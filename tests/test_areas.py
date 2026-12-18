from pathlib import Path
import json
import unittest

from tests.support import load_attribute


class AreaRegistryTests(unittest.TestCase):
    def test_committed_registry_contains_all_national_areas(self):
        payload = json.loads(
            Path("data/areas.json").read_text(encoding="utf-8")
        )

        self.assertEqual(
            sum(area["level"] == "wojewodztwo" for area in payload["areas"]),
            16,
        )
        self.assertEqual(
            sum(area["level"] == "powiat" for area in payload["areas"]),
            380,
        )

    def test_resolves_county_and_parent_voivodeship(self):
        AreaRegistry = load_attribute("data_import.areas", "AreaRegistry")
        registry = AreaRegistry.from_file(Path("data/areas.json"))

        county, voivodeship = registry.hierarchy_for("1412")

        self.assertEqual((county.name, county.level), ("Miński", "powiat"))
        self.assertEqual(
            (voivodeship.code, voivodeship.name, voivodeship.level),
            ("14", "Mazowieckie", "wojewodztwo"),
        )

    def test_unknown_county_has_an_actionable_error(self):
        AreaRegistry = load_attribute("data_import.areas", "AreaRegistry")
        AreaRegistryError = load_attribute(
            "data_import.areas", "AreaRegistryError"
        )
        registry = AreaRegistry.from_file(Path("data/areas.json"))

        with self.assertRaisesRegex(AreaRegistryError, "9999"):
            registry.hierarchy_for("9999")


if __name__ == "__main__":
    unittest.main()
