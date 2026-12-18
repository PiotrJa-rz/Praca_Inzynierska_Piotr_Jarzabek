from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import unittest

from backend.schema import (
    NODE_SCHEMA_QUERY,
    RELATIONSHIP_ENDPOINTS_QUERY,
    REL_SCHEMA_QUERY,
    GraphSchema,
    Neo4jSchemaProvider,
    NodeSchema,
    RelationshipSchema,
    SchemaCache,
)


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.queries = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def run(self, query):
        self.queries.append(query)
        return self.responses[query]


class FakeDriver:
    def __init__(self, responses):
        self.session_instance = FakeSession(responses)

    def session(self):
        return self.session_instance


class SchemaProviderTests(unittest.TestCase):
    def test_endpoint_query_maps_virtual_relationships_to_virtual_nodes(self):
        normalized_query = " ".join(RELATIONSHIP_ENDPOINTS_QUERY.split())

        self.assertEqual(
            normalized_query,
            " ".join(
                """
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
                """.split()
            ),
        )

    def test_load_combines_nodes_properties_and_relationship_endpoints(self):
        responses = {
            NODE_SCHEMA_QUERY: [
                {
                    "nodeLabels": ["Building"],
                    "propertyName": "id",
                    "propertyTypes": ["STRING"],
                },
                {
                    "nodeLabels": ["Building"],
                    "propertyName": "fobud",
                    "propertyTypes": ["STRING"],
                },
                {
                    "nodeLabels": ["Area"],
                    "propertyName": "name",
                    "propertyTypes": ["STRING"],
                },
                {
                    "nodeLabels": ["Area"],
                    "propertyName": "level",
                    "propertyTypes": ["STRING"],
                },
            ],
            REL_SCHEMA_QUERY: [
                {
                    "relType": "[:WITHIN]",
                    "propertyName": None,
                    "propertyTypes": [],
                }
            ],
            RELATIONSHIP_ENDPOINTS_QUERY: [
                {
                    "type": "WITHIN",
                    "from_labels": ["Building"],
                    "to_labels": ["Area"],
                },
                {
                    "type": "WITHIN",
                    "from_labels": ["Area"],
                    "to_labels": ["Area"],
                },
            ],
        }
        driver = FakeDriver(responses)

        schema = Neo4jSchemaProvider().load(driver)

        self.assertEqual(
            schema.node("Building").properties["fobud"],
            ("STRING",),
        )
        self.assertTrue(
            schema.has_relationship("WITHIN", "Building", "Area")
        )
        self.assertTrue(
            schema.has_relationship("WITHIN", "Area", "Area")
        )
        self.assertEqual(
            driver.session_instance.queries,
            [
                NODE_SCHEMA_QUERY,
                REL_SCHEMA_QUERY,
                RELATIONSHIP_ENDPOINTS_QUERY,
            ],
        )

    def test_point_list_type_names_are_normalized(self):
        rows = [
            {
                "nodeLabels": ["Road"],
                "propertyName": f"vertices_{index}",
                "propertyTypes": [type_name],
            }
            for index, type_name in enumerate(
                (
                    "PointArray",
                    "LIST<POINT NOT NULL>",
                    "LIST<POINT>",
                    "LIST OF POINT",
                )
            )
        ]
        rows.append(
            {
                "nodeLabels": ["Road"],
                "propertyName": "bbox_min",
                "propertyTypes": ["Point"],
            }
        )
        driver = FakeDriver(
            {
                NODE_SCHEMA_QUERY: rows,
                REL_SCHEMA_QUERY: [
                    {
                        "relType": "[:WITHIN]",
                        "propertyName": None,
                        "propertyTypes": [],
                    }
                ],
                RELATIONSHIP_ENDPOINTS_QUERY: [
                    {
                        "type": "WITHIN",
                        "from_labels": ["Road"],
                        "to_labels": ["Road"],
                    }
                ],
            }
        )

        properties = Neo4jSchemaProvider().load(driver).node("Road").properties

        for index in range(4):
            self.assertEqual(properties[f"vertices_{index}"], ("LIST<POINT>",))
        self.assertEqual(properties["bbox_min"], ("POINT",))

    def test_prompt_payload_is_deterministic_and_json_serializable(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "Area",
                    {
                        "level": ("STRING",),
                        "name": ("STRING",),
                    },
                ),
                NodeSchema(
                    "Building",
                    {
                        "fobud": ("STRING",),
                        "id": ("STRING",),
                    },
                ),
            ),
            relationships=(
                RelationshipSchema("WITHIN", ("Building",), ("Area",)),
            ),
        )

        payload = schema.to_prompt_payload()

        self.assertEqual(
            payload,
            {
                "nodes": [
                    {
                        "label": "Area",
                        "properties": {
                            "level": ["STRING"],
                            "name": ["STRING"],
                        },
                    },
                    {
                        "label": "Building",
                        "properties": {
                            "fobud": ["STRING"],
                            "id": ["STRING"],
                        },
                    },
                ],
                "relationships": [
                    {
                        "type": "WITHIN",
                        "from": ["Building"],
                        "to": ["Area"],
                    }
                ],
            },
        )


class SchemaCacheTests(unittest.TestCase):
    def test_loads_once_for_sequential_calls(self):
        cache = SchemaCache()
        schema = GraphSchema(nodes=(), relationships=())
        calls = []

        def loader():
            calls.append("loaded")
            return schema

        self.assertIs(cache.get_or_load(loader), schema)
        self.assertIs(cache.get_or_load(loader), schema)
        self.assertEqual(calls, ["loaded"])

    def test_loads_once_when_calls_are_parallel(self):
        cache = SchemaCache()
        schema = GraphSchema(nodes=(), relationships=())
        calls = 0
        calls_lock = Lock()

        def loader():
            nonlocal calls
            with calls_lock:
                calls += 1
            return schema

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(
                pool.map(
                    lambda _: cache.get_or_load(loader),
                    range(8),
                )
            )

        self.assertEqual(calls, 1)
        self.assertTrue(all(result is schema for result in results))



class SchemaSnapshotTests(unittest.TestCase):
    def test_prompt_payload_round_trips(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema("Area", {"name": ("STRING",)}),
                NodeSchema("Road", {"vertices": ("LIST<POINT>",), "id": ("STRING",)}),
            ),
            relationships=(RelationshipSchema("WITHIN", ("Road",), ("Area",)),),
        )

        restored = GraphSchema.from_prompt_payload(schema.to_prompt_payload())

        self.assertEqual(restored.to_prompt_payload(), schema.to_prompt_payload())
        self.assertEqual(restored.node("Road").properties["vertices"], ("LIST<POINT>",))
        self.assertTrue(restored.has_relationship("WITHIN", "Road", "Area"))


if __name__ == "__main__":
    unittest.main()
