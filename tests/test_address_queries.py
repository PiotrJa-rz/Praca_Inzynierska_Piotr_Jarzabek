import json
import unittest

from backend.dynamic_query import (
    DynamicPlanError,
    build_dynamic_query,
    build_reference_query,
    parse_dynamic_plan,
)
from backend.schema import GraphSchema, NodeSchema, RelationshipSchema


LINE_PROPERTIES = {
    "bbox_max": ("POINT",),
    "bbox_min": ("POINT",),
    "vertices": ("LIST<POINT>",),
}


def address_schema_fixture():
    return GraphSchema(
        nodes=(
            NodeSchema("Area", {"level": ("STRING",), "name": ("STRING",)}),
            NodeSchema(
                "Building",
                {
                    "address": ("STRING",),
                    "fobud": ("STRING",),
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "location": ("POINT",),
                },
            ),
            NodeSchema(
                "Street",
                {
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "locality": ("STRING",),
                    "location": ("POINT",),
                    "name": ("STRING",),
                    "street_type": ("STRING",),
                    **LINE_PROPERTIES,
                },
            ),
            NodeSchema(
                "Address",
                {
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "label": ("STRING",),
                    "locality": ("STRING",),
                    "location": ("POINT",),
                    "number": ("STRING",),
                    "postal_code": ("STRING",),
                    "street": ("STRING",),
                },
            ),
            NodeSchema(
                "Road",
                {
                    "NUMERDROGI": ("STRING",),
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "location": ("POINT",),
                    **LINE_PROPERTIES,
                },
            ),
        ),
        relationships=(
            RelationshipSchema(
                "WITHIN",
                ("Address", "Building", "Road", "Street"),
                ("Area",),
            ),
        ),
    )


def building_plan(near, filters=None):
    return {
        "target": "Building",
        "area": None,
        "filters": filters or [],
        "near": near,
        "return_fields": ["id", "fobud", "address", "lat", "lon"],
        "limit": 1000,
    }


def address_near(distance_m=500):
    return {
        "target": "Address",
        "filters": [
            {"property": "street", "operator": "contains", "value": "Kołobrzeskiej"},
            {"property": "number", "operator": "token_equals", "value": "33"},
        ],
        "distance_m": distance_m,
    }


class PointReferenceTests(unittest.TestCase):
    def test_address_reference_uses_point_distance(self):
        schema = address_schema_fixture()
        plan = parse_dynamic_plan(json.dumps(building_plan(address_near())), schema)

        query = build_dynamic_query(plan, schema)

        text = query.text
        self.assertTrue(text.startswith("MATCH (r:Address)\nWHERE\n"))
        self.assertIn("r.location.latitude - $near_lat_margin", text)
        self.assertIn("r.location.longitude + $near_distance_m", text)
        self.assertIn("cos(radians(r.location.latitude))", text)
        self.assertIn(
            "WITH n, point.distance(r.location, n.location) AS distance", text
        )
        self.assertNotIn("vertices", text)
        self.assertNotIn("bbox_min", text)
        self.assertNotIn("n <> r", text)
        self.assertEqual(query.parameters["near_filter_0"], "Kołobrzesk")
        self.assertEqual(query.parameters["near_filter_1"], "33")

    def test_same_label_reference_excludes_itself(self):
        schema = address_schema_fixture()
        near = {
            "target": "Building",
            "filters": [
                {"property": "address", "operator": "contains", "value": "Ostrowska 5"}
            ],
            "distance_m": 100,
        }
        plan = parse_dynamic_plan(json.dumps(building_plan(near)), schema)

        query = build_dynamic_query(plan, schema)

        self.assertIn("n <> r", query.text)

    def test_street_reference_keeps_line_distance(self):
        schema = address_schema_fixture()
        near = {
            "target": "Street",
            "filters": [
                {"property": "name", "operator": "contains", "value": "Ostrowska"},
                {"property": "locality", "operator": "contains", "value": "Zambrowie"},
            ],
            "distance_m": 500,
        }
        plan = parse_dynamic_plan(json.dumps(building_plan(near)), schema)

        query = build_dynamic_query(plan, schema)

        self.assertTrue(query.text.startswith("MATCH (r:Street)\nWHERE\n"))
        self.assertIn("vertex IN r.vertices", query.text)
        self.assertEqual(query.parameters["near_filter_1"], "Zambrow")

    def test_reference_without_location_or_vertices_is_rejected(self):
        schema = address_schema_fixture()
        near = {"target": "Area", "filters": [], "distance_m": 100}

        with self.assertRaises(DynamicPlanError):
            parse_dynamic_plan(json.dumps(building_plan(near)), schema)

    def test_address_reference_query_returns_point_coordinates(self):
        schema = address_schema_fixture()
        plan = parse_dynamic_plan(json.dumps(building_plan(address_near())), schema)

        query = build_reference_query(plan, schema)

        self.assertIn("r.label AS label", query.text)
        self.assertIn("r.street AS street", query.text)
        self.assertIn("r.number AS number", query.text)
        self.assertIn("r.location.latitude AS lat", query.text)
        self.assertIn("r.location.longitude AS lon", query.text)

    def test_street_reference_query_returns_name_and_locality(self):
        schema = address_schema_fixture()
        near = {
            "target": "Street",
            "filters": [{"property": "name", "operator": "contains", "value": "Lipowa"}],
            "distance_m": 30,
        }
        plan = parse_dynamic_plan(json.dumps(building_plan(near)), schema)

        query = build_reference_query(plan, schema)

        self.assertIn("r.geometry AS geometry", query.text)
        self.assertIn("r.name AS name", query.text)
        self.assertIn("r.locality AS locality", query.text)


class TextMatchingTests(unittest.TestCase):
    def test_contains_ignores_polish_diacritics_on_both_sides(self):
        schema = address_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": "Street",
                    "area": None,
                    "filters": [
                        {"property": "locality", "operator": "contains", "value": "Zambrowie"}
                    ],
                    "return_fields": ["id", "name"],
                    "limit": 1000,
                }
            ),
            schema,
        )

        query = build_dynamic_query(plan, schema)

        folded_column = (
            'reduce(t = toLower(toString(coalesce(n.locality, ""))), '
            "l IN $polish_letters | replace(t, l[0], l[1]))"
        )
        folded_value = (
            "reduce(t = toLower($filter_0), "
            "l IN $polish_letters | replace(t, l[0], l[1]))"
        )
        self.assertIn(f"{folded_column} CONTAINS {folded_value}", query.text)
        self.assertEqual(query.parameters["filter_0"], "Zambrow")
        self.assertEqual(
            query.parameters["polish_letters"],
            [["ą", "a"], ["ć", "c"], ["ę", "e"], ["ł", "l"], ["ń", "n"],
             ["ó", "o"], ["ś", "s"], ["ź", "z"], ["ż", "z"]],
        )

    def test_numeric_filters_do_not_add_letter_parameter(self):
        schema = address_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": "Address",
                    "area": None,
                    "filters": [
                        {"property": "number", "operator": "token_equals", "value": "33"}
                    ],
                    "return_fields": ["id"],
                    "limit": 1000,
                }
            ),
            schema,
        )

        query = build_dynamic_query(plan, schema)

        self.assertNotIn("polish_letters", query.parameters)


class TokenOperatorTests(unittest.TestCase):
    def parse_filter(self, value):
        schema = address_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": "Address",
                    "area": None,
                    "filters": [
                        {"property": "street", "operator": "token_equals", "value": value}
                    ],
                    "return_fields": ["id"],
                    "limit": 1000,
                }
            ),
            schema,
        )
        return plan.filters[0]

    def test_token_equals_on_words_becomes_stemmed_contains(self):
        query_filter = self.parse_filter("Kołobrzeskiej")

        self.assertEqual(query_filter.operator, "contains")
        self.assertEqual(query_filter.value, "Kołobrzesk")

    def test_token_equals_keeps_codes_with_digits(self):
        for value in ("33", "33a", "S8", "1993B"):
            with self.subTest(value):
                query_filter = self.parse_filter(value)
                self.assertEqual(query_filter.operator, "token_equals")
                self.assertEqual(query_filter.value, value)


class GenericTypeFilterTests(unittest.TestCase):
    def filters_for(self, target, property_name, value):
        schema = address_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": target,
                    "area": None,
                    "filters": [
                        {"property": property_name, "operator": "contains", "value": value}
                    ],
                    "return_fields": ["id"],
                    "limit": 1000,
                }
            ),
            schema,
        )
        return [(item.property, item.value) for item in plan.filters]

    def test_filter_repeating_the_target_type_is_dropped(self):
        self.assertEqual(self.filters_for("Building", "fobud", "budynki"), [])
        self.assertEqual(self.filters_for("Street", "name", "ulice"), [])

    def test_meaningful_filters_are_kept(self):
        self.assertEqual(
            self.filters_for("Building", "fobud", "budynki mieszkalne"),
            [("fobud", "budynki mieszkaln")],
        )
        self.assertEqual(
            self.filters_for("Street", "name", "Lipowa"),
            [("name", "Lipow")],
        )

    def test_generic_technical_structure_filter_is_dropped(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "PointObject",
                    {"RODZAJ": ("STRING",), "id": ("STRING",)},
                ),
            ),
            relationships=(),
        )
        for value, expected in (
            ("budowle techniczne", []),
            ("obiekty techniczne", []),
            ("komin", [("RODZAJ", "komin")]),
        ):
            with self.subTest(value):
                plan = parse_dynamic_plan(
                    json.dumps(
                        {
                            "target": "PointObject",
                            "filters": [
                                {"property": "RODZAJ", "operator": "contains", "value": value}
                            ],
                            "return_fields": ["id"],
                        }
                    ),
                    schema,
                )
                self.assertEqual(
                    [(item.property, item.value) for item in plan.filters],
                    expected,
                )


class LocalityIntentTests(unittest.TestCase):
    def reconciled_near_filters(self, user_input):
        from backend.dynamic_query import reconcile_plan_with_user_intent

        schema = address_schema_fixture()
        near = {
            "target": "Street",
            "filters": [
                {"property": "name", "operator": "contains", "value": "Lipow"},
                {"property": "locality", "operator": "contains", "value": "Zambrow"},
            ],
            "distance_m": 30,
        }
        plan = parse_dynamic_plan(json.dumps(building_plan(near)), schema)
        plan = reconcile_plan_with_user_intent(plan, user_input, ("Zambrowski",))
        return [item.property for item in plan.near.filters]

    def test_locality_invented_by_model_is_dropped(self):
        self.assertEqual(
            self.reconciled_near_filters(
                "znajdź budynki przy ulicy Lipowej w powiecie zambrowskim"
            ),
            ["name"],
        )

    def test_locality_named_by_user_is_kept(self):
        self.assertEqual(
            self.reconciled_near_filters("znajdź budynki przy ulicy Lipowej w Zambrowie"),
            ["name", "locality"],
        )


class AddressAliasTests(unittest.TestCase):
    def resolve(self, target, property_name, operator="contains", value="x"):
        schema = address_schema_fixture()
        plan = parse_dynamic_plan(
            json.dumps(
                {
                    "target": target,
                    "area": None,
                    "filters": [
                        {"property": property_name, "operator": operator, "value": value}
                    ],
                    "return_fields": ["id"],
                    "limit": 1000,
                }
            ),
            schema,
        )
        return plan.filters[0].property

    def test_polish_address_field_names_resolve_per_target(self):
        self.assertEqual(self.resolve("Address", "ulica"), "street")
        self.assertEqual(self.resolve("Street", "ulica"), "name")
        self.assertEqual(self.resolve("Street", "nazwa ulicy"), "name")
        self.assertEqual(self.resolve("Address", "miejscowość"), "locality")
        self.assertEqual(self.resolve("Address", "numer domu"), "number")
        self.assertEqual(self.resolve("Address", "numer"), "number")
        self.assertEqual(self.resolve("Road", "numer"), "NUMERDROGI")
        self.assertEqual(self.resolve("Address", "kod pocztowy"), "postal_code")
        self.assertEqual(self.resolve("Building", "adres"), "address")


if __name__ == "__main__":
    unittest.main()
