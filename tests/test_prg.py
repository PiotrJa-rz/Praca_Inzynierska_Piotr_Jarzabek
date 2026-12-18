import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests.support import load_attribute


def street_feature(local_id, teryt, name="Ostrowska", locality="Zambrów"):
    return {
        "type": "Feature",
        "geometry": {
            "type": "MultiLineString",
            "coordinates": [[[22.24, 52.98], [22.2415, 52.98]]],
        },
        "properties": {
            "idLokalny": local_id,
            "nazwaUlicy": name,
            "rodzaj": "ulica",
            "nazwaMiejscowosci": locality,
            "idSIMCNazwyMiejscowosci": "0395231",
            "idULICNazwyUlicy": "15472",
            "terytGminy": teryt,
        },
    }


def address_feature(
    local_id,
    teryt,
    lon=22.24,
    lat=52.98,
    street="Ostrowska",
    number="33",
    locality="Zambrów",
):
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "idLokalny": local_id,
            "nazwaUlicy": street,
            "numerPorzadkowy": number,
            "nazwaMiejscowosci": locality,
            "kodPocztowy": "18-300",
            "idSIMCNazwyMiejscowosci": "0395231",
            "idULICNazwyUlicy": "15472",
            "terytGminy": teryt,
        },
    }


class FakeFetch:
    """Serves OGC API pages keyed by URL and records requested URLs."""

    def __init__(self, pages):
        self.pages = pages
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        return self.pages[url]


class FeatureIterationTests(unittest.TestCase):
    def test_follows_next_links_and_passes_bbox(self):
        iter_features = load_attribute("data_import.prg", "iter_features")
        first = "https://example.test/collections/Ulica/items?f=json&limit=100&bbox=1.0,2.0,3.0,4.0"
        second = "https://example.test/collections/Ulica/items?offset=100"
        fetch = FakeFetch(
            {
                first: {
                    "features": [{"id": 1}],
                    "links": [{"rel": "next", "href": second}],
                },
                second: {"features": [{"id": 2}], "links": []},
            }
        )

        features = list(
            iter_features(
                "https://example.test",
                "Ulica",
                bbox=(1.0, 2.0, 3.0, 4.0),
                fetch=fetch,
            )
        )

        self.assertEqual(features, [{"id": 1}, {"id": 2}])
        self.assertEqual(fetch.urls, [first, second])


class AreaBoundingBoxTests(unittest.TestCase):
    def test_generates_county_bounding_boxes_from_boundaries(self):
        generate_area_bboxes = load_attribute(
            "data_import.prg", "generate_area_bboxes"
        )
        page = "https://prg.test/collections/GranicaPowiatu/items?f=json&limit=100"
        fetch = FakeFetch(
            {
                page: {
                    "features": [
                        {
                            "geometry": {
                                "type": "MultiPolygon",
                                "coordinates": [
                                    [[[22.0, 52.8], [22.6, 52.8], [22.6, 53.2], [22.0, 52.8]]]
                                ],
                            },
                            "properties": {"kod": "2014"},
                        }
                    ],
                    "links": [],
                }
            }
        )

        with TemporaryDirectory() as directory:
            output = Path(directory) / "area_bboxes.json"
            summary = generate_area_bboxes(
                output,
                base_url="https://prg.test",
                fetch=fetch,
            )
            payload = json.loads(output.read_text(encoding="utf-8"))

        self.assertEqual(summary["areas"], 1)
        self.assertEqual(payload["2014"], [22.0, 52.8, 22.6, 53.2])


class RecordTests(unittest.TestCase):
    def test_street_records_keep_county_streets_with_vertices(self):
        build_street_records = load_attribute(
            "data_import.prg", "build_street_records"
        )

        records = build_street_records(
            [
                street_feature("ID-a", "2014011"),
                street_feature("ID-b", "2013052", name="Południowa"),
            ],
            "2014",
        )

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.id, "street:2014:ID-a")
        self.assertEqual(record.area_code, "2014")
        self.assertEqual(record.properties["name"], "Ostrowska")
        self.assertEqual(record.properties["locality"], "Zambrów")
        self.assertEqual(record.properties["street_type"], "ulica")
        self.assertEqual(record.properties["gmina_teryt"], "2014011")
        self.assertTrue(record.geometry.startswith("MULTILINESTRING"))
        self.assertGreaterEqual(len(record.vertices), 6)
        self.assertLessEqual(record.bbox_min_lon, 22.24)
        self.assertGreaterEqual(record.bbox_max_lon, 22.2415)

    def test_address_records_build_labels_and_filter_county(self):
        build_address_records = load_attribute(
            "data_import.prg", "build_address_records"
        )

        records = build_address_records(
            [
                address_feature("ID-1", "2014011"),
                address_feature(
                    "ID-2",
                    "2014052",
                    street=None,
                    number="54",
                    locality="Wola Zambrowska",
                ),
                address_feature("ID-3", "2013102"),
            ],
            "2014",
        )

        self.assertEqual([record.id for record in records], [
            "address:2014:ID-1",
            "address:2014:ID-2",
        ])
        first, second = records
        self.assertEqual(first.properties["street"], "Ostrowska")
        self.assertEqual(first.properties["number"], "33")
        self.assertEqual(first.properties["postal_code"], "18-300")
        self.assertEqual(first.properties["label"], "Ostrowska 33, Zambrów")
        self.assertEqual(second.properties["label"], "Wola Zambrowska 54")
        self.assertIsNone(second.properties["street"])
        self.assertEqual(first.geometry, "POINT (22.24 52.98)")
        self.assertEqual((first.lat, first.lon), (52.98, 22.24))


class BuildingMatchTests(unittest.TestCase):
    def test_matches_address_inside_building_or_within_ten_metres(self):
        match_addresses_to_buildings = load_attribute(
            "data_import.prg", "match_addresses_to_buildings"
        )
        build_address_records = load_attribute(
            "data_import.prg", "build_address_records"
        )
        # Budynek ~14 x 11 m wokół punktu (22.24, 52.98).
        building = (
            "building:2014:a",
            "POLYGON ((22.2399 52.97995, 22.2401 52.97995, "
            "22.2401 52.98005, 22.2399 52.98005, 22.2399 52.97995))",
        )
        addresses = build_address_records(
            [
                address_feature("inside", "2014011"),
                # ~7 m na wschód od krawędzi budynku.
                address_feature("near", "2014011", lon=22.2402, number="35"),
                # ~140 m od budynku.
                address_feature("far", "2014011", lon=22.242, number="99"),
            ],
            "2014",
        )

        matches = match_addresses_to_buildings(addresses, [building])

        self.assertEqual(
            matches,
            {
                "address:2014:inside": "building:2014:a",
                "address:2014:near": "building:2014:a",
            },
        )


class FakeResult(list):
    pass


class FakeTransaction:
    def __init__(self, driver):
        self.driver = driver

    def run(self, query, **parameters):
        self.driver.calls.append((query, parameters))
        if "RETURN b.id AS id" in query:
            return FakeResult(self.driver.buildings)
        return FakeResult()


class FakeSession:
    def __init__(self, driver):
        self.driver = driver

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute_write(self, callback, *args):
        return callback(FakeTransaction(self.driver), *args)

    def execute_read(self, callback, *args):
        return callback(FakeTransaction(self.driver), *args)


class FakeDriver:
    def __init__(self, buildings=()):
        self.calls = []
        self.buildings = list(buildings)
        self.closed = False

    def session(self):
        return FakeSession(self)

    def close(self):
        self.closed = True


class ImportAddressesTests(unittest.TestCase):
    def pages(self):
        base = "https://prg.test/collections"
        bbox = "bbox=22.0,52.8,22.6,53.2"
        return {
            f"{base}/Ulica/items?f=json&limit=100&{bbox}": {
                "features": [
                    street_feature("ID-a", "2014011"),
                    street_feature("ID-x", "2013052"),
                ],
                "links": [],
            },
            f"{base}/PunktAdresowy/items?f=json&limit=100&{bbox}": {
                "features": [
                    address_feature("ID-1", "2014011"),
                    address_feature("ID-2", "2013102"),
                ],
                "links": [],
            },
        }

    def run_import(self, driver, bboxes, **kwargs):
        import_addresses = load_attribute("data_import.prg", "import_addresses")
        with TemporaryDirectory() as directory:
            bboxes_path = Path(directory) / "area_bboxes.json"
            bboxes_path.write_text(json.dumps(bboxes), encoding="utf-8")
            return import_addresses(
                area_code="2014",
                areas_path=Path("data/areas.json"),
                bboxes_path=bboxes_path,
                base_url="https://prg.test",
                fetch=FakeFetch(self.pages()),
                driver_factory=lambda *_args, **_kwargs: driver,
                **kwargs,
            )

    def test_imports_county_streets_addresses_and_links_buildings(self):
        driver = FakeDriver(
            buildings=[
                {
                    "id": "building:2014:a",
                    "geometry": (
                        "POLYGON ((22.2399 52.97995, 22.2401 52.97995, "
                        "22.2401 52.98005, 22.2399 52.98005, 22.2399 52.97995))"
                    ),
                }
            ]
        )

        summary = self.run_import(driver, {"2014": [22.0, 52.8, 22.6, 53.2]})

        self.assertEqual(summary.streets, 1)
        self.assertEqual(summary.addresses, 1)
        self.assertEqual(summary.linked_buildings, 1)
        queries = [query for query, _ in driver.calls]
        self.assertTrue(any("CREATE INDEX" in query for query in queries))
        self.assertTrue(any("MERGE (s:Street" in query for query in queries))
        self.assertTrue(any("MERGE (a:Address" in query for query in queries))
        link_rows = next(
            parameters["rows"]
            for query, parameters in driver.calls
            if "HAS_ADDRESS" in query
        )
        self.assertEqual(
            link_rows,
            [
                {
                    "building_id": "building:2014:a",
                    "address_ids": ["address:2014:ID-1"],
                    "address": "Ostrowska 33, Zambrów",
                }
            ],
        )
        self.assertTrue(driver.closed)

    def test_building_linking_can_be_disabled(self):
        driver = FakeDriver()

        summary = self.run_import(
            driver,
            {"2014": [22.0, 52.8, 22.6, 53.2]},
            link_buildings=False,
        )

        self.assertEqual(summary.linked_buildings, 0)
        self.assertFalse(
            any("HAS_ADDRESS" in query for query, _ in driver.calls)
        )

    def test_missing_bbox_is_reported_before_connecting(self):
        DataImportError = load_attribute("data_import.errors", "DataImportError")
        driver = FakeDriver()

        with self.assertRaisesRegex(DataImportError, "generate-area-bboxes"):
            self.run_import(driver, {})

        self.assertEqual(driver.calls, [])


if __name__ == "__main__":
    unittest.main()
