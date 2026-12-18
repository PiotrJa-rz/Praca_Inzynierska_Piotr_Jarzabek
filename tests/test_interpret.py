import json
import unittest

from backend.cadastre import CadastrePlan
from backend.dynamic_query import DynamicPlan
from backend.interpret import fast_path_plan, interpret_model_response
from backend.schema import GraphSchema, NodeSchema, RelationshipSchema


def schema_fixture():
    return GraphSchema(
        nodes=(
            NodeSchema("Area", {"level": ("STRING",), "name": ("STRING",)}),
            NodeSchema(
                "Building",
                {"fobud": ("STRING",), "id": ("STRING",), "location": ("POINT",)},
            ),
        ),
        relationships=(RelationshipSchema("WITHIN", ("Building",), ("Area",)),),
    )


class FastPathTests(unittest.TestCase):
    def test_parcel_identifier_skips_the_model(self):
        plan = fast_path_plan("co stoi na działce 201401_1.0001.618")

        self.assertIsInstance(plan, CadastrePlan)
        self.assertEqual(plan.parcel_id, "201401_1.0001.618")
        self.assertTrue(plan.contents)

    def test_other_queries_need_the_model(self):
        self.assertIsNone(fast_path_plan("znajdź budynki mieszkalne"))


class ModelResponseTests(unittest.TestCase):
    def interpret(self, raw, query="znajdź budynki", context=None):
        return interpret_model_response(raw, query, schema_fixture(), context, ("Zambrowski",))

    def test_dynamic_plan_is_validated_and_reconciled(self):
        result = self.interpret(
            json.dumps(
                {
                    "target": "Building",
                    "area": {"name": "Zambrowski", "level": "powiat"},
                    "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkalne"}],
                    "return_fields": ["id"],
                    "limit": 1000,
                }
            ),
            query="znajdź budynki mieszkalne",
        )

        self.assertEqual(result.kind, "dynamic")
        self.assertIsInstance(result.plan, DynamicPlan)
        self.assertIsNone(result.plan.area)
        self.assertEqual(result.plan.filters[0].value, "mieszkaln")

    def test_context_query_keeps_area_intent(self):
        result = self.interpret(
            json.dumps(
                {
                    "target": "Building",
                    "area": {"name": "Zambrowski", "level": "powiat"},
                    "filters": [],
                    "return_fields": ["id"],
                    "limit": 1000,
                }
            ),
            query="a teraz tylko mieszkalne",
            context={"query": "znajdź budynki w powiecie zambrowskim", "plan": {}},
        )

        self.assertEqual(result.plan.area.name, "Zambrowski")

    def test_cadastre_plan_gets_contents_from_question(self):
        result = self.interpret(
            json.dumps(
                {"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}}
            ),
            query="co stoi na działce przy Ostrowskiej 22 w Zambrowie",
        )

        self.assertEqual(result.kind, "cadastre")
        self.assertTrue(result.plan.contents)

    def test_invalid_plan_reports_the_reason(self):
        result = self.interpret('{"target": "Unknown"}')

        self.assertEqual(result.kind, "invalid")
        self.assertIsNone(result.plan)
        self.assertIn("Unknown", result.error)

    def test_not_json_is_invalid(self):
        result = self.interpret("to nie jest JSON")

        self.assertEqual(result.kind, "invalid")


if __name__ == "__main__":
    unittest.main()
