"""Porównanie planu wygenerowanego przez model z planem wzorcowym.

Plan jest oceniany składowymi (cel, obszar, filtry, odległość, agregacja,
sortowanie, adres/działka). Teksty porównujemy po sprowadzeniu do wspólnego
rdzenia, bo w języku polskim ta sama wartość ma wiele form fleksyjnych
(„Ostrowska” / „Ostrowskiej”), a backend i tak wyszukuje po prefiksie.
Liczby, numery dróg, domów i działek muszą zgadzać się dokładnie.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
import statistics

from backend.cadastre import CadastrePlan
from backend.dynamic_query import DynamicFilter, DynamicPlan, _normalise_token

TEXT_OPERATORS = frozenset({"equals", "contains", "starts_with", "token_equals"})
# Ile końcowych liter może się różnić, żeby dwie formy uznać za ten sam rdzeń.
INFLECTION_SLACK = 3
MIN_STEM = 4


def _fold(value: object) -> str:
    return _normalise_token(str(value))


def _common_prefix(left: str, right: str) -> int:
    size = 0
    for a, b in zip(left, right):
        if a != b:
            break
        size += 1
    return size


def _words_match(left: str, right: str) -> bool:
    if any(character.isdigit() for character in left + right):
        return left == right
    shorter = min(len(left), len(right))
    needed = max(min(MIN_STEM, shorter), shorter - INFLECTION_SLACK)
    return _common_prefix(left, right) >= needed


def texts_match(expected: object, actual: object) -> bool:
    """True when every expected word occurs in the actual text.

    Words are compared up to inflection and diacritics, so the model may be
    more specific than the reference („wieża widokowa” for „widokow”), but
    not more general („wieża” for „wieża widokowa”).
    """
    wanted, got = _fold(expected).split("_"), _fold(actual).split("_")
    wanted, got = [w for w in wanted if w], [w for w in got if w]
    if not wanted or not got:
        return wanted == got
    return all(any(_words_match(w, g) for g in got) for w in wanted)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _numeric_condition(item: DynamicFilter) -> tuple[str, float]:
    # „> 2” i „>= 3” to dla liczb całkowitych ten sam warunek.
    operator, value = item.operator, item.value
    if isinstance(value, int) and operator == "gt":
        return "gte", value + 1
    if isinstance(value, int) and operator == "lt":
        return "lte", value - 1
    return operator, float(value)


def filters_match(expected: DynamicFilter, actual: DynamicFilter) -> bool:
    if expected.property != actual.property:
        return False
    if _is_number(expected.value) or _is_number(actual.value):
        if not (_is_number(expected.value) and _is_number(actual.value)):
            return False
        return _numeric_condition(expected) == _numeric_condition(actual)
    if expected.operator not in TEXT_OPERATORS or actual.operator not in TEXT_OPERATORS:
        return expected.operator == actual.operator and expected.value == actual.value
    return texts_match(expected.value, actual.value)


def filter_sets_match(
    expected: Sequence[DynamicFilter], actual: Sequence[DynamicFilter]
) -> bool:
    """Every expected condition is present and nothing was added."""
    if len(expected) != len(actual):
        return False
    remaining = list(actual)
    for wanted in expected:
        found = next((item for item in remaining if filters_match(wanted, item)), None)
        if found is None:
            return False
        remaining.remove(found)
    return True


def _optional(expected: object, actual: object, compare) -> bool | None:
    if expected is None and actual is None:
        return None
    if expected is None or actual is None:
        return False
    return compare(expected, actual)


def _compare_dynamic(
    expected: DynamicPlan,
    actual: DynamicPlan,
    accept_distances: Iterable[float] | None,
) -> dict[str, bool | None]:
    distances = set(accept_distances or ())

    def near_match(wanted, got) -> bool:
        allowed = distances | {wanted.distance_m}
        return (
            wanted.target == got.target
            and got.distance_m in allowed
            and filter_sets_match(wanted.filters, got.filters)
        )

    def order_match(wanted, got) -> bool:
        return (
            wanted.property == got.property
            and wanted.direction == got.direction
            and expected.limit == actual.limit
        )

    return {
        "target": expected.target == actual.target,
        "area": _optional(
            expected.area,
            actual.area,
            lambda wanted, got: _fold(wanted.name) == _fold(got.name)
            and wanted.level == got.level,
        ),
        "filters": filter_sets_match(expected.filters, actual.filters),
        "near": _optional(expected.near, actual.near, near_match),
        "aggregate": _optional(expected.aggregate, actual.aggregate, lambda a, b: a == b),
        "order_by": _optional(expected.order_by, actual.order_by, order_match),
    }


def _compare_cadastre(expected: CadastrePlan, actual: CadastrePlan) -> dict[str, bool | None]:
    def address_match(wanted, got) -> bool:
        return (
            texts_match(wanted.locality, got.locality)
            and _optional(wanted.street, got.street, texts_match) is not False
            and _fold(wanted.number) == _fold(got.number)
        )

    def parcel_match() -> bool | None:
        if expected.parcel_id is not None:
            return expected.parcel_id == actual.parcel_id
        if expected.parcel_number is None:
            return None
        if expected.parcel_number != actual.parcel_number:
            return False
        # Obręb i miejscowość ULDK traktuje tak samo, więc model może użyć dowolnego.
        wanted = [place for place in (expected.region, expected.locality) if place]
        got = [place for place in (actual.region, actual.locality) if place]
        return any(texts_match(a, b) for a in wanted for b in got)

    return {
        "target": expected.kind == actual.kind,
        "address": _optional(expected.address, actual.address, address_match),
        "parcel": parcel_match(),
        "contents": expected.contents == actual.contents,
    }


def compare_plans(
    expected: DynamicPlan | CadastrePlan,
    actual: DynamicPlan | CadastrePlan | None,
    accept_distances: Iterable[float] | None = None,
) -> dict[str, object]:
    """Compare plans component by component; ``correct`` needs all of them."""
    if actual is None or type(expected) is not type(actual):
        return {"correct": False, "components": {"kind": False}}
    if isinstance(expected, DynamicPlan):
        components = _compare_dynamic(expected, actual, accept_distances)
    else:
        components = _compare_cadastre(expected, actual)
    components = {"kind": True, **components}
    return {
        "correct": all(value is not False for value in components.values()),
        "components": components,
    }


def score_item(
    expected_alternatives: Sequence[DynamicPlan | CadastrePlan],
    actual: DynamicPlan | CadastrePlan | None,
    accept_distances: Iterable[float] | None = None,
) -> dict[str, object]:
    """Score against every acceptable plan and keep the best match."""
    best = None
    for index, expected in enumerate(expected_alternatives):
        result = compare_plans(expected, actual, accept_distances)
        hits = sum(value is True for value in result["components"].values())
        key = (result["correct"], hits)
        if best is None or key > best[0]:
            best = (key, {**result, "matched_alternative": index})
    return best[1]


def _rate(values: Sequence[bool]) -> float | None:
    return sum(values) / len(values) if values else None


def _accuracy(records: Sequence[dict]) -> dict[str, object]:
    executed = [r["result_correct"] for r in records if r.get("result_correct") is not None]
    return {
        "items": len(records),
        "valid_rate": _rate([bool(r["valid"]) for r in records]),
        "plan_accuracy": _rate([bool(r["correct"]) for r in records]),
        "result_accuracy": _rate(executed),
    }


def _percentile(values: Sequence[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, round(fraction * (len(ordered) - 1)))
    return ordered[index]


def summarize(records: Sequence[dict]) -> dict[str, object]:
    """Overall, per-category and per-component accuracy plus model latency."""
    summary = _accuracy(records)

    by_category = defaultdict(list)
    for record in records:
        by_category[record["category"]].append(record)
    summary["categories"] = {
        category: _accuracy(items) for category, items in by_category.items()
    }

    components = defaultdict(list)
    for record in records:
        for name, value in (record.get("components") or {}).items():
            if value is not None:
                components[name].append(bool(value))
    summary["components"] = {name: _rate(values) for name, values in components.items()}

    # Szybka ścieżka (pełny identyfikator działki) nie pyta modelu.
    latencies = [r["latency_s"] for r in records if not r.get("fast_path")]
    summary["latency"] = {
        "model_calls": len(latencies),
        "mean_s": statistics.fmean(latencies) if latencies else None,
        "median_s": statistics.median(latencies) if latencies else None,
        "p95_s": _percentile(latencies, 0.95) if latencies else None,
    }
    return summary
