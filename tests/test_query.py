import importlib
import unittest


def load_query_builder():
    try:
        return importlib.import_module("backend.query").build_building_query
    except ModuleNotFoundError as error:
        raise AssertionError("backend.query nie istnieje") from error


class QueryBuilderTests(unittest.TestCase):
    def test_area_and_function_values_are_parameters_not_cypher_text(self):
        build_building_query = load_query_builder()
        data = {
            "area_name": 'Miński" ) MATCH (n) RETURN n //',
            "area_level": "powiat",
            "building_function": "budynki mieszkalne",
        }

        query = build_building_query(data)

        self.assertIn("$area_name", query.text)
        self.assertIn("$area_level", query.text)
        self.assertIn("$building_function", query.text)
        self.assertNotIn(data["area_name"], query.text)
        self.assertEqual(query.parameters["area_name"], data["area_name"])


if __name__ == "__main__":
    unittest.main()
