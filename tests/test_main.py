import asyncio
from contextlib import redirect_stdout
from io import StringIO
import json
import subprocess
import sys
import unittest
import importlib
from pathlib import Path
from unittest.mock import patch

from backend.schema import GraphSchema, NodeSchema, RelationshipSchema


def load_main_module():
    try:
        return importlib.import_module("main")
    except ModuleNotFoundError as error:
        raise AssertionError("rootowy main.py nie istnieje") from error


class MainCliTests(unittest.TestCase):
    def test_parser_accepts_download_options(self):
        main = load_main_module()
        args = main.build_parser().parse_args(
            [
                "download",
                "--output-dir",
                "D:/BDOT10k/2026-09-06",
                "--force",
            ]
        )

        self.assertEqual(args.command, "download")
        self.assertEqual(args.output_dir, Path("D:/BDOT10k/2026-09-06"))
        self.assertTrue(args.force)

    def test_run_download_delegates_to_configured_downloader(self):
        main = load_main_module()
        calls = []

        def downloader(**kwargs):
            calls.append(kwargs)
            return {"files": 2}

        with redirect_stdout(StringIO()) as output:
            result = main.run_download(
                Path("D:/BDOT10k"),
                True,
                downloader=downloader,
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            calls,
            [{"output_dir": Path("D:/BDOT10k"), "force": True}],
        )
        self.assertIn('"files": 2', output.getvalue())

    def test_download_command_uses_injected_downloader(self):
        main = load_main_module()
        calls = []

        def downloader(**kwargs):
            calls.append(kwargs)
            return {"files": 2}

        with redirect_stdout(StringIO()):
            result = main.main(
                ["download", "--output-dir", "D:/BDOT10k"],
                downloader=downloader,
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            calls,
            [{"output_dir": Path("D:/BDOT10k"), "force": False}],
        )

    def test_parser_accepts_selected_download_class_and_area_code(self):
        main = load_main_module()
        args = main.build_parser().parse_args(
            [
                "download",
                "--output-dir",
                "D:/BDOT10k",
                "--class",
                "OT_SKDR_L",
            ]
        )
        self.assertEqual(args.object_classes, ["OT_SKDR_L"])

        import_args = main.build_parser().parse_args(
            [
                "import",
                "--data-dir",
                "D:/BDOT10k",
                "--area-code",
                "2014",
            ]
        )
        self.assertEqual(import_args.area_code, "2014")

    def test_run_download_forwards_selected_class(self):
        main = load_main_module()
        calls = []

        def downloader(**kwargs):
            calls.append(kwargs)
            return {"files": 1}

        with redirect_stdout(StringIO()):
            result = main.run_download(
                Path("D:/BDOT10k"),
                False,
                object_classes=["OT_SKDR_L"],
                downloader=downloader,
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            calls,
            [
                {
                    "output_dir": Path("D:/BDOT10k"),
                    "force": False,
                    "object_classes": ["OT_SKDR_L"],
                }
            ],
        )

    def test_import_command_forwards_area_code(self):
        main = load_main_module()
        calls = []

        def importer(**kwargs):
            calls.append(kwargs)
            return {"files": 1, "areas": 1, "buildings": 0, "points": 0}

        with redirect_stdout(StringIO()):
            result = main.main(
                [
                    "import",
                    "--data-dir",
                    "D:/BDOT10k",
                    "--area-code",
                    "2014",
                ],
                importer=importer,
            )

        self.assertEqual(result, 0)
        self.assertEqual(calls[0]["area_code"], "2014")

    def test_parser_accepts_generate_areas_options(self):
        main = load_main_module()
        args = main.build_parser().parse_args(
            [
                "generate-areas",
                "--terc",
                "D:/BDOT10k/2026-09-06/TERC.csv",
                "--output",
                "data/areas.json",
            ]
        )

        self.assertEqual(args.command, "generate-areas")
        self.assertEqual(
            args.terc,
            Path("D:/BDOT10k/2026-09-06/TERC.csv"),
        )
        self.assertEqual(args.output, Path("data/areas.json"))

    def test_generate_area_bboxes_command_uses_injected_generator(self):
        main = load_main_module()
        calls = []

        def bbox_generator(**kwargs):
            calls.append(kwargs)
            return {"areas": 380}

        with redirect_stdout(StringIO()) as output:
            result = main.main(
                ["generate-area-bboxes", "--output", "data/area_bboxes.json"],
                bbox_generator=bbox_generator,
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            calls, [{"output_path": Path("data/area_bboxes.json")}]
        )
        self.assertIn('"areas": 380', output.getvalue())

    def test_import_addresses_command_forwards_options(self):
        main = load_main_module()
        calls = []

        def address_importer(**kwargs):
            calls.append(kwargs)
            return {"streets": 1, "addresses": 2}

        with redirect_stdout(StringIO()) as output:
            result = main.main(
                [
                    "import-addresses",
                    "--area-code",
                    "2014",
                    "--neo4j-uri",
                    "bolt://localhost:7687",
                    "--no-link-buildings",
                ],
                address_importer=address_importer,
            )

        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["area_code"], "2014")
        self.assertEqual(calls[0]["neo4j_uri"], "bolt://localhost:7687")
        self.assertFalse(calls[0]["link_buildings"])
        self.assertEqual(calls[0]["areas_path"], main.DEFAULT_AREAS)
        self.assertEqual(calls[0]["bboxes_path"], main.DEFAULT_AREA_BBOXES)
        self.assertIn('"addresses": 2', output.getvalue())

    def test_run_generate_areas_delegates_to_configured_generator(self):
        main = load_main_module()
        calls = []

        def generator(**kwargs):
            calls.append(kwargs)
            return {"counties": 380}

        with redirect_stdout(StringIO()) as output:
            result = main.run_generate_areas(
                Path("D:/TERC.csv"),
                Path("data/areas.json"),
                generator=generator,
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            calls,
            [
                {
                    "terc_path": Path("D:/TERC.csv"),
                    "output_path": Path("data/areas.json"),
                }
            ],
        )
        self.assertIn('"counties": 380', output.getvalue())

    def test_generate_areas_command_uses_injected_generator(self):
        main = load_main_module()
        calls = []

        def generator(**kwargs):
            calls.append(kwargs)
            return {"counties": 380}

        with redirect_stdout(StringIO()):
            result = main.main(
                [
                    "generate-areas",
                    "--terc",
                    "D:/TERC.csv",
                    "--output",
                    "data/areas.json",
                ],
                generator=generator,
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            calls,
            [
                {
                    "terc_path": Path("D:/TERC.csv"),
                    "output_path": Path("data/areas.json"),
                }
            ],
        )

    def test_parser_accepts_serve_options(self):
        main = load_main_module()
        args = main.build_parser().parse_args(
            ["serve", "--host", "127.0.0.1", "--port", "9000"]
        )

        self.assertEqual(args.command, "serve")
        self.assertEqual(args.host, "127.0.0.1")
        self.assertEqual(args.port, 9000)

    def test_parser_accepts_import_options(self):
        main = load_main_module()
        args = main.build_parser().parse_args(
            [
                "import",
                "--data-dir",
                "C:/bdot10k",
                "--areas",
                "C:/config/areas.json",
                "--batch-size",
                "2",
                "--skip-preflight",
                "--max-records",
                "7",
            ]
        )

        self.assertEqual(args.command, "import")
        self.assertEqual(args.data_dir, Path("C:/bdot10k"))
        self.assertEqual(args.areas, Path("C:/config/areas.json"))
        self.assertEqual(args.batch_size, 2)
        self.assertTrue(args.skip_preflight)
        self.assertEqual(args.max_records, 7)

    def test_partial_import_options_are_forwarded_to_importer(self):
        main = load_main_module()
        calls = []

        def importer(**kwargs):
            calls.append(kwargs)
            return {"files": 1, "areas": 1, "buildings": 7, "points": 0}

        with redirect_stdout(StringIO()):
            result = main.main(
                [
                    "import",
                    "--data-dir",
                    "C:/bdot10k",
                    "--skip-preflight",
                    "--max-records",
                    "7",
                ],
                importer=importer,
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            calls,
            [
                {
                    "data_dir": Path("C:/bdot10k"),
                    "areas_path": main.DEFAULT_AREAS,
                    "neo4j_uri": None,
                    "neo4j_user": None,
                    "neo4j_password": None,
                    "batch_size": 1000,
                    "preflight": False,
                    "max_records": 7,
                }
            ],
        )

    def test_run_server_delegates_to_configured_runner(self):
        main = load_main_module()
        calls = []

        def runner(app, *, host, port):
            calls.append((app, host, port))

        result = main.run_server("0.0.0.0", 8000, runner=runner)

        self.assertEqual(result, 0)
        self.assertEqual(calls, [("backend.main:app", "0.0.0.0", 8000)])

    def test_importing_main_does_not_load_backend_or_read_data(self):
        result = subprocess.run(
            [sys.executable, "-c", "import main; print('loaded')"],
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "loaded")

    def test_importing_backend_does_not_create_a_database_driver(self):
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import backend.main; print(hasattr(backend.main, 'driver'))",
            ],
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "False")

    def test_import_command_reports_controlled_data_error(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [
                    sys.executable,
                    "main.py",
                    "import",
                    "--data-dir",
                    directory,
                ],
                check=False,
                capture_output=True,
                text=True,
            )

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Nie znaleziono", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_cors_allows_json_post_preflight(self):
        import backend.main as backend_main

        cors_middleware = next(
            middleware
            for middleware in backend_main.app.user_middleware
            if middleware.cls.__name__ == "CORSMiddleware"
        )

        self.assertEqual(
            cors_middleware.kwargs["allow_origins"],
            ["http://localhost:8080"],
        )
        self.assertEqual(cors_middleware.kwargs["allow_methods"], ["GET", "POST"])
        self.assertEqual(
            cors_middleware.kwargs["allow_headers"],
            ["Content-Type"],
        )


class RequestStub:
    def __init__(self, value):
        self.value = value

    async def json(self):
        return {"query": self.value}


class DriverStub:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


def routing_schema():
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
                "Building",
                {
                    "fobud": ("STRING",),
                    "floors": ("INTEGER",),
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "location": ("POINT",),
                },
            ),
        ),
        relationships=(
            RelationshipSchema("WITHIN", ("Building",), ("Area",)),
        ),
    )


class DynamicRoutingTests(unittest.TestCase):
    def test_valid_dynamic_plan_is_used_before_legacy_prompt(self):
        import backend.main as backend_main

        driver = DriverStub()
        dynamic_response = json.dumps(
            {
                "target": "Building",
                "area": {
                    "name": "Warszawski",
                    "level": "powiat",
                },
                "filters": [
                    {
                        "property": "fobud",
                        "operator": "contains",
                        "value": "budynki mieszkalne",
                    }
                ],
                "return_fields": ["id", "geometry", "lat", "lon"],
                "limit": 1000,
            }
        )

        with patch.object(
            backend_main,
            "create_driver",
            return_value=driver,
        ), patch.object(
            backend_main,
            "get_cached_schema",
            return_value=routing_schema(),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            return_value=dynamic_response,
        ), patch.object(
            backend_main,
            "query_llama",
        ) as legacy_llama, patch.object(
            backend_main,
            "run_query",
            return_value=[{"id": "building:1"}],
        ) as run_query:
            response = asyncio.run(
                backend_main.api_query(
                    RequestStub(
                        "Znajdź budynki mieszkalne w powiecie warszawskim"
                    )
                )
            )

        self.assertEqual(response["mode"], "dynamic")
        self.assertEqual(response["results"], [{"id": "building:1"}])
        self.assertEqual(
            response["query"],
            "Znajdź budynki mieszkalne w powiecie warszawskim",
        )
        legacy_llama.assert_not_called()
        self.assertEqual(run_query.call_args.kwargs["driver"], driver)
        self.assertTrue(driver.closed)

    def test_numeric_alias_plan_stays_dynamic_with_combined_filters(self):
        import backend.main as backend_main

        driver = DriverStub()
        dynamic_response = json.dumps(
            {
                "target": "Building",
                "area": {
                    "name": "Warszawski",
                    "level": "powiat",
                },
                "filters": [
                    {
                        "property": "building function",
                        "operator": "contains",
                        "value": "mieszkal",
                    },
                    {
                        "property": "liczba pięter",
                        "operator": "powyżej",
                        "value": "3",
                    },
                ],
                "return_fields": ["id", "fobud", "floors"],
                "limit": 1000,
            }
        )

        with patch.object(
            backend_main,
            "create_driver",
            return_value=driver,
        ), patch.object(
            backend_main,
            "get_cached_schema",
            return_value=routing_schema(),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            return_value=dynamic_response,
        ), patch.object(
            backend_main,
            "query_llama",
        ) as legacy_llama, patch.object(
            backend_main,
            "run_query",
            return_value=[{"id": "building:1", "floors": 4}],
        ) as run_query:
            response = asyncio.run(
                backend_main.api_query(
                    RequestStub(
                        "Znajdź budynki mieszkalne powyżej 3 pięter "
                        "w powiecie warszawskim"
                    )
                )
            )

        self.assertEqual(response["mode"], "dynamic")
        self.assertEqual(response["results"], [{"id": "building:1", "floors": 4}])
        parameters = run_query.call_args.args[1]
        self.assertEqual(parameters["filter_0"], "mieszkal")
        self.assertEqual(
            parameters["filter_1"],
            3,
        )
        self.assertIn("$filter_0", run_query.call_args.args[0])
        self.assertIn("$filter_1", run_query.call_args.args[0])
        legacy_llama.assert_not_called()
        self.assertTrue(driver.closed)

    def test_model_area_is_ignored_when_user_query_has_no_area(self):
        import backend.main as backend_main

        driver = DriverStub()
        dynamic_response = json.dumps(
            {
                "target": "Building",
                "area": {
                    "name": "Warszawski",
                    "level": "powiat",
                },
                "filters": [
                    {
                        "property": "floors",
                        "operator": "gt",
                        "value": 2,
                    }
                ],
                "return_fields": ["id", "floors", "lat", "lon"],
                "limit": 1000,
            }
        )

        with patch.object(
            backend_main,
            "create_driver",
            return_value=driver,
        ), patch.object(
            backend_main,
            "get_cached_schema",
            return_value=routing_schema(),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            return_value=dynamic_response,
        ), patch.object(
            backend_main,
            "query_llama",
        ) as legacy_llama, patch.object(
            backend_main,
            "run_query",
            return_value=[],
        ) as run_query:
            response = asyncio.run(
                backend_main.api_query(
                    RequestStub(
                        "znajdź budynki mające więcej niż 2 piętra"
                    )
                )
            )

        self.assertEqual(response["mode"], "dynamic")
        cypher = run_query.call_args.args[0]
        parameters = run_query.call_args.args[1]
        self.assertNotIn("WITHIN", cypher)
        self.assertNotIn("area_name", parameters)
        self.assertNotIn("area_level", parameters)
        self.assertEqual(parameters["filter_0"], 2)
        self.assertIsNone(json.loads(response["llm"])["area"])
        legacy_llama.assert_not_called()
        self.assertTrue(driver.closed)

    def test_invalid_dynamic_plan_uses_legacy_prompt(self):
        import backend.main as backend_main

        driver = DriverStub()
        with patch.object(
            backend_main,
            "create_driver",
            return_value=driver,
        ), patch.object(
            backend_main,
            "get_cached_schema",
            return_value=routing_schema(),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            return_value="not json",
        ), patch.object(
            backend_main,
            "query_llama",
            return_value=json.dumps(
                {
                    "object": "Building",
                    "relation": "within",
                    "area_name": "Warszawski",
                    "area_level": "powiat",
                    "building_function": "budynki mieszkalne",
                }
            ),
        ) as legacy_llama, patch.object(
            backend_main,
            "run_query",
            return_value=[],
        ):
            response = asyncio.run(
                backend_main.api_query(
                    RequestStub("budynki w powiecie warszawskim")
                )
            )

        self.assertEqual(response["mode"], "legacy")
        legacy_llama.assert_called_once()
        self.assertTrue(driver.closed)

    def test_ollama_failure_is_controlled_and_does_not_fallback(self):
        import backend.main as backend_main

        driver = DriverStub()
        with patch.object(
            backend_main,
            "create_driver",
            return_value=driver,
        ), patch.object(
            backend_main,
            "get_cached_schema",
            return_value=routing_schema(),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            side_effect=RuntimeError("ollama unavailable"),
        ), patch.object(
            backend_main,
            "query_llama",
        ) as legacy_llama:
            response = asyncio.run(
                backend_main.api_query(RequestStub("budynki"))
            )

        self.assertEqual(response.status_code, 502)
        self.assertIn("ollam", response.body.decode("utf-8").lower())
        self.assertNotIn(b"Traceback", response.body)
        legacy_llama.assert_not_called()
        self.assertTrue(driver.closed)

    def test_schema_failure_is_controlled_and_does_not_call_ollama(self):
        import backend.main as backend_main

        driver = DriverStub()
        with patch.object(
            backend_main,
            "create_driver",
            return_value=driver,
        ), patch.object(
            backend_main,
            "get_cached_schema",
            side_effect=RuntimeError("neo4j unavailable"),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
        ) as dynamic_llama:
            response = asyncio.run(
                backend_main.api_query(RequestStub("budynki"))
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"schematu", response.body.lower())
        dynamic_llama.assert_not_called()
        self.assertTrue(driver.closed)


    def test_legacy_ollama_failure_is_controlled_after_dynamic_fallback(self):
        import backend.main as backend_main

        driver = DriverStub()
        with patch.object(
            backend_main,
            "create_driver",
            return_value=driver,
        ), patch.object(
            backend_main,
            "get_cached_schema",
            return_value=routing_schema(),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            return_value="not json",
        ), patch.object(
            backend_main,
            "query_llama",
            side_effect=RuntimeError("legacy ollama unavailable"),
        ) as legacy_llama:
            response = asyncio.run(
                backend_main.api_query(
                    RequestStub("budynki w powiecie warszawskim")
                )
            )

        self.assertEqual(response.status_code, 502)
        self.assertIn("ollam", response.body.decode("utf-8").lower())
        self.assertNotIn(b"Traceback", response.body)
        legacy_llama.assert_called_once()
        self.assertTrue(driver.closed)


def proximity_routing_schema():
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
            NodeSchema(
                "Road",
                {
                    "NUMERDROGI": ("STRING",),
                    "bbox_max": ("POINT",),
                    "bbox_min": ("POINT",),
                    "geometry": ("STRING",),
                    "id": ("STRING",),
                    "location": ("POINT",),
                    "vertices": ("LIST<POINT>",),
                },
            ),
        ),
        relationships=(
            RelationshipSchema("WITHIN", ("PointObject", "Road"), ("Area",)),
        ),
    )


def proximity_llm_response():
    return json.dumps(
        {
            "target": "PointObject",
            "area": None,
            "filters": [],
            "near": {
                "target": "Road",
                "filters": [
                    {
                        "property": "NUMERDROGI",
                        "operator": "token_equals",
                        "value": "63",
                    }
                ],
                "distance_m": 500,
            },
            "return_fields": ["id", "RODZAJ", "lat", "lon"],
            "limit": 1000,
        }
    )


class ContextRequestStub:
    def __init__(self, query, context):
        self.body = {"query": query, "context": context}

    async def json(self):
        return self.body


def street_schema():
    return GraphSchema(
        nodes=(
            NodeSchema("Area", {"level": ("STRING",), "name": ("STRING",)}),
            NodeSchema(
                "Building",
                {"fobud": ("STRING",), "id": ("STRING",), "location": ("POINT",)},
            ),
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
        ),
        relationships=(
            RelationshipSchema("WITHIN", ("Building", "Street"), ("Area",)),
        ),
    )


LIPOWA_PLAN = {
    "target": "Building",
    "area": None,
    "filters": [],
    "near": {
        "target": "Street",
        "filters": [
            {"property": "name", "operator": "contains", "value": "Lipow"},
            {"property": "locality", "operator": "contains", "value": "Zambrow"},
        ],
        "distance_m": 30,
    },
    "return_fields": ["id", "fobud", "lat", "lon"],
    "limit": 1000,
}


class ConversationTests(unittest.TestCase):
    def ask(self, query, context, llm_plan):
        import backend.main as backend_main

        with patch.object(
            backend_main, "create_driver", return_value=DriverStub()
        ), patch.object(
            backend_main, "get_cached_schema", return_value=street_schema()
        ), patch.object(
            backend_main, "query_llama_dynamic", return_value=json.dumps(llm_plan)
        ) as llama, patch.object(
            backend_main, "run_query", return_value=[{"id": "b1"}]
        ):
            response = asyncio.run(
                backend_main.api_query(ContextRequestStub(query, context))
            )
        return response, llama

    def test_follow_up_passes_previous_plan_and_keeps_its_locality(self):
        narrowed = json.loads(json.dumps(LIPOWA_PLAN))
        narrowed["filters"] = [
            {"property": "fobud", "operator": "contains", "value": "mieszkalne"}
        ]
        context = {"query": "znajdź budynki przy Lipowej w Zambrowie", "plan": LIPOWA_PLAN}

        response, llama = self.ask("a teraz tylko mieszkalne", context, narrowed)

        passed_context = llama.call_args.kwargs["context"]
        self.assertEqual(passed_context["query"], context["query"])
        self.assertEqual(passed_context["plan"]["near"]["distance_m"], 30)
        plan = json.loads(response["llm"])
        self.assertEqual(
            [item["property"] for item in plan["near"]["filters"]],
            ["name", "locality"],
        )
        self.assertTrue(response["followup"])
        self.assertEqual(
            response["explanation"],
            "Szukałem: budynki · funkcja zawiera „mieszkaln…” · do 30 m od ulicy "
            "(nazwa zawiera „Lipow…”, miejscowość zawiera „Zambrow…”)",
        )
        self.assertEqual(response["parameters"]["near_filter_0"], "Lipow")

    def test_invalid_context_is_ignored(self):
        response, llama = self.ask(
            "znajdź budynki przy Lipowej w Zambrowie",
            {"query": "x", "plan": {"target": "Nope"}},
            LIPOWA_PLAN,
        )

        self.assertIsNone(llama.call_args.kwargs["context"])
        self.assertEqual(response["mode"], "dynamic")
        self.assertFalse(response["followup"])

    def test_statistics_after_a_search_is_not_a_follow_up(self):
        statistics = {
            "target": "Building",
            "area": None,
            "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}],
            "aggregate": {"function": "count"},
            "limit": 1000,
        }
        context = {"query": "znajdź budynki przy Lipowej w Zambrowie", "plan": LIPOWA_PLAN}

        response, _ = self.ask("ile jest budynków mieszkalnych", context, statistics)

        self.assertFalse(response["followup"])

    def test_new_independent_question_is_not_a_follow_up(self):
        roads = {
            "target": "Street",
            "area": None,
            "filters": [{"property": "name", "operator": "contains", "value": "Ostrowsk"}],
            "return_fields": ["name"],
            "limit": 1000,
        }
        context = {"query": "znajdź budynki przy Lipowej w Zambrowie", "plan": LIPOWA_PLAN}

        response, _ = self.ask("znajdź ulicę Ostrowską", context, roads)

        self.assertFalse(response["followup"])
        self.assertEqual(response["explanation"], "Szukałem: ulice · nazwa zawiera „Ostrowsk…”")


class CadastreRoutingTests(unittest.TestCase):
    def ask(self, llm_response, lookup_result=None, lookup_error=None):
        import backend.main as backend_main
        from backend.cadastre import CadastreResult

        service = unittest.mock.Mock()
        if lookup_error is not None:
            service.lookup.side_effect = lookup_error
        else:
            service.lookup.return_value = lookup_result or CadastreResult([])
        with patch.object(
            backend_main, "create_driver", return_value=DriverStub()
        ), patch.object(
            backend_main, "get_cached_schema", return_value=routing_schema()
        ), patch.object(
            backend_main, "query_llama_dynamic", return_value=llm_response
        ), patch.object(
            backend_main, "get_cadastre_service", return_value=service
        ), patch.object(
            backend_main, "run_query"
        ) as run_query:
            response = asyncio.run(
                backend_main.api_query(
                    RequestStub("znajdź działkę przy ulicy Paderewskiego 33 w Warszawie")
                )
            )
        return response, service, run_query

    def test_parcel_plan_uses_cadastre_service_and_enables_parcel_layer(self):
        from backend.cadastre import CadastreResult

        parcel = {"kind": "parcel", "parcel": "33/1", "geometry": "POLYGON((0 0,1 0,1 1,0 0))"}
        response, service, run_query = self.ask(
            json.dumps(
                {
                    "target": "Parcel",
                    "address": {"locality": "Warszawa", "street": "Paderewskiego", "number": "33"},
                }
            ),
            CadastreResult([parcel]),
        )

        self.assertEqual(response["mode"], "cadastre")
        self.assertEqual(response["layers"], ["parcels"])
        self.assertEqual(response["results"], [parcel])
        self.assertIsNone(response["notice"])
        self.assertIsNone(response["cypher"])
        self.assertEqual(json.loads(response["llm"])["target"], "Parcel")
        service.lookup.assert_called_once()
        run_query.assert_not_called()

    def test_cadastre_notice_is_returned_with_empty_results(self):
        from backend.cadastre import CadastreResult

        response, _, _ = self.ask(
            json.dumps(
                {"target": "Parcel", "address": {"locality": "Zambrów", "number": "33"}}
            ),
            CadastreResult([], "Nie znalazłem adresu Zambrów 33 w rejestrze adresów."),
        )

        self.assertEqual(response["results"], [])
        self.assertEqual(
            response["notice"], "Nie znalazłem adresu Zambrów 33 w rejestrze adresów."
        )

    def test_cadastre_service_failure_is_controlled(self):
        from backend.cadastre import CadastreServiceError

        response, _, _ = self.ask(
            json.dumps(
                {"target": "Parcel", "address": {"locality": "Warszawa", "number": "1"}}
            ),
            lookup_error=CadastreServiceError("timeout"),
        )

        self.assertEqual(response.status_code, 502)

    def test_non_parcel_queries_do_not_enable_parcel_layer(self):
        import backend.main as backend_main

        with patch.object(
            backend_main, "create_driver", return_value=DriverStub()
        ), patch.object(
            backend_main, "get_cached_schema", return_value=routing_schema()
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            return_value=json.dumps(
                {"target": "Building", "filters": [], "return_fields": ["id"], "limit": 10}
            ),
        ), patch.object(backend_main, "run_query", return_value=[]):
            response = asyncio.run(backend_main.api_query(RequestStub("znajdź budynki")))

        self.assertEqual(response["layers"], [])

    def test_parcel_identifier_in_query_skips_the_language_model(self):
        import backend.main as backend_main
        from backend.cadastre import CadastreResult

        service = unittest.mock.Mock()
        service.lookup.return_value = CadastreResult([{"kind": "parcel", "parcel": "59"}])
        with patch.object(
            backend_main, "get_cadastre_service", return_value=service
        ), patch.object(
            backend_main, "create_driver"
        ) as create_driver, patch.object(
            backend_main, "query_llama_dynamic"
        ) as llama:
            response = asyncio.run(
                backend_main.api_query(
                    RequestStub("znajdź działkę o numerze 022602_1.0003.59")
                )
            )

        self.assertEqual(response["mode"], "cadastre")
        self.assertEqual(response["layers"], ["parcels"])
        self.assertEqual(
            json.loads(response["llm"]),
            {"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}},
        )
        self.assertEqual(service.lookup.call_args.args[0].parcel_id, "022602_1.0003.59")
        llama.assert_not_called()
        create_driver.assert_not_called()

    def test_parcel_at_endpoint_returns_parcel_under_point(self):
        import backend.main as backend_main

        service = unittest.mock.Mock()
        service.parcel_at.return_value = {"kind": "parcel", "parcel": "618"}
        with patch.object(backend_main, "get_cadastre_service", return_value=service):
            found = asyncio.run(backend_main.api_parcel_at(lat=52.98, lon=22.23))
            service.parcel_at.return_value = None
            missing = asyncio.run(backend_main.api_parcel_at(lat=52.98, lon=22.23))

        self.assertEqual(found, {"kind": "parcel", "parcel": "618"})
        self.assertEqual(missing.status_code, 404)
        service.parcel_at.assert_called_with(lat=52.98, lon=22.23)


PARCEL_ROW = {
    "kind": "parcel",
    "parcel": "618",
    "region": "Zambrów",
    "geometry": "POLYGON((22.236 52.982,22.237 52.982,22.237 52.9826,22.236 52.982))",
}


class ParcelContentsRoutingTests(unittest.TestCase):
    def ask(self, query, llm_plan=None, contents=None, contents_error=None, parcels=None):
        import backend.main as backend_main
        from backend.cadastre import CadastreResult
        from backend.parcel_contents import ParcelContents

        service = unittest.mock.Mock()
        service.lookup.return_value = CadastreResult(
            [PARCEL_ROW] if parcels is None else parcels
        )
        if contents is None:
            contents = ParcelContents(
                buildings=[{"kind": "building", "id": "b1", "overlap": 1.0}],
                points=[{"kind": "point_object", "id": "p1"}],
                has_data=True,
                cypher="MATCH (n:Building) RETURN n",
                parameters={"min_lat": 52.9},
            )
        finder = unittest.mock.Mock(return_value=contents)
        if contents_error is not None:
            finder.side_effect = contents_error
        driver = DriverStub()
        with patch.object(
            backend_main, "get_cadastre_service", return_value=service
        ), patch.object(
            backend_main, "create_driver", return_value=driver
        ), patch.object(
            backend_main, "get_cached_schema", return_value=routing_schema()
        ), patch.object(
            backend_main, "query_llama_dynamic", return_value=json.dumps(llm_plan or {})
        ) as llama, patch.object(
            backend_main, "find_objects_on_parcel", finder
        ):
            response = asyncio.run(backend_main.api_query(RequestStub(query)))
        return response, service, finder, llama

    def test_contents_plan_adds_objects_from_neo4j(self):
        response, service, finder, _ = self.ask(
            "co stoi na działce przy Ostrowskiej 22 w Zambrowie",
            {
                "target": "Parcel",
                "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"},
                "contents": True,
            },
        )

        self.assertEqual(response["mode"], "cadastre")
        self.assertEqual(
            [row["kind"] for row in response["results"]],
            ["parcel", "building", "point_object"],
        )
        self.assertEqual(
            response["contents"], {"buildings": 1, "points": 1, "has_data": True}
        )
        self.assertEqual(response["cypher"], "MATCH (n:Building) RETURN n")
        self.assertEqual(response["parameters"], {"min_lat": 52.9})
        self.assertEqual(finder.call_args.args[0], PARCEL_ROW["geometry"])

    def test_contents_question_sets_flag_even_if_model_forgot(self):
        response, service, finder, _ = self.ask(
            "co stoi na działce przy Ostrowskiej 22 w Zambrowie",
            {
                "target": "Parcel",
                "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"},
            },
        )

        self.assertTrue(service.lookup.call_args.args[0].contents)
        finder.assert_called_once()
        self.assertTrue(json.loads(response["llm"])["contents"])

    def test_identifier_fast_path_understands_contents_question(self):
        response, service, finder, llama = self.ask(
            "co stoi na działce 201401_1.0001.618"
        )

        llama.assert_not_called()
        self.assertTrue(service.lookup.call_args.args[0].contents)
        self.assertEqual(response["contents"]["buildings"], 1)

    def test_neo4j_failure_still_returns_the_parcel(self):
        response, _, _, _ = self.ask(
            "co stoi na działce 201401_1.0001.618",
            contents_error=RuntimeError("neo4j down"),
        )

        self.assertEqual(response["results"], [PARCEL_ROW])
        self.assertIsNone(response["contents"])
        self.assertEqual(
            response["notice"],
            "Znalazłem działkę, ale nie udało się sprawdzić obiektów w bazie Neo4j.",
        )

    def test_missing_parcel_skips_neo4j(self):
        response, _, finder, _ = self.ask("co stoi na działce 201401_1.0001.9999", parcels=[])

        finder.assert_not_called()
        self.assertIsNone(response["contents"])


class ModelSelectionTests(unittest.TestCase):
    def test_model_and_thinking_mode_can_be_chosen(self):
        import backend.main as backend_main

        reply = {"message": {"content": "{}"}}
        with patch.object(backend_main.ollama, "chat", return_value=reply) as chat:
            backend_main.query_llama_dynamic(
                "znajdź drogi", proximity_routing_schema(), model="qwen3.6:27b", think=False
            )
            backend_main.query_llama_dynamic("znajdź drogi", proximity_routing_schema())

        chosen, default = chat.call_args_list
        self.assertEqual(chosen.kwargs["model"], "qwen3.6:27b")
        self.assertIs(chosen.kwargs["think"], False)
        self.assertEqual(default.kwargs["model"], backend_main.OLLAMA_MODEL)
        self.assertNotIn("think", default.kwargs)


class OllamaContextTests(unittest.TestCase):
    def test_ollama_calls_use_context_large_enough_for_prompt(self):
        import backend.main as backend_main

        reply = {"message": {"content": "{}"}}
        with patch.object(
            backend_main.ollama,
            "chat",
            return_value=reply,
        ) as chat:
            backend_main.query_llama_dynamic(
                "znajdź drogi",
                proximity_routing_schema(),
            )
            backend_main.query_llama("znajdź budynki")

        for call in chat.call_args_list:
            self.assertGreaterEqual(call.kwargs["options"]["num_ctx"], 8192)
            self.assertEqual(call.kwargs["options"]["temperature"], 0)


class ProximityRoutingTests(unittest.TestCase):
    def run_proximity_query(self, run_query_side_effect):
        import backend.main as backend_main

        driver = DriverStub()
        with patch.object(
            backend_main,
            "create_driver",
            return_value=driver,
        ), patch.object(
            backend_main,
            "get_cached_schema",
            return_value=proximity_routing_schema(),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            return_value=proximity_llm_response(),
        ), patch.object(
            backend_main,
            "query_llama",
        ) as legacy_llama, patch.object(
            backend_main,
            "run_query",
            side_effect=run_query_side_effect,
        ) as run_query:
            response = asyncio.run(
                backend_main.api_query(
                    RequestStub(
                        "znajdź budowle techniczne 500 m od drogi 63"
                    )
                )
            )
        legacy_llama.assert_not_called()
        self.assertTrue(driver.closed)
        return response, run_query

    def test_proximity_plan_returns_results_and_reference_roads(self):
        results = [{"id": "point:1", "distance_m": 120.0}]
        roads = [{"id": "road:1", "geometry": "LINESTRING (22 53, 22.1 53)"}]

        response, run_query = self.run_proximity_query([results, roads])

        self.assertEqual(response["mode"], "dynamic")
        self.assertEqual(response["results"], results)
        self.assertEqual(response["reference"], roads)
        self.assertEqual(run_query.call_count, 2)
        main_cypher = run_query.call_args_list[0].args[0]
        reference_cypher = run_query.call_args_list[1].args[0]
        self.assertIn("point.withinBBox", main_cypher)
        self.assertIn("r.geometry AS geometry", reference_cypher)
        self.assertNotIn("point.withinBBox", reference_cypher)
        self.assertEqual(json.loads(response["llm"])["near"]["distance_m"], 500)

    def test_reference_query_failure_is_controlled(self):
        response, _ = self.run_proximity_query(
            [[{"id": "point:1"}], RuntimeError("neo4j down")]
        )

        self.assertEqual(response.status_code, 503)

    def test_plain_dynamic_plan_has_no_reference_field(self):
        import backend.main as backend_main

        with patch.object(
            backend_main,
            "create_driver",
            return_value=DriverStub(),
        ), patch.object(
            backend_main,
            "get_cached_schema",
            return_value=proximity_routing_schema(),
        ), patch.object(
            backend_main,
            "query_llama_dynamic",
            return_value=json.dumps(
                {
                    "target": "Road",
                    "area": None,
                    "filters": [],
                    "return_fields": ["id", "geometry"],
                    "limit": 1000,
                }
            ),
        ), patch.object(
            backend_main,
            "run_query",
            return_value=[],
        ) as run_query:
            response = asyncio.run(
                backend_main.api_query(RequestStub("znajdź drogi"))
            )

        self.assertNotIn("reference", response)
        self.assertEqual(run_query.call_count, 1)


class RecordStub:
    def __init__(self, data):
        self._data = data

    def data(self):
        return self._data


class ReadTransactionStub:
    def __init__(self, records):
        self.records = records
        self.calls = []

    def run(self, cypher, parameters):
        self.calls.append((cypher, parameters))
        return [RecordStub(record) for record in self.records]


class ReadOnlySessionStub:
    def __init__(self, records):
        self.tx = ReadTransactionStub(records)
        self.read_transactions = 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute_read(self, work, *args):
        self.read_transactions += 1
        return work(self.tx, *args)

    def execute_write(self, *args, **kwargs):
        raise AssertionError("application queries must not open write transactions")

    def run(self, *args, **kwargs):
        raise AssertionError("application queries must not use auto-commit transactions")


class ReadOnlyDriverStub(DriverStub):
    def __init__(self, records):
        super().__init__()
        self.session_stub = ReadOnlySessionStub(records)

    def session(self, **kwargs):
        return self.session_stub


class ReadOnlyQueryTests(unittest.TestCase):
    def test_run_query_uses_read_transaction_and_passes_parameters(self):
        import backend.main as backend_main

        driver = ReadOnlyDriverStub([{"id": "b1"}, {"id": "b2"}])

        results = backend_main.run_query(
            "MATCH (n:Building) WHERE n.floors > $filter_0 RETURN n.id AS id",
            {"filter_0": 3},
            driver=driver,
        )

        self.assertEqual(results, [{"id": "b1"}, {"id": "b2"}])
        self.assertEqual(driver.session_stub.read_transactions, 1)
        self.assertEqual(
            driver.session_stub.tx.calls,
            [(
                "MATCH (n:Building) WHERE n.floors > $filter_0 RETURN n.id AS id",
                {"filter_0": 3},
            )],
        )
        self.assertFalse(driver.closed)

    def test_run_query_without_parameters_sends_empty_mapping(self):
        import backend.main as backend_main

        driver = ReadOnlyDriverStub([])

        backend_main.run_query("RETURN 1 AS one", driver=driver)

        self.assertEqual(driver.session_stub.tx.calls, [("RETURN 1 AS one", {})])


if __name__ == "__main__":
    unittest.main()
