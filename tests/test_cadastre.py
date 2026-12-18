import json
import unittest

from backend.cadastre import (
    CadastrePlanError,
    CadastreService,
    CadastreServiceError,
    parse_cadastre_plan,
    parse_uldk_rows,
    serialize_cadastre_plan,
)


PARCEL_POLYGON = (
    "SRID=4326;POLYGON((21.1580 52.2619,21.1583 52.2620,"
    "21.1581 52.2622,21.1578 52.2621,21.1580 52.2619))"
)
PARCEL_ROW = (
    "146509_8.0919.33/1|mazowieckie|powiat Warszawa|Warszawa (miasto)|"
    f"3-09-19|33/1|{PARCEL_POLYGON}"
)
BUILDING_ROW = (
    "146509_8.0919.70_BUD|mazowieckie|powiat Warszawa|Warszawa (miasto)|"
    f"3-09-19|70_BUD|{PARCEL_POLYGON}"
)
GEOCODED = {
    "results": {
        "1": {
            "city": "Warszawa",
            "street": "ulica Ignacego Paderewskiego",
            "number": "33",
            "code": "04-450",
            "x": "647238.98",
            "y": "490640.64",
        }
    }
}
NOT_GEOCODED = {"results": None, "returned objects": 0}


class FakeFetch:
    """Returns the first response whose key is contained in the URL."""

    def __init__(self, responses):
        self.responses = responses
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        for key, response in self.responses.items():
            if key in url:
                if isinstance(response, Exception):
                    raise response
                return response
        raise AssertionError(f"unexpected URL {url}")


class CadastrePlanTests(unittest.TestCase):
    def test_parses_parcel_by_address(self):
        plan = parse_cadastre_plan(
            json.dumps(
                {
                    "target": "Parcel",
                    "address": {
                        "locality": "Warszawa",
                        "street": "Paderewskiego",
                        "number": "33",
                    },
                }
            )
        )

        self.assertEqual(plan.kind, "parcel")
        self.assertEqual(plan.address.locality, "Warszawa")
        self.assertEqual(plan.address.street, "Paderewskiego")
        self.assertEqual(plan.address.number, "33")

    def test_parses_parcel_by_number_and_building_by_address(self):
        by_number = parse_cadastre_plan(
            json.dumps(
                {
                    "target": "Parcel",
                    "parcel": {"number": "33/1", "region": "3-09-19", "locality": "Warszawa"},
                }
            )
        )
        building = parse_cadastre_plan(
            json.dumps(
                {
                    "target": "CadastralBuilding",
                    "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"},
                }
            )
        )

        self.assertEqual((by_number.parcel_number, by_number.region), ("33/1", "3-09-19"))
        self.assertEqual(building.kind, "building")

    def test_non_cadastral_plans_are_left_for_neo4j(self):
        self.assertIsNone(parse_cadastre_plan(json.dumps({"target": "Building"})))
        self.assertIsNone(parse_cadastre_plan("not json"))

    def test_rejects_invalid_cadastral_plans(self):
        invalid = [
            {"target": "Parcel"},
            {"target": "Parcel", "address": {"locality": "Warszawa", "street": "Lipowa"}},
            {"target": "Parcel", "address": {"locality": "", "number": "3"}},
            {"target": "Parcel", "parcel": {"number": "33/1; DROP", "locality": "Warszawa"}},
            {"target": "Parcel", "parcel": {"number": "33/1"}},
            {"target": "Parcel", "address": {"locality": "W" * 200, "number": "1"}},
            {"target": "Parcel", "address": {"locality": "Warszawa", "number": "1"}, "cypher": "x"},
            {"target": "CadastralBuilding", "parcel": {"number": "1", "locality": "X"}},
        ]
        for data in invalid:
            with self.subTest(data=data):
                with self.assertRaises(CadastrePlanError):
                    parse_cadastre_plan(json.dumps(data))

    def test_serializes_plan_for_diagnostics(self):
        plan = parse_cadastre_plan(
            json.dumps(
                {
                    "target": "Parcel",
                    "address": {"locality": "Warszawa", "street": "Paderewskiego", "number": "33"},
                }
            )
        )

        self.assertEqual(
            json.loads(serialize_cadastre_plan(plan)),
            {
                "target": "Parcel",
                "address": {"locality": "Warszawa", "street": "Paderewskiego", "number": "33"},
            },
        )


class ParcelIdentifierTests(unittest.TestCase):
    def test_parses_parcel_by_identifier(self):
        plan = parse_cadastre_plan(
            json.dumps({"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}})
        )

        self.assertEqual(plan.parcel_id, "022602_1.0003.59")
        self.assertEqual(
            json.loads(serialize_cadastre_plan(plan)),
            {"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}},
        )

    def test_rejects_malformed_identifier(self):
        for value in ("022602_1.0003", "abc", "022602_1.0003.59; DROP"):
            with self.subTest(value):
                with self.assertRaises(CadastrePlanError):
                    parse_cadastre_plan(
                        json.dumps({"target": "Parcel", "parcel": {"id": value}})
                    )

    def test_finds_identifier_in_user_text(self):
        from backend.cadastre import find_parcel_id

        self.assertEqual(
            find_parcel_id("znajdź działkę o numerze 022602_1.0003.59"),
            "022602_1.0003.59",
        )
        self.assertEqual(
            find_parcel_id("pokaż 146509_8.0919.33/1, proszę"),
            "146509_8.0919.33/1",
        )
        self.assertEqual(
            find_parcel_id("działka 146509_8.0919.AR_12.33/1"),
            "146509_8.0919.AR_12.33/1",
        )
        self.assertIsNone(find_parcel_id("znajdź działkę 33/1 w obrębie 3-09-19"))

    def test_lookup_by_identifier_asks_uldk_with_the_id(self):
        row = (
            "022602_1.0003.59|dolnośląskie|powiat złotoryjski|Złotoryja (miasto)|"
            f"Obręb 3|59|{PARCEL_POLYGON}"
        )
        fetch = FakeFetch({"request=GetParcelByIdOrNr": "1\n" + row})
        plan = parse_cadastre_plan(
            json.dumps({"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}})
        )

        result = CadastreService(fetch=fetch).lookup(plan)

        self.assertIn("id=022602_1.0003.59&", fetch.urls[0])
        self.assertEqual(result.results[0]["parcel"], "59")
        self.assertEqual(result.results[0]["region"], "Obręb 3")

    def test_missing_identifier_returns_notice(self):
        fetch = FakeFetch({"GetParcelByIdOrNr": "-1 brak wyników"})
        plan = parse_cadastre_plan(
            json.dumps({"target": "Parcel", "parcel": {"id": "022602_1.0003.99999"}})
        )

        result = CadastreService(fetch=fetch).lookup(plan)

        self.assertEqual(
            result.notice,
            "Nie znalazłem działki o identyfikatorze 022602_1.0003.99999.",
        )


class UldkParsingTests(unittest.TestCase):
    def test_parses_rows_after_status_line(self):
        rows = parse_uldk_rows("0\n" + PARCEL_ROW + "\n")

        self.assertEqual(rows, [PARCEL_ROW.split("|")])

    def test_no_results_and_errors_give_empty_list(self):
        self.assertEqual(parse_uldk_rows("-1 brak wyników\n"), [])
        self.assertEqual(parse_uldk_rows(""), [])


class CadastreLookupTests(unittest.TestCase):
    def plan(self, **data):
        return parse_cadastre_plan(json.dumps(data))

    def test_parcel_by_address_geocodes_then_asks_uldk_by_point(self):
        fetch = FakeFetch(
            {
                "uug/?request=GetAddress": GEOCODED,
                "request=GetParcelByXY": "0\n" + PARCEL_ROW,
            }
        )
        service = CadastreService(fetch=fetch)

        result = service.lookup(
            self.plan(
                target="Parcel",
                address={"locality": "Warszawa", "street": "Paderewskiego", "number": "33"},
            )
        )

        self.assertIn("address=Warszawa%2C%20Paderewskiego%2033", fetch.urls[0])
        self.assertIn("xy=647238.98,490640.64&", fetch.urls[1])
        self.assertIsNone(result.notice)
        [parcel] = result.results
        self.assertEqual(parcel["kind"], "parcel")
        self.assertEqual(parcel["parcel"], "33/1")
        self.assertEqual(parcel["region"], "3-09-19")
        self.assertEqual(parcel["commune"], "Warszawa (miasto)")
        self.assertEqual(parcel["address"], "ul. Ignacego Paderewskiego 33, Warszawa")
        self.assertTrue(parcel["geometry"].startswith("POLYGON(("))
        self.assertAlmostEqual(parcel["lat"], 52.262, places=2)
        self.assertAlmostEqual(parcel["lon"], 21.158, places=2)

    def test_unknown_address_returns_notice(self):
        service = CadastreService(fetch=FakeFetch({"uug/": NOT_GEOCODED}))

        result = service.lookup(
            self.plan(
                target="Parcel",
                address={"locality": "Zambrów", "street": "Kołobrzeska", "number": "33"},
            )
        )

        self.assertEqual(result.results, [])
        self.assertEqual(
            result.notice,
            "Nie znalazłem adresu Kołobrzeska 33, Zambrów w rejestrze adresów.",
        )

    def test_parcel_by_number_uses_region_or_locality(self):
        fetch = FakeFetch({"request=GetParcelByIdOrNr": "1\n" + PARCEL_ROW})
        service = CadastreService(fetch=fetch)

        service.lookup(
            self.plan(target="Parcel", parcel={"number": "33/1", "region": "3-09-19"})
        )
        service.lookup(
            self.plan(target="Parcel", parcel={"number": "120", "locality": "Wola Zambrowska"})
        )

        self.assertIn("id=3-09-19%2033%2F1", fetch.urls[0])
        self.assertIn("id=Wola%20Zambrowska%20120", fetch.urls[1])

    def test_missing_parcel_by_number_returns_notice(self):
        service = CadastreService(fetch=FakeFetch({"GetParcelByIdOrNr": "-1 brak wyników"}))

        result = service.lookup(
            self.plan(target="Parcel", parcel={"number": "9999", "region": "3-09-19"})
        )

        self.assertEqual(result.results, [])
        self.assertEqual(
            result.notice,
            "Nie znalazłem działki 9999 w obrębie 3-09-19.",
        )

    def test_building_by_address(self):
        fetch = FakeFetch(
            {
                "uug/?request=GetAddress": GEOCODED,
                "request=GetBuildingByXY": "0\n" + BUILDING_ROW,
            }
        )

        result = CadastreService(fetch=fetch).lookup(
            self.plan(
                target="CadastralBuilding",
                address={"locality": "Warszawa", "street": "Paderewskiego", "number": "33"},
            )
        )

        [building] = result.results
        self.assertEqual(building["kind"], "cadastral_building")
        self.assertEqual(building["building"], "70_BUD")
        self.assertEqual(building["address"], "ul. Ignacego Paderewskiego 33, Warszawa")

    def test_parcel_at_point_uses_wgs84(self):
        fetch = FakeFetch({"request=GetParcelByXY": "0\n" + PARCEL_ROW})

        parcel = CadastreService(fetch=fetch).parcel_at(lat=52.262, lon=21.158)

        self.assertIn("xy=21.158,52.262,4326&", fetch.urls[0])
        self.assertEqual(parcel["parcel"], "33/1")

    def test_service_failure_is_reported(self):
        service = CadastreService(fetch=FakeFetch({"uug/": OSError("timeout")}))

        with self.assertRaises(CadastreServiceError):
            service.lookup(
                self.plan(
                    target="Parcel",
                    address={"locality": "Warszawa", "street": "Paderewskiego", "number": "33"},
                )
            )



class ParcelContentsPlanTests(unittest.TestCase):
    def test_parses_and_serializes_contents_flag(self):
        plan = parse_cadastre_plan(
            json.dumps(
                {
                    "target": "Parcel",
                    "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"},
                    "contents": True,
                }
            )
        )

        self.assertTrue(plan.contents)
        self.assertTrue(json.loads(serialize_cadastre_plan(plan))["contents"])

    def test_contents_flag_must_be_boolean_and_only_for_parcels(self):
        for data in (
            {"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}, "contents": "tak"},
            {
                "target": "CadastralBuilding",
                "address": {"locality": "Zambrów", "number": "1"},
                "contents": True,
            },
        ):
            with self.subTest(data=data):
                with self.assertRaises(CadastrePlanError):
                    parse_cadastre_plan(json.dumps(data))

    def test_detects_questions_about_parcel_contents(self):
        from backend.cadastre import wants_parcel_contents

        for text in (
            "co stoi na działce 022602_1.0003.59",
            "co jest na działce przy Ostrowskiej 22 w Zambrowie",
            "jakie budynki są na działce 618 w obrębie Zambrów",
            "pokaż zabudowę działki 33/1 w obrębie 3-09-19",
            "co się znajduje na działce Zambrów 618",
        ):
            with self.subTest(text):
                self.assertTrue(wants_parcel_contents(text))
        for text in (
            "znajdź działkę o numerze 022602_1.0003.59",
            "pokaż działkę przy Ostrowskiej 22",
        ):
            with self.subTest(text):
                self.assertFalse(wants_parcel_contents(text))


class MisplacedParcelNumberTests(unittest.TestCase):
    def test_parcel_number_given_as_address_becomes_parcel_query(self):
        with_region = parse_cadastre_plan(
            json.dumps(
                {
                    "target": "Parcel",
                    "address": {"locality": "Zambrów", "region": "Zambrów", "number": "1484/24"},
                    "contents": True,
                }
            )
        )
        without_street = parse_cadastre_plan(
            json.dumps(
                {"target": "Parcel", "address": {"locality": "Zambrów", "number": "1484/24"}}
            )
        )

        self.assertIsNone(with_region.address)
        self.assertEqual(
            (with_region.parcel_number, with_region.region, with_region.contents),
            ("1484/24", "Zambrów", True),
        )
        self.assertEqual(
            (without_street.parcel_number, without_street.locality), ("1484/24", "Zambrów")
        )

    def test_house_number_without_street_stays_an_address(self):
        plan = parse_cadastre_plan(
            json.dumps({"target": "Parcel", "address": {"locality": "Wola Zambrowska", "number": "54"}})
        )

        self.assertEqual(plan.address.number, "54")


if __name__ == "__main__":
    unittest.main()
