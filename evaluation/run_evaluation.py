"""Ewaluacja modelu językowego na zestawie poleceń testowych.

Każde polecenie przechodzi tę samą drogę co w aplikacji: szybka ścieżka dla
pełnego identyfikatora działki, w przeciwnym razie model (Ollama) →
walidacja i uzgodnienie planu z treścią polecenia. Wynikowy plan porównujemy
z planem wzorcowym, a z ``--execute`` także wyniki zapytań w Neo4j.

Przykład:
    python -m evaluation.run_evaluation --model llama3.1:8b
    python -m evaluation.run_evaluation --model qwen3.5:9b --no-think --execute

Eksperymenty do rozdziału 6 (każdy zapisuje osobny raport z etykietą --tag):
    --num-ctx 2048          okno kontekstu modelu
    --temperature 0.8       temperatura próbkowania
    --repeat 5              każde polecenie kilka razy (powtarzalność)
    --no-reconcile          plan bez korekt intencji po stronie serwera
    --legacy                pierwsza wersja promptu (tylko budynki)
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from datetime import datetime
import json
from pathlib import Path
import re
import time

from backend.cadastre import CadastrePlan, serialize_cadastre_plan
from backend.dynamic_query import (
    DynamicPlan,
    DynamicPlanError,
    build_dynamic_query,
    serialize_dynamic_plan,
    validate_dynamic_plan,
)
from backend.interpret import fast_path_plan, interpret_model_response
from backend.main import (
    OLLAMA_MODEL,
    OLLAMA_OPTIONS,
    conversation_context,
    create_driver,
    get_known_area_names,
    query_llama,
    query_llama_dynamic,
    run_query,
)
from backend.schema import GraphSchema
from evaluation.dataset import EVALUATION_DIR, load_items, load_schema, parse_expected
from evaluation.scoring import score_item, summarize

RESULTS_DIR = EVALUATION_DIR / "results"
WARMUP_QUERY = "Znajdź budynki w powiecie zambrowskim"

AskModel = Callable[[str, GraphSchema, dict | None], str]
Execute = Callable[[DynamicPlan, GraphSchema], list[dict]]


def _serialize(plan: DynamicPlan | CadastrePlan | None) -> str | None:
    if isinstance(plan, DynamicPlan):
        return serialize_dynamic_plan(plan)
    if isinstance(plan, CadastrePlan):
        return serialize_cadastre_plan(plan)
    return None


def result_key(rows: Sequence[dict], ordered: bool) -> tuple:
    """Comparable form of query results.

    Object lists are compared by id (returned fields may differ between
    equally good plans); statistics rows have no id and are compared whole.
    """
    if rows and all("id" in row for row in rows):
        items = [str(row["id"]) for row in rows]
    else:
        items = [json.dumps(row, sort_keys=True, default=str) for row in rows]
    return tuple(items) if ordered else tuple(sorted(items))


LEGACY_RETURN_FIELDS = ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"]


def legacy_plan(raw_response: str, schema: GraphSchema) -> DynamicPlan | None:
    """Translate an answer of the first prompt version into a plan.

    The old prompt returned only an area and a building function; the
    application then ran a fixed Cypher template. Expressed as a plan, the
    answer can be scored exactly like the current one.
    """
    try:
        data = json.loads(raw_response)
        function = data.get("building_function")
        filters = []
        if function not in (None, "", "null"):
            filters.append({"property": "fobud", "operator": "contains", "value": function})
        return validate_dynamic_plan(
            {
                "target": "Building",
                "area": {"name": data["area_name"], "level": data["area_level"]},
                "filters": filters,
                "return_fields": LEGACY_RETURN_FIELDS,
                "limit": 1000,
            },
            schema,
        )
    except (DynamicPlanError, TypeError, ValueError, KeyError, AttributeError):
        return None


def consistency(records: Sequence[dict]) -> dict[str, object] | None:
    """How often repeated runs of the same command gave the same plan."""
    plans: dict[str, list] = {}
    for record in records:
        plans.setdefault(record["id"], []).append(record.get("plan"))
    repeated = {key: value for key, value in plans.items() if len(value) > 1}
    if not repeated:
        return None
    distinct = [len(set(value)) for value in repeated.values()]
    return {
        "items": len(repeated),
        "runs_per_item": max(len(value) for value in repeated.values()),
        "identical_share": sum(1 for count in distinct if count == 1) / len(distinct),
        "mean_distinct_plans": sum(distinct) / len(distinct),
    }


def _results_match(expected: DynamicPlan, actual: DynamicPlan, schema, execute: Execute) -> bool:
    ordered = expected.order_by is not None
    return result_key(execute(expected, schema), ordered) == result_key(
        execute(actual, schema), ordered
    )


def evaluate_item(
    item: dict,
    schema: GraphSchema,
    ask_model: AskModel,
    area_names: Sequence[str] | None = None,
    execute: Execute | None = None,
    reconcile: bool = True,
    legacy: bool = False,
) -> dict:
    """Run one command and score the plan the application would use."""
    if area_names is None:
        area_names = get_known_area_names()
    expected = [parse_expected(plan, schema) for plan in item["expected"]]
    context = conversation_context(item.get("context"), schema)
    record = {
        "id": item["id"],
        "category": item["category"],
        "query": item["query"],
        "fast_path": False,
        "raw_response": None,
        "plan": None,
        "error": None,
        "latency_s": 0.0,
        "result_correct": None,
    }

    plan = fast_path_plan(item["query"])
    if plan is not None:
        record["fast_path"] = True
    else:
        started = time.perf_counter()
        try:
            raw = ask_model(item["query"], schema, context)
        except Exception as error:  # błąd modelu liczymy jako złą odpowiedź
            record["latency_s"] = time.perf_counter() - started
            record["error"] = f"{type(error).__name__}: {error}"
            raw = None
        else:
            record["latency_s"] = time.perf_counter() - started
        record["raw_response"] = raw
        if raw is not None and legacy:
            plan = legacy_plan(raw, schema)
            record["error"] = None if plan is not None else "Legacy answer is not a valid plan"
        elif raw is not None:
            interpretation = interpret_model_response(
                raw, item["query"], schema, context, area_names, reconcile=reconcile
            )
            plan = interpretation.plan if interpretation.kind != "invalid" else None
            record["error"] = interpretation.error

    record["valid"] = plan is not None
    record["plan"] = _serialize(plan)
    score = score_item(expected, plan, item.get("accept_distances"))
    record["correct"] = score["correct"]
    record["components"] = score["components"]
    record["matched_alternative"] = score["matched_alternative"]

    reference = expected[score["matched_alternative"]]
    if execute is not None and isinstance(reference, DynamicPlan):
        if isinstance(plan, DynamicPlan):
            try:
                record["result_correct"] = _results_match(reference, plan, schema, execute)
            except Exception as error:
                record["result_correct"] = False
                record["error"] = record["error"] or f"Neo4j: {error}"
        else:
            record["result_correct"] = False
    return record


def _percent(value: float | None) -> str:
    return "—" if value is None else f"{100 * value:.1f}%"


def _seconds(value: float | None) -> str:
    return "—" if value is None else f"{value:.2f} s"


def render_markdown(meta: dict, records: Sequence[dict]) -> str:
    summary = summarize(records)
    summary["consistency"] = consistency(records)
    think = {None: "domyślnie", True: "włączone", False: "wyłączone"}[meta.get("think")]
    options = meta.get("options") or OLLAMA_OPTIONS
    title = f"# Ewaluacja modelu {meta['model']}"
    if meta.get("tag"):
        title += f" ({meta['tag']})"
    prompt = "pierwsza wersja (tylko budynki)" if meta.get("legacy") else "aktualny"
    reconciled = "nie" if meta.get("reconcile") is False else "tak"
    lines = [
        title,
        "",
        f"- Myślenie (think): {think}",
        f"- Okno kontekstu: {options.get('num_ctx')}, temperatura: {options.get('temperature')}",
        f"- Prompt: {prompt}, korekty intencji: {reconciled}",
        f"- Polecenia: {summary['items']}",
        f"- Poprawny plan (dokładność): **{_percent(summary['plan_accuracy'])}**",
        f"- Plan poprawny składniowo: {_percent(summary['valid_rate'])}",
        f"- Zgodność wyników w Neo4j: {_percent(summary['result_accuracy'])}",
        f"- Czas odpowiedzi modelu: średnio {_seconds(summary['latency']['mean_s'])},"
        f" mediana {_seconds(summary['latency']['median_s'])},"
        f" p95 {_seconds(summary['latency']['p95_s'])}"
        f" ({summary['latency']['model_calls']} wywołań)",
    ]
    repeated = summary.get("consistency")
    if repeated:
        lines.append(
            f"- Powtórzenia: {repeated['runs_per_item']} na polecenie; identyczny plan we wszystkich:"
            f" {_percent(repeated['identical_share'])}; średnio"
            f" {repeated['mean_distinct_plans']:.2f} różnych planów na polecenie"
        )
    lines += [
        "",
        "## Kategorie",
        "",
        "| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |",
        "|---|---:|---:|---:|---:|",
    ]
    for category, values in summary["categories"].items():
        lines.append(
            f"| {category} | {values['items']} | {_percent(values['plan_accuracy'])}"
            f" | {_percent(values['valid_rate'])} | {_percent(values['result_accuracy'])} |"
        )
    lines += ["", "## Składowe planu", "", "| Składowa | Trafność |", "|---|---:|"]
    for name, value in summary["components"].items():
        lines.append(f"| {name} | {_percent(value)} |")

    failed = [record for record in records if not record["correct"]]
    lines += ["", f"## Błędne odpowiedzi ({len(failed)})", ""]
    if failed:
        lines += ["| Id | Polecenie | Błędne składowe | Plan modelu |", "|---|---|---|---|"]
    for record in failed:
        wrong = [name for name, value in (record.get("components") or {}).items() if value is False]
        detail = record.get("plan") or record.get("error") or "brak planu"
        detail = str(detail).replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {record['id']} | {record['query']} | {', '.join(wrong) or '—'} | `{detail}` |"
        )
    return "\n".join(lines) + "\n"


def _neo4j_executor():
    driver = create_driver()
    # Bez bazy każde porównanie wypadłoby jako błąd — lepiej przerwać od razu.
    driver.verify_connectivity()

    def execute(plan: DynamicPlan, schema: GraphSchema) -> list[dict]:
        cypher = build_dynamic_query(plan, schema)
        return run_query(cypher.text, cypher.parameters, driver=driver)

    return driver, execute


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", default=OLLAMA_MODEL)
    think = parser.add_mutually_exclusive_group()
    think.add_argument("--think", dest="think", action="store_true", default=None)
    think.add_argument("--no-think", dest="think", action="store_false")
    parser.add_argument("--execute", action="store_true", help="porównaj też wyniki zapytań w Neo4j")
    parser.add_argument("--category", action="append", help="tylko wybrane kategorie")
    parser.add_argument("--ids", nargs="+", help="tylko wybrane polecenia")
    parser.add_argument("--output", type=Path, default=RESULTS_DIR)
    parser.add_argument("--num-ctx", type=int, help="okno kontekstu (domyślnie jak w aplikacji)")
    parser.add_argument("--temperature", type=float, help="temperatura (domyślnie jak w aplikacji)")
    parser.add_argument("--repeat", type=int, default=1, help="ile razy wysłać każde polecenie")
    parser.add_argument("--no-reconcile", dest="reconcile", action="store_false",
                        help="bez korekt intencji po stronie serwera")
    parser.add_argument("--legacy", action="store_true", help="pierwsza wersja promptu (tylko budynki)")
    parser.add_argument("--tag", help="etykieta eksperymentu w nazwie raportu")
    args = parser.parse_args(argv)

    schema = load_schema()
    items = load_items()
    if args.category:
        items = [item for item in items if item["category"] in args.category]
    if args.ids:
        items = [item for item in items if item["id"] in args.ids]

    options = dict(OLLAMA_OPTIONS)
    if args.num_ctx is not None:
        options["num_ctx"] = args.num_ctx
    if args.temperature is not None:
        options["temperature"] = args.temperature

    def ask(query, schema, context):
        if args.legacy:
            return query_llama(query, model=args.model, options=options, think=args.think)
        return query_llama_dynamic(
            query, schema, context=context, model=args.model, think=args.think, options=options
        )

    # Pierwsze wywołanie ładuje model do pamięci — nie wliczamy go do czasu.
    ask(WARMUP_QUERY, schema, None)

    driver, execute = _neo4j_executor() if args.execute else (None, None)
    records = []
    try:
        runs = [(item, run) for run in range(args.repeat) for item in items]
        for number, (item, run) in enumerate(runs, start=1):
            record = evaluate_item(
                item, schema, ask, execute=execute, reconcile=args.reconcile, legacy=args.legacy
            )
            record["run"] = run
            records.append(record)
            mark = "OK " if record["correct"] else "ŹLE"
            print(
                f"[{number:3}/{len(runs)}] {mark} {record['latency_s']:6.2f} s  {item['id']}  {item['query']}",
                flush=True,
            )
    finally:
        if driver is not None:
            driver.close()

    meta = {
        "model": args.model,
        "think": args.think,
        "execute": args.execute,
        "options": options,
        "repeat": args.repeat,
        "reconcile": args.reconcile,
        "legacy": args.legacy,
        "tag": args.tag,
        "started": datetime.now().isoformat(timespec="seconds"),
    }
    args.output.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9.]+", "-", args.model) + datetime.now().strftime("_%Y%m%d-%H%M")
    if args.think is not None:
        stem += "_think" if args.think else "_nothink"
    if args.tag:
        stem += "_" + re.sub(r"[^A-Za-z0-9.]+", "-", args.tag)
    summary = summarize(records)
    summary["consistency"] = consistency(records)
    (args.output / f"{stem}.json").write_text(
        json.dumps({"meta": meta, "summary": summary, "records": records}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    report = render_markdown(meta, records)
    (args.output / f"{stem}.md").write_text(report, encoding="utf-8")
    print()
    print(report.split("## Błędne")[0])
    print(f"Zapisano: {args.output / stem}.json / .md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
