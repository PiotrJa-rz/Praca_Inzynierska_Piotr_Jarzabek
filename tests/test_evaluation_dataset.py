from collections import Counter
import unittest

from backend.cadastre import CadastrePlan
from backend.dynamic_query import DynamicPlan
from backend.interpret import fast_path_plan
from evaluation.dataset import load_items, load_schema, parse_expected
from evaluation.scoring import score_item


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = load_schema()
        cls.items = load_items()

    def test_has_about_a_hundred_unique_commands_in_every_category(self):
        ids = [item["id"] for item in self.items]
        categories = Counter(item["category"] for item in self.items)

        self.assertGreaterEqual(len(self.items), 100)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(categories), 9)
        self.assertTrue(all(count >= 10 for count in categories.values()))

    def test_every_expected_plan_is_valid_for_the_schema(self):
        for item in self.items:
            with self.subTest(item=item["id"]):
                self.assertTrue(item["expected"])
                for plan in item["expected"]:
                    parsed = parse_expected(plan, self.schema)
                    self.assertIsInstance(parsed, (DynamicPlan, CadastrePlan))

    def test_expected_plan_matches_itself(self):
        for item in self.items:
            expected = [parse_expected(plan, self.schema) for plan in item["expected"]]
            with self.subTest(item=item["id"]):
                self.assertTrue(score_item(expected, expected[0])["correct"])

    def test_conversation_items_carry_a_valid_previous_plan(self):
        from backend.main import conversation_context

        followups = [item for item in self.items if "context" in item]

        self.assertGreaterEqual(len(followups), 10)
        for item in followups:
            with self.subTest(item=item["id"]):
                self.assertIsNotNone(conversation_context(item["context"], self.schema))

    def test_fast_path_items_need_no_model(self):
        for item in self.items:
            plan = fast_path_plan(item["query"])
            if plan is None:
                continue
            with self.subTest(item=item["id"]):
                expected = [parse_expected(p, self.schema) for p in item["expected"]]
                self.assertTrue(score_item(expected, plan)["correct"])


if __name__ == "__main__":
    unittest.main()
