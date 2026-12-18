"""Polish, human-readable description of the plan that was actually run.

The chat shows it under every answer, so the user can check that the model
searched for what was asked and did not invent conditions.
"""

from __future__ import annotations

from numbers import Real

from backend.cadastre import CadastrePlan
from backend.dynamic_query import DynamicFilter, DynamicPlan


TARGET_NAMES = {
    "Address": "adresy",
    "Building": "budynki",
    "PointObject": "budowle techniczne",
    "Road": "drogi",
    "Street": "ulice",
}

# Dopełniacz: „do 30 m od drogi / ulicy / adresu”.
REFERENCE_NAMES = {
    "Address": "adresu",
    "Building": "budynku",
    "PointObject": "budowli technicznej",
    "Road": "drogi",
    "Street": "ulicy",
}

PROPERTY_NAMES = {
    "KATEGORIAZARZADZANIA": "kategoria",
    "KLASADROGI": "klasa drogi",
    "MATERIALNAWIERZCHNI": "nawierzchnia",
    "NAZWADROGI": "nazwa drogi",
    "NUMERDROGI": "numer drogi",
    "RODZAJ": "rodzaj",
    "WYSOKOSC": "wysokość",
    "address": "adres",
    "floors": "liczba kondygnacji",
    "fobud": "funkcja",
    "fsbud": "rodzaj budynku",
    "locality": "miejscowość",
    "name": "nazwa",
    "number": "numer",
    "pfbud": "przeważająca funkcja",
    "postal_code": "kod pocztowy",
    "street": "ulica",
}

OPERATOR_SYMBOLS = {
    "equals": "=",
    "token_equals": "=",
    "gt": ">",
    "gte": "≥",
    "lt": "<",
    "lte": "≤",
}

AREA_LEVELS = {"powiat": "powiat", "wojewodztwo": "województwo"}
MAX_LIMIT = 1000
# Biernik: „Policzyłem średnią / sumę / minimum / maksimum”.
AGGREGATE_NAMES = {"avg": "średnią", "sum": "sumę", "min": "minimum", "max": "maksimum"}
GROUP_AREA_NAMES = {"powiat": "w podziale na powiaty", "wojewodztwo": "w podziale na województwa"}


def _number(value: Real) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{value}".replace(".", ",")


def _results_word(count: int) -> str:
    if count == 1:
        return "wynik"
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return "wyniki"
    return "wyników"


def _distance(metres: Real) -> str:
    if metres >= 1000:
        return f"{_number(metres / 1000)} km"
    return f"{_number(metres)} m"


def _describe_filter(query_filter: DynamicFilter) -> str:
    name = PROPERTY_NAMES.get(query_filter.property, query_filter.property)
    value = query_filter.value
    if query_filter.operator == "contains":
        return f"{name} zawiera „{value}…”"
    if query_filter.operator == "starts_with":
        return f"{name} zaczyna się od „{value}…”"
    shown = _number(value) if isinstance(value, Real) and not isinstance(value, bool) \
        else str(value)
    return f"{name} {OPERATOR_SYMBOLS[query_filter.operator]} {shown}"


def describe_dynamic_plan(plan: DynamicPlan) -> str:
    parts = [TARGET_NAMES.get(plan.target, plan.target)]
    parts.extend(_describe_filter(item) for item in plan.filters)
    if plan.near is not None:
        reference = REFERENCE_NAMES.get(plan.near.target, plan.near.target)
        description = f"do {_distance(plan.near.distance_m)} od {reference}"
        if plan.near.filters:
            conditions = ", ".join(_describe_filter(item) for item in plan.near.filters)
            description += f" ({conditions})"
        parts.append(description)
    if plan.area is not None:
        parts.append(f"{AREA_LEVELS.get(plan.area.level, plan.area.level)} {plan.area.name}")

    aggregate = plan.aggregate
    if aggregate is None:
        if plan.order_by is not None:
            name = PROPERTY_NAMES.get(plan.order_by.property, plan.order_by.property)
            extreme = "największej" if plan.order_by.direction == "desc" else "najmniejszej"
            parts.append(f"od {extreme} wartości: {name}")
        if plan.limit < MAX_LIMIT:
            parts.append(f"maks. {plan.limit} {_results_word(plan.limit)}")
        return "Szukałem: " + " · ".join(parts)

    if aggregate.group_by_area is not None:
        parts.append(GROUP_AREA_NAMES[aggregate.group_by_area])
    elif aggregate.group_by_property is not None:
        name = PROPERTY_NAMES.get(aggregate.group_by_property, aggregate.group_by_property)
        parts.append(f"w podziale według: {name}")
    if aggregate.function == "count":
        prefix = "Policzyłem"
    else:
        measured = PROPERTY_NAMES.get(aggregate.property, aggregate.property)
        prefix = f"Policzyłem {AGGREGATE_NAMES[aggregate.function]} ({measured})"
    return f"{prefix}: " + " · ".join(parts)


def _describe_parcel_contents(plan: CadastrePlan) -> str:
    if plan.address is not None:
        where = f"pod adresem {plan.address.label()}"
    elif plan.parcel_id is not None:
        where = f"o identyfikatorze {plan.parcel_id}"
    elif plan.region:
        where = f"{plan.parcel_number} w obrębie {plan.region}"
    else:
        where = f"{plan.parcel_number} w miejscowości {plan.locality}"
    return (
        f"Szukałem: budynki i budowle na działce {where} · "
        "źródło: GUGiK (ULDK) + BDOT10k (Neo4j)"
    )


def describe_cadastre_plan(plan: CadastrePlan) -> str:
    if plan.contents:
        return _describe_parcel_contents(plan)
    what = "działka" if plan.kind == "parcel" else "budynek z ewidencji gruntów"
    if plan.address is not None:
        return (
            f"Szukałem: {what} pod adresem {plan.address.label()} · "
            "źródło: GUGiK (UUG, ULDK)"
        )
    if plan.parcel_id is not None:
        return (
            f"Szukałem: działka o identyfikatorze {plan.parcel_id} · "
            "źródło: GUGiK (ULDK)"
        )
    where = f"w obrębie {plan.region}" if plan.region else f"w miejscowości {plan.locality}"
    return f"Szukałem: działka {plan.parcel_number} {where} · źródło: GUGiK (ULDK)"
