from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests.support import load_attribute


class DiscoveryTests(unittest.TestCase):
    def test_discovers_supported_classes_recursively_and_sorts_them(self):
        DatasetKind = load_attribute("data_import.discovery", "DatasetKind")
        discover_sources = load_attribute(
            "data_import.discovery", "discover_sources"
        )
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "1414_SHP").mkdir()
            (root / "1414_SHP" / "PL__OT_BUWT_P.SHP").touch()
            (root / "1414_SHP" / "PL__OT_BUBD_A.shp").touch()
            (root / "ignore.txt").touch()

            sources = discover_sources(root)

        self.assertEqual(
            [source.kind for source in sources],
            [DatasetKind.BUILDING, DatasetKind.POINT],
        )
        self.assertEqual(sources[0].path.suffix.lower(), ".shp")

    def test_returns_empty_list_for_a_valid_directory_without_layers(self):
        discover_sources = load_attribute(
            "data_import.discovery", "discover_sources"
        )
        with TemporaryDirectory() as directory:
            self.assertEqual(discover_sources(Path(directory)), [])

    def test_discovers_road_class_as_line_dataset(self):
        DatasetKind = load_attribute("data_import.discovery", "DatasetKind")
        discover_sources = load_attribute(
            "data_import.discovery", "discover_sources"
        )
        with TemporaryDirectory() as directory:
            root = Path(directory)
            road_path = root / "2014_OT_SKDR_L.parquet"
            road_path.touch()

            [source] = discover_sources(root)

        self.assertEqual(source.kind, DatasetKind.LINE)
        self.assertEqual(source.object_class, "OT_SKDR_L")


if __name__ == "__main__":
    unittest.main()
