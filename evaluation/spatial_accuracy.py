"""Dokładność odległości od drogi liczonej w systemie (rozdział 6.6 pracy).

System liczy odległość budynku od drogi tak samo jak zapytanie z planem
``near``: od punktu ``location`` budynku (centroid) do najbliższego z
wierzchołków drogi zagęszczonych co 20 m, funkcją ``point.distance`` w WGS-84.
Skrypt porównuje tę wartość z odległością obliczoną dokładnie w układzie
PL-1992 (EPSG:2180):

* od centroidu budynku do linii drogi — błąd samego algorytmu,
* od obrysu budynku do linii drogi — różnica wobec odległości „od budynku”.

Przykład:
    python -m evaluation.spatial_accuracy --roads-per-class 8
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import random
import statistics
from pathlib import Path
from typing import Sequence

from pyproj import Transformer
import shapely
from shapely.ops import transform

from backend.dynamic_query import METRES_PER_DEGREE
from backend.main import create_driver
from evaluation.dataset import EVALUATION_DIR

RESULTS_DIR = EVALUATION_DIR / "results"
THRESHOLDS_M = (50, 100, 200, 500)
# Margines większy od największego progu, żeby złapać też budynki, które
# system odrzuca, a dokładna odległość mieści się w progu.
SEARCH_RADIUS_M = max(THRESHOLDS_M) + 150

ROADS_QUERY = "MATCH (r:Road) RETURN r.id AS id, r.KLASADROGI AS road_class ORDER BY id"

# To samo wyrażenie co w backend.dynamic_query._near_lines.
PAIRS_QUERY = f"""
MATCH (r:Road {{id: $road_id}})
MATCH (n:Building)
WHERE point.withinBBox(
    n.location,
    point({{
        latitude: r.bbox_min.latitude - $lat_margin,
        longitude: r.bbox_min.longitude - $radius / ({METRES_PER_DEGREE}.0 * cos(radians(r.bbox_max.latitude)))
    }}),
    point({{
        latitude: r.bbox_max.latitude + $lat_margin,
        longitude: r.bbox_max.longitude + $radius / ({METRES_PER_DEGREE}.0 * cos(radians(r.bbox_max.latitude)))
    }})
)
WITH r, n, reduce(
    best = -1.0,
    vertex IN r.vertices |
    CASE
        WHEN best < 0 OR point.distance(vertex, n.location) < best
        THEN point.distance(vertex, n.location)
        ELSE best
    END
) AS distance
WHERE distance <= $radius
RETURN r.geometry AS road_geometry, n.id AS building, n.geometry AS building_geometry,
       distance AS system_m
"""

_TO_PL1992 = Transformer.from_crs("EPSG:4326", "EPSG:2180", always_xy=True)


def to_pl1992(wkt: str):
    return transform(_TO_PL1992.transform, shapely.from_wkt(wkt))


def sample_roads(rows: Sequence[dict], per_class: int, seed: int) -> list[dict]:
    """Stała (seed) próba odcinków dróg, po kilka z każdej klasy."""
    by_class: dict[str, list[dict]] = {}
    for row in rows:
        by_class.setdefault(row["road_class"] or "brak", []).append(row)
    rng = random.Random(seed)
    sample = []
    for road_class in sorted(by_class):
        roads = by_class[road_class]
        sample.extend(rng.sample(roads, min(per_class, len(roads))))
    return sample


def measure_pairs(rows: Sequence[dict]) -> list[dict]:
    pairs, roads = [], {}
    for row in rows:
        road = roads.get(row["road_geometry"])
        if road is None:
            road = roads[row["road_geometry"]] = to_pl1992(row["road_geometry"])
        building = to_pl1992(row["building_geometry"])
        pairs.append(
            {
                "building": row["building"],
                "system_m": row["system_m"],
                "centroid_m": building.centroid.distance(road),
                "outline_m": building.distance(road),
            }
        )
    return pairs


def _stats(values: Sequence[float]) -> dict[str, float]:
    ordered = sorted(values)
    absolute = sorted(abs(value) for value in values)
    return {
        "mean_m": statistics.fmean(ordered),
        "mean_abs_m": statistics.fmean(absolute),
        "median_abs_m": statistics.median(absolute),
        "p95_abs_m": absolute[max(0, round(0.95 * len(absolute)) - 1)],
        "max_abs_m": absolute[-1],
    }


def classification(pairs: Sequence[dict], reference: str, threshold: float) -> dict[str, float]:
    """Zgodność decyzji „w odległości ≤ progu” systemu i odległości dokładnej."""
    inside_exact = [p for p in pairs if p[reference] <= threshold]
    inside_system = [p for p in pairs if p["system_m"] <= threshold]
    missed = sum(1 for p in inside_exact if p["system_m"] > threshold)
    extra = sum(1 for p in inside_system if p[reference] > threshold)
    relevant = len(inside_exact) + extra
    return {
        "threshold_m": threshold,
        "exact_inside": len(inside_exact),
        "system_inside": len(inside_system),
        "missed": missed,
        "extra": extra,
        "agreement": 1 - (missed + extra) / relevant if relevant else 1.0,
    }


def summarize(pairs: Sequence[dict]) -> dict:
    # Błędy liczymy w zakresie, o który użytkownik może zapytać.
    within = [p for p in pairs if min(p["system_m"], p["centroid_m"]) <= max(THRESHOLDS_M)]
    return {
        "pairs": len(within),
        "buildings": len({p["building"] for p in within}),
        "algorithm_error": _stats([p["system_m"] - p["centroid_m"] for p in within]),
        "outline_difference": _stats([p["system_m"] - p["outline_m"] for p in within]),
        "vs_centroid": [classification(pairs, "centroid_m", t) for t in THRESHOLDS_M],
        "vs_outline": [classification(pairs, "outline_m", t) for t in THRESHOLDS_M],
    }


def render_markdown(meta: dict, summary: dict) -> str:
    def row(name, s):
        return (f"| {name} | {s['mean_m']:+.2f} | {s['mean_abs_m']:.2f} | {s['median_abs_m']:.2f}"
                f" | {s['p95_abs_m']:.2f} | {s['max_abs_m']:.2f} |")

    lines = [
        "# Dokładność odległości od drogi",
        "",
        f"- Odcinki dróg w próbie: {meta['roads']} (po {meta['roads_per_class']} z każdej klasy, seed {meta['seed']})",
        f"- Par budynek–droga do {max(THRESHOLDS_M)} m: {summary['pairs']} ({summary['buildings']} budynków)",
        "",
        "## Różnica odległości systemu i dokładnej [m]",
        "",
        "| Porównanie | Średnia (ze znakiem) | Śr. bezwzględna | Mediana | p95 | Maks. |",
        "|---|---:|---:|---:|---:|---:|",
        row("system − centroid do linii (błąd algorytmu)", summary["algorithm_error"]),
        row("system − obrys do linii", summary["outline_difference"]),
        "",
    ]
    for key, title in (("vs_centroid", "centroid budynku"), ("vs_outline", "obrys budynku")):
        lines += [
            f"## Zgodność decyzji „w odległości ≤ X” (odniesienie: {title})",
            "",
            "| Próg | Wg dokładnej | Wg systemu | Pominięte | Nadmiarowe | Zgodność |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
        for c in summary[key]:
            lines.append(f"| {c['threshold_m']} m | {c['exact_inside']} | {c['system_inside']} | {c['missed']}"
                         f" | {c['extra']} | {100 * c['agreement']:.2f}% |")
        lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--roads-per-class", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=RESULTS_DIR)
    args = parser.parse_args(argv)

    driver = create_driver()
    rows = []
    try:
        with driver.session() as session:
            roads = sample_roads(session.run(ROADS_QUERY).data(), args.roads_per_class, args.seed)
            for road in roads:
                rows += session.run(
                    PAIRS_QUERY,
                    road_id=road["id"],
                    radius=float(SEARCH_RADIUS_M),
                    lat_margin=SEARCH_RADIUS_M / METRES_PER_DEGREE,
                ).data()
    finally:
        driver.close()

    pairs = measure_pairs(rows)
    summary = summarize(pairs)
    meta = {
        "roads": len(roads),
        "roads_per_class": args.roads_per_class,
        "seed": args.seed,
        "road_ids": [road["id"] for road in roads],
        "started": datetime.now().isoformat(timespec="seconds"),
    }
    args.output.mkdir(parents=True, exist_ok=True)
    stem = args.output / datetime.now().strftime("spatial-accuracy_%Y%m%d-%H%M")
    stem.with_suffix(".json").write_text(
        json.dumps({"meta": meta, "summary": summary, "pairs": pairs}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    markdown = render_markdown(meta, summary)
    stem.with_suffix(".md").write_text(markdown, encoding="utf-8")
    print(markdown)
    print(f"Zapisano: {stem}.json / .md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
