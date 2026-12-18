import json
import unittest

from backend.dynamic_query import (
    DynamicPlanError,
    build_dynamic_query,
    build_reference_query,
    parse_dynamic_plan,
    reconcile_plan_with_user_intent,
    serialize_dynamic_plan,
)
from backend.schema import GraphSchema, NodeSchema, RelationshipSchema


def proximity_schema_fixture():
    return GraphSchema(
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
                    "location": ("POINT",),
                },
            ),
            NodeSchema(
                "PointObject",
                {
                    "RODZAJ": ("STRING",),
                    "WYSOKOSC": ("FLOAT",),
                    "id": ("STRING",),
                    "location": ("POINT",),
                },
            ),
            NodeSchema(
                "Road",
                {
                    "KATEGORIAZARZADZANIA": ("STRING",),
                    "KLASADROGI": ("STRING",),
                    "NAZWADROGI": ("STRING",),
                    "NUMERDROGI": ("STRING",),
                    "UWAGI": ("STRING",),
                    "bbox_max": ("POINT",),
                    "bbox_min": ("POINT",),
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "location": ("POINT",),
                    "vertices": ("LIST<POINT>",),
                },
            ),
        ),
        relationships=(
            RelationshipSchema(
                "WITHIN",
                ("Building", "PointObject", "Road"),
                ("Area",),
            ),
        ),
    )


def near_road_plan(**overrides):
    plan = {
        "target": "PointObject",
        "area": None,
        "filters": [],
        "near": {
            "target": "Road",
            "filters": [
                {
                    "property": "NUMERDROGI",
                    "operator": "token_equals",
                    "value": "63",
                }
            ],
            "distance_m": 500,
        },
        "return_fields": ["id", "RODZAJ", "lat", "lon"],
        "limit": 1000,
    }
    plan.update(overrides)
    return plan


class RoadAttributeTests(unittest.TestCase):
    def test_token_equals_matches_whole_road_numbers(self):
        schema = proximity_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": "Road",
                    "area": None,
                    "filters": [
                        {
                            "property": "NUMERDROGI",
                            "operator": "token_equals",
                            "value": "S8",
                        }
                    ],
                    "return_fields": ["id", "geometry", "NUMERDROGI"],
                    "limit": 1000,
                }
            ),
            schema,
        )

        query = build_dynamic_query(plan, schema)

        self.assertIn(
            'toUpper($filter_0) IN [token IN split(toString(coalesce('
            'n.NUMERDROGI, "")), "|") | toUpper(trim(token))]',
            query.text,
        )
        self.assertEqual(query.parameters["filter_0"], "S8")
        self.assertNotIn("S8", query.text)

    def test_road_property_aliases_resolve_to_schema_names(self):
        schema = proximity_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": "Road",
                    "area": None,
                    "filters": [
                        {
                            "property": "numer drogi",
                            "operator": "has_token",
                            "value": "63",
                        },
                        {
                            "property": "kategoria",
                            "operator": "contains",
                            "value": "krajow",
                        },
                    ],
                    "return_fields": ["id", "geometry"],
                    "limit": 1000,
                }
            ),
            schema,
        )

        self.assertEqual(
            [(item.property, item.operator) for item in plan.filters],
            [
                ("NUMERDROGI", "token_equals"),
                ("KATEGORIAZARZADZANIA", "contains"),
            ],
        )

    def test_list_and_point_return_fields_are_dropped(self):
        schema = proximity_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": "Road",
                    "area": None,
                    "filters": [],
                    "return_fields": [
                        "id",
                        "vertices",
                        "bbox_min",
                        "location",
                        "lat",
                    ],
                    "limit": 1000,
                }
            ),
            schema,
        )

        self.assertEqual(plan.return_fields, ("id", "lat"))

    def test_plan_with_only_non_scalar_return_fields_is_rejected(self):
        schema = proximity_schema_fixture()
        with self.assertRaises(DynamicPlanError):
            parse_dynamic_plan(
                json.dumps(
                    {
                        "target": "Road",
                        "area": None,
                        "filters": [],
                        "return_fields": ["vertices", "location"],
                        "limit": 1000,
                    }
                ),
                schema,
            )

    def test_contains_values_drop_polish_inflection_of_last_word(self):
        schema = proximity_schema_fixture()
        cases = {
            "mieszkalny": "mieszkaln",
            "kominy": "komin",
            "budynki mieszkalne": "budynki mieszkaln",
            "wojewódzkie": "wojewódzk",
            "krajowa": "krajow",
            "grunt": "grunt",
            "masa": "masa",
            "S8": "S8",
        }
        for raw_value, expected in cases.items():
            with self.subTest(raw_value):
                plan = parse_dynamic_plan(
                    json.dumps(
                        {
                            "target": "Road",
                            "area": None,
                            "filters": [
                                {
                                    "property": "KATEGORIAZARZADZANIA",
                                    "operator": "contains",
                                    "value": raw_value,
                                }
                            ],
                            "return_fields": ["id"],
                            "limit": 1000,
                        }
                    ),
                    schema,
                )
                self.assertEqual(plan.filters[0].value, expected)

    def test_equals_values_are_not_stemmed(self):
        schema = proximity_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": "Road",
                    "area": None,
                    "filters": [
                        {
                            "property": "KATEGORIAZARZADZANIA",
                            "operator": "equals",
                            "value": "krajowa",
                        }
                    ],
                    "return_fields": ["id"],
                    "limit": 1000,
                }
            ),
            schema,
        )

        self.assertEqual(plan.filters[0].value, "krajowa")


class NearPlanValidationTests(unittest.TestCase):
    def test_parses_near_road_plan_and_coerces_distance_text(self):
        schema = proximity_schema_fixture()
        raw = near_road_plan()
        raw["near"]["distance_m"] = "500"

        plan = parse_dynamic_plan(json.dumps(raw), schema)

        self.assertEqual(plan.near.target, "Road")
        self.assertEqual(plan.near.distance_m, 500)
        self.assertEqual(plan.near.filters[0].property, "NUMERDROGI")
        self.assertEqual(plan.near.filters[0].operator, "token_equals")

    def test_plan_without_near_keeps_near_empty(self):
        schema = proximity_schema_fixture()
        raw = near_road_plan()
        del raw["near"]

        plan = parse_dynamic_plan(json.dumps(raw), schema)

        self.assertIsNone(plan.near)

    def test_rejects_invalid_near_definitions(self):
        schema = proximity_schema_fixture()
        invalid_near = {
            "reference without vertices or location": {
                "target": "Area",
                "filters": [],
                "distance_m": 500,
            },
            "unknown reference": {
                "target": "River",
                "filters": [],
                "distance_m": 500,
            },
            "zero distance": {
                "target": "Road",
                "filters": [],
                "distance_m": 0,
            },
            "distance above limit": {
                "target": "Road",
                "filters": [],
                "distance_m": 50001,
            },
            "non numeric distance": {
                "target": "Road",
                "filters": [],
                "distance_m": "blisko",
            },
            "unknown key": {
                "target": "Road",
                "filters": [],
                "distance_m": 500,
                "cypher": "MATCH (n) DETACH DELETE n",
            },
            "unknown reference property": {
                "target": "Road",
                "filters": [
                    {"property": "RODZAJ", "operator": "equals", "value": "x"}
                ],
                "distance_m": 500,
            },
        }
        for description, near in invalid_near.items():
            with self.subTest(description):
                with self.assertRaises(DynamicPlanError):
                    parse_dynamic_plan(
                        json.dumps(near_road_plan(near=near)),
                        schema,
                    )

    def test_rejects_near_for_target_without_point_location(self):
        schema = proximity_schema_fixture()
        raw = near_road_plan(
            target="Area",
            return_fields=["name"],
        )

        with self.assertRaises(DynamicPlanError):
            parse_dynamic_plan(json.dumps(raw), schema)

    def test_serialized_plan_contains_near_only_when_present(self):
        schema = proximity_schema_fixture()
        near_plan = parse_dynamic_plan(json.dumps(near_road_plan()), schema)
        plain = near_road_plan()
        del plain["near"]
        plain_plan = parse_dynamic_plan(json.dumps(plain), schema)

        serialized_near = json.loads(serialize_dynamic_plan(near_plan))
        serialized_plain = json.loads(serialize_dynamic_plan(plain_plan))

        self.assertEqual(
            serialized_near["near"],
            {
                "target": "Road",
                "filters": [
                    {
                        "property": "NUMERDROGI",
                        "operator": "token_equals",
                        "value": "63",
                    }
                ],
                "distance_m": 500,
            },
        )
        self.assertNotIn("near", serialized_plain)

    def test_area_reconciliation_keeps_near_reference(self):
        schema = proximity_schema_fixture()
        raw = near_road_plan(area={"name": "Warszawski", "level": "powiat"})
        plan = parse_dynamic_plan(json.dumps(raw), schema)

        reconciled = reconcile_plan_with_user_intent(
            plan,
            "znajdź budowle techniczne 500 m od drogi 63",
            ("Zambrowski",),
        )

        self.assertIsNone(reconciled.area)
        self.assertEqual(reconciled.near, plan.near)


class NearQueryBuilderTests(unittest.TestCase):
    def test_builds_parameterized_read_only_proximity_query(self):
        schema = proximity_schema_fixture()
        raw = near_road_plan(
            filters=[
                {"property": "WYSOKOSC", "operator": "gt", "value": 10}
            ]
        )
        plan = parse_dynamic_plan(json.dumps(raw), schema)

        query = build_dynamic_query(plan, schema)

        text = query.text
        self.assertTrue(text.startswith("MATCH (r:Road)\nWHERE\n"))
        self.assertIn("toUpper($near_filter_0) IN", text)
        self.assertIn("coalesce(r.NUMERDROGI", text)
        self.assertIn("MATCH (n:PointObject)\n", text)
        self.assertIn("point.withinBBox(", text)
        self.assertIn("r.bbox_min.latitude - $near_lat_margin", text)
        self.assertIn("r.bbox_max.latitude + $near_lat_margin", text)
        self.assertIn("cos(radians(r.bbox_max.latitude))", text)
        self.assertIn("n.WYSOKOSC > $filter_0", text)
        self.assertIn("vertex IN r.vertices", text)
        self.assertIn("point.distance(vertex, n.location)", text)
        self.assertIn("WHERE distance <= $near_distance_m", text)
        self.assertIn("WITH n, min(distance) AS distance_m", text)
        self.assertIn("round(distance_m) AS distance_m", text)
        self.assertIn("ORDER BY distance_m", text)
        self.assertTrue(text.endswith("LIMIT $limit"))
        self.assertEqual(query.parameters["near_filter_0"], "63")
        self.assertEqual(query.parameters["filter_0"], 10)
        self.assertEqual(query.parameters["near_distance_m"], 500)
        self.assertAlmostEqual(
            query.parameters["near_lat_margin"],
            500 / 111_320,
        )
        self.assertNotIn("63", text)
        for keyword in ("CREATE", "MERGE", "DELETE", "SET ", "DROP", "REMOVE"):
            self.assertNotIn(keyword, text.upper())

    def test_proximity_query_limits_targets_to_area(self):
        schema = proximity_schema_fixture()
        raw = near_road_plan(area={"name": "Zambrowski", "level": "powiat"})
        plan = parse_dynamic_plan(json.dumps(raw), schema)

        query = build_dynamic_query(plan, schema)

        self.assertIn(
            "MATCH (n:PointObject)-[:WITHIN*]->(a:Area {",
            query.text,
        )
        self.assertEqual(query.parameters["area_name"], "Zambrowski")
        self.assertEqual(query.parameters["area_level"], "powiat")

    def test_proximity_query_without_reference_filters_matches_any_road(self):
        schema = proximity_schema_fixture()
        raw = near_road_plan()
        raw["near"]["filters"] = []
        plan = parse_dynamic_plan(json.dumps(raw), schema)

        query = build_dynamic_query(plan, schema)

        self.assertTrue(query.text.startswith("MATCH (r:Road)\nMATCH (n:"))

    def test_reference_query_returns_matching_road_geometries(self):
        schema = proximity_schema_fixture()
        plan = parse_dynamic_plan(json.dumps(near_road_plan()), schema)

        query = build_reference_query(plan, schema)

        self.assertTrue(query.text.startswith("MATCH (r:Road)\nWHERE\n"))
        self.assertIn("r.geometry AS geometry", query.text)
        self.assertIn("r.NUMERDROGI AS NUMERDROGI", query.text)
        self.assertIn("r.KATEGORIAZARZADZANIA AS KATEGORIAZARZADZANIA", query.text)
        self.assertNotIn("UWAGI", query.text)
        self.assertNotIn("vertices", query.text)
        self.assertEqual(query.parameters["near_filter_0"], "63")
        self.assertEqual(query.parameters["limit"], 1000)

    def test_reference_query_requires_near_plan(self):
        schema = proximity_schema_fixture()
        raw = near_road_plan()
        del raw["near"]
        plan = parse_dynamic_plan(json.dumps(raw), schema)

        with self.assertRaises(DynamicPlanError):
            build_reference_query(plan, schema)


if __name__ == "__main__":
    unittest.main()
