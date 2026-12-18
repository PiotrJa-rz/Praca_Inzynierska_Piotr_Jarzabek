"""Turning a user's command into a validated plan.

Shared by the API and by the language-model evaluation, so both judge
exactly the same path: identifier fast path → model response → plan for
GUGiK services (cadastre) or for Neo4j (dynamic), after validation and the
backend's intent corrections.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable

from backend.cadastre import (
    CadastrePlan,
    CadastrePlanError,
    find_parcel_id,
    parse_cadastre_plan,
    wants_parcel_contents,
)
from backend.dynamic_query import (
    DynamicPlan,
    DynamicPlanError,
    parse_dynamic_plan,
    reconcile_plan_with_user_intent,
)
from backend.schema import GraphSchema


@dataclass(frozen=True)
class Interpretation:
    kind: str  # "cadastre", "dynamic" albo "invalid"
    plan: CadastrePlan | DynamicPlan | None = None
    error: str | None = None


def _with_contents_intent(plan: CadastrePlan, query: str) -> CadastrePlan:
    # „Co stoi na działce…” — nie polegamy tylko na modelu, który mógł
    # zapomnieć o fladze contents.
    if plan.kind == "parcel" and not plan.contents and wants_parcel_contents(query):
        return replace(plan, contents=True)
    return plan


def fast_path_plan(query: str) -> CadastrePlan | None:
    """A full parcel identifier is unambiguous — no model is needed."""
    parcel_id = find_parcel_id(query)
    if parcel_id is None:
        return None
    return _with_contents_intent(CadastrePlan(kind="parcel", parcel_id=parcel_id), query)


def interpret_model_response(
    raw_response: str,
    query: str,
    schema: GraphSchema,
    context: dict | None,
    area_names: Iterable[str],
    reconcile: bool = True,
) -> Interpretation:
    """``reconcile=False`` skips the intent corrections (used in experiments)."""
    try:
        cadastre_plan = parse_cadastre_plan(raw_response)
    except CadastrePlanError:
        cadastre_plan = None
    if cadastre_plan is not None:
        if not reconcile:
            return Interpretation("cadastre", cadastre_plan)
        return Interpretation("cadastre", _with_contents_intent(cadastre_plan, query))

    try:
        plan = parse_dynamic_plan(raw_response, schema)
    except DynamicPlanError as error:
        return Interpretation("invalid", error=str(error))
    if not reconcile:
        return Interpretation("dynamic", plan)
    # W kontynuacji obszar i miejscowość mogą pochodzić z poprzedniego
    # polecenia, więc intencję sprawdzamy na obu poleceniach naraz.
    intent_text = f"{context['query']} {query}" if context else query
    plan = reconcile_plan_with_user_intent(plan, intent_text, area_names)
    return Interpretation("dynamic", plan)
