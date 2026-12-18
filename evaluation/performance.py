"""Wydajność systemu (rozdział 6.7 pracy).

Trzy pomiary, każdy włączany osobno:

``--neo4j``       czas wykonania w Neo4j zapytań zbudowanych z planów wzorcowych
                  (rozgrzewka + kilka powtórzeń, bez modelu),
``--e2e``         pełna obsługa polecenia przez endpoint ``POST /query``
                  (w procesie, przez TestClient) z podziałem na etapy:
                  model, Neo4j, usługi ewidencji i pozostałe,
``--cold-start``  czas wczytania modelu przez Ollamę po zwolnieniu pamięci.

Przykład:
    python -m evaluation.performance --neo4j --e2e --cold-start
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import statistics
import time
from typing import Sequence
import urllib.request

from backend.dynamic_query import DynamicPlan, build_dynamic_query
import backend.main as app_module
from evaluation.dataset import EVALUATION_DIR, load_items, load_schema, parse_expected

RESULTS_DIR = EVALUATION_DIR / "results"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")


def describe(values: Sequence[float]) -> dict[str, float] | None:
    if not values:
        return None
    ordered = sorted(values)
    return {
        "n": len(ordered),
        "mean_s": statistics.fmean(ordered),
        "median_s": statistics.median(ordered),
        "p95_s": ordered[max(0, round(0.95 * len(ordered)) - 1)],
        "max_s": ordered[-1],
    }


# --- 1. Neo4j -----------------------------------------------------------------

def _timed_read(tx, cypher, parameters):
    result = tx.run(cypher, parameters)
    rows = list(result)
    summary = result.consume()
    return len(rows), summary.result_available_after, summary.result_consumed_after


def measure_neo4j(items: Sequence[dict], repeats: int) -> list[dict]:
    schema = load_schema()
    driver = app_module.create_driver()
    records = []
    try:
        with driver.session() as session:
            for item in items:
                plan = parse_expected(item["expected"][0], schema)
                if not isinstance(plan, DynamicPlan):
                    continue
                cypher = build_dynamic_query(plan, schema)
                session.execute_read(_timed_read, cypher.text, cypher.parameters)  # rozgrzewka
                runs = []
                for _ in range(repeats):
                    started = time.perf_counter()
                    rows, available, consumed = session.execute_read(
                        _timed_read, cypher.text, cypher.parameters
                    )
                    runs.append(
                        {"client_s": time.perf_counter() - started,
                         "server_s": (available + consumed) / 1000}
                    )
                records.append(
                    {
                        "id": item["id"],
                        "category": item["category"],
                        "query": item["query"],
                        "rows": rows,
                        "client_s": statistics.median(r["client_s"] for r in runs),
                        "server_s": statistics.median(r["server_s"] for r in runs),
                    }
                )
                print(f"{item['id']:5} {records[-1]['client_s']:7.3f} s  {rows:5} wierszy  {item['query']}",
                      flush=True)
    finally:
        driver.close()
    return records


# --- 2. Pełna obsługa polecenia -------------------------------------------------

class StageTimer:
    """Mierzy czas funkcji backend.main wywoływanych przez endpoint."""

    def __init__(self):
        self.stages: dict[str, float] = {}
        self._depth = 0

    def wrap(self, stage: str, function):
        def timed(*args, **kwargs):
            # run_query wywołane z wnętrza usług ewidencji liczy się do nich.
            if self._depth and stage == "neo4j":
                return function(*args, **kwargs)
            self._depth += 1
            started = time.perf_counter()
            try:
                return function(*args, **kwargs)
            finally:
                self._depth -= 1
                self.stages[stage] = self.stages.get(stage, 0.0) + time.perf_counter() - started
        return timed


@contextmanager
def patched_stages(timer: StageTimer):
    names = {"query_llama_dynamic": "model", "query_llama": "model",
             "run_query": "neo4j", "lookup_cadastre": "cadastre"}
    originals = {name: getattr(app_module, name) for name in names}
    for name, stage in names.items():
        setattr(app_module, name, timer.wrap(stage, originals[name]))
    try:
        yield
    finally:
        for name, function in originals.items():
            setattr(app_module, name, function)


def measure_e2e(items: Sequence[dict]) -> list[dict]:
    from fastapi.testclient import TestClient

    client = TestClient(app_module.app)
    client.post("/query", json={"query": "Znajdź budynki w powiecie zambrowskim"})  # wczytanie modelu
    records = []
    for item in items:
        timer = StageTimer()
        body = {"query": item["query"]}
        if item.get("context"):
            body["context"] = item["context"]
        with patched_stages(timer):
            started = time.perf_counter()
            response = client.post("/query", json=body)
            total = time.perf_counter() - started
        stages = {stage: timer.stages.get(stage, 0.0) for stage in ("model", "neo4j", "cadastre")}
        stages["other"] = max(0.0, total - sum(stages.values()))
        payload = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
        records.append(
            {
                "id": item["id"],
                "category": item["category"],
                "query": item["query"],
                "status": response.status_code,
                "rows": len(payload.get("results") or []),
                "bytes": len(response.content),
                "total_s": total,
                **{f"{stage}_s": value for stage, value in stages.items()},
            }
        )
        print(f"{item['id']:5} {total:7.2f} s  model {stages['model']:5.2f}  neo4j {stages['neo4j']:5.2f}"
              f"  ewidencja {stages['cadastre']:5.2f}  {response.status_code}  {item['query']}", flush=True)
    return records


# --- 3. Wczytanie modelu ------------------------------------------------------

def _ollama(path: str, body: dict) -> dict:
    request = urllib.request.Request(
        OLLAMA_URL + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.loads(response.read())


def measure_cold_start(models: Sequence[str], repeats: int) -> list[dict]:
    records = []
    for model in models:
        for run in range(repeats):
            _ollama("/api/generate", {"model": model, "keep_alive": 0})  # zwolnienie pamięci
            time.sleep(3)
            started = time.perf_counter()
            answer = _ollama("/api/generate", {
                "model": model, "prompt": "OK", "stream": False, "think": False,
                "options": {**app_module.OLLAMA_OPTIONS, "num_predict": 1},
            })
            records.append({"model": model, "run": run, "total_s": time.perf_counter() - started,
                            "load_s": answer.get("load_duration", 0) / 1e9})
            print(f"{model} #{run + 1}: wczytanie {records[-1]['load_s']:.2f} s", flush=True)
    return records


# --- Raport -------------------------------------------------------------------

def _by_category(records, key):
    categories: dict[str, list[float]] = {}
    for record in records:
        categories.setdefault(record["category"], []).append(record[key])
    return {category: describe(values) for category, values in categories.items()}


def summarize(neo4j, e2e, cold) -> dict:
    summary = {}
    if neo4j:
        summary["neo4j"] = {"all": describe([r["client_s"] for r in neo4j]),
                            "server": describe([r["server_s"] for r in neo4j]),
                            "categories": _by_category(neo4j, "client_s")}
    if e2e:
        ok = [r for r in e2e if r["status"] == 200]
        summary["e2e"] = {
            "all": describe([r["total_s"] for r in ok]),
            "stages": {stage: statistics.fmean(r[f"{stage}_s"] for r in ok)
                       for stage in ("model", "neo4j", "cadastre", "other")},
            "categories": _by_category(ok, "total_s"),
            "errors": len(e2e) - len(ok),
        }
    if cold:
        models: dict[str, list[float]] = {}
        for record in cold:
            models.setdefault(record["model"], []).append(record["load_s"])
        summary["cold_start"] = {model: describe(values) for model, values in models.items()}
    return summary


def _fmt(stats, key="mean_s"):
    return "—" if not stats else f"{stats[key]:.3f} s"


def render_markdown(summary: dict, neo4j: Sequence[dict]) -> str:
    lines = ["# Wydajność systemu", ""]
    if "neo4j" in summary:
        s = summary["neo4j"]
        lines += ["## Zapytania w Neo4j (plany wzorcowe, mediana z powtórzeń)", "",
                  f"- Wszystkie: średnio {_fmt(s['all'])}, mediana {_fmt(s['all'], 'median_s')},"
                  f" p95 {_fmt(s['all'], 'p95_s')}, maks. {_fmt(s['all'], 'max_s')} ({s['all']['n']} zapytań)",
                  f"- Czas po stronie serwera Neo4j: średnio {_fmt(s['server'])}", "",
                  "| Kategoria | Zapytania | Średnio | Mediana | Maks. |", "|---|---:|---:|---:|---:|"]
        for category, c in s["categories"].items():
            lines.append(f"| {category} | {c['n']} | {_fmt(c)} | {_fmt(c, 'median_s')} | {_fmt(c, 'max_s')} |")
        lines += ["", "Najwolniejsze:", "", "| Id | Polecenie | Wiersze | Czas |", "|---|---|---:|---:|"]
        for r in sorted(neo4j, key=lambda r: -r["client_s"])[:5]:
            lines.append(f"| {r['id']} | {r['query']} | {r['rows']} | {r['client_s']:.3f} s |")
        lines.append("")
    if "e2e" in summary:
        s = summary["e2e"]
        st = s["stages"]
        lines += ["## Pełna obsługa polecenia (POST /query)", "",
                  f"- Średnio {_fmt(s['all'])}, mediana {_fmt(s['all'], 'median_s')}, p95 {_fmt(s['all'], 'p95_s')}"
                  f" ({s['all']['n']} poleceń, błędów: {s['errors']})",
                  f"- Średni podział: model {st['model']:.2f} s, Neo4j {st['neo4j']:.3f} s,"
                  f" usługi ewidencji {st['cadastre']:.2f} s, pozostałe {st['other']:.3f} s", "",
                  "| Kategoria | Polecenia | Średnio | Mediana | Maks. |", "|---|---:|---:|---:|---:|"]
        for category, c in s["categories"].items():
            lines.append(f"| {category} | {c['n']} | {_fmt(c)} | {_fmt(c, 'median_s')} | {_fmt(c, 'max_s')} |")
        lines.append("")
    if "cold_start" in summary:
        lines += ["## Wczytanie modelu do pamięci", "", "| Model | Średnio | Maks. |", "|---|---:|---:|"]
        for model, c in summary["cold_start"].items():
            lines.append(f"| {model} | {c['mean_s']:.1f} s | {c['max_s']:.1f} s |")
        lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--neo4j", action="store_true")
    parser.add_argument("--e2e", action="store_true")
    parser.add_argument("--cold-start", action="store_true")
    parser.add_argument("--repeat", type=int, default=5, help="powtórzenia zapytań Neo4j")
    parser.add_argument("--cold-repeat", type=int, default=3)
    parser.add_argument("--models", nargs="+", default=[app_module.OLLAMA_MODEL])
    parser.add_argument("--category", action="append")
    parser.add_argument("--output", type=Path, default=RESULTS_DIR)
    args = parser.parse_args(argv)

    items = [i for i in load_items() if not args.category or i["category"] in args.category]
    neo4j = measure_neo4j(items, args.repeat) if args.neo4j else []
    e2e = measure_e2e(items) if args.e2e else []
    cold = measure_cold_start(args.models, args.cold_repeat) if args.cold_start else []

    summary = summarize(neo4j, e2e, cold)
    meta = {"model": app_module.OLLAMA_MODEL, "repeat": args.repeat,
            "started": datetime.now().isoformat(timespec="seconds")}
    args.output.mkdir(parents=True, exist_ok=True)
    stem = args.output / datetime.now().strftime("performance_%Y%m%d-%H%M")
    stem.with_suffix(".json").write_text(
        json.dumps({"meta": meta, "summary": summary, "neo4j": neo4j, "e2e": e2e, "cold_start": cold},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    markdown = render_markdown(summary, neo4j)
    stem.with_suffix(".md").write_text(markdown, encoding="utf-8")
    print(markdown)
    print(f"Zapisano: {stem}.json / .md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
