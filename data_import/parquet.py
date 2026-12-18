import json
from pathlib import Path
from typing import Iterator

import geopandas as gpd
from pyproj import CRS

from .errors import DataImportError


def parquet_columns(path: Path) -> tuple[str, ...]:
    parquet_file = _open_parquet(path)
    try:
        return tuple(parquet_file.schema_arrow.names)
    except Exception as error:
        raise DataImportError(
            f"Nie można odczytać schematu GeoParquet {path}: {error}"
        ) from error


def iter_parquet_frames(
    path: Path,
    batch_size: int = 1000,
) -> Iterator[gpd.GeoDataFrame]:
    if batch_size < 1:
        raise ValueError("batch_size musi być większy od zera")

    path = Path(path)
    parquet_file = _open_parquet(path)
    geometry_column, crs = _geometry_info(parquet_file, path)
    try:
        batches = parquet_file.iter_batches(batch_size=batch_size)
        for batch in batches:
            frame = batch.to_pandas()
            if geometry_column not in frame.columns:
                raise DataImportError(
                    f"GeoParquet {path} nie zawiera kolumny geometrii "
                    f"{geometry_column}"
                )
            raw_geometry = frame.pop(geometry_column)
            try:
                geometry = gpd.GeoSeries.from_wkb(raw_geometry, crs=crs)
            except (TypeError, ValueError) as error:
                raise DataImportError(
                    f"Nie można zdekodować geometrii GeoParquet {path}: "
                    f"{error}"
                ) from error
            geometry.name = geometry_column
            yield gpd.GeoDataFrame(frame, geometry=geometry, crs=crs)
    except DataImportError:
        raise
    except Exception as error:
        raise DataImportError(
            f"Nie można iterować po GeoParquet {path}: {error}"
        ) from error


def _open_parquet(path: Path):
    path = Path(path)
    try:
        import pyarrow.parquet as pq
    except ImportError as error:
        raise DataImportError(
            "Brak zależności pyarrow wymaganej do odczytu GeoParquet"
        ) from error
    try:
        return pq.ParquetFile(path)
    except Exception as error:
        raise DataImportError(
            f"Nie można otworzyć GeoParquet {path}: {error}"
        ) from error


def _geometry_info(parquet_file, path: Path) -> tuple[str, CRS | None]:
    schema = parquet_file.schema_arrow
    names = tuple(schema.names)
    metadata = schema.metadata or {}
    try:
        geo_metadata = json.loads(metadata.get(b"geo", b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise DataImportError(
            f"Niepoprawne metadane GeoParquet {path}: {error}"
        ) from error

    geometry_column = geo_metadata.get("primary_column")
    if geometry_column not in names:
        geometry_column = next(
            (name for name in names if name.casefold() == "geometry"),
            None,
        )
    if geometry_column is None:
        raise DataImportError(
            f"GeoParquet {path} nie zawiera rozpoznanej kolumny geometrii"
        )

    column_metadata = geo_metadata.get("columns", {}).get(geometry_column, {})
    crs_payload = column_metadata.get("crs")
    if crs_payload is None:
        return geometry_column, None
    try:
        if isinstance(crs_payload, dict):
            crs = CRS.from_json_dict(crs_payload)
        else:
            crs = CRS.from_user_input(crs_payload)
    except (TypeError, ValueError) as error:
        raise DataImportError(
            f"Niepoprawny CRS w GeoParquet {path}: {error}"
        ) from error
    return geometry_column, crs
