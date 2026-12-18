import unittest

from backend.parcel_contents import (
    BUILDINGS_ON_PARCEL_QUERY,
    NEARBY_BUILDINGS_QUERY,
    POINTS_ON_PARCEL_QUERY,
    find_objects_on_parcel,
)


PARCEL = (
    "POLYGON((22.2360 52.9820,22.2370 52.9820,22.2370 52.9826,"
    "22.2360 52.9826,22.2360 52.9820))"
)


def box(min_lon, min_lat, max_lon, max_lat):
    return (
        f"POLYGON(({min_lon} {min_lat},{max_lon} {min_lat},{max_lon} {max_lat},"
        f"{min_lon} {max_lat},{min_lon} {min_lat}))"
    )


BUILDINGS = [
    {"id": "inside", "fobud": "budynki mieszkalne", "geometry": box(22.2362, 52.9821, 22.2364, 52.9822)},
    {"id": "half", "fobud": "budynki gospodarcze", "geometry": box(22.2368, 52.9821, 22.2372, 52.9822)},
    {"id": "sliver", "fobud": "budynki mieszkalne", "geometry": box(22.23695, 52.9821, 22.2375, 52.9822)},
    {"id": "no-geometry", "fobud": "budynki mieszkalne", "geometry": None},
]
POINTS = [
    {"id": "chimney-in", "RODZAJ": "komin", "lat": 52.9823, "lon": 22.2365},
    {"id": "mast-out", "RODZAJ": "maszt", "lat": 52.9830, "lon": 22.2365},
]


class FakeRun:
    def __init__(self, buildings=(), points=(), nearby=()):
        self.responses = {
            BUILDINGS_ON_PARCEL_QUERY: list(buildings),
            POINTS_ON_PARCEL_QUERY: list(points),
            NEARBY_BUILDINGS_QUERY: list(nearby),
        }
        self.calls = []

    def __call__(self, query, parameters):
        self.calls.append((query, parameters))
        return self.responses[query]


class ParcelContentsTests(unittest.TestCase):
    def test_keeps_buildings_mostly_on_the_parcel_and_points_inside(self):
        run = FakeRun(BUILDINGS, POINTS)

        contents = find_objects_on_parcel(PARCEL, run)

        self.assertEqual([b["id"] for b in contents.buildings], ["inside", "half"])
        self.assertEqual(contents.buildings[0]["overlap"], 1.0)
        self.assertAlmostEqual(contents.buildings[1]["overlap"], 0.5, places=1)
        self.assertTrue(all(b["kind"] == "building" for b in contents.buildings))
        self.assertEqual([p["id"] for p in contents.points], ["chimney-in"])
        self.assertEqual(contents.points[0]["kind"], "point_object")
        self.assertTrue(contents.has_data)
        self.assertNotIn(NEARBY_BUILDINGS_QUERY, [query for query, _ in run.calls])

    def test_candidate_search_uses_parcel_bounding_box_with_margin(self):
        run = FakeRun(BUILDINGS, POINTS)

        contents = find_objects_on_parcel(PARCEL, run)

        building_parameters = run.calls[0][1]
        self.assertLess(building_parameters["min_lon"], 22.2360)
        self.assertGreater(building_parameters["max_lat"], 52.9826)
        self.assertAlmostEqual(
            52.9826 - building_parameters["max_lat"], -50 / 111_320, places=6
        )
        self.assertIn("point.withinBBox", BUILDINGS_ON_PARCEL_QUERY)
        self.assertIn(BUILDINGS_ON_PARCEL_QUERY, contents.cypher)
        self.assertIn(POINTS_ON_PARCEL_QUERY, contents.cypher)
        self.assertEqual(contents.parameters["min_lon"], building_parameters["min_lon"])

    def test_empty_parcel_in_imported_area_has_data(self):
        run = FakeRun(nearby=[{"found": 1}])

        contents = find_objects_on_parcel(PARCEL, run)

        self.assertEqual((contents.buildings, contents.points), ([], []))
        self.assertTrue(contents.has_data)

    def test_parcel_outside_imported_area_has_no_data(self):
        run = FakeRun()

        contents = find_objects_on_parcel(PARCEL, run)

        self.assertFalse(contents.has_data)
        nearby_parameters = next(p for q, p in run.calls if q == NEARBY_BUILDINGS_QUERY)
        self.assertAlmostEqual(
            nearby_parameters["max_lat"] - 52.9826, 500 / 111_320, places=6
        )

    def test_queries_are_read_only(self):
        for query in (BUILDINGS_ON_PARCEL_QUERY, POINTS_ON_PARCEL_QUERY, NEARBY_BUILDINGS_QUERY):
            for keyword in ("CREATE", "MERGE", "DELETE", "SET ", "REMOVE"):
                self.assertNotIn(keyword, query.upper())


if __name__ == "__main__":
    unittest.main()
