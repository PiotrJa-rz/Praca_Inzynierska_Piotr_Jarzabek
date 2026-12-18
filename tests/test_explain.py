import json
import unittest

from backend.cadastre import parse_cadastre_plan
from backend.dynamic_query import (
    AreaFilter,
    DynamicFilter,
    DynamicPlan,
    NearFilter,
)
from backend.explain import describe_cadastre_plan, describe_dynamic_plan


def plan(**overrides):
    values = {
        "target": "Building",
        "area": None,
        "filters": (),
        "return_fields": ("id",),
        "limit": 1000,
    }
    values.update(overrides)
    return DynamicPlan(**values)


class DynamicPlanDescriptionTests(unittest.TestCase):
    def test_describes_target_filters_and_area(self):
        text = describe_dynamic_plan(
            plan(
                area=AreaFilter("Mazowieckie", "wojewodztwo"),
                filters=(
                    DynamicFilter("fobud", "contains", "mieszkal"),
                    DynamicFilter("floors", "gt", 2),
                ),
            )
        )

        self.assertEqual(
            text,
            "Szukałem: budynki · funkcja zawiera „mieszkal…” · "
            "liczba kondygnacji > 2 · województwo Mazowieckie",
        )

    def test_describes_distance_reference(self):
        text = describe_dynamic_plan(
            plan(
                near=NearFilter(
                    "Street",
                    (
                        DynamicFilter("name", "contains", "Lipow"),
                        DynamicFilter("locality", "contains", "Zambrow"),
                    ),
                    30,
                )
            )
        )

        self.assertEqual(
            text,
            "Szukałem: budynki · do 30 m od ulicy "
            "(nazwa zawiera „Lipow…”, miejscowość zawiera „Zambrow…”)",
        )

    def test_describes_other_targets_operators_and_limits(self):
        text = describe_dynamic_plan(
            plan(
                target="PointObject",
                area=AreaFilter("Zambrowski", "powiat"),
                filters=(DynamicFilter("WYSOKOSC", "lte", 30.5),),
                near=NearFilter(
                    "Road",
                    (DynamicFilter("NUMERDROGI", "token_equals", "S8"),),
                    2000,
                ),
                limit=50,
            )
        )

        self.assertEqual(
            text,
            "Szukałem: budowle techniczne · wysokość ≤ 30,5 · "
            "do 2 km od drogi (numer drogi = S8) · powiat Zambrowski · "
            "maks. 50 wyników",
        )

    def test_unknown_labels_and_properties_fall_back_to_names(self):
        text = describe_dynamic_plan(
            plan(target="River", filters=(DynamicFilter("NAZWA", "equals", "Narew"),))
        )

        self.assertEqual(text, "Szukałem: River · NAZWA = Narew")


class AggregateDescriptionTests(unittest.TestCase):
    def test_describes_counts_and_statistics(self):
        from backend.dynamic_query import AggregateSpec

        self.assertEqual(
            describe_dynamic_plan(
                plan(
                    area=AreaFilter("Mazowieckie", "wojewodztwo"),
                    filters=(DynamicFilter("fobud", "contains", "mieszkal"),),
                    return_fields=(),
                    aggregate=AggregateSpec("count", group_by_area="powiat"),
                )
            ),
            "Policzyłem: budynki · funkcja zawiera „mieszkal…” · "
            "województwo Mazowieckie · w podziale na powiaty",
        )
        self.assertEqual(
            describe_dynamic_plan(
                plan(
                    area=AreaFilter("Zambrowski", "powiat"),
                    return_fields=(),
                    aggregate=AggregateSpec("avg", property="floors"),
                )
            ),
            "Policzyłem średnią (liczba kondygnacji): budynki · powiat Zambrowski",
        )
        self.assertEqual(
            describe_dynamic_plan(
                plan(
                    target="PointObject",
                    return_fields=(),
                    aggregate=AggregateSpec("max", property="WYSOKOSC", group_by_property="RODZAJ"),
                )
            ),
            "Policzyłem maksimum (wysokość): budowle techniczne · "
            "w podziale według: rodzaj",
        )


class OrderDescriptionTests(unittest.TestCase):
    def test_describes_sorting_and_small_limits(self):
        from backend.dynamic_query import OrderSpec

        self.assertEqual(
            describe_dynamic_plan(
                plan(
                    target="PointObject",
                    area=AreaFilter("Zambrowski", "powiat"),
                    order_by=OrderSpec("WYSOKOSC", "desc"),
                    limit=1,
                )
            ),
            "Szukałem: budowle techniczne · powiat Zambrowski · "
            "od największej wartości: wysokość · maks. 1 wynik",
        )
        self.assertEqual(
            describe_dynamic_plan(
                plan(order_by=OrderSpec("floors", "asc"), limit=3)
            ),
            "Szukałem: budynki · od najmniejszej wartości: liczba kondygnacji · "
            "maks. 3 wyniki",
        )


class CadastrePlanDescriptionTests(unittest.TestCase):
    def describe(self, data):
        return describe_cadastre_plan(parse_cadastre_plan(json.dumps(data)))

    def test_describes_cadastral_requests(self):
        self.assertEqual(
            self.describe(
                {
                    "target": "Parcel",
                    "address": {"locality": "Warszawa", "street": "Paderewskiego", "number": "33"},
                }
            ),
            "Szukałem: działka pod adresem Paderewskiego 33, Warszawa · źródło: GUGiK (UUG, ULDK)",
        )
        self.assertEqual(
            self.describe({"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}}),
            "Szukałem: działka o identyfikatorze 022602_1.0003.59 · źródło: GUGiK (ULDK)",
        )
        self.assertEqual(
            self.describe({"target": "Parcel", "parcel": {"number": "33/1", "region": "3-09-19"}}),
            "Szukałem: działka 33/1 w obrębie 3-09-19 · źródło: GUGiK (ULDK)",
        )
        self.assertEqual(
            self.describe(
                {
                    "target": "CadastralBuilding",
                    "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"},
                }
            ),
            "Szukałem: budynek z ewidencji gruntów pod adresem Ostrowska 22, Zambrów · "
            "źródło: GUGiK (UUG, ULDK)",
        )



class ParcelContentsDescriptionTests(unittest.TestCase):
    def test_describes_contents_request(self):
        plan = parse_cadastre_plan(
            json.dumps(
                {"target": "Parcel", "parcel": {"id": "201401_1.0001.618"}, "contents": True}
            )
        )

        self.assertEqual(
            describe_cadastre_plan(plan),
            "Szukałem: budynki i budowle na działce o identyfikatorze 201401_1.0001.618 · "
            "źródło: GUGiK (ULDK) + BDOT10k (Neo4j)",
        )


if __name__ == "__main__":
    unittest.main()
