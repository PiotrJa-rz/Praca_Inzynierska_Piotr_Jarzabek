import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from data_import.download import download_national_datasets


class FakeResponse:
    def __init__(self, payload: bytes):
        self.payload = payload
        self.offset = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            size = len(self.payload)
        chunk = self.payload[self.offset : self.offset + size]
        self.offset += len(chunk)
        return chunk


class DownloadTests(unittest.TestCase):
    def test_downloads_both_supported_classes_and_writes_manifest(self):
        responses = {
            "OT_BUBD_A": b"buildings",
            "OT_BUWT_P": b"points",
        }

        def opener(request):
            object_class = Path(request.full_url).stem
            return FakeResponse(responses[object_class])

        with TemporaryDirectory() as directory:
            output = Path(directory)
            summary = download_national_datasets(
                output,
                opener=opener,
                clock=lambda: "2026-09-06T12:00:00Z",
            )

            self.assertEqual(
                {item.object_class for item in summary.files},
                {"OT_BUBD_A", "OT_BUWT_P"},
            )
            self.assertTrue((output / "OT_BUBD_A.parquet").read_bytes())
            manifest = json.loads(
                summary.manifest_path.read_text(encoding="utf-8")
            )
            self.assertEqual(len(manifest["files"]), 2)
            self.assertEqual(
                manifest["downloaded_at"], "2026-09-06T12:00:00Z"
            )

    def test_existing_nonempty_files_are_reused_without_network(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            for name in ("OT_BUBD_A.parquet", "OT_BUWT_P.parquet"):
                (output / name).write_bytes(b"cached")

            def unexpected_opener(_request):
                raise AssertionError("sieć nie powinna zostać użyta")

            summary = download_national_datasets(
                output,
                opener=unexpected_opener,
            )

            self.assertTrue(all(not item.downloaded for item in summary.files))

    def test_downloads_only_selected_road_class(self):
        def opener(request):
            self.assertEqual(
                request.full_url,
                "https://opendata.geoportal.gov.pl/bdot10k/schemat2021/"
                "GeoParquet/OT_SKDR_L.parquet",
            )
            return FakeResponse(b"roads")

        with TemporaryDirectory() as directory:
            output = Path(directory)
            summary = download_national_datasets(
                output,
                object_classes=["OT_SKDR_L"],
                opener=opener,
                clock=lambda: "2026-09-21T12:00:00Z",
            )

            self.assertEqual(
                [item.object_class for item in summary.files],
                ["OT_SKDR_L"],
            )
            self.assertEqual(
                (output / "OT_SKDR_L.parquet").read_bytes(),
                b"roads",
            )
            manifest = json.loads(
                summary.manifest_path.read_text(encoding="utf-8")
            )
            self.assertEqual(
                manifest["files"][0]["object_class"],
                "OT_SKDR_L",
            )


if __name__ == "__main__":
    unittest.main()
