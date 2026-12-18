from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import re

from .errors import DataImportError


class DatasetKind(str, Enum):
    BUILDING = "building"
    POINT = "point"
    LINE = "line"


@dataclass(frozen=True)
class DatasetSource:
    path: Path
    kind: DatasetKind
    layer: str | None = None

    @property
    def object_class(self) -> str:
        if self.kind is DatasetKind.BUILDING:
            return "OT_BUBD_A"
        if self.kind is DatasetKind.LINE:
            return "OT_SKDR_L"
        return "OT_BUWT_P"


_CLASS_PATTERNS = (
    ("OT_BUBD_A", DatasetKind.BUILDING),
    ("OT_BUWT_P", DatasetKind.POINT),
    ("OT_SKDR_L", DatasetKind.LINE),
)
_SUPPORTED_SUFFIXES = {".shp", ".gpkg", ".parquet"}


def _class_from_name(name: str) -> tuple[str, DatasetKind] | None:
    upper_name = name.upper()
    for object_class, kind in _CLASS_PATTERNS:
        if re.search(rf"(?<![A-Z0-9]){object_class}(?![A-Z0-9])", upper_name):
            return object_class, kind
    return None


def _gpkg_layers(path: Path) -> list[str]:
    try:
        from pyogrio import list_layers

        return [str(row[0]) for row in list_layers(path)]
    except (ImportError, OSError, RuntimeError, ValueError):
        try:
            from fiona import listlayers

            return [str(layer) for layer in listlayers(path)]
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            raise DataImportError(
                f"Nie można odczytać warstw GeoPackage {path}: {error}"
            ) from error


def _sources_for_file(path: Path) -> list[DatasetSource]:
    suffix = path.suffix.lower()
    if suffix not in _SUPPORTED_SUFFIXES:
        return []

    named_class = _class_from_name(path.stem)
    if suffix != ".gpkg":
        if named_class is None:
            return []
        _, kind = named_class
        return [DatasetSource(path=path, kind=kind)]

    layers = _gpkg_layers(path)
    sources = []
    for layer in layers:
        layer_class = _class_from_name(layer)
        if layer_class is None:
            continue
        _, kind = layer_class
        sources.append(DatasetSource(path=path, kind=kind, layer=layer))

    if sources or named_class is None:
        return sources

    _, kind = named_class
    return [DatasetSource(path=path, kind=kind)]


def discover_sources(data_dir: Path) -> list[DatasetSource]:
    data_dir = Path(data_dir)
    if not data_dir.exists():
        raise DataImportError(f"Katalog danych nie istnieje: {data_dir}")
    if not data_dir.is_dir():
        raise DataImportError(f"Ścieżka danych nie jest katalogiem: {data_dir}")

    sources = []
    for path in data_dir.rglob("*"):
        if path.is_file():
            sources.extend(_sources_for_file(path))

    return sorted(
        sources,
        key=lambda source: (
            str(source.path).casefold(),
            (source.layer or "").casefold(),
            source.kind.value,
        ),
    )
