import json
import unittest

from backend.cadastre import parse_cadastre_plan
from backend.dynamic_query import parse_dynamic_plan
from backend.schema import GraphSchema, NodeSchema, RelationshipSchema
from evaluation.scoring import compare_plans, score_item, summarize, texts_match


def schema_fixture():
    return GraphSchema(
        nodes=(
            NodeSchema("Area", {"level": ("STRING",), "name": ("STRING",)}),
            NodeSchema(
                "Building",
                {
                    "fobud": ("STRING",),
                    "floors": ("INTEGER",),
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
        relationships=(RelationshipSchema("WITHIN", ("Building", "Road"), ("Area",)),),
    )


def dynamic(**overrides):
    data = {
        "target": "Building",
        "area": {"name": "Zambrowski", "level": "powiat"},
        "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkalne"}],
        "return_fields": ["id"],
        "limit": 1000,
    }
    data.update(overrides)
    return parse_dynamic_plan(json.dumps(data), schema_fixture())


def near_road(distance=100, number="63"):
    return {
        "target": "Road",
        "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": number}],
        "distance_m": distance,
    }


class TextMatchTests(unittest.TestCase):
    def test_stems_and_diacritics_match(self):
        self.assertTrue(texts_match("mieszkal", "mieszkaln"))
        self.assertTrue(texts_match("Zambrów", "zambrow"))
        self.assertTrue(texts_match("Kołobrzesk", "Kołobrzeska"))
        self.assertFalse(texts_match("mieszkal", "przemysł"))

    def test_codes_must_match_exactly(self):
        self.assertTrue(texts_match("S8", "s8"))
        self.assertFalse(texts_match("63", "631"))
        self.assertFalse(texts_match("22", "2"))

    def test_model_may_be_more_specific_but_not_more_general(self):
        self.assertTrue(texts_match("widokow", "wieża widokowa"))
        self.assertTrue(texts_match("mieszkal", "budynki mieszkalne"))
        self.assertFalse(texts_match("wieża widokowa", "wieża"))
        self.assertFalse(texts_match("mieszkal", "niemieszkalne"))


class DynamicComparisonTests(unittest.TestCase):
    def test_identical_plans_are_correct(self):
        result = compare_plans(dynamic(), dynamic(filters=[
            {"property": "fobud", "operator": "equals", "value": "mieszkal"}
        ]))

        self.assertTrue(result["correct"])
        self.assertTrue(all(value is not False for value in result["components"].values()))

    def test_extra_or_missing_conditions_are_errors(self):
        extra = compare_plans(
            dynamic(),
            dynamic(filters=[
                {"property": "fobud", "operator": "contains", "value": "mieszkal"},
                {"property": "floors", "operator": "gt", "value": 2},
            ]),
        )
        missing_area = compare_plans(dynamic(), dynamic(area=None))

        self.assertFalse(extra["correct"])
        self.assertFalse(extra["components"]["filters"])
        self.assertTrue(extra["components"]["area"])
        self.assertFalse(missing_area["components"]["area"])

    def test_distance_and_reference_are_compared(self):
        expected = dynamic(near=near_road(100))

        self.assertTrue(compare_plans(expected, dynamic(near=near_road(100)))["correct"])
        self.assertFalse(compare_plans(expected, dynamic(near=near_road(200)))["components"]["near"])
        self.assertFalse(compare_plans(expected, dynamic(near=near_road(100, "S8")))["correct"])
        self.assertTrue(
            compare_plans(expected, dynamic(near=near_road(30)), accept_distances=[30, 100])["correct"]
        )

    def test_wrong_target_or_kind_fails(self):
        cadastre = parse_cadastre_plan(json.dumps({"target": "Parcel", "parcel": {"id": "201401_1.0001.618"}}))

        self.assertFalse(compare_plans(dynamic(), cadastre)["correct"])
        self.assertFalse(compare_plans(dynamic(), None)["correct"])


class CadastreComparisonTests(unittest.TestCase):
    def parcel(self, **data):
        return parse_cadastre_plan(json.dumps({"target": "Parcel", **data}))

    def test_address_parcels_compare_fuzzily_but_numbers_exactly(self):
        expected = self.parcel(address={"locality": "Zambrów", "street": "Ostrowska", "number": "22"})

        self.assertTrue(
            compare_plans(expected, self.parcel(address={"locality": "Zambrów", "street": "Ostrowskiej", "number": "22"}))["correct"]
        )
        self.assertFalse(
            compare_plans(expected, self.parcel(address={"locality": "Zambrów", "street": "Ostrowska", "number": "2"}))["correct"]
        )

    def test_region_and_locality_are_interchangeable_and_contents_matter(self):
        expected = self.parcel(parcel={"number": "618", "region": "Zambrów"}, contents=True)

        self.assertTrue(compare_plans(expected, self.parcel(parcel={"number": "618", "locality": "Zambrów"}, contents=True))["correct"])
        self.assertFalse(compare_plans(expected, self.parcel(parcel={"number": "618", "region": "Zambrów"}))["correct"])


class ItemScoringTests(unittest.TestCase):
    def test_best_matching_alternative_wins(self):
        statistic = dynamic(aggregate={"function": "max", "property": "floors"}, filters=[])
        sorting = dynamic(filters=[], order_by={"property": "floors", "direction": "desc"}, limit=1)

        score = score_item([statistic, sorting], sorting)

        self.assertTrue(score["correct"])
        self.assertEqual(score["matched_alternative"], 1)


class SummaryTests(unittest.TestCase):
    def test_accuracy_per_category_and_latency(self):
        records = [
            {"category": "budynki", "valid": True, "correct": True, "result_correct": True, "latency_s": 1.0, "fast_path": False},
            {"category": "budynki", "valid": True, "correct": False, "result_correct": True, "latency_s": 3.0, "fast_path": False},
            {"category": "drogi", "valid": False, "correct": False, "result_correct": None, "latency_s": 2.0, "fast_path": False},
            {"category": "działki", "valid": True, "correct": True, "result_correct": None, "latency_s": 0.0, "fast_path": True},
        ]

        summary = summarize(records)

        self.assertEqual(summary["items"], 4)
        self.assertAlmostEqual(summary["plan_accuracy"], 0.5)
        self.assertAlmostEqual(summary["valid_rate"], 0.75)
        self.assertAlmostEqual(summary["result_accuracy"], 1.0)
        self.assertEqual(summary["categories"]["budynki"]["plan_accuracy"], 0.5)
        self.assertAlmostEqual(summary["latency"]["mean_s"], 2.0)
        self.assertEqual(summary["latency"]["model_calls"], 3)


if __name__ == "__main__":
    unittest.main()
