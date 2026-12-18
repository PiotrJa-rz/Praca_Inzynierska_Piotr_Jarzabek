import unittest

from tests.support import load_attribute


class FakeTransaction:
    def __init__(self):
        self.calls = []

    def run(self, query, **parameters):
        self.calls.append((query, parameters))


class FakeSession:
    def __init__(self, transaction):
        self.transaction = transaction

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute_write(self, callback, *args):
        return callback(self.transaction, *args)


class FakeDriver:
    def __init__(self):
        self.transaction = FakeTransaction()

    def session(self):
        return FakeSession(self.transaction)


class WriterTests(unittest.TestCase):
    def test_building_query_is_parameterized_and_batched(self):
        Neo4jWriter = load_attribute("data_import.neo4j_writer", "Neo4jWriter")
        driver = FakeDriver()
        writer = Neo4jWriter(driver, batch_size=1)

        writer.write_buildings(
            [
                {
                    "id": "building:1412:a",
                    "area_code": "1412",
                    "fobud": "budynki mieszkalne",
                },
                {
                    "id": "building:1412:b",
                    "area_code": "1412",
                    "fobud": "budynki biurowe",
                },
            ]
        )

        self.assertEqual(len(driver.transaction.calls), 2)
        query, parameters = driver.transaction.calls[0]
        self.assertIn("MERGE (b:Building", query)
        self.assertIn("$rows", query)
        self.assertNotIn("budynki mieszkalne", query)
        self.assertEqual(parameters["rows"][0]["id"], "building:1412:a")

    def test_road_query_is_parameterized_and_batched(self):
        Neo4jWriter = load_attribute("data_import.neo4j_writer", "Neo4jWriter")
        driver = FakeDriver()
        writer = Neo4jWriter(driver, batch_size=1)

        writer.write_roads(
            [
                {
                    "id": "road:2014:a",
                    "area_code": "2014",
                    "source_class": "OT_SKDR_L",
                    "properties": {
                        "nazwaDrogi": "Droga testowa",
                        "klasaDrogi": "G",
                    },
                    "geometry": "LINESTRING (21 52, 21.1 52.1)",
                    "lat": 52.05,
                    "lon": 21.05,
                },
                {
                    "id": "road:2014:b",
                    "area_code": "2014",
                    "source_class": "OT_SKDR_L",
                    "properties": {"nazwaDrogi": None},
                    "geometry": "MULTILINESTRING ((21 52,21.1 52.1))",
                    "lat": 52.05,
                    "lon": 21.05,
                },
            ]
        )

        self.assertEqual(len(driver.transaction.calls), 2)
        query, parameters = driver.transaction.calls[0]
        self.assertIn("MERGE (r:Road {id: row.id})", query)
        self.assertIn("SET r += row.properties", query)
        self.assertIn("r.source_class = row.source_class", query)
        self.assertIn("r.geometry = row.geometry", query)
        self.assertIn(
            "point({latitude: row.lat, longitude: row.lon})",
            query,
        )
        self.assertIn(
            'MATCH (p:Area {code: row.area_code, level: "powiat"})',
            query,
        )
        self.assertIn("MERGE (r)-[:WITHIN]->(p)", query)
        self.assertNotIn("Droga testowa", query)
        self.assertEqual(
            parameters["rows"][0]["properties"]["nazwaDrogi"],
            "Droga testowa",
        )


    def test_ensure_indexes_creates_id_lookups_and_waits_for_them(self):
        Neo4jWriter = load_attribute("data_import.neo4j_writer", "Neo4jWriter")
        driver = FakeDriver()
        writer = Neo4jWriter(driver)

        writer.ensure_indexes()

        queries = [query for query, _ in driver.transaction.calls]
        for label, properties in (
            ("Building", "(n.id)"),
            ("PointObject", "(n.id)"),
            ("Road", "(n.id)"),
            ("Area", "(n.code, n.level)"),
        ):
            self.assertTrue(
                any(
                    "CREATE INDEX" in query
                    and "IF NOT EXISTS" in query
                    and f"FOR (n:{label}) ON {properties}" in query
                    for query in queries
                ),
                f"brak indeksu dla {label}",
            )
        self.assertIn("db.awaitIndexes", queries[-1])
        self.assertTrue(
            all("INDEX" in query for query in queries[:-1])
        )


    def test_road_query_stores_vertices_and_bounding_box_as_points(self):
        ROAD_QUERY = load_attribute("data_import.neo4j_writer", "ROAD_QUERY")

        self.assertIn(
            "r.vertices = [vertex IN row.vertices | "
            "point({latitude: vertex[0], longitude: vertex[1]})]",
            ROAD_QUERY,
        )
        self.assertIn(
            "r.bbox_min = point({latitude: row.bbox_min_lat, "
            "longitude: row.bbox_min_lon})",
            ROAD_QUERY,
        )
        self.assertIn(
            "r.bbox_max = point({latitude: row.bbox_max_lat, "
            "longitude: row.bbox_max_lon})",
            ROAD_QUERY,
        )

    def test_ensure_indexes_creates_point_indexes_for_locations(self):
        Neo4jWriter = load_attribute("data_import.neo4j_writer", "Neo4jWriter")
        driver = FakeDriver()

        Neo4jWriter(driver).ensure_indexes()

        queries = [query for query, _ in driver.transaction.calls]
        for label in ("Building", "PointObject", "Road"):
            self.assertTrue(
                any(
                    "CREATE POINT INDEX" in query
                    and "IF NOT EXISTS" in query
                    and f"FOR (n:{label}) ON (n.location)" in query
                    for query in queries
                ),
                f"brak indeksu punktowego dla {label}",
            )


if __name__ == "__main__":
    unittest.main()
