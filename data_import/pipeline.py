from collections import defaultdict
from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import Callable, Iterator

import geopandas as gpd
from neo4j import GraphDatabase

from .areas import AreaRegistry
from .discovery import DatasetKind, DatasetSource, discover_sources
from .errors import DataImportError
from .neo4j_writer import Neo4jWriter
from .parquet import iter_parquet_frames
from .transform import (
    build_building_records,
    build_point_records,
    build_road_records,
    normalize_teryt,
)


@dataclass(frozen=True)
class ImportSummary:
    files: int
    areas: int
    buildings: int
    points: int
    roads: int = 0


@dataclass
class _PreflightSummary:
    area_codes: set[str] = field(default_factory=set)
    buildings: int = 0
    points: int = 0
    roads: int = 0


def import_directory(
    data_dir: Path,
    areas_path: Path,
    neo4j_uri: str | None = None,
    neo4j_user: str | None = None,
    neo4j_password: str | None = None,
    driver_factory: Callable | None = None,
    batch_size: int = 1000,
    preflight: bool = True,
    max_records: int | None = None,
    area_code: str | None = None,
) -> ImportSummary:
    if batch_size < 1:
        raise ValueError("batch_size musi być większy od zera")
    if max_records is not None and max_records < 1:
        raise ValueError("max_records musi być większe od zera")

    data_dir = Path(data_dir)
    areas_path = Path(areas_path)
    sources = discover_sources(data_dir)
    if not sources:
        raise DataImportError(
            f"Nie znaleziono obsługiwanych warstw BDOT10k w {data_dir}"
        )

    registry = AreaRegistry.from_file(areas_path)
    target_area_code = (
        normalize_teryt(area_code) if area_code is not None else None
    )
    if target_area_code is not None:
        registry.hierarchy_for(target_area_code)
    summary = (
        _preflight_sources(
            sources,
            registry,
            batch_size,
            max_records=max_records,
            area_code=target_area_code,
        )
        if preflight
        else _PreflightSummary()
    )

    uri = neo4j_uri or os.getenv("NEO4J_URI", "bolt://neo4j:7687")
    user = neo4j_user or os.getenv("NEO4J_USER", "neo4j")
    password = neo4j_password or os.getenv("NEO4J_PASSWORD", "Piotris123")
    factory = driver_factory or GraphDatabase.driver
    driver = factory(uri, auth=(user, password))
    writer = Neo4jWriter(driver, batch_size=batch_size)
    written_areas = set()
    try:
        writer.ensure_indexes()
        for source in sources:
            try:
                for frame in _iter_source_frames(
                    source,
                    batch_size,
                    max_records=max_records,
                ):
                    records = _records_from_frame(
                        source,
                        frame,
                        area_code=target_area_code,
                    )
                    rows_by_area = defaultdict(list)
                    for record in records:
                        rows_by_area[record.area_code].append(record.as_row())

                    if not preflight:
                        summary.area_codes.update(rows_by_area)
                        if source.kind is DatasetKind.BUILDING:
                            summary.buildings += len(records)
                        elif source.kind is DatasetKind.POINT:
                            summary.points += len(records)
                        else:
                            summary.roads += len(records)

                    for area_code in sorted(rows_by_area):
                        if area_code not in written_areas:
                            county, voivodeship = registry.hierarchy_for(
                                area_code
                            )
                            writer.write_area_hierarchy(county, voivodeship)
                            written_areas.add(area_code)
                        if source.kind is DatasetKind.BUILDING:
                            writer.write_buildings(rows_by_area[area_code])
                        elif source.kind is DatasetKind.POINT:
                            writer.write_points(rows_by_area[area_code])
                        else:
                            writer.write_roads(rows_by_area[area_code])
            except DataImportError as error:
                raise DataImportError(
                    f"Źródło {source.path}: {error}"
                ) from error
    finally:
        driver.close()

    return ImportSummary(
        files=len(sources),
        areas=len(summary.area_codes),
        buildings=summary.buildings,
        points=summary.points,
        roads=summary.roads,
    )


def _preflight_sources(
    sources: list[DatasetSource],
    registry: AreaRegistry,
    batch_size: int,
    max_records: int | None = None,
    area_code: str | None = None,
) -> _PreflightSummary:
    summary = _PreflightSummary()
    for source in sources:
        try:
            for frame in _iter_source_frames(
                source,
                batch_size,
                max_records=max_records,
            ):
                records = _records_from_frame(
                    source,
                    frame,
                    area_code=area_code,
                )
                for record in records:
                    if record.area_code not in summary.area_codes:
                        registry.hierarchy_for(record.area_code)
                        summary.area_codes.add(record.area_code)
                if source.kind is DatasetKind.BUILDING:
                    summary.buildings += len(records)
                elif source.kind is DatasetKind.POINT:
                    summary.points += len(records)
                else:
                    summary.roads += len(records)
        except DataImportError as error:
            raise DataImportError(
                f"Źródło {source.path}: {error}"
            ) from error
    return summary


def _iter_source_frames(
    source: DatasetSource,
    batch_size: int,
    max_records: int | None = None,
) -> Iterator[gpd.GeoDataFrame]:
    if source.path.suffix.lower() == ".parquet":
        remaining = max_records
        for frame in iter_parquet_frames(source.path, batch_size=batch_size):
            if remaining is None:
                yield frame
                continue
            if remaining <= 0:
                break
            if len(frame) > remaining:
                yield frame.iloc[:remaining].copy()
                break
            yield frame
            remaining -= len(frame)
            if remaining == 0:
                break
        return
    frame = _read_source(source)
    if max_records is None:
        yield frame
    else:
        yield frame.iloc[:max_records].copy()


def _records_from_frame(
    source: DatasetSource,
    frame: gpd.GeoDataFrame,
    area_code: str | None = None,
):
    frame = _filter_frame_by_area(frame, area_code)
    if frame.empty:
        return []
    if source.kind is DatasetKind.BUILDING:
        return build_building_records(frame)
    if source.kind is DatasetKind.LINE:
        return build_road_records(frame, source.object_class)
    return build_point_records(frame, source.object_class)


def _filter_frame_by_area(
    frame: gpd.GeoDataFrame,
    area_code: str | None,
) -> gpd.GeoDataFrame:
    if area_code is None:
        return frame

    columns = {str(column).upper(): column for column in frame.columns}
    teryt_column = columns.get("TERYT")
    if teryt_column is None:
        raise DataImportError("Brak wymaganej kolumny TERYT")
    normalized_codes = frame[teryt_column].map(normalize_teryt)
    return frame.loc[normalized_codes == area_code].copy()


def _read_source(source: DatasetSource) -> gpd.GeoDataFrame:
    suffix = source.path.suffix.lower()
    if suffix == ".parquet":
        return gpd.read_parquet(source.path)
    if source.layer:
        return gpd.read_file(source.path, layer=source.layer)
    return gpd.read_file(source.path)
