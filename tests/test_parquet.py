from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import geopandas as gpd
from shapely.geometry import Point

from data_import.parquet import iter_parquet_frames


class ParquetTests(unittest.TestCase):
    def test_iter_parquet_frames_yields_bounded_frames_with_crs(self):
        frame = gpd.GeoDataFrame(
            {"TERYT": ["0401", "0401"], "LOKALNYID": ["a", "b"]},
            geometry=[Point(18.0, 52.0), Point(18.1, 52.1)],
            crs="EPSG:4326",
        )

        with TemporaryDirectory() as directory:
            path = Path(directory) / "OT_BUBD_A.parquet"
            frame.to_parquet(path)
            batches = list(iter_parquet_frames(path, batch_size=1))

        self.assertEqual([len(batch) for batch in batches], [1, 1])
        self.assertEqual(batches[0].crs.to_epsg(), 4326)
        self.assertEqual(batches[1].iloc[0]["LOKALNYID"], "b")
        self.assertEqual(batches[0].geometry.iloc[0].geom_type, "Point")


if __name__ == "__main__":
    unittest.main()
