from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import re
from threading import Lock
from typing import Callable


NODE_SCHEMA_QUERY = "CALL db.schema.nodeTypeProperties()"
REL_SCHEMA_QUERY = "CALL db.schema.relTypeProperties()"
RELATIONSHIP_ENDPOINTS_QUERY = """
CALL db.schema.visualization()
YIELD nodes, relationships
UNWIND nodes AS node
WITH relationships,
     collect({key:elementId(node), labels:labels(node)}) AS node_data
UNWIND relationships AS relationship
WITH type(relationship) AS relationship_type,
     elementId(startNode(relationship)) AS from_key,
     elementId(endNode(relationship)) AS to_key,
     node_data
WITH relationship_type,
     head([item IN node_data WHERE item.key = from_key | item.labels]) AS from_labels,
     head([item IN node_data WHERE item.key = to_key | item.labels]) AS to_labels
RETURN DISTINCT relationship_type AS type, from_labels, to_labels
"""

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class SchemaLoadError(RuntimeError):
    """The Neo4j schema metadata cannot be used safely."""


@dataclass(frozen=True)
class NodeSchema:
    label: str
    properties: dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class RelationshipSchema:
    type: str
    from_labels: tuple[str, ...]
    to_labels: tuple[str, ...]


@dataclass(frozen=True)
class GraphSchema:
    nodes: tuple[NodeSchema, ...]
    relationships: tuple[RelationshipSchema, ...]

    def node(self, label: str) -> NodeSchema:
        for node in self.nodes:
            if node.label == label:
                return node
        raise KeyError(label)

    def has_relationship(
        self,
        rel_type: str,
        from_label: str,
        to_label: str,
    ) -> bool:
        return any(
            relation.type == rel_type
            and from_label in relation.from_labels
            and to_label in relation.to_labels
            for relation in self.relationships
        )

    @classmethod
    def from_prompt_payload(cls, payload: Mapping[str, object]) -> "GraphSchema":
        """Rebuild a schema saved with ``to_prompt_payload`` (e.g. a snapshot)."""
        return cls(
            nodes=tuple(
                NodeSchema(
                    node["label"],
                    {name: tuple(types) for name, types in node["properties"].items()},
                )
                for node in payload["nodes"]
            ),
            relationships=tuple(
                RelationshipSchema(
                    relation["type"], tuple(relation["from"]), tuple(relation["to"])
                )
                for relation in payload["relationships"]
            ),
        )

    def to_prompt_payload(self) -> dict[str, object]:
        return {
            "nodes": [
                {
                    "label": node.label,
                    "properties": {
                        name: list(types)
                        for name, types in sorted(node.properties.items())
                    },
                }
                for node in sorted(self.nodes, key=lambda item: item.label)
            ],
            "relationships": [
                {
                    "type": relation.type,
                    "from": list(relation.from_labels),
                    "to": list(relation.to_labels),
                }
                for relation in sorted(
                    self.relationships,
                    key=lambda item: (
                        item.type,
                        item.from_labels,
                        item.to_labels,
                    ),
                )
            ],
        }


def _record_data(record: object) -> dict[str, object]:
    data_method = getattr(record, "data", None)
    value = data_method() if callable(data_method) else record
    if not isinstance(value, Mapping):
        raise SchemaLoadError("Neo4j schema procedure returned a non-map row")
    return dict(value)


def _as_values(value: object) -> tuple[object, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    if isinstance(value, Sequence):
        return tuple(value)
    raise SchemaLoadError("Neo4j schema metadata contains an invalid list")


def _safe_schema_name(value: object, description: str) -> str:
    if not isinstance(value, str):
        raise SchemaLoadError(f"Invalid {description} in Neo4j schema")
    candidate = value.strip().strip("`")
    if not _IDENTIFIER.fullmatch(candidate):
        raise SchemaLoadError(f"Invalid {description} in Neo4j schema")
    return candidate


def _node_labels(row: Mapping[str, object]) -> tuple[str, ...]:
    raw_labels = _as_values(row.get("nodeLabels"))
    if not raw_labels:
        node_type = row.get("nodeType")
        if isinstance(node_type, str):
            raw_labels = tuple(
                match.group(1)
                for match in re.finditer(
                    r":`?([A-Za-z_][A-Za-z0-9_]*)`?", node_type
                )
            )
            if not raw_labels:
                raw_labels = (node_type.strip(" :`"),)

    labels = []
    for raw_label in raw_labels:
        label = str(raw_label).strip().strip(" :`")
        if label:
            labels.append(_safe_schema_name(label, "node label"))
    return tuple(dict.fromkeys(labels))


def _relationship_type(value: object) -> str:
    if not isinstance(value, str):
        raise SchemaLoadError("Invalid relationship type in Neo4j schema")
    candidate = value.strip().replace("`", "")
    match = re.fullmatch(r"\[:([A-Za-z_][A-Za-z0-9_]*)\]", candidate)
    if match:
        candidate = match.group(1)
    else:
        candidate = candidate.strip(" :[]")
    return _safe_schema_name(candidate, "relationship type")


def _property_types(value: object) -> tuple[str, ...]:
    raw_types = _as_values(value)
    if not raw_types:
        return ("UNKNOWN",)

    normalized = set()
    for raw_type in raw_types:
        if not isinstance(raw_type, str):
            raise SchemaLoadError("Invalid property type in Neo4j schema")
        property_type = raw_type.strip().upper()
        # Neo4j zależnie od wersji raportuje listę punktów jako PointArray
        # albo w składni typów Cyphera, np. LIST<POINT NOT NULL>.
        if property_type in {
            "POINTARRAY",
            "LIST<POINT>",
            "LIST<POINT NOT NULL>",
            "LIST OF POINT",
        }:
            property_type = "LIST<POINT>"
        elif property_type.endswith(".STRING"):
            property_type = "STRING"
        elif property_type in {"LONG", "INT", "JAVA.LANG.LONG"}:
            property_type = "INTEGER"
        elif property_type in {
            "DOUBLE",
            "JAVA.LANG.DOUBLE",
        }:
            property_type = "FLOAT"
        elif property_type.endswith(".FLOAT"):
            property_type = "FLOAT"
        elif property_type.endswith(".INTEGER"):
            property_type = "INTEGER"
        elif property_type.endswith(".POINT"):
            property_type = "POINT"
        normalized.add(property_type or "UNKNOWN")
    return tuple(sorted(normalized))


def _endpoint_labels(value: object, description: str) -> tuple[str, ...]:
    labels = []
    for raw_label in _as_values(value):
        label = str(raw_label).strip().strip(" :`")
        if label:
            labels.append(_safe_schema_name(label, description))
    return tuple(dict.fromkeys(labels))


class Neo4jSchemaProvider:
    def load(self, driver: object) -> GraphSchema:
        try:
            with driver.session() as session:
                node_rows = [
                    _record_data(record)
                    for record in session.run(NODE_SCHEMA_QUERY)
                ]
                relationship_rows = [
                    _record_data(record)
                    for record in session.run(REL_SCHEMA_QUERY)
                ]
                endpoint_rows = [
                    _record_data(record)
                    for record in session.run(RELATIONSHIP_ENDPOINTS_QUERY)
                ]
        except SchemaLoadError:
            raise
        except Exception as error:
            raise SchemaLoadError(
                "Unable to load Neo4j schema metadata"
            ) from error

        properties_by_label = defaultdict(lambda: defaultdict(set))
        for row in node_rows:
            labels = _node_labels(row)
            for label in labels:
                properties_by_label.setdefault(label, defaultdict(set))
                property_name = row.get("propertyName")
                if property_name is None:
                    continue
                safe_property = _safe_schema_name(
                    property_name,
                    "property name",
                )
                properties_by_label[label][safe_property].update(
                    _property_types(row.get("propertyTypes"))
                )

        if not properties_by_label:
            raise SchemaLoadError("Neo4j schema contains no node labels")

        nodes = tuple(
            NodeSchema(
                label=label,
                properties={
                    property_name: tuple(sorted(types))
                    for property_name, types in sorted(properties.items())
                },
            )
            for label, properties in sorted(properties_by_label.items())
        )

        relationship_types = set()
        for row in relationship_rows:
            raw_type = row.get("relType")
            if raw_type is None:
                continue
            relationship_types.add(_relationship_type(raw_type))

        if not relationship_types:
            raise SchemaLoadError(
                "Neo4j schema contains no relationship types"
            )

        endpoints = defaultdict(lambda: {"from": set(), "to": set()})
        for row in endpoint_rows:
            raw_type = row.get("type", row.get("relType"))
            if raw_type is None:
                continue
            relation_type = _relationship_type(raw_type)
            endpoints[relation_type]["from"].update(
                _endpoint_labels(row.get("from_labels"), "source label")
            )
            endpoints[relation_type]["to"].update(
                _endpoint_labels(row.get("to_labels"), "target label")
            )

        relationships = []
        for relation_type in sorted(relationship_types):
            relation_endpoints = endpoints.get(relation_type)
            if not relation_endpoints:
                raise SchemaLoadError(
                    f"Missing endpoints for relationship {relation_type}"
                )
            from_labels = tuple(sorted(relation_endpoints["from"]))
            to_labels = tuple(sorted(relation_endpoints["to"]))
            if not from_labels or not to_labels:
                raise SchemaLoadError(
                    f"Missing endpoints for relationship {relation_type}"
                )
            relationships.append(
                RelationshipSchema(
                    type=relation_type,
                    from_labels=from_labels,
                    to_labels=to_labels,
                )
            )

        return GraphSchema(
            nodes=nodes,
            relationships=tuple(relationships),
        )


class SchemaCache:
    def __init__(self):
        self._schema: GraphSchema | None = None
        self._lock = Lock()

    def get_or_load(self, loader: Callable[[], GraphSchema]) -> GraphSchema:
        if self._schema is not None:
            return self._schema

        with self._lock:
            if self._schema is None:
                loaded = loader()
                if not isinstance(loaded, GraphSchema):
                    raise TypeError("schema loader returned an invalid value")
                self._schema = loaded
            return self._schema
