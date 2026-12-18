from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from data_import.errors import DataImportError
from data_import.teryt import generate_areas_from_terc, parse_terc


TERC_HEADER = "WOJ;POW;GMI;RODZ;NAZWA;NAZDOD;STAN_NA\n"


class TerytTests(unittest.TestCase):
    def test_parse_terc_builds_voivodeships_and_counties(self):
        content = TERC_HEADER + (
            "04;;;;Kujawsko-Pomorskie;województwo;2026-01-01\n"
            "04;01;;;Aleksandrowski;powiat;2026-01-01\n"
            "04;63;;;Bydgoszcz;miasto na prawach powiatu;2026-01-01\n"
        )

        with TemporaryDirectory() as directory:
            path = Path(directory) / "TERC.csv"
            path.write_text(content, encoding="utf-8")
            areas = parse_terc(path)

        self.assertEqual(
            [
                (area.code, area.name, area.level, area.parent_code)
                for area in areas
            ],
            [
                ("04", "Kujawsko-Pomorskie", "wojewodztwo", None),
                ("0401", "Aleksandrowski", "powiat", "04"),
                ("0463", "Bydgoszcz", "powiat", "04"),
            ],
        )

    def test_generation_rejects_registry_with_wrong_counts(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "TERC.csv"
            source.write_text(
                TERC_HEADER
                + "04;;;;Kujawsko-Pomorskie;województwo;2026-01-01\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(DataImportError, "16.*380"):
                generate_areas_from_terc(
                    source,
                    Path(directory) / "areas.json",
                )


if __name__ == "__main__":
    unittest.main()
