import json
import unittest

from backend.dynamic_query import (
    AreaFilter,
    DynamicFilter,
    DynamicPlan,
    DynamicPlanError,
    build_dynamic_query,
    parse_dynamic_plan,
    reconcile_plan_with_user_intent,
)
from backend.schema import (
    GraphSchema,
    NodeSchema,
    RelationshipSchema,
)


def schema_fixture():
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
                    "floors": ("INTEGER",),
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "location": ("POINT",),
                },
            ),
        ),
        relationships=(
            RelationshipSchema("WITHIN", ("Area", "Building"), ("Area",)),
        ),
    )


def technical_structure_schema_fixture():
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
                "PointObject",
                {
                    "RODZAJ": ("STRING",),
                    "WYSOKOSC": ("FLOAT",),
                    "id": ("STRING",),
                    "lat": ("FLOAT",),
                    "lon": ("FLOAT",),
                },
            ),
        ),
        relationships=(
            RelationshipSchema("WITHIN", ("PointObject",), ("Area",)),
        ),
    )


def technical_structure_mixed_schema_fixture():
    schema = technical_structure_schema_fixture()
    point_object = schema.node("PointObject")
    return GraphSchema(
        nodes=(
            schema.node("Area"),
            NodeSchema(
                "PointObject",
                {
                    **point_object.properties,
                    "location": ("POINT",),
                },
            ),
        ),
        relationships=schema.relationships,
    )


def road_schema_fixture():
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
                "Road",
                {
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "klasaDrogi": ("STRING",),
                    "location": ("POINT",),
                    "nazwaDrogi": ("STRING",),
                },
            ),
        ),
        relationships=(
            RelationshipSchema("WITHIN", ("Road",), ("Area",)),
        ),
    )


def building_plan():
    return {
        "target": "Building",
        "area": {
            "name": "Warszawski",
            "level": "powiat",
        },
        "filters": [
            {
                "property": "fobud",
                "operator": "contains",
                "value": "budynki mieszkalne",
            },
            {
                "property": "floors",
                "operator": "gte",
                "value": 2,
            },
        ],
        "return_fields": [
            "id",
            "fobud",
            "floors",
            "geometry",
            "lat",
            "lon",
        ],
        "limit": 1000,
    }


class DynamicPlanTests(unittest.TestCase):
    def test_parses_valid_json_plan(self):
        raw = (
            '{"target":"Building",'
            '"area":{"name":"Warszawski","level":"powiat"},'
            '"filters":[{"property":"fobud","operator":"contains",'
            '"value":"budynki mieszkalne"}],'
            '"return_fields":["id","geometry","lat","lon"],'
            '"limit":1000}'
        )

        plan = parse_dynamic_plan(raw, schema_fixture())

        self.assertEqual(plan.target, "Building")
        self.assertEqual(plan.area.name, "Warszawski")
        self.assertEqual(plan.filters[0].operator, "contains")
        self.assertEqual(plan.limit, 1000)

    def test_normalizes_numeric_operator_aliases_and_string_values(self):
        data = building_plan()
        data["filters"] = [
            {
                "property": "floor",
                "operator": "greater_than",
                "value": "3",
            },
            {
                "property": "floors",
                "operator": "at_least",
                "value": "4",
            },
            {
                "property": "floors",
                "operator": "less than",
                "value": "5",
            },
            {
                "property": "liczba_pieter",
                "operator": "not_greater_than",
                "value": "6",
            },
        ]

        try:
            plan = parse_dynamic_plan(json.dumps(data), schema_fixture())
        except DynamicPlanError as error:
            self.fail(f"numeric plan variants were rejected: {error}")

        self.assertEqual(
            [
                (item.property, item.operator, item.value)
                for item in plan.filters
            ],
            [
                ("floors", "gt", 3),
                ("floors", "gte", 4),
                ("floors", "lt", 5),
                ("floors", "lte", 6),
            ],
        )

    def test_normalizes_common_polish_floor_aliases(self):
        data = building_plan()
        data["filters"] = [
            {
                "property": "pieter",
                "operator": "powyżej",
                "value": "3",
            },
            {
                "property": "kondygnacji",
                "operator": "co najmniej",
                "value": "4",
            },
        ]

        plan = parse_dynamic_plan(json.dumps(data), schema_fixture())

        self.assertEqual(
            [(item.property, item.operator, item.value) for item in plan.filters],
            [("floors", "gt", 3), ("floors", "gte", 4)],
        )

    def test_parses_technical_structures_without_inventing_height_filter(self):
        schema = technical_structure_schema_fixture()
        data = {
            "target": "PointObject",
            "area": {
                "name": "Nowy Dwór",
                "level": "powiat",
            },
            "filters": [],
            "return_fields": ["id", "RODZAJ", "lat", "lon"],
        }

        plan = parse_dynamic_plan(json.dumps(data), schema)
        query = build_dynamic_query(plan, schema)

        self.assertEqual(plan.target, "PointObject")
        self.assertEqual(plan.filters, ())
        self.assertIn("MATCH (n:PointObject)", query.text)
        self.assertNotIn("WHERE", query.text)
        self.assertIn("n.lat AS lat", query.text)
        self.assertIn("n.lon AS lon", query.text)

    def test_normalizes_height_alias_for_technical_structures(self):
        schema = technical_structure_schema_fixture()
        data = {
            "target": "PointObject",
            "filters": [
                {
                    "property": "wysokość",
                    "operator": "powyżej",
                    "value": "10",
                }
            ],
            "return_fields": ["id", "WYSOKOSC", "lat", "lon"],
        }

        plan = parse_dynamic_plan(json.dumps(data, ensure_ascii=False), schema)
        query = build_dynamic_query(plan, schema)

        self.assertEqual(
            (plan.filters[0].property, plan.filters[0].operator, plan.filters[0].value),
            ("WYSOKOSC", "gt", 10),
        )
        self.assertIn("n.WYSOKOSC > $filter_0", query.text)
        self.assertEqual(query.parameters["filter_0"], 10)
        self.assertIn("n.lat AS lat", query.text)
        self.assertIn("n.lon AS lon", query.text)

    def test_prefers_point_location_over_legacy_coordinates(self):
        schema = technical_structure_mixed_schema_fixture()
        data = {
            "target": "PointObject",
            "filters": [],
            "return_fields": ["id", "RODZAJ", "lat", "lon"],
        }

        plan = parse_dynamic_plan(json.dumps(data), schema)
        query = build_dynamic_query(plan, schema)

        self.assertIn("n.location.latitude AS lat", query.text)
        self.assertIn("n.location.longitude AS lon", query.text)
        self.assertNotIn("n.lat AS lat", query.text)
        self.assertNotIn("n.lon AS lon", query.text)

    def test_clears_model_area_when_user_query_has_no_area(self):
        schema = technical_structure_schema_fixture()
        data = {
            "target": "PointObject",
            "area": {
                "name": "Warszawski",
                "level": "powiat",
            },
            "filters": [
                {
                    "property": "WYSOKOSC",
                    "operator": "gt",
                    "value": 10,
                }
            ],
            "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"],
        }

        plan = parse_dynamic_plan(json.dumps(data), schema)
        plan = reconcile_plan_with_user_intent(
            plan,
            "znajdź budowle techniczne o wysokości 10 metrów",
            ("Warszawski", "Mazowieckie"),
        )
        query = build_dynamic_query(plan, schema)

        self.assertIsNone(plan.area)
        self.assertNotIn("WITHIN", query.text)
        self.assertNotIn("area_name", query.parameters)
        self.assertNotIn("area_level", query.parameters)
        self.assertEqual(query.parameters["filter_0"], 10)

    def test_keeps_model_area_when_user_query_mentions_a_county(self):
        schema = technical_structure_schema_fixture()
        data = {
            "target": "PointObject",
            "area": {
                "name": "Warszawski",
                "level": "powiat",
            },
            "filters": [],
            "return_fields": ["id", "RODZAJ", "lat", "lon"],
        }

        plan = parse_dynamic_plan(json.dumps(data), schema)
        plan = reconcile_plan_with_user_intent(
            plan,
            "znajdź budowle techniczne w powiecie warszawskim",
            ("Warszawski", "Mazowieckie"),
        )

        self.assertEqual(plan.area, AreaFilter("Warszawski", "powiat"))

    def test_keeps_text_filter_value_for_mixed_type_property(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "Building",
                    {
                        "code": ("INTEGER", "STRING"),
                        "id": ("STRING",),
                    },
                ),
            ),
            relationships=(),
        )
        data = {
            "target": "Building",
            "filters": [
                {
                    "property": "code",
                    "operator": "contains",
                    "value": "3",
                },
            ],
            "return_fields": ["id"],
        }

        try:
            plan = parse_dynamic_plan(json.dumps(data), schema)
        except DynamicPlanError as error:
            self.fail(f"mixed-type text filter was rejected: {error}")

        self.assertEqual(plan.filters[0].value, "3")

        query = build_dynamic_query(plan, schema)
        self.assertIn('toLower(toString(coalesce(n.code, "")))', query.text)
        self.assertIn(" CONTAINS ", query.text)

    def test_preserves_large_integer_threshold_without_float_rounding(self):
        data = {
            "target": "Building",
            "filters": [
                {
                    "property": "floors",
                    "operator": "gt",
                    "value": "9007199254740993",
                },
            ],
            "return_fields": ["floors"],
        }

        plan = parse_dynamic_plan(json.dumps(data), schema_fixture())

        self.assertEqual(plan.filters[0].value, 9007199254740993)

    def test_preserves_large_integer_threshold_for_float_like_types(self):
        data = {
            "target": "Building",
            "filters": [
                {
                    "property": "measurement",
                    "operator": "gt",
                    "value": "9007199254740993",
                },
            ],
            "return_fields": ["measurement"],
        }

        for property_type in ("FLOAT", "DOUBLE", "NUMBER"):
            with self.subTest(property_type=property_type):
                schema = GraphSchema(
                    nodes=(
                        NodeSchema(
                            "Building",
                            {
                                "measurement": (property_type,),
                            },
                        ),
                    ),
                    relationships=(),
                )
                plan = parse_dynamic_plan(json.dumps(data), schema)

                self.assertIsInstance(plan.filters[0].value, int)
                self.assertEqual(plan.filters[0].value, 9007199254740993)

    def test_builder_revalidates_manually_constructed_filter_values(self):
        plan = DynamicPlan(
            target="Building",
            area=AreaFilter(name="Warszawski", level="powiat"),
            filters=(
                DynamicFilter(
                    property="floors",
                    operator="gt",
                    value="3",
                ),
            ),
            return_fields=("id",),
            limit=1000,
        )

        query = build_dynamic_query(plan, schema_fixture())
        self.assertEqual(query.parameters["filter_0"], 3)

        invalid_plan = DynamicPlan(
            target=plan.target,
            area=plan.area,
            filters=(
                DynamicFilter(
                    property="floors",
                    operator="gt",
                    value={"raw": 3},
                ),
            ),
            return_fields=plan.return_fields,
            limit=plan.limit,
        )
        with self.assertRaises(DynamicPlanError):
            build_dynamic_query(invalid_plan, schema_fixture())

    def test_rejects_unsafe_property_even_when_schema_contains_it(self):
        unsafe_property = "code` DETACH DELETE n //"
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "Building",
                    {
                        unsafe_property: ("STRING",),
                        "id": ("STRING",),
                    },
                ),
            ),
            relationships=(),
        )
        data = {
            "target": "Building",
            "filters": [
                {
                    "property": unsafe_property,
                    "operator": "equals",
                    "value": "x",
                },
            ],
            "return_fields": ["id"],
        }

        with self.assertRaises(DynamicPlanError):
            parse_dynamic_plan(json.dumps(data), schema)

    def test_builds_read_only_query_with_parameters(self):
        schema = schema_fixture()
        plan = parse_dynamic_plan(json.dumps(building_plan()), schema)

        query = build_dynamic_query(plan, schema)

        self.assertIn("MATCH (n:Building)", query.text)
        self.assertIn("WITHIN", query.text)
        self.assertIn("$area_name", query.text)
        self.assertIn("$area_level", query.text)
        self.assertIn("$filter_0", query.text)
        self.assertIn("$filter_1", query.text)
        self.assertIn("$limit", query.text)
        self.assertNotIn("Warszawski", query.text)
        self.assertNotIn("budynki mieszkalne", query.text)
        self.assertEqual(query.parameters["area_name"], "Warszawski")
        self.assertEqual(query.parameters["filter_1"], 2)
        self.assertEqual(query.parameters["limit"], 1000)
        self.assertNotIn("CREATE", query.text.upper())
        self.assertNotIn("MERGE", query.text.upper())
        self.assertNotIn("DELETE", query.text.upper())
        self.assertNotIn("SET", query.text.upper())
        self.assertNotIn("DROP", query.text.upper())

    def test_builds_road_query_without_area_using_only_parameterized_limit(self):
        schema = road_schema_fixture()
        plan = DynamicPlan(
            target="Road",
            area=None,
            filters=(),
            return_fields=("id", "geometry", "lat", "lon"),
            limit=1000,
        )

        query = build_dynamic_query(plan, schema)

        self.assertIn("MATCH (n:Road)", query.text)
        self.assertNotIn("WITHIN", query.text)
        self.assertNotIn("area_name", query.parameters)
        self.assertEqual(query.parameters, {"limit": 1000})
        self.assertIn("n.geometry AS geometry", query.text)
        self.assertIn("n.location.latitude AS lat", query.text)
        self.assertIn("n.location.longitude AS lon", query.text)

    def test_builds_road_query_with_area_using_parameters(self):
        schema = road_schema_fixture()
        plan = DynamicPlan(
            target="Road",
            area=AreaFilter(name="Zambrowski", level="powiat"),
            filters=(),
            return_fields=("id", "geometry", "lat", "lon"),
            limit=1000,
        )

        query = build_dynamic_query(plan, schema)

        self.assertIn("MATCH (n:Road)-[:WITHIN*]->(a:Area", query.text)
        self.assertIn("$area_name", query.text)
        self.assertIn("$area_level", query.text)
        self.assertEqual(query.parameters["area_name"], "Zambrowski")
        self.assertEqual(query.parameters["area_level"], "powiat")
        self.assertNotIn("Zambrowski", query.text)

    def test_latitude_and_longitude_require_location_point(self):
        data = building_plan()
        data["return_fields"] = ["id", "lat", "lon"]

        plan = parse_dynamic_plan(json.dumps(data), schema_fixture())
        query = build_dynamic_query(plan, schema_fixture())

        self.assertIn("n.location.latitude AS lat", query.text)
        self.assertIn("n.location.longitude AS lon", query.text)

    def test_clamps_limit_and_applies_default(self):
        data = building_plan()
        data.pop("limit")
        default_plan = parse_dynamic_plan(json.dumps(data), schema_fixture())
        self.assertEqual(default_plan.limit, 1000)

        data["limit"] = 5000
        clamped_plan = parse_dynamic_plan(json.dumps(data), schema_fixture())
        self.assertEqual(clamped_plan.limit, 1000)

    def test_rejects_unknown_target_property_operator_and_unsafe_identifier(self):
        schema = schema_fixture()

        invalid_plans = [
            dict(building_plan(), target="Unknown"),
            dict(
                building_plan(),
                filters=[
                    {
                        "property": "missing",
                        "operator": "equals",
                        "value": "x",
                    }
                ],
            ),
            dict(
                building_plan(),
                filters=[
                    {
                        "property": "fobud",
                        "operator": "contains OR 1=1",
                        "value": "x",
                    }
                ],
            ),
            dict(
                building_plan(),
                target="Building) DETACH DELETE n //",
            ),
        ]

        for invalid in invalid_plans:
            with self.subTest(invalid=invalid):
                with self.assertRaises(DynamicPlanError):
                    parse_dynamic_plan(json.dumps(invalid), schema)

    def test_rejects_incompatible_operator_type_and_missing_area_path(self):
        schema = schema_fixture()
        numeric_on_text = building_plan()
        numeric_on_text["filters"] = [
            {
                "property": "fobud",
                "operator": "gte",
                "value": 2,
            }
        ]

        with self.assertRaises(DynamicPlanError):
            parse_dynamic_plan(json.dumps(numeric_on_text), schema)

        no_area_path = GraphSchema(
            nodes=schema.nodes,
            relationships=(),
        )
        with self.assertRaises(DynamicPlanError):
            parse_dynamic_plan(json.dumps(building_plan()), no_area_path)


if __name__ == "__main__":
    unittest.main()
