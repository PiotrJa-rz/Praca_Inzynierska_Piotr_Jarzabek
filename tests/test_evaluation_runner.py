import json
import unittest

from evaluation.dataset import load_schema
from evaluation.run_evaluation import (
    consistency,
    evaluate_item,
    legacy_plan,
    render_markdown,
    result_key,
)

ZAMB = {"name": "Zambrowski", "level": "powiat"}


def item(query, expected, context=None, category="budynki"):
    data = {"id": "T01", "category": category, "query": query, "expected": expected}
    if context:
        data["context"] = context
    return data


def building_plan(**overrides):
    plan = {
        "target": "Building",
        "area": ZAMB,
        "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}],
        "return_fields": ["id", "fobud"],
        "limit": 1000,
    }
    plan.update(overrides)
    return plan


class FakeModel:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def __call__(self, query, schema, context):
        self.calls.append((query, context))
        return self.answer


class EvaluateItemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = load_schema()

    def test_scores_the_reconciled_model_plan(self):
        # Model dorzuca obszar, którego nie było w poleceniu — backend go usuwa.
        model = FakeModel(json.dumps(building_plan(area={"name": "Mazowieckie", "level": "wojewodztwo"})))
        record = evaluate_item(
            item("Znajdź budynki mieszkalne", [building_plan(area=None)]),
            self.schema,
            model,
        )

        self.assertTrue(record["valid"])
        self.assertTrue(record["correct"])
        self.assertFalse(record["fast_path"])
        self.assertIn("Mazowieckie", record["raw_response"])
        self.assertIsNone(json.loads(record["plan"])["area"])

    def test_invalid_answer_is_recorded_as_error(self):
        record = evaluate_item(
            item("Znajdź budynki mieszkalne w powiecie zambrowskim", [building_plan()]),
            self.schema,
            FakeModel("to nie jest JSON"),
        )

        self.assertFalse(record["valid"])
        self.assertFalse(record["correct"])
        self.assertTrue(record["error"])

    def test_model_exception_does_not_stop_the_run(self):
        def broken(*_):
            raise RuntimeError("Ollama nie odpowiada")

        record = evaluate_item(item("Znajdź budynki", [building_plan()]), self.schema, broken)

        self.assertFalse(record["valid"])
        self.assertIn("Ollama", record["error"])

    def test_parcel_identifier_skips_the_model(self):
        model = FakeModel("{}")
        record = evaluate_item(
            item("Znajdź działkę 022602_1.0003.59", [{"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}}], category="dzialki"),
            self.schema,
            model,
        )

        self.assertTrue(record["correct"])
        self.assertTrue(record["fast_path"])
        self.assertEqual(model.calls, [])

    def test_previous_plan_is_passed_to_the_model(self):
        model = FakeModel(json.dumps(building_plan(filters=[])))
        context = {"query": "Znajdź budynki mieszkalne w powiecie zambrowskim", "plan": building_plan()}

        record = evaluate_item(
            item("a bez filtra funkcji", [building_plan(filters=[])], context=context, category="kontynuacja"),
            self.schema,
            model,
        )

        self.assertTrue(record["correct"])
        self.assertEqual(model.calls[0][1]["plan"]["target"], "Building")

    def test_results_are_compared_when_executor_is_given(self):
        model = FakeModel(json.dumps(building_plan(filters=[])))
        rows = {True: [{"id": "a"}, {"id": "b"}], False: [{"id": "a"}]}

        def execute(plan, schema):
            return rows[bool(plan.filters)]

        record = evaluate_item(
            item("Znajdź budynki mieszkalne w powiecie zambrowskim", [building_plan()]),
            self.schema,
            model,
            execute=execute,
        )

        self.assertFalse(record["correct"])
        self.assertFalse(record["result_correct"])


class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = load_schema()

    def test_without_reconcile_the_invented_area_stays(self):
        model = FakeModel(json.dumps(building_plan(area={"name": "Mazowieckie", "level": "wojewodztwo"})))
        record = evaluate_item(
            item("Znajdź budynki mieszkalne", [building_plan(area=None)]),
            self.schema,
            model,
            reconcile=False,
        )

        self.assertTrue(record["valid"])
        self.assertFalse(record["correct"])
        self.assertEqual(json.loads(record["plan"])["area"]["name"], "Mazowieckie")

    def test_legacy_answer_is_scored_as_a_plan(self):
        answer = json.dumps({
            "object": "Building",
            "relation": "within",
            "area_name": "Zambrowski",
            "area_level": "powiat",
            "building_function": "budynki mieszkalne",
        })
        record = evaluate_item(
            item("Znajdź budynki mieszkalne w powiecie zambrowskim", [building_plan()]),
            self.schema,
            FakeModel(answer),
            legacy=True,
        )

        self.assertTrue(record["correct"])

    def test_legacy_answer_without_area_is_invalid(self):
        self.assertIsNone(legacy_plan(json.dumps({"building_function": "x"}), self.schema))
        self.assertIsNone(legacy_plan("not json", self.schema))

    def test_consistency_counts_distinct_plans_per_command(self):
        records = [
            {"id": "A", "plan": "p1"}, {"id": "A", "plan": "p1"},
            {"id": "B", "plan": "p1"}, {"id": "B", "plan": "p2"},
        ]
        result = consistency(records)

        self.assertEqual(result["runs_per_item"], 2)
        self.assertEqual(result["identical_share"], 0.5)
        self.assertEqual(result["mean_distinct_plans"], 1.5)
        self.assertIsNone(consistency([{"id": "A", "plan": "p1"}]))


class ResultKeyTests(unittest.TestCase):
    def test_lists_compare_by_id_and_ignore_returned_fields(self):
        self.assertEqual(
            result_key([{"id": "b", "fobud": "x"}, {"id": "a"}], ordered=False),
            result_key([{"id": "a", "lat": 1}, {"id": "b"}], ordered=False),
        )
        self.assertNotEqual(
            result_key([{"id": "a"}, {"id": "b"}], ordered=True),
            result_key([{"id": "b"}, {"id": "a"}], ordered=True),
        )

    def test_statistics_compare_whole_rows(self):
        self.assertEqual(result_key([{"count": 3}], ordered=False), result_key([{"count": 3}], ordered=False))
        self.assertNotEqual(result_key([{"count": 3}], ordered=False), result_key([{"count": 4}], ordered=False))


class MarkdownTests(unittest.TestCase):
    def test_report_lists_overall_and_failed_items(self):
        records = [
            {"id": "B01", "category": "budynki", "query": "q1", "valid": True, "correct": True,
             "result_correct": None, "latency_s": 1.0, "fast_path": False, "components": {"target": True}},
            {"id": "B02", "category": "budynki", "query": "q2", "valid": True, "correct": False,
             "result_correct": None, "latency_s": 2.0, "fast_path": False,
             "components": {"target": True, "filters": False}, "plan": "{}"},
        ]

        text = render_markdown({"model": "llama3.1:8b", "think": None}, records)

        self.assertIn("llama3.1:8b", text)
        self.assertIn("50.0%", text)
        self.assertIn("B02", text)
        self.assertIn("filters", text)
        self.assertNotIn("| B01 |", text)


if __name__ == "__main__":
    unittest.main()
