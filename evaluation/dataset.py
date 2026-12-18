"""Zestaw poleceń testowych i zapisany schemat grafu.

Schemat jest zamrożony w pliku, żeby każdy model dostał identyczny prompt,
a plany wzorcowe dało się sprawdzić bez uruchomionego Neo4j.
"""

from __future__ import annotations

import json
from pathlib import Path

from backend.cadastre import CADASTRE_TARGETS, CadastrePlan, parse_cadastre_plan
from backend.dynamic_query import DynamicPlan, parse_dynamic_plan
from backend.schema import GraphSchema

EVALUATION_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = EVALUATION_DIR / "schema_snapshot.json"
COMMANDS_PATH = EVALUATION_DIR / "commands.json"


def load_schema(path: Path = SCHEMA_PATH) -> GraphSchema:
    return GraphSchema.from_prompt_payload(json.loads(path.read_text(encoding="utf-8")))


def load_items(path: Path = COMMANDS_PATH) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["items"]


def parse_expected(plan: dict, schema: GraphSchema) -> DynamicPlan | CadastrePlan:
    """Validate a reference plan exactly like a model answer (no reconciling)."""
    raw = json.dumps(plan, ensure_ascii=False)
    if plan.get("target") in CADASTRE_TARGETS:
        return parse_cadastre_plan(raw)
    return parse_dynamic_plan(raw, schema)
