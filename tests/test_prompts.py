import json
import unittest

from backend.prompts import build_dynamic_messages
from backend.schema import (
    GraphSchema,
    NodeSchema,
    RelationshipSchema,
)


class DynamicPromptTests(unittest.TestCase):
    def test_messages_include_user_text_and_serialized_current_schema(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "Area",
                    {
                        "level": ("STRING",),
                        "name": ("STRING",),
                    },
                ),
                NodeSchema(
                    "Building",
                    {
                        "fobud": ("STRING",),
                        "id": ("STRING",),
                        "location": ("POINT",),
                    },
                ),
            ),
            relationships=(
                RelationshipSchema("WITHIN", ("Building",), ("Area",)),
            ),
        )

        messages = build_dynamic_messages(
            "Znajdź budynki mieszkalne w powiecie warszawskim",
            schema,
        )

        self.assertEqual(messages[1]["role"], "user")
        self.assertEqual(
            messages[1]["content"],
            "Znajdź budynki mieszkalne w powiecie warszawskim",
        )
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn('"Building"', messages[0]["content"])
        self.assertIn('"WITHIN"', messages[0]["content"])
        self.assertIn('"fobud"', messages[0]["content"])
        self.assertIn("contains", messages[0]["content"])
        self.assertIn("starts_with", messages[0]["content"])
        self.assertIn("return_fields", messages[0]["content"])
        self.assertIn("Nie zwracaj Cyphera", messages[0]["content"])

    def test_schema_json_is_valid_and_prompt_requires_controlled_fields(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema("Building", {"id": ("STRING",)}),
            ),
            relationships=(),
        )

        system_message = build_dynamic_messages("budynki", schema)[0]["content"]
        schema_fragment = system_message.split("Aktualny schemat:\n", 1)[1]
        payload = json.loads(schema_fragment)

        self.assertEqual(payload["nodes"][0]["label"], "Building")
        self.assertIn("target", system_message)
        self.assertIn("area", system_message)
        self.assertIn("filters", system_message)
        self.assertIn("limit", system_message)

    def test_prompt_explicitly_uses_null_area_without_an_area_reference(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema("PointObject", {"WYSOKOSC": ("FLOAT",), "id": ("STRING",)}),
            ),
            relationships=(),
        )

        system_message = build_dynamic_messages(
            "znajdź budowle techniczne o wysokości 10 metrów",
            schema,
        )[0]["content"]

        self.assertIn('"area": null', system_message)
        self.assertIn("nie podaje obszaru", system_message)

    def test_prompt_teaches_numeric_polish_variants_and_combined_filters(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "Area",
                    {
                        "level": ("STRING",),
                        "name": ("STRING",),
                    },
                ),
                NodeSchema(
                    "Building",
                    {
                        "floors": ("INTEGER",),
                        "fobud": ("STRING",),
                        "id": ("STRING",),
                    },
                ),
            ),
            relationships=(
                RelationshipSchema("WITHIN", ("Building",), ("Area",)),
            ),
        )

        system_message = build_dynamic_messages(
            "budynki mieszkalne powyżej 3 pięter",
            schema,
        )[0]["content"]

        self.assertIn("więcej niż", system_message)
        self.assertIn("co najmniej", system_message)
        self.assertIn("mniej niż", system_message)
        self.assertIn("nie więcej niż", system_message)
        self.assertIn('"property": "floors"', system_message)
        self.assertIn('"operator": "gt"', system_message)
        self.assertIn('"operator": "gte"', system_message)
        self.assertIn("wszystkie warunki", system_message)

    def test_prompt_teaches_technical_structures_and_height_property(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "Area",
                    {
                        "level": ("STRING",),
                        "name": ("STRING",),
                    },
                ),
                NodeSchema(
                    "PointObject",
                    {
                        "RODZAJ": ("STRING",),
                        "WYSOKOSC": ("FLOAT",),
                        "id": ("STRING",),
                        "lat": ("FLOAT",),
                        "lon": ("FLOAT",),
                    },
                ),
            ),
            relationships=(
                RelationshipSchema("WITHIN", ("PointObject",), ("Area",)),
            ),
        )

        system_message = build_dynamic_messages(
            "znajdź budowle techniczne powyżej 10 m",
            schema,
        )[0]["content"]

        self.assertIn("budowle techniczne", system_message)
        self.assertIn("PointObject", system_message)
        self.assertIn("WYSOKOSC", system_message)
        self.assertIn("nie dodawaj filtra", system_message)

    def test_prompt_teaches_road_target_without_inventing_name_filter(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "Area",
                    {
                        "level": ("STRING",),
                        "name": ("STRING",),
                    },
                ),
                NodeSchema(
                    "Road",
                    {
                        "geometry": ("STRING",),
                        "id": ("STRING",),
                        "klasaDrogi": ("STRING",),
                        "location": ("POINT",),
                        "nazwaDrogi": ("STRING",),
                    },
                ),
            ),
            relationships=(
                RelationshipSchema("WITHIN", ("Road",), ("Area",)),
            ),
        )

        system_message = build_dynamic_messages(
            "znajdź drogi w powiecie zambrowskim",
            schema,
        )[0]["content"]

        self.assertIn("Road", system_message)
        self.assertIn("drogi", system_message)
        self.assertIn("ulice", system_message)
        self.assertIn("nazwaDrogi", system_message)
        self.assertIn("geometry", system_message)
        self.assertIn("location", system_message)
        self.assertIn("nie twórz filtra nazwaDrogi", system_message)

    def test_road_example_does_not_require_optional_schema_fields(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema(
                    "Road",
                    {
                        "geometry": ("STRING",),
                        "id": ("STRING",),
                        "location": ("POINT",),
                    },
                ),
            ),
            relationships=(),
        )

        system_message = build_dynamic_messages("znajdź drogi", schema)[0][
            "content"
        ]

        self.assertNotIn(
            '"return_fields": ["id", "geometry", "nazwaDrogi", "klasaDrogi", "lat", "lon"]',
            system_message,
        )

    def test_bdot_road_attributes_are_taught_when_schema_has_them(self):
        system_message = build_dynamic_messages(
            "znajdź drogi krajowe w powiecie zambrowskim",
            bdot_road_schema(),
        )[0]["content"]

        self.assertIn("KATEGORIAZARZADZANIA", system_message)
        self.assertIn("wojewódzk", system_message)
        self.assertIn("NUMERDROGI", system_message)
        self.assertIn('"operator": "token_equals"', system_message)
        self.assertIn("MATERIALNAWIERZCHNI", system_message)
        self.assertIn("„drogi gruntowe”", system_message)
        self.assertIn("Nie dodawaj filtra drogi, którego", system_message)

    def test_proximity_section_teaches_nearby_without_distance(self):
        system_message = build_dynamic_messages(
            "znajdź kominy przy drodze 679",
            bdot_road_schema(),
        )[0]["content"]

        self.assertIn("Znajdź kominy przy drodze wojewódzkiej 679", system_message)
        self.assertIn('"value": "komin"', system_message)
        self.assertIn("nigdy nie wpisuj do filters", system_message)

    def test_proximity_section_is_added_only_for_distance_ready_schema(self):
        with_vertices = build_dynamic_messages(
            "znajdź budowle techniczne 500 m od drogi 63",
            bdot_road_schema(),
        )[0]["content"]
        without_vertices = build_dynamic_messages(
            "znajdź budowle techniczne 500 m od drogi 63",
            bdot_road_schema(include_vertices=False),
        )[0]["content"]

        self.assertIn('"near"', with_vertices)
        self.assertIn("distance_m", with_vertices)
        self.assertIn("500 m od drogi", with_vertices)
        self.assertIn("vertices", with_vertices)
        self.assertNotIn('"near"', without_vertices)
        self.assertNotIn("distance_m", without_vertices)


class AggregatePromptTests(unittest.TestCase):
    def test_prompt_teaches_counts_grouping_and_statistics(self):
        schema = GraphSchema(
            nodes=(
                NodeSchema("Area", {"level": ("STRING",), "name": ("STRING",)}),
                NodeSchema("Building", {"fobud": ("STRING",), "floors": ("INTEGER",)}),
            ),
            relationships=(RelationshipSchema("WITHIN", ("Building",), ("Area",)),),
        )

        prompt = build_dynamic_messages("ile budynków", schema)[0]["content"]

        self.assertIn(
            "Ile budynków mieszkalnych jest w każdym powiecie województwa mazowieckiego?",
            prompt,
        )
        self.assertIn('"aggregate": {"function": "count", "group_by": {"area_level": "powiat"}}', prompt)
        self.assertIn('"aggregate": {"function": "avg", "property": "floors"}', prompt)
        self.assertIn('"group_by": {"property": "fobud"}', prompt)
        self.assertIn("Jaka jest najwyższa budowla techniczna w powiecie zambrowskim?", prompt)
        self.assertIn('"order_by": {"property": "WYSOKOSC", "direction": "desc"}', prompt)


class FollowUpPromptTests(unittest.TestCase):
    def schema(self):
        return GraphSchema(
            nodes=(NodeSchema("Building", {"fobud": ("STRING",), "id": ("STRING",)}),),
            relationships=(),
        )

    def test_context_puts_previous_query_and_plan_before_new_command(self):
        previous_plan = {
            "target": "Building",
            "area": None,
            "filters": [],
            "return_fields": ["id"],
            "limit": 1000,
        }

        messages = build_dynamic_messages(
            "a teraz tylko mieszkalne",
            self.schema(),
            context={
                "query": "znajdź budynki przy Lipowej w Zambrowie",
                "plan": previous_plan,
            },
        )

        user = messages[1]["content"]
        # Plan jest jedynym wiarygodnym stanem rozmowy; sklejone wcześniejsze
        # polecenia myliły model (wracał do obszaru z pierwszego pytania).
        self.assertNotIn("Poprzednie polecenie", user)
        self.assertTrue(
            user.startswith(
                "Poprzedni plan: " + json.dumps(previous_plan, ensure_ascii=False)
            )
        )
        self.assertTrue(user.endswith("Nowe polecenie: a teraz tylko mieszkalne"))
        self.assertIn("Kontynuacja rozmowy", messages[0]["content"])
        self.assertIn("zwiększ do 100 m", messages[0]["content"])

    def test_without_context_the_user_message_is_the_command(self):
        messages = build_dynamic_messages("znajdź budynki", self.schema())

        self.assertEqual(messages[1]["content"], "znajdź budynki")
        self.assertNotIn("Kontynuacja rozmowy", messages[0]["content"])


class CadastrePromptTests(unittest.TestCase):
    def test_prompt_teaches_parcel_and_cadastral_building_plans(self):
        schema = GraphSchema(
            nodes=(NodeSchema("Building", {"id": ("STRING",)}),),
            relationships=(),
        )

        prompt = build_dynamic_messages(
            "znajdź działkę przy ulicy Paderewskiego 33 w Warszawie", schema
        )[0]["content"]

        self.assertIn('"target": "Parcel"', prompt)
        self.assertIn('"target": "CadastralBuilding"', prompt)
        self.assertIn("Znajdź działkę przy ulicy Paderewskiego 33 w Warszawie", prompt)
        self.assertIn('"locality": "Warszawa"', prompt)
        self.assertIn("w mianowniku", prompt)
        self.assertIn('"region": "3-09-19"', prompt)
        self.assertIn('{"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}}', prompt)
        self.assertIn("Co stoi na działce przy Ostrowskiej 22 w Zambrowie?", prompt)
        self.assertIn('"contents": true', prompt)
        self.assertIn('"region": "Zambrów"', prompt)


class AddressPromptTests(unittest.TestCase):
    def test_address_section_is_added_when_schema_has_streets_or_addresses(self):
        schema = bdot_road_schema()
        with_addresses = GraphSchema(
            nodes=schema.nodes
            + (
                NodeSchema(
                    "Street",
                    {
                        "name": ("STRING",),
                        "locality": ("STRING",),
                        "location": ("POINT",),
                        "vertices": ("LIST<POINT>",),
                        "bbox_min": ("POINT",),
                        "bbox_max": ("POINT",),
                    },
                ),
                NodeSchema(
                    "Address",
                    {
                        "street": ("STRING",),
                        "number": ("STRING",),
                        "locality": ("STRING",),
                        "location": ("POINT",),
                    },
                ),
            ),
            relationships=schema.relationships,
        )

        prompt = build_dynamic_messages(
            "znajdź budynki 500 m od ulicy Kołobrzeskiej 33",
            with_addresses,
        )[0]["content"]
        without = build_dynamic_messages(
            "znajdź budynki 500 m od ulicy Kołobrzeskiej 33",
            schema,
        )[0]["content"]

        self.assertIn('"target": "Address"', prompt)
        self.assertIn('"target": "Street"', prompt)
        self.assertIn('"value": "Kołobrzesk"', prompt)
        self.assertIn('"property": "number", "operator": "token_equals"', prompt)
        self.assertIn("oznaczają Street, a nie Road", prompt)
        self.assertIn("zawsze dodaj filtr locality", prompt)
        self.assertIn("Znajdź budynki przy ulicy Lipowej w Zambrowie", prompt)
        self.assertIn("Znajdź ulicę Kościuszki w Zambrowie", prompt)
        self.assertIn("Pokaż adres Ostrowska 6 w Zambrowie", prompt)
        self.assertIn("near dodawaj tylko", prompt)
        self.assertNotIn('"target": "Address"', without)

    def test_proximity_section_forbids_generic_technical_type_filter(self):
        prompt = build_dynamic_messages(
            "znajdź budowle techniczne 500 m od drogi 63",
            bdot_road_schema(),
        )[0]["content"]

        self.assertIn("nie dodawaj filtra RODZAJ dla samego", prompt)
        self.assertIn("„budynki mieszkalne 100 m od drogi S8”", prompt)


def bdot_road_schema(include_vertices=True):
    road_properties = {
        "KATEGORIAZARZADZANIA": ("STRING",),
        "KLASADROGI": ("STRING",),
        "MATERIALNAWIERZCHNI": ("STRING",),
        "NAZWADROGI": ("STRING",),
        "NUMERDROGI": ("STRING",),
        "geometry": ("STRING",),
        "id": ("STRING",),
        "location": ("POINT",),
    }
    if include_vertices:
        road_properties.update(
            {
                "bbox_max": ("POINT",),
                "bbox_min": ("POINT",),
                "vertices": ("LIST<POINT>",),
            }
        )
    return GraphSchema(
        nodes=(
            NodeSchema(
                "Area",
                {
                    "level": ("STRING",),
                    "name": ("STRING",),
                },
            ),
            NodeSchema(
                "PointObject",
                {
                    "RODZAJ": ("STRING",),
                    "id": ("STRING",),
                    "location": ("POINT",),
                },
            ),
            NodeSchema("Road", road_properties),
        ),
        relationships=(
            RelationshipSchema("WITHIN", ("PointObject", "Road"), ("Area",)),
        ),
    )


if __name__ == "__main__":
    unittest.main()
