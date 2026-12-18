from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest

import main

from tests.support import load_attribute


class PipelineCliTests(unittest.TestCase):
    def test_data_import_package_exports_public_api(self):
        import importlib

        package = importlib.import_module("data_import")

        for name in (
            "AreaGenerationSummary",
            "DownloadSummary",
            "download_national_datasets",
            "generate_areas_from_terc",
            "parse_terc",
            "DatasetSource",
            "discover_sources",
            "Area",
            "AreaRegistry",
            "ImportSummary",
            "import_directory",
        ):
            with self.subTest(name=name):
                self.assertTrue(hasattr(package, name))

    def test_import_directory_rejects_a_directory_without_supported_sources(self):
        import_directory = load_attribute(
            "data_import.pipeline", "import_directory"
        )
        DataImportError = load_attribute(
            "data_import.pipeline", "DataImportError"
        )

        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            with self.assertRaises(DataImportError):
                import_directory(
                    data_dir=Path(directory),
                    areas_path=Path("data/areas.json"),
                )

    def test_validation_error_names_the_source_file(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        import geopandas as gpd
        from shapely.geometry import LineString, Point

        import_directory = load_attribute(
            "data_import.pipeline", "import_directory"
        )
        DataImportError = load_attribute(
            "data_import.pipeline", "DataImportError"
        )
        frame = gpd.GeoDataFrame(
            {"LOKALNYID": ["x"]},
            geometry=[Point(20.7, 52.4)],
            crs="EPSG:4326",
        )

        with TemporaryDirectory() as directory:
            source = Path(directory) / "1414__OT_BUBD_A.shp"
            source.touch()
            with patch(
                "data_import.pipeline._read_source", return_value=frame
            ):
                with self.assertRaisesRegex(
                    DataImportError, "1414__OT_BUBD_A.shp"
                ):
                    import_directory(
                        data_dir=Path(directory),
                        areas_path=Path("data/areas.json"),
                    )

    def test_unknown_parquet_county_is_rejected_before_driver_creation(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        import geopandas as gpd
        from shapely.geometry import Point

        import_directory = load_attribute(
            "data_import.pipeline", "import_directory"
        )
        ImportSummary = load_attribute(
            "data_import.pipeline", "ImportSummary"
        )
        DataImportError = load_attribute(
            "data_import.pipeline", "DataImportError"
        )
        frame = gpd.GeoDataFrame(
            {"TERYT": ["9999"], "LOKALNYID": ["x"]},
            geometry=[Point(20.7, 52.4)],
            crs="EPSG:4326",
        )
        driver_calls = []

        def driver_factory(*args, **kwargs):
            driver_calls.append((args, kwargs))
            raise AssertionError("driver nie powinien zostać utworzony")

        with TemporaryDirectory() as directory:
            source = Path(directory) / "OT_BUBD_A.parquet"
            frame.to_parquet(source)
            with patch(
                "data_import.pipeline.gpd.read_parquet",
                side_effect=AssertionError(
                    "pipeline nie powinien ładować całego Parquet"
                ),
            ):
                with self.assertRaisesRegex(DataImportError, "9999"):
                    import_directory(
                        data_dir=Path(directory),
                        areas_path=Path("data/areas.json"),
                        driver_factory=driver_factory,
                        batch_size=1,
                    )

        self.assertEqual(driver_calls, [])

    def test_imports_national_parquet_in_batches_and_returns_counts(self):
        from tempfile import TemporaryDirectory

        import geopandas as gpd
        from shapely.geometry import Point

        import_directory = load_attribute(
            "data_import.pipeline", "import_directory"
        )
        ImportSummary = load_attribute(
            "data_import.pipeline", "ImportSummary"
        )

        class Transaction:
            def __init__(self):
                self.calls = []

            def run(self, query, **parameters):
                self.calls.append((query, parameters))

        class Session:
            def __init__(self, transaction):
                self.transaction = transaction

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def execute_write(self, callback):
                return callback(self.transaction)

        class Driver:
            def __init__(self):
                self.transaction = Transaction()
                self.closed = False

            def session(self):
                return Session(self.transaction)

            def close(self):
                self.closed = True

        frame = gpd.GeoDataFrame(
            {
                "TERYT": ["0401", "0401"],
                "LOKALNYID": ["a", "b"],
                "FOBUD": ["mieszkalny", "biurowy"],
            },
            geometry=[Point(18.0, 52.0), Point(18.1, 52.1)],
            crs="EPSG:4326",
        )
        driver = Driver()

        with TemporaryDirectory() as directory:
            source = Path(directory) / "OT_BUBD_A.parquet"
            frame.to_parquet(source)
            summary = import_directory(
                data_dir=Path(directory),
                areas_path=Path("data/areas.json"),
                driver_factory=lambda *_args, **_kwargs: driver,
                batch_size=1,
            )

        self.assertEqual(summary, ImportSummary(files=1, areas=1, buildings=2, points=0))
        self.assertEqual(summary.roads, 0)
        self.assertTrue(driver.closed)
        queries = [query for query, _ in driver.transaction.calls]
        first_data_write = next(
            position
            for position, query in enumerate(queries)
            if "$rows" in query or "$county_code" in query
        )
        index_queries = queries[:first_data_write]
        self.assertTrue(
            any("FOR (n:Building) ON (n.id)" in query for query in index_queries)
        )
        self.assertIn("db.awaitIndexes", index_queries[-1])
        data_queries = queries[first_data_write:]
        self.assertEqual(len(data_queries), 3)
        self.assertTrue(all("$rows" in query or "$county_code" in query for query in data_queries))

    def test_partial_import_skips_preflight_and_limits_parquet_rows(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        import geopandas as gpd
        from shapely.geometry import Point

        import_directory = load_attribute(
            "data_import.pipeline", "import_directory"
        )
        ImportSummary = load_attribute(
            "data_import.pipeline", "ImportSummary"
        )

        class Transaction:
            def __init__(self):
                self.calls = []

            def run(self, query, **parameters):
                self.calls.append((query, parameters))

        class Session:
            def __init__(self, transaction):
                self.transaction = transaction

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def execute_write(self, callback):
                return callback(self.transaction)

        class Driver:
            def __init__(self):
                self.transaction = Transaction()
                self.closed = False

            def session(self):
                return Session(self.transaction)

            def close(self):
                self.closed = True

        frame = gpd.GeoDataFrame(
            {
                "TERYT": ["0401", "0401"],
                "LOKALNYID": ["a", "b"],
                "FOBUD": ["mieszkalny", "biurowy"],
            },
            geometry=[Point(18.0, 52.0), Point(18.1, 52.1)],
            crs="EPSG:4326",
        )
        driver = Driver()

        with TemporaryDirectory() as directory:
            source = Path(directory) / "OT_BUBD_A.parquet"
            frame.to_parquet(source)
            with patch(
                "data_import.pipeline._preflight_sources",
                side_effect=AssertionError(
                    "tryb częściowy nie powinien wykonywać pełnego preflightu"
                ),
            ):
                summary = import_directory(
                    data_dir=Path(directory),
                    areas_path=Path("data/areas.json"),
                    driver_factory=lambda *_args, **_kwargs: driver,
                    batch_size=1,
                    preflight=False,
                    max_records=1,
                )

        self.assertEqual(summary, ImportSummary(files=1, areas=1, buildings=1, points=0))
        self.assertEqual(summary.roads, 0)
        self.assertTrue(driver.closed)
        data_queries = [
            query
            for query, _ in driver.transaction.calls
            if "$rows" in query or "$county_code" in query
        ]
        self.assertEqual(len(data_queries), 2)

    def test_parquet_frame_iterator_stops_after_max_records(self):
        from unittest.mock import patch

        import geopandas as gpd
        from shapely.geometry import Point

        pipeline = __import__("data_import.pipeline", fromlist=["_iter_source_frames"])
        DatasetKind = load_attribute("data_import.discovery", "DatasetKind")
        DatasetSource = load_attribute("data_import.discovery", "DatasetSource")
        frame = gpd.GeoDataFrame(
            {"TERYT": ["0401", "0401", "0401"]},
            geometry=[Point(18.0, 52.0), Point(18.1, 52.1), Point(18.2, 52.2)],
            crs="EPSG:4326",
        )
        source = DatasetSource(Path("OT_BUBD_A.parquet"), DatasetKind.BUILDING)

        with patch(
            "data_import.pipeline.iter_parquet_frames",
            return_value=[frame.iloc[:2], frame.iloc[2:]],
        ):
            frames = list(
                pipeline._iter_source_frames(
                    source,
                    batch_size=2,
                    max_records=3,
                )
            )

        self.assertEqual([len(current) for current in frames], [2, 1])

    def test_import_command_serializes_summary(self):
        ImportSummary = load_attribute(
            "data_import.pipeline", "ImportSummary"
        )
        output = StringIO()

        def fake_importer(**kwargs):
            self.assertEqual(kwargs["data_dir"], Path("data"))
            self.assertEqual(kwargs["batch_size"], 1000)
            return ImportSummary(files=2, areas=1, buildings=5, points=3)

        with redirect_stdout(output):
            result = main.main(
                ["import", "--data-dir", "data"], importer=fake_importer
            )

        self.assertEqual(result, 0)
        self.assertIn('"buildings": 5', output.getvalue())

    def test_imports_only_requested_county_from_national_road_parquet(self):
        from tempfile import TemporaryDirectory

        import geopandas as gpd
        from shapely.geometry import LineString

        import_directory = load_attribute(
            "data_import.pipeline", "import_directory"
        )

        class Transaction:
            def __init__(self):
                self.calls = []

            def run(self, query, **parameters):
                self.calls.append((query, parameters))

        class Session:
            def __init__(self, transaction):
                self.transaction = transaction

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def execute_write(self, callback):
                return callback(self.transaction)

        class Driver:
            def __init__(self):
                self.transaction = Transaction()
                self.closed = False

            def session(self):
                return Session(self.transaction)

            def close(self):
                self.closed = True

        frame = gpd.GeoDataFrame(
            {
                "TERYT": ["2014", "2001"],
                "LOKALNYID": ["road-2014", "road-other"],
                "nazwaDrogi": ["Droga lokalna", "Inna droga"],
            },
            geometry=[
                LineString([(21.0, 52.0), (21.1, 52.1)]),
                LineString([(22.0, 53.0), (22.1, 53.1)]),
            ],
            crs="EPSG:4326",
        )
        driver = Driver()

        with TemporaryDirectory() as directory:
            source = Path(directory) / "OT_SKDR_L.parquet"
            frame.to_parquet(source)
            summary = import_directory(
                data_dir=Path(directory),
                areas_path=Path("data/areas.json"),
                driver_factory=lambda *_args, **_kwargs: driver,
                batch_size=10,
                area_code="2014",
            )

        road_batches = [
            parameters["rows"]
            for query, parameters in driver.transaction.calls
            if "Road" in query and "$rows" in query
        ]
        self.assertEqual(summary.roads, 1)
        self.assertEqual(
            [row["area_code"] for batch in road_batches for row in batch],
            ["2014"],
        )
        self.assertTrue(driver.closed)

    def test_unknown_area_code_is_rejected_before_driver_creation(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        import geopandas as gpd
        from shapely.geometry import LineString

        import_directory = load_attribute(
            "data_import.pipeline", "import_directory"
        )
        DataImportError = load_attribute(
            "data_import.pipeline", "DataImportError"
        )
        frame = gpd.GeoDataFrame(
            {
                "TERYT": ["2014"],
                "LOKALNYID": ["road-1"],
            },
            geometry=[LineString([(21.0, 52.0), (21.1, 52.1)])],
            crs="EPSG:4326",
        )

        with TemporaryDirectory() as directory:
            source = Path(directory) / "OT_SKDR_L.parquet"
            frame.to_parquet(source)
            with patch(
                "data_import.pipeline.GraphDatabase.driver",
                side_effect=AssertionError(
                    "driver nie powinien zostać utworzony"
                ),
            ):
                with self.assertRaises(DataImportError):
                    import_directory(
                        data_dir=Path(directory),
                        areas_path=Path("data/areas.json"),
                        area_code="9999",
                    )


if __name__ == "__main__":
    unittest.main()
