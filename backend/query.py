from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class CypherQuery:
    text: str
    parameters: dict[str, object]


def build_building_query(data: Mapping[str, object]) -> CypherQuery:
    parameters = {
        "area_name": data["area_name"],
        "area_level": data["area_level"],
        "building_function": data.get("building_function"),
    }
    text = """
MATCH (b:Building)-[:WITHIN*]->(a:Area {
    name: $area_name,
    level: $area_level
})
"""
    if parameters["building_function"] not in (None, "null"):
        text += """
WHERE toLower(coalesce(b.fobud, "")) CONTAINS toLower($building_function)
"""
    text += """
RETURN
    b.id AS id,
    b.fobud AS fobud,
    b.fsbud AS fsbud,
    b.pfbud AS pfbud,
    b.floors AS floors,
    b.geometry AS geometry,
    b.location.latitude AS lat,
    b.location.longitude AS lon
"""
    return CypherQuery(text=text, parameters=parameters)
