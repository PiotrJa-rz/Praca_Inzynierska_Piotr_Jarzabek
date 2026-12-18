from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .errors import DataImportError


@dataclass(frozen=True)
class DownloadSpec:
    object_class: str
    url: str
    filename: str


@dataclass(frozen=True)
class DownloadFile:
    object_class: str
    url: str
    path: Path
    size: int
    sha256: str
    downloaded: bool


@dataclass(frozen=True)
class DownloadSummary:
    output_dir: Path
    files: tuple[DownloadFile, ...]
    manifest_path: Path


DEFAULT_DOWNLOADS = (
    DownloadSpec(
        object_class="OT_BUBD_A",
        url=(
            "https://opendata.geoportal.gov.pl/bdot10k/schemat2021/"
            "GeoParquet/OT_BUBD_A.parquet"
        ),
        filename="OT_BUBD_A.parquet",
    ),
    DownloadSpec(
        object_class="OT_BUWT_P",
        url=(
            "https://opendata.geoportal.gov.pl/bdot10k/schemat2021/"
            "GeoParquet/OT_BUWT_P.parquet"
        ),
        filename="OT_BUWT_P.parquet",
    ),
)

ROAD_DOWNLOAD = DownloadSpec(
    object_class="OT_SKDR_L",
    url=(
        "https://opendata.geoportal.gov.pl/bdot10k/schemat2021/"
        "GeoParquet/OT_SKDR_L.parquet"
    ),
    filename="OT_SKDR_L.parquet",
)

_DOWNLOAD_CATALOG = {
    spec.object_class: spec
    for spec in (*DEFAULT_DOWNLOADS, ROAD_DOWNLOAD)
}

_CHUNK_SIZE = 1024 * 1024
_DOWNLOAD_TIMEOUT_SECONDS = 120


def download_national_datasets(
    output_dir: Path,
    *,
    force: bool = False,
    object_classes: Sequence[str] | None = None,
    opener: Callable | None = None,
    clock: Callable | None = None,
) -> DownloadSummary:
    output_dir = Path(output_dir)
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise DataImportError(
            f"Nie można utworzyć katalogu pobierania {output_dir}: {error}"
        ) from error

    if opener is None:
        opener = lambda request: urlopen(  # noqa: E731
            request, timeout=_DOWNLOAD_TIMEOUT_SECONDS
        )

    downloaded_at = _timestamp(clock)
    results = []
    for spec in _selected_downloads(object_classes):
        target = output_dir / spec.filename
        if not force and target.is_file() and target.stat().st_size > 0:
            size, digest = _file_digest(target, spec.url)
            was_downloaded = False
        else:
            size, digest = _download_file(spec, target, opener)
            was_downloaded = True
        results.append(
            DownloadFile(
                object_class=spec.object_class,
                url=spec.url,
                path=target,
                size=size,
                sha256=digest,
                downloaded=was_downloaded,
            )
        )

    manifest_path = output_dir / "manifest.json"
    manifest = {
        "downloaded_at": downloaded_at,
        "output_dir": str(output_dir),
        "files": [
            {
                **asdict(result),
                "path": str(result.path),
            }
            for result in results
        ],
    }
    try:
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as error:
        raise DataImportError(
            f"Nie można zapisać manifestu {manifest_path}: {error}"
        ) from error

    return DownloadSummary(
        output_dir=output_dir,
        files=tuple(results),
        manifest_path=manifest_path,
    )


def _selected_downloads(
    object_classes: Sequence[str] | None,
) -> tuple[DownloadSpec, ...]:
    if object_classes is None:
        return DEFAULT_DOWNLOADS

    selected = []
    seen = set()
    for object_class in object_classes:
        spec = _DOWNLOAD_CATALOG.get(object_class)
        if spec is None:
            supported = ", ".join(sorted(_DOWNLOAD_CATALOG))
            raise DataImportError(
                f"Nieobsługiwana klasa BDOT10k {object_class!r}; "
                f"dostępne: {supported}"
            )
        if object_class not in seen:
            selected.append(spec)
            seen.add(object_class)
    return tuple(selected)


def _download_file(
    spec: DownloadSpec,
    target: Path,
    opener: Callable,
) -> tuple[int, str]:
    partial = target.with_name(target.name + ".part")
    digest = hashlib.sha256()
    size = 0
    try:
        with opener(
            Request(spec.url, headers={"User-Agent": "Praca-inzynierska/1.0"})
        ) as response:
            with partial.open("wb") as stream:
                while True:
                    chunk = response.read(_CHUNK_SIZE)
                    if not chunk:
                        break
                    stream.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
        if size == 0:
            raise DataImportError(f"Pobrany plik z URL {spec.url} jest pusty")
        partial.replace(target)
    except DataImportError:
        _remove_partial(partial)
        raise
    except (HTTPError, URLError, OSError, ValueError) as error:
        _remove_partial(partial)
        raise DataImportError(
            f"Nie można pobrać {spec.url} do {target}: {error}"
        ) from error
    return size, digest.hexdigest()


def _file_digest(path: Path, url: str) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    try:
        with path.open("rb") as stream:
            while chunk := stream.read(_CHUNK_SIZE):
                digest.update(chunk)
                size += len(chunk)
    except OSError as error:
        raise DataImportError(
            f"Nie można odczytać istniejącego pliku {path} ({url}): {error}"
        ) from error
    if size == 0:
        raise DataImportError(f"Istniejący plik {path} jest pusty")
    return size, digest.hexdigest()


def _remove_partial(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def _timestamp(clock: Callable | None) -> str:
    value = clock() if clock else datetime.now(timezone.utc)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)
