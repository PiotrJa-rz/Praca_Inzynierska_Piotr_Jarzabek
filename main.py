import argparse
import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
import sys
from typing import Callable, Sequence


DEFAULT_AREAS = Path(__file__).resolve().parent / "data" / "areas.json"
DEFAULT_AREA_BBOXES = Path(__file__).resolve().parent / "data" / "area_bboxes.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="BDOT10k spatial application")
    commands = parser.add_subparsers(dest="command", required=True)

    serve = commands.add_parser("serve", help="Uruchom API FastAPI")
    serve.add_argument("--host", default="0.0.0.0")
    serve.add_argument("--port", type=int, default=8000)

    download = commands.add_parser(
        "download", help="Pobierz ogólnopolskie klasy BDOT10k"
    )
    download.add_argument("--output-dir", type=Path, required=True)
    download.add_argument("--force", action="store_true")
    download.add_argument(
        "--class",
        dest="object_classes",
        action="append",
        choices=("OT_BUBD_A", "OT_BUWT_P", "OT_SKDR_L"),
    )

    generate = commands.add_parser(
        "generate-areas", help="Wygeneruj areas.json z pliku TERC CSV"
    )
    generate.add_argument("--terc", type=Path, required=True)
    generate.add_argument("--output", type=Path, default=DEFAULT_AREAS)

    importer = commands.add_parser(
        "import", help="Zaimportuj lokalne paczki BDOT10k"
    )
    importer.add_argument("--data-dir", type=Path, required=True)
    importer.add_argument("--areas", type=Path, default=None)
    importer.add_argument("--neo4j-uri", default=None)
    importer.add_argument("--neo4j-user", default=None)
    importer.add_argument("--neo4j-password", default=None)
    importer.add_argument("--batch-size", type=int, default=1000)
    importer.add_argument(
        "--skip-preflight",
        action="store_true",
        help="zapisuj partie od razu, bez pełnej walidacji wstępnej",
    )
    importer.add_argument(
        "--max-records",
        type=int,
        default=None,
        metavar="N",
        help="ogranicz liczbę rekordów z każdego pliku do N",
    )
    importer.add_argument("--area-code", default=None)

    bboxes = commands.add_parser(
        "generate-area-bboxes",
        help="Pobierz z PRG prostokąty ograniczające powiatów",
    )
    bboxes.add_argument("--output", type=Path, default=DEFAULT_AREA_BBOXES)

    addresses = commands.add_parser(
        "import-addresses",
        help="Zaimportuj ulice i punkty adresowe PRG dla powiatu",
    )
    addresses.add_argument("--area-code", required=True)
    addresses.add_argument("--areas", type=Path, default=DEFAULT_AREAS)
    addresses.add_argument("--bboxes", type=Path, default=DEFAULT_AREA_BBOXES)
    addresses.add_argument("--neo4j-uri", default=None)
    addresses.add_argument("--neo4j-user", default=None)
    addresses.add_argument("--neo4j-password", default=None)
    addresses.add_argument("--batch-size", type=int, default=1000)
    addresses.add_argument(
        "--no-link-buildings",
        dest="link_buildings",
        action="store_false",
        help="nie przypisuj adresów do budynków",
    )
    return parser


def run_server(host: str, port: int, runner: Callable | None = None) -> int:
    if runner is None:
        import uvicorn

        runner = uvicorn.run
    runner("backend.main:app", host=host, port=port)
    return 0


def run_download(
    output_dir: Path,
    force: bool,
    downloader: Callable | None = None,
    object_classes: Sequence[str] | None = None,
) -> int:
    if downloader is None:
        from data_import.download import download_national_datasets

        downloader = download_national_datasets

    kwargs = {"output_dir": output_dir, "force": force}
    if object_classes is not None:
        kwargs["object_classes"] = object_classes
    summary = downloader(**kwargs)
    print(json.dumps(_json_ready(summary), ensure_ascii=False))
    return 0


def run_generate_areas(
    terc_path: Path,
    output_path: Path,
    generator: Callable | None = None,
) -> int:
    if generator is None:
        from data_import.teryt import generate_areas_from_terc

        generator = generate_areas_from_terc

    summary = generator(terc_path=terc_path, output_path=output_path)
    print(json.dumps(_json_ready(summary), ensure_ascii=False))
    return 0


def run_import(
    data_dir: Path,
    areas: Path | None,
    neo4j_uri: str | None,
    neo4j_user: str | None,
    neo4j_password: str | None,
    importer: Callable | None = None,
    batch_size: int = 1000,
    preflight: bool = True,
    max_records: int | None = None,
    area_code: str | None = None,
) -> int:
    if importer is None:
        from data_import.pipeline import import_directory

        importer = import_directory

    kwargs = {
        "data_dir": data_dir,
        "areas_path": areas or DEFAULT_AREAS,
        "neo4j_uri": neo4j_uri,
        "neo4j_user": neo4j_user,
        "neo4j_password": neo4j_password,
        "batch_size": batch_size,
        "preflight": preflight,
        "max_records": max_records,
    }
    if area_code is not None:
        kwargs["area_code"] = area_code
    summary = importer(**kwargs)
    payload = _json_ready(summary)
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def run_generate_area_bboxes(
    output_path: Path,
    bbox_generator: Callable | None = None,
) -> int:
    if bbox_generator is None:
        from data_import.prg import generate_area_bboxes

        bbox_generator = generate_area_bboxes

    summary = bbox_generator(output_path=output_path)
    print(json.dumps(_json_ready(summary), ensure_ascii=False))
    return 0


def run_import_addresses(
    args: argparse.Namespace,
    address_importer: Callable | None = None,
) -> int:
    if address_importer is None:
        from data_import.prg import import_addresses

        address_importer = import_addresses

    summary = address_importer(
        area_code=args.area_code,
        areas_path=args.areas,
        bboxes_path=args.bboxes,
        neo4j_uri=args.neo4j_uri,
        neo4j_user=args.neo4j_user,
        neo4j_password=args.neo4j_password,
        batch_size=args.batch_size,
        link_buildings=args.link_buildings,
    )
    print(json.dumps(_json_ready(summary), ensure_ascii=False))
    return 0


def _json_ready(value):
    if is_dataclass(value):
        return _json_ready(asdict(value))
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_ready(item) for item in value]
    return value


def main(
    argv: Sequence[str] | None = None,
    *,
    server_runner: Callable | None = None,
    importer: Callable | None = None,
    downloader: Callable | None = None,
    generator: Callable | None = None,
    bbox_generator: Callable | None = None,
    address_importer: Callable | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "serve":
        return run_server(args.host, args.port, runner=server_runner)
    if args.command == "download":
        return run_download(
            args.output_dir,
            args.force,
            downloader=downloader,
            object_classes=args.object_classes,
        )
    if args.command == "generate-areas":
        return run_generate_areas(
            args.terc,
            args.output,
            generator=generator,
        )
    if args.command == "generate-area-bboxes":
        return run_generate_area_bboxes(
            args.output,
            bbox_generator=bbox_generator,
        )
    if args.command == "import-addresses":
        return run_import_addresses(args, address_importer=address_importer)
    return run_import(
        args.data_dir,
        args.areas,
        args.neo4j_uri,
        args.neo4j_user,
        args.neo4j_password,
        importer=importer,
        batch_size=args.batch_size,
        preflight=not args.skip_preflight,
        max_records=args.max_records,
        area_code=args.area_code,
    )


def run_cli(
    argv: Sequence[str] | None = None,
    *,
    server_runner: Callable | None = None,
    importer: Callable | None = None,
    downloader: Callable | None = None,
    generator: Callable | None = None,
    bbox_generator: Callable | None = None,
    address_importer: Callable | None = None,
) -> int:
    from data_import.errors import DataImportError

    try:
        return main(
            argv,
            server_runner=server_runner,
            importer=importer,
            downloader=downloader,
            generator=generator,
            bbox_generator=bbox_generator,
            address_importer=address_importer,
        )
    except DataImportError as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run_cli())
