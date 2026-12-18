import json
import unittest

from backend.dynamic_query import (
    DynamicPlanError,
    build_dynamic_query,
    parse_dynamic_plan,
    serialize_dynamic_plan,
)
from backend.schema import GraphSchema, NodeSchema, RelationshipSchema


def schema_fixture():
    return GraphSchema(
        nodes=(
            NodeSchema("Area", {"level": ("STRING",), "name": ("STRING",)}),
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
            NodeSchema(
                "Road",
                {
                    "NUMERDROGI": ("STRING",),
                    "location": ("POINT",),
                    "vertices": ("LIST<POINT>",),
                    "bbox_min": ("POINT",),
                    "bbox_max": ("POINT",),
                },
            ),
        ),
        relationships=(
            RelationshipSchema("WITHIN", ("Area", "Building", "Road"), ("Area",)),
        ),
    )


def plan(**overrides):
    data = {
        "target": "Building",
        "area": {"name": "Mazowieckie", "level": "wojewodztwo"},
        "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}],
        "aggregate": {"function": "count", "group_by": {"area_level": "powiat"}},
        "limit": 1000,
    }
    data.update(overrides)
    return data


def parse(data):
    return parse_dynamic_plan(json.dumps(data), schema_fixture())


class AggregateValidationTests(unittest.TestCase):
    def test_parses_count_grouped_by_county_without_return_fields(self):
        parsed = parse(plan())

        self.assertEqual(parsed.aggregate.function, "count")
        self.assertIsNone(parsed.aggregate.property)
        self.assertEqual(parsed.aggregate.group_by_area, "powiat")
        self.assertIsNone(parsed.aggregate.group_by_property)
        self.assertEqual(parsed.return_fields, ())

    def test_parses_average_and_property_grouping(self):
        parsed = parse(
            plan(
                aggregate={
                    "function": "avg",
                    "property": "liczba kondygnacji",
                    "group_by": {"property": "funkcja"},
                }
            )
        )

        self.assertEqual(parsed.aggregate.function, "avg")
        self.assertEqual(parsed.aggregate.property, "floors")
        self.assertEqual(parsed.aggregate.group_by_property, "fobud")

    def test_normalises_function_aliases(self):
        for alias, expected in (("ile", "count"), ("średnia", "avg"), ("suma", "sum")):
            with self.subTest(alias):
                aggregate = {"function": alias}
                if expected != "count":
                    aggregate["property"] = "floors"
                self.assertEqual(parse(plan(aggregate=aggregate)).aggregate.function, expected)

    def test_rejects_invalid_aggregates(self):
        invalid = [
            {"function": "median"},
            {"function": "avg"},
            {"function": "avg", "property": "fobud"},
            {"function": "count", "group_by": {"property": "nieistnieje"}},
            {"function": "count", "group_by": {"area_level": "gmina"}},
            {"function": "count", "group_by": {"area_level": "powiat", "property": "fobud"}},
            {"function": "count", "cypher": "MATCH (n) DETACH DELETE n"},
            {"function": "count", "group_by": {"property": "location"}},
        ]
        for aggregate in invalid:
            with self.subTest(aggregate=aggregate):
                with self.assertRaises(DynamicPlanError):
                    parse(plan(aggregate=aggregate))

    def test_plan_without_aggregate_still_needs_return_fields(self):
        data = plan()
        del data["aggregate"]

        with self.assertRaises(DynamicPlanError):
            parse(data)

    def test_serialized_plan_keeps_aggregate(self):
        serialized = json.loads(serialize_dynamic_plan(parse(plan())))

        self.assertEqual(
            serialized["aggregate"],
            {"function": "count", "group_by": {"area_level": "powiat"}},
        )
        self.assertNotIn("return_fields", serialized)


class AggregateQueryTests(unittest.TestCase):
    def build(self, data):
        schema = schema_fixture()
        return build_dynamic_query(parse_dynamic_plan(json.dumps(data), schema), schema)

    def test_count_grouped_by_county(self):
        query = self.build(plan())

        self.assertIn(
            "MATCH (n:Building)-[:WITHIN*]->(a:Area {", query.text
        )
        self.assertIn(
            "MATCH (n)-[:WITHIN*1..2]->(g:Area {level: $group_level})", query.text
        )
        self.assertIn("RETURN g.name AS group, count(DISTINCT n) AS value", query.text)
        self.assertIn("ORDER BY value DESC, group", query.text)
        self.assertTrue(query.text.endswith("LIMIT $limit"))
        self.assertEqual(query.parameters["group_level"], "powiat")
        self.assertEqual(query.parameters["area_name"], "Mazowieckie")
        for keyword in ("CREATE", "MERGE", "DELETE", "SET ", "REMOVE"):
            self.assertNotIn(keyword, query.text.upper())

    def test_total_count_without_grouping(self):
        query = self.build(plan(aggregate={"function": "count"}))

        self.assertIn("RETURN count(DISTINCT n) AS value", query.text)
        self.assertNotIn("group", query.text)
        self.assertNotIn("LIMIT", query.text)

    def test_average_grouped_by_property(self):
        query = self.build(
            plan(
                aggregate={
                    "function": "avg",
                    "property": "floors",
                    "group_by": {"property": "fobud"},
                }
            )
        )

        self.assertIn("WITH DISTINCT n", query.text)
        self.assertIn(
            "RETURN n.fobud AS group, avg(n.floors) AS value", query.text
        )

    def test_aggregate_after_distance_search(self):
        query = self.build(
            plan(
                area=None,
                filters=[],
                near={
                    "target": "Road",
                    "filters": [
                        {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}
                    ],
                    "distance_m": 500,
                },
                aggregate={"function": "count", "group_by": {"property": "fobud"}},
            )
        )

        self.assertIn("WITH n, min(distance) AS distance_m", query.text)
        self.assertIn("RETURN n.fobud AS group, count(DISTINCT n) AS value", query.text)
        self.assertNotIn("distance_m AS", query.text)



class GroupingIntentTests(unittest.TestCase):
    def reconciled(self, user_input):
        from backend.dynamic_query import reconcile_plan_with_user_intent

        parsed = parse(plan(area=None, filters=[]))
        return reconcile_plan_with_user_intent(parsed, user_input, ()).aggregate

    def test_grouping_requested_by_user_is_kept(self):
        for text in (
            "ile budynków jest w każdym powiecie",
            "ile budynków według powiatów",
            "liczba budynków w podziale na powiaty",
            "ile budynków w poszczególnych powiatach",
        ):
            with self.subTest(text):
                self.assertEqual(self.reconciled(text).group_by_area, "powiat")

    def test_grouping_invented_by_model_is_dropped(self):
        aggregate = self.reconciled("ile kominów jest w odległości 2 km od drogi 63")

        self.assertEqual(aggregate.function, "count")
        self.assertIsNone(aggregate.group_by_area)


def point_schema():
    return GraphSchema(
        nodes=(
            NodeSchema("Area", {"level": ("STRING",), "name": ("STRING",)}),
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
                    "NUMERDROGI": ("STRING",),
                    "location": ("POINT",),
                    "vertices": ("LIST<POINT>",),
                    "bbox_min": ("POINT",),
                    "bbox_max": ("POINT",),
                },
            ),
        ),
        relationships=(RelationshipSchema("WITHIN", ("PointObject", "Road"), ("Area",)),),
    )


def tallest(**overrides):
    data = {
        "target": "PointObject",
        "area": {"name": "Zambrowski", "level": "powiat"},
        "filters": [],
        "order_by": {"property": "WYSOKOSC", "direction": "desc"},
        "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"],
        "limit": 1,
    }
    data.update(overrides)
    return data


class OrderByTests(unittest.TestCase):
    def parse(self, data):
        return parse_dynamic_plan(json.dumps(data), point_schema())

    def test_parses_and_builds_sorted_search(self):
        parsed = self.parse(tallest())
        query = build_dynamic_query(parsed, point_schema())

        self.assertEqual(parsed.order_by.property, "WYSOKOSC")
        self.assertEqual(parsed.order_by.direction, "desc")
        self.assertIn(
            "WITH DISTINCT n\nWHERE n.WYSOKOSC IS NOT NULL\n"
            "ORDER BY n.WYSOKOSC DESC\nLIMIT $limit\nRETURN",
            query.text,
        )
        self.assertEqual(query.parameters["limit"], 1)
        self.assertEqual(
            json.loads(serialize_dynamic_plan(parsed))["order_by"],
            {"property": "WYSOKOSC", "direction": "desc"},
        )

    def test_max_filter_from_model_becomes_sorting(self):
        data = tallest(
            filters=[{"property": "WYSOKOSC", "operator": "max", "value": None}]
        )
        del data["order_by"]

        parsed = self.parse(data)

        self.assertEqual(parsed.filters, ())
        self.assertEqual(
            (parsed.order_by.property, parsed.order_by.direction),
            ("WYSOKOSC", "desc"),
        )

    def test_sorting_near_a_road_orders_by_property_not_distance(self):
        parsed = self.parse(
            tallest(
                area=None,
                limit=5,
                near={
                    "target": "Road",
                    "filters": [
                        {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}
                    ],
                    "distance_m": 2000,
                },
                order_by={"property": "wysokość", "direction": "asc"},
            )
        )
        query = build_dynamic_query(parsed, point_schema())

        self.assertIn(
            "WITH n, min(distance) AS distance_m\nWHERE n.WYSOKOSC IS NOT NULL", query.text
        )
        self.assertIn("ORDER BY n.WYSOKOSC ASC", query.text)
        self.assertNotIn("ORDER BY distance_m", query.text)

    def test_rejects_invalid_sorting(self):
        for order_by in (
            {"property": "WYSOKOSC", "direction": "sideways"},
            {"property": "nieistnieje", "direction": "desc"},
            {"property": "location", "direction": "desc"},
            {"property": "WYSOKOSC", "direction": "desc", "cypher": "x"},
        ):
            with self.subTest(order_by=order_by):
                with self.assertRaises(DynamicPlanError):
                    self.parse(tallest(order_by=order_by))


if __name__ == "__main__":
    unittest.main()
