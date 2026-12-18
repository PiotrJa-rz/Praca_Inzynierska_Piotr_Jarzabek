import unittest

from evaluation import performance, spatial_accuracy


class SpatialAccuracyTests(unittest.TestCase):
    def test_pairs_use_pl1992_distances(self):
        # Droga wzdłuż południka, budynek ok. 0,001° (ok. 68 m) na wschód.
        rows = [{
            "road_geometry": "LINESTRING (21.0 52.0, 21.0 52.01)",
            "building": "b1",
            "building_geometry": "POLYGON ((21.0009 52.005, 21.0011 52.005, 21.0011 52.0052, 21.0009 52.0052, 21.0009 52.005))",
            "system_m": 68.0,
        }]
        pair = spatial_accuracy.measure_pairs(rows)[0]
        self.assertAlmostEqual(pair["centroid_m"], 68.6, delta=1.0)
        self.assertLess(pair["outline_m"], pair["centroid_m"])

    def test_classification_counts_missed_and_extra(self):
        pairs = [
            {"system_m": 40, "outline_m": 30},
            {"system_m": 60, "outline_m": 45},   # pominięty przez system
            {"system_m": 49, "outline_m": 55},   # nadmiarowy
            {"system_m": 90, "outline_m": 80},
        ]
        result = spatial_accuracy.classification(pairs, "outline_m", 50)
        self.assertEqual((result["exact_inside"], result["system_inside"]), (2, 2))
        self.assertEqual((result["missed"], result["extra"]), (1, 1))
        self.assertAlmostEqual(result["agreement"], 1 / 3)

    def test_sample_is_stratified_and_repeatable(self):
        rows = [{"id": f"r{i}", "road_class": "a" if i < 10 else "b"} for i in range(13)]
        first = spatial_accuracy.sample_roads(rows, 2, seed=1)
        self.assertEqual(first, spatial_accuracy.sample_roads(rows, 2, seed=1))
        self.assertEqual(sorted(r["road_class"] for r in first), ["a", "a", "b", "b"])


class PerformanceTests(unittest.TestCase):
    def test_describe(self):
        stats = performance.describe([3.0, 1.0, 2.0])
        self.assertEqual((stats["n"], stats["median_s"], stats["max_s"]), (3, 2.0, 3.0))
        self.assertIsNone(performance.describe([]))

    def test_nested_neo4j_call_counts_to_cadastre(self):
        timer = performance.StageTimer()
        neo4j = timer.wrap("neo4j", lambda: None)
        cadastre = timer.wrap("cadastre", lambda: neo4j())
        cadastre()
        neo4j()
        self.assertIn("cadastre", timer.stages)
        self.assertIn("neo4j", timer.stages)
        self.assertLess(timer.stages["neo4j"], timer.stages["cadastre"] + 1)

    def test_patched_stages_restores_functions(self):
        original = performance.app_module.run_query
        with performance.patched_stages(performance.StageTimer()):
            self.assertIsNot(performance.app_module.run_query, original)
        self.assertIs(performance.app_module.run_query, original)


if __name__ == "__main__":
    unittest.main()
