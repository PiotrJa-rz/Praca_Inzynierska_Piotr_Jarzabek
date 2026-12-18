import geopandas as gp
from dataclasses import replace
from neo4j import GraphDatabase
from fastapi import FastAPI
from functools import lru_cache
import json
import ollama
import os
from pathlib import Path
from pydantic import BaseModel

from backend.dynamic_query import (
    DynamicPlanError,
    build_dynamic_query,
    build_reference_query,
    parse_dynamic_plan,
    reconcile_plan_with_user_intent,
    serialize_dynamic_plan,
    validate_dynamic_plan,
)
from backend.cadastre import (
    CadastrePlan,
    CadastrePlanError,
    CadastreService,
    CadastreServiceError,
    find_parcel_id,
    parse_cadastre_plan,
    serialize_cadastre_plan,
    wants_parcel_contents,
)
from backend.parcel_contents import find_objects_on_parcel
from backend.explain import describe_cadastre_plan, describe_dynamic_plan
from backend.interpret import fast_path_plan, interpret_model_response
from backend.prompts import build_dynamic_messages
from backend.query import build_building_query
from backend.schema import GraphSchema, Neo4jSchemaProvider, SchemaCache




SYSTEM_PROMPT2 = """
You are a translator from natural language to structured JSON for a Neo4j spatial knowledge graph.

Graph schema:

Nodes:
- Building
- Area

Area levels:
- powiat
- wojewodztwo

Relations:
- (Building)-[:WITHIN]->(Area)
- (Area)-[:WITHIN]->(Area)

Rules:
1. Return ONLY valid JSON.
2. Do not explain anything.
3. Do not use markdown.
4. Do not add comments.
5. Always detect:
   - object
   - relation
   - area_name
   - area_level
6. If user asks about buildings in a powiat:
   area_level = "powiat"
7. If user asks about buildings in a wojewodztwo:
   area_level = "wojewodztwo"
8. Normalize Polish characters if needed.
9. Keep exact administrative names if possible.

Output format:

{
  "object": "Building",
  "relation": "within",
  "area_name": "...",
  "area_level": "powiat"
}

Examples:

User:
budynki w powiecie mińskim

Output:
{
  "object": "Building",
  "relation": "within",
  "area_name": "Miński",
  "area_level": "powiat"
}

User:
budynki w województwie mazowieckim

Output:
{
  "object": "Building",
  "relation": "within",
  "area_name": "Mazowieckie",
  "area_level": "wojewodztwo"
}

User:
pokaż budynki w mazowieckim

Output:
{
  "object": "Building",
  "relation": "within",
  "area_name": "Mazowieckie",
  "area_level": "wojewodztwo"
}
"""


# Integracja z LLM
SYSTEM_PROMPT_BUDYNKI_PROSTY = """
You convert user queries into structured JSON.

Graph schema:
- Building
- Area (powiat, wojewodztwo)

Relation:
- within

Rules:
- Return ONLY JSON
- Do not explain anything

Output format:
{
  "object": "Building",
  "relation": "within",
  "area_name": "...",
  "area_level": "powiat or wojewodztwo"
}
"""



SYSTEM_PROMPT_BUDYNKI_Z_FUNKCJA_PROSTA = """
Przekształcasz zapytania użytkownika do ustrukturyzowanego formatu JSON.

Schemat grafu:
- Building
- Area (powiat, województwo)

Właściwości budynku:
- fobud
- fsbud
- pfbud
- floors

Relacja:
- within

Zasady:
- Zwracaj WYŁĄCZNIE poprawny JSON
- Nie dodawaj wyjaśnień
- Nie używaj markdown
- Nie dodawaj komentarzy

Format odpowiedzi:
{
  "object": "Building",
  "relation": "within",
  "area_name": "...",
  "area_level": "powiat lub wojewodztwo",
  "building_function": "mieszkalna lub inna lub null"
}

Przykłady:

Użytkownik:
daj budynki w powiecie Mińskim o funkcji mieszkalnej

Odpowiedź:
{
  "object": "Building",
  "relation": "within",
  "area_name": "Miński",
  "area_level": "powiat",
  "building_function": "budynki mieszkalne"
}

Użytkownik:
budynki w powiecie Nowy Dwór o funkcji obiekt handlowo-usługowy

Odpowiedź:
{
  "object": "Building",
  "relation": "within",
  "area_name": "Nowy Dwór",
  "area_level": "powiat",
  "building_function": "budynki handlowo usługowe"
}
"""




SYSTEM_PROMPT_BUDYNKI_Z_FUNKCJA_PROSTA = """
You convert user queries into structured JSON.

Graph schema:
- Building
- Area (powiat, wojewodztwo)

Building properties:
- fobud
- fsbud
- pfbud
- floors

Relation:
- within

Rules:
- Return ONLY JSON
- Do not explain anything

Output format:
{
  "object": "Building",
  "relation": "within",
  "area_name": "...",
  "area_level": "powiat or wojewodztwo",
  "building_function": "mieszkalna or other or null"
}

Examples:

User:
daj budynki w powiecie Mińskim o funkcji mieszkalnej

Output:
{
  "object": "Building",
  "relation": "within",
  "area_name": "Miński",
  "area_level": "powiat",
  "building_function": "budynki mieszkalne"
}

budynki w powiecie nowy dwór o funkcji obiekt handlowo-usługowy
Output:
{
    "object": "Building",
  "relation": "within",
  "area_name": "Miński",
  "area_level": "powiat",
  "building_function": "budynki handlowo usługowe"
}
"""


SYSTEM_PROMPT_BUDYNKI_Z_FUNKCJA = """
You convert user queries into structured JSON.

Graph schema:
- Building
- Area (powiat, wojewodztwo)

Building properties:
- fobud
- fsbud
- pfbud
- floors

Relation:
- within

Rules:
- Return ONLY JSON
- Do not explain anything

Output format:
{
  "object": "Building",
  "relation": "within",
  "area_name": "...",
  "area_level": "powiat or wojewodztwo",
  "building_function": "mieszkalna or other or null"
}

Examples:

User:
daj budynki w powiecie Mińskim o funkcji mieszkalnej

Output:
{
  "object": "Building",
  "relation": "within",
  "area_name": "Miński",
  "area_level": "powiat",
  "building_function": "budynki mieszkalne"
}

budynki w powiecie nowy dwór o funkcji obiekt handlowo-usługowy
Output:
{
    "object": "Building",
  "relation": "within",
  "area_name": "Miński",
  "area_level": "powiat",
  "building_function": "budynki handlowo usługowe"
}

buidling_function dopasuj do dostępnych: budynki mieszkalne, budynki handlowo-usługowe, budynki przemysłowe, budynki biurowe
"""







def create_driver():
    return GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://neo4j:7687"),
        auth=(
            os.getenv("NEO4J_USER", "neo4j"),
            os.getenv("NEO4J_PASSWORD", "Piotris123"),
        ),
    )






# Domyślne okno Ollamy (2048 tokenów) obcina początek promptu, czyli
# instrukcje; prompt z polskimi przykładami i schematem ma ok. 6,5 tys. tokenów.
# temperature 0 — to samo polecenie ma zawsze dawać ten sam plan zapytania.
OLLAMA_OPTIONS = {"num_ctx": 12288, "temperature": 0}
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

_SCHEMA_PROVIDER = Neo4jSchemaProvider()
_SCHEMA_CACHE = SchemaCache()
_AREA_REGISTRY_PATH = Path(__file__).resolve().parents[1] / "data" / "areas.json"


@lru_cache(maxsize=1)
def get_known_area_names() -> tuple[str, ...]:
    try:
        payload = json.loads(_AREA_REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ()

    raw_areas = payload.get("areas") if isinstance(payload, dict) else None
    if not isinstance(raw_areas, list):
        return ()
    return tuple(
        area["name"].strip()
        for area in raw_areas
        if isinstance(area, dict)
        and isinstance(area.get("name"), str)
        and area["name"].strip()
    )


def get_cached_schema(driver) -> GraphSchema:
    return _SCHEMA_CACHE.get_or_load(
        lambda: _SCHEMA_PROVIDER.load(driver)
    )


def query_llama(user_input, model=None, options=None, think=None):
    extra = {} if think is None else {"think": think}
    response = ollama.chat(
        model=model or OLLAMA_MODEL,
        options=options or OLLAMA_OPTIONS,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT_BUDYNKI_Z_FUNKCJA
            },
            {
                "role": "user",
                "content": user_input
            }
        ],
        **extra,
    )
    
    return response['message']['content']


def query_llama_dynamic(
    user_input: str,
    schema: GraphSchema,
    context: dict | None = None,
    model: str | None = None,
    think: bool | None = None,
    options: dict | None = None,
) -> str:
    # think=False wyłącza tryb „myślenia” w modelach, które go mają (np. Qwen3).
    extra = {} if think is None else {"think": think}
    response = ollama.chat(
        model=model or OLLAMA_MODEL,
        format="json",
        options=options or OLLAMA_OPTIONS,
        messages=build_dynamic_messages(user_input, schema, context),
        **extra,
    )
    try:
        return response["message"]["content"]
    except (KeyError, TypeError) as error:
        raise RuntimeError("Ollama returned no message content") from error


# Do Cyphera
def to_cypher(data):
    return build_building_query(data).text

#

# data = json.loads(query_llama("budynki w wojewodztwie mazowieckim"))
#query = to_cypher(data)
def _read_records(tx, cypher, parameters):
    return [record.data() for record in tx.run(cypher, parameters)]


def run_query(cypher, parameters=None, driver=None):
    """Run an application query in a read-only transaction.

    Neo4j rejects any write attempted in such a transaction, so even a
    query built by mistake cannot change the data.
    """
    owns_driver = driver is None
    active_driver = driver or create_driver()
    try:
        with active_driver.session() as session:
            return session.execute_read(_read_records, cypher, parameters or {})
    finally:
        if owns_driver:
            active_driver.close()
# res = run_query(query)
# print(res)
    



from fastapi.middleware.cors import CORSMiddleware
# Simple API
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:8080'],
    allow_methods=['GET', 'POST'],
    allow_headers=['Content-Type'],
)

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


@lru_cache(maxsize=1)
def get_cadastre_service() -> CadastreService:
    return CadastreService()


def parcel_objects(parcel: dict):
    """Buildings and structures from Neo4j standing on a ULDK parcel."""
    driver = create_driver()
    try:
        return find_objects_on_parcel(
            parcel["geometry"],
            lambda cypher, parameters: run_query(cypher, parameters, driver=driver),
        )
    finally:
        driver.close()


def lookup_cadastre(query: str, plan: CadastrePlan):
    """Answer a parcel/building request from GUGiK services (and Neo4j)."""
    # „Co stoi na działce…” — nie polegamy tylko na modelu, który mógł
    # zapomnieć o fladze contents.
    if plan.kind == "parcel" and not plan.contents and wants_parcel_contents(query):
        plan = replace(plan, contents=True)
    try:
        result = get_cadastre_service().lookup(plan)
    except CadastreServiceError:
        return JSONResponse(
            status_code=502,
            content={
                "error": "Nie udało się połączyć z usługą działek GUGiK"
            },
        )

    results = list(result.results)
    notice = result.notice
    cypher = None
    parameters = None
    contents_summary = None
    if plan.contents and results:
        try:
            contents = parcel_objects(results[0])
        except Exception:
            notice = "Znalazłem działkę, ale nie udało się sprawdzić obiektów w bazie Neo4j."
        else:
            results = [results[0], *contents.buildings, *contents.points]
            cypher = contents.cypher
            parameters = contents.parameters
            contents_summary = {
                "buildings": len(contents.buildings),
                "points": len(contents.points),
                "has_data": contents.has_data,
            }

    return {
        "query": query,
        "llm": serialize_cadastre_plan(plan),
        "cypher": cypher,
        "parameters": parameters,
        "results": results,
        "notice": notice,
        "contents": contents_summary,
        "mode": "cadastre",
        "followup": False,
        "explanation": describe_cadastre_plan(plan),
        # Warstwa WMS z działkami ma być widoczna tylko przy tych zapytaniach.
        "layers": ["parcels"],
    }


MAX_CONTEXT_QUERY_LENGTH = 500


def conversation_context(raw_context: object, schema: GraphSchema) -> dict | None:
    """Return the previous query and its re-validated plan, or None.

    The context comes from the browser, so the previous plan goes through
    the same schema validation as any plan produced by the model.
    """
    if not isinstance(raw_context, dict):
        return None
    previous_query = raw_context.get("query")
    if (
        not isinstance(previous_query, str)
        or not previous_query.strip()
        or len(previous_query) > MAX_CONTEXT_QUERY_LENGTH
    ):
        return None
    try:
        plan = validate_dynamic_plan(raw_context.get("plan"), schema)
    except (DynamicPlanError, TypeError, ValueError, KeyError):
        return None
    return {
        "query": previous_query.strip(),
        "plan": json.loads(serialize_dynamic_plan(plan)),
    }


def is_followup(context: dict | None, plan) -> bool:
    """A continuation keeps the kind of question: target, reference, statistics."""
    if not context:
        return False
    previous = context["plan"]
    previous_near = (previous.get("near") or {}).get("target")
    current_near = plan.near.target if plan.near is not None else None
    return (
        previous["target"] == plan.target
        and previous_near == current_near
        and ("aggregate" in previous) == (plan.aggregate is not None)
    )


@app.get("/parcel-at")
async def api_parcel_at(lat: float, lon: float):
    try:
        parcel = get_cadastre_service().parcel_at(lat=lat, lon=lon)
    except CadastreServiceError:
        return JSONResponse(
            status_code=502,
            content={"error": "Nie udało się połączyć z usługą działek GUGiK"},
        )
    if parcel is None:
        return JSONResponse(
            status_code=404,
            content={"error": "W tym miejscu nie ma działki ewidencyjnej"},
        )
    return parcel
class QueryRequest(BaseModel):
    query: str

@app.post("/query")
async def api_query(request: Request):
    body = await request.json()
    query = body.get("query", "")

    if not isinstance(query, str) or not query.strip():
        return JSONResponse(
            status_code=400,
            content={"error": "Brak pola query"},
        )

    # Pełny identyfikator działki jest jednoznaczny — nie potrzebujemy modelu
    # ani Neo4j, a model mógłby przekręcić cyfry.
    fast_plan = fast_path_plan(query)
    if fast_plan is not None:
        return lookup_cadastre(query, fast_plan)

    driver = None
    try:
        try:
            driver = create_driver()
            schema = get_cached_schema(driver)
        except Exception:
            return JSONResponse(
                status_code=503,
                content={
                    "error": "Nie udało się pobrać schematu Neo4j"
                },
            )

        context = conversation_context(body.get("context"), schema)
        try:
            dynamic_llm_response = query_llama_dynamic(
                query, schema, context=context
            )
        except Exception:
            return JSONResponse(
                status_code=502,
                content={
                    "error": "Nie udało się skontaktować z Ollamą"
                },
            )

        interpretation = interpret_model_response(
            dynamic_llm_response, query, schema, context, get_known_area_names()
        )
        if interpretation.kind == "cadastre":
            return lookup_cadastre(query, interpretation.plan)

        dynamic_plan = interpretation.plan
        try:
            if interpretation.kind != "dynamic":
                raise DynamicPlanError(interpretation.error or "Invalid plan")
            dynamic_cypher = build_dynamic_query(dynamic_plan, schema)
            reference_cypher = (
                build_reference_query(dynamic_plan, schema)
                if dynamic_plan.near is not None
                else None
            )
        except DynamicPlanError:
            try:
                legacy_llm_response = query_llama(query)
            except Exception:
                return JSONResponse(
                    status_code=502,
                    content={
                        "error": "Nie udało się skontaktować z Ollamą"
                    },
                )

            try:
                legacy_data = json.loads(legacy_llm_response)
                legacy_cypher = build_building_query(legacy_data)
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                return JSONResponse(
                    status_code=502,
                    content={
                        "error": "Model nie zwrócił poprawnego zapytania"
                    },
                )

            try:
                legacy_results = run_query(
                    legacy_cypher.text,
                    legacy_cypher.parameters,
                    driver=driver,
                )
            except Exception:
                return JSONResponse(
                    status_code=503,
                    content={
                        "error": "Nie udało się wykonać zapytania w Neo4j"
                    },
                )

            return {
                "query": query,
                "llm": legacy_llm_response,
                "cypher": legacy_cypher.text,
                "parameters": legacy_cypher.parameters,
                "results": legacy_results,
                "mode": "legacy",
                "layers": [],
                "followup": False,
                "explanation": (
                    "Tryb awaryjny: uproszczone wyszukiwanie budynków "
                    "(model nie zwrócił poprawnego planu)."
                ),
            }

        try:
            dynamic_results = run_query(
                dynamic_cypher.text,
                dynamic_cypher.parameters,
                driver=driver,
            )
            reference_results = (
                run_query(
                    reference_cypher.text,
                    reference_cypher.parameters,
                    driver=driver,
                )
                if reference_cypher is not None
                else None
            )
        except Exception:
            return JSONResponse(
                status_code=503,
                content={
                    "error": "Nie udało się wykonać zapytania w Neo4j"
                },
            )

        response = {
            "query": query,
            "llm": serialize_dynamic_plan(dynamic_plan),
            "cypher": dynamic_cypher.text,
            "parameters": dynamic_cypher.parameters,
            "results": dynamic_results,
            "mode": "dynamic",
            "layers": [],
            "followup": is_followup(context, dynamic_plan),
            "explanation": describe_dynamic_plan(dynamic_plan),
        }
        if reference_results is not None:
            response["reference"] = reference_results
        return response
    finally:
        if driver is not None:
            driver.close()
