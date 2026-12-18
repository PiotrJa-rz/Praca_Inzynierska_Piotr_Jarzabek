import math
import unittest

import geopandas as gpd
from shapely.geometry import LineString, MultiLineString, Point, Polygon

from tests.support import load_attribute


class TransformTests(unittest.TestCase):
    def test_normalize_teryt_preserves_leading_zeroes(self):
        normalize_teryt = load_attribute(
            "data_import.transform", "normalize_teryt"
        )
        self.assertEqual(normalize_teryt(401), "0401")
        self.assertEqual(normalize_teryt(" 1412 "), "1412")

    def test_building_record_uses_global_id_and_wgs84_geometry(self):
        build_building_records = load_attribute(
            "data_import.transform", "build_building_records"
        )
        frame = gpd.GeoDataFrame(
            {
                "TERYT": [401],
                "LOKALNYID": ["building-7"],
                "FOBUD": ["budynki mieszkalne"],
                "FSBUD": ["budynek jednorodzinny"],
                "PFBUD": ["mieszkalny"],
                "LICZ_KONDY": [2.0],
            },
            geometry=[
                Polygon(
                    [
                        (500000, 550000),
                        (500010, 550000),
                        (500010, 550010),
                        (500000, 550010),
                    ]
                )
            ],
            crs="EPSG:2180",
        )

        [record] = build_building_records(frame)

        self.assertEqual(record.id, "building:0401:building-7")
        self.assertEqual(record.area_code, "0401")
        self.assertEqual(record.floors, 2)
        self.assertTrue(record.geometry.startswith("POLYGON"))
        self.assertTrue(math.isfinite(record.lat))
        self.assertTrue(math.isfinite(record.lon))
        self.assertLess(abs(record.lat), 90)
        self.assertLess(abs(record.lon), 180)

    def test_building_record_accepts_current_geoportal_field_names(self):
        build_building_records = load_attribute(
            "data_import.transform", "build_building_records"
        )
        frame = gpd.GeoDataFrame(
            {
                "TERYT": ["2001"],
                "LOKALNYID": ["national-building"],
                "FUNKCJAOGOLNABUDYNKU": ["budynki mieszkalne"],
                "PRZEWAZAJACAFUNKCJABUDYNKU": ["budynek jednorodzinny"],
                "FSBUD": ["mieszkalny"],
                "LICZBAKONDYGNACJI": [2],
            },
            geometry=[
                Polygon(
                    [
                        (500000, 550000),
                        (500010, 550000),
                        (500010, 550010),
                        (500000, 550010),
                    ]
                )
            ],
            crs="EPSG:2180",
        )

        [record] = build_building_records(frame)

        self.assertEqual(record.fobud, "budynki mieszkalne")
        self.assertEqual(record.pfbud, "budynek jednorodzinny")
        self.assertEqual(record.floors, 2)

    def test_missing_crs_is_rejected_before_database_write(self):
        build_building_records = load_attribute(
            "data_import.transform", "build_building_records"
        )
        DataValidationError = load_attribute(
            "data_import.transform", "DataValidationError"
        )
        frame = gpd.GeoDataFrame(
            {"TERYT": [1412], "LOKALNYID": ["x"]},
            geometry=[Point(21, 52)],
        )

        with self.assertRaises(DataValidationError):
            build_building_records(frame)

    def test_point_record_keeps_source_class_and_area_code(self):
        build_point_records = load_attribute(
            "data_import.transform", "build_point_records"
        )
        frame = gpd.GeoDataFrame(
            {
                "TERYT": [1414],
                "LOKALNYID": ["point-1"],
                "RODZAJ": ["komin"],
            },
            geometry=[Point(20.7, 52.4)],
            crs="EPSG:4326",
        )

        [record] = build_point_records(frame, "OT_BUWT_P")

        self.assertEqual(record.id, "point:1414:point-1")
        self.assertEqual(record.area_code, "1414")
        self.assertEqual(record.object_class, "OT_BUWT_P")
        self.assertEqual(record.properties["RODZAJ"], "komin")

    def test_point_object_wrapper_uses_explicit_source_class(self):
        ObiektPunktowyBudowlaTechniczna = load_attribute(
            "data_import.point_objects",
            "ObiektPunktowyBudowlaTechniczna",
        )
        frame = gpd.GeoDataFrame(
            {
                "TERYT": [1414],
                "LOKALNYID": ["point-2"],
            },
            geometry=[Point(20.7, 52.4)],
            crs="EPSG:4326",
        )

        [record] = ObiektPunktowyBudowlaTechniczna().records_from_frame(frame)

        self.assertEqual(record.object_class, "OT_BUWT_P")
        self.assertEqual(record.id, "point:1414:point-2")

    def test_road_record_reprojects_line_and_keeps_optional_properties(self):
        build_road_records = load_attribute(
            "data_import.transform", "build_road_records"
        )
        frame = gpd.GeoDataFrame(
            {
                "TERYT": [2014, 2001],
                "LOKALNYID": ["road-1", "road-2"],
                "nazwaDrogi": ["Droga testowa", None],
                "klasaDrogi": ["G", "L"],
            },
            geometry=[
                LineString([(500000, 550000), (500100, 550100)]),
                LineString([(500200, 550200), (500300, 550300)]),
            ],
            crs="EPSG:2180",
        )

        records = build_road_records(frame)

        self.assertEqual(records[0].id, "road:2014:road-1")
        self.assertEqual(records[0].area_code, "2014")
        self.assertEqual(records[0].source_class, "OT_SKDR_L")
        self.assertEqual(records[0].properties["nazwaDrogi"], "Droga testowa")
        self.assertTrue(records[0].geometry.startswith("LINESTRING"))
        self.assertTrue(-90 < records[0].lat < 90)
        self.assertTrue(-180 < records[0].lon < 180)
        self.assertIsNone(records[1].properties["nazwaDrogi"])

    def test_road_record_accepts_multiline_geometry(self):
        build_road_records = load_attribute(
            "data_import.transform", "build_road_records"
        )
        frame = gpd.GeoDataFrame(
            {
                "TERYT": ["2014"],
                "LOKALNYID": ["multi-road"],
            },
            geometry=[
                MultiLineString(
                    [
                        [(500000, 550000), (500100, 550100)],
                        [(500200, 550200), (500300, 550300)],
                    ]
                )
            ],
            crs="EPSG:2180",
        )

        [record] = build_road_records(frame)

        self.assertTrue(record.geometry.startswith("MULTILINESTRING"))

    def test_road_record_rejects_missing_crs_and_non_line_geometry(self):
        build_road_records = load_attribute(
            "data_import.transform", "build_road_records"
        )
        DataValidationError = load_attribute(
            "data_import.transform", "DataValidationError"
        )
        missing_crs = gpd.GeoDataFrame(
            {"TERYT": ["2014"], "LOKALNYID": ["missing-crs"]},
            geometry=[LineString([(20, 52), (21, 53)])],
        )
        point_geometry = gpd.GeoDataFrame(
            {"TERYT": ["2014"], "LOKALNYID": ["point"]},
            geometry=[Point(20, 52)],
            crs="EPSG:4326",
        )

        with self.assertRaises(DataValidationError):
            build_road_records(missing_crs)
        with self.assertRaises(DataValidationError):
            build_road_records(point_geometry)


    def test_road_record_densifies_vertices_and_stores_bounding_box(self):
        build_road_records = load_attribute(
            "data_import.transform", "build_road_records"
        )
        ROAD_VERTEX_SPACING_M = load_attribute(
            "data_import.transform", "ROAD_VERTEX_SPACING_M"
        )
        frame = gpd.GeoDataFrame(
            {"TERYT": ["2014"], "LOKALNYID": ["straight-road"]},
            geometry=[LineString([(600000, 450000), (600100, 450000)])],
            crs="EPSG:2180",
        )

        [record] = build_road_records(frame)

        self.assertEqual(ROAD_VERTEX_SPACING_M, 20)
        self.assertEqual(len(record.vertices), 6)
        latitudes = [lat for lat, _ in record.vertices]
        longitudes = [lon for _, lon in record.vertices]
        self.assertAlmostEqual(record.bbox_min_lat, min(latitudes))
        self.assertAlmostEqual(record.bbox_min_lon, min(longitudes))
        self.assertAlmostEqual(record.bbox_max_lat, max(latitudes))
        self.assertAlmostEqual(record.bbox_max_lon, max(longitudes))
        first_lat, first_lon = record.vertices[0]
        second_lat, second_lon = record.vertices[1]
        metres_per_degree = 111_320 * math.cos(math.radians(first_lat))
        step = math.hypot(
            (second_lat - first_lat) * 111_320,
            (second_lon - first_lon) * metres_per_degree,
        )
        self.assertAlmostEqual(step, 20, delta=0.5)

    def test_multiline_road_vertices_cover_every_part(self):
        build_road_records = load_attribute(
            "data_import.transform", "build_road_records"
        )
        frame = gpd.GeoDataFrame(
            {"TERYT": ["2014"], "LOKALNYID": ["multi-road"]},
            geometry=[
                MultiLineString(
                    [
                        [(600000, 450000), (600040, 450000)],
                        [(600000, 451000), (600040, 451000)],
                    ]
                )
            ],
            crs="EPSG:2180",
        )

        [record] = build_road_records(frame)

        self.assertEqual(len(record.vertices), 6)
        self.assertGreater(record.bbox_max_lat - record.bbox_min_lat, 0.008)


if __name__ == "__main__":
    unittest.main()
