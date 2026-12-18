from dataclasses import asdict, dataclass
import math
import re
from typing import Mapping

import geopandas as gpd
import pandas as pd
from pyproj import Transformer
import shapely
from shapely.geometry import Point
from shapely.ops import transform as transform_geometry

from .errors import DataValidationError


WGS84 = "EPSG:4326"
METRIC_CRS = "EPSG:3857"
POLAND_CRS = "EPSG:2180"
ROAD_VERTEX_SPACING_M = 20


@dataclass(frozen=True)
class BuildingRecord:
    id: str
    area_code: str
    fobud: str | None
    fsbud: str | None
    pfbud: str | None
    floors: int | None
    geometry: str
    lat: float
    lon: float

    def as_row(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class PointObjectRecord:
    id: str
    area_code: str
    object_class: str
    properties: Mapping[str, object]
    geometry: str
    lat: float
    lon: float

    def as_row(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class RoadRecord:
    id: str
    area_code: str
    source_class: str
    properties: Mapping[str, object]
    geometry: str
    lat: float
    lon: float
    vertices: tuple[tuple[float, float], ...]
    bbox_min_lat: float
    bbox_min_lon: float
    bbox_max_lat: float
    bbox_max_lon: float

    def as_row(self) -> dict[str, object]:
        return asdict(self)


def normalize_teryt(value: object) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        raise DataValidationError("Kod TERYT nie może być pusty")
    if isinstance(value, bool):
        raise DataValidationError(f"Niepoprawny kod TERYT: {value!r}")
    if isinstance(value, float):
        if not value.is_integer():
            raise DataValidationError(f"Niepoprawny kod TERYT: {value!r}")
        value = int(value)

    code = str(value).strip()
    if re.fullmatch(r"\d+\.0+", code):
        code = code.split(".", 1)[0]
    if not code.isdigit():
        raise DataValidationError(f"Niepoprawny kod TERYT: {value!r}")
    code = code.zfill(4)
    if len(code) != 4:
        raise DataValidationError(
            f"Kod TERYT powiatu musi mieć 4 cyfry: {value!r}"
        )
    return code


def build_building_records(frame: gpd.GeoDataFrame) -> list[BuildingRecord]:
    columns = _column_map(frame)
    teryt_column = _require_column(columns, "TERYT")
    local_id_column = _require_column(columns, "LOKALNYID")
    fobud_column = _first_column(
        columns,
        "FOBUD",
        "FUNKCJAOGOLNABUDYNKU",
    )
    fsbud_column = _first_column(columns, "FSBUD")
    pfbud_column = _first_column(
        columns,
        "PFBUD",
        "PRZEWAZAJACAFUNKCJABUDYNKU",
    )
    floors_column = _first_column(
        columns,
        "LICZ_KONDY",
        "LICZBAKONDYGNACJI",
    )

    wgs_frame, centroids = _prepare_geometry(frame)
    records = []
    for position, (_, row) in enumerate(frame.iterrows()):
        area_code = normalize_teryt(row[teryt_column])
        local_id = _required_text(row[local_id_column], "LOKALNYID", position)
        records.append(
            BuildingRecord(
                id=f"building:{area_code}:{local_id}",
                area_code=area_code,
                fobud=_optional_text(_value(row, fobud_column)),
                fsbud=_optional_text(_value(row, fsbud_column)),
                pfbud=_optional_text(_value(row, pfbud_column)),
                floors=_optional_floor(_value(row, floors_column)),
                geometry=wgs_frame.geometry.iloc[position].wkt,
                lat=float(centroids.iloc[position].y),
                lon=float(centroids.iloc[position].x),
            )
        )
    return records


def build_point_records(
    frame: gpd.GeoDataFrame,
    object_class: str,
    area_code: str | None = None,
) -> list[PointObjectRecord]:
    columns = _column_map(frame)
    teryt_column = _require_column(columns, "TERYT")
    local_id_column = _require_column(columns, "LOKALNYID")
    normalized_area_code = normalize_teryt(area_code) if area_code else None

    wgs_frame, centroids = _prepare_geometry(frame)
    records = []
    excluded_columns = {
        frame.geometry.name,
        teryt_column,
        local_id_column,
    }
    for position, (_, row) in enumerate(frame.iterrows()):
        row_area_code = normalize_teryt(row[teryt_column])
        current_area_code = normalized_area_code or row_area_code
        local_id = _required_text(row[local_id_column], "LOKALNYID", position)
        properties = {
            str(column): _native_value(row[column])
            for column in frame.columns
            if column not in excluded_columns
        }
        records.append(
            PointObjectRecord(
                id=f"point:{current_area_code}:{local_id}",
                area_code=current_area_code,
                object_class=object_class,
                properties=properties,
                geometry=wgs_frame.geometry.iloc[position].wkt,
                lat=float(centroids.iloc[position].y),
                lon=float(centroids.iloc[position].x),
            )
        )
    return records


def build_road_records(
    frame: gpd.GeoDataFrame,
    object_class: str = "OT_SKDR_L",
) -> list[RoadRecord]:
    columns = _column_map(frame)
    teryt_column = _require_column(columns, "TERYT")
    local_id_column = _require_column(columns, "LOKALNYID")

    wgs_frame, centroids = _prepare_geometry(frame)
    for geometry in wgs_frame.geometry:
        if geometry.geom_type not in {"LineString", "MultiLineString"}:
            raise DataValidationError(
                "Warstwa drogowa może zawierać wyłącznie "
                "geometrię LineString lub MultiLineString"
            )

    road_vertices = densified_line_vertices(frame)
    records = []
    excluded_columns = {
        frame.geometry.name,
        teryt_column,
        local_id_column,
    }
    for position, (_, row) in enumerate(frame.iterrows()):
        area_code = normalize_teryt(row[teryt_column])
        local_id = _required_text(row[local_id_column], "LOKALNYID", position)
        properties = {
            str(column): _native_value(row[column])
            for column in frame.columns
            if column not in excluded_columns
        }
        vertices = road_vertices[position]
        latitudes = [lat for lat, _ in vertices]
        longitudes = [lon for _, lon in vertices]
        records.append(
            RoadRecord(
                id=f"road:{area_code}:{local_id}",
                area_code=area_code,
                source_class=object_class,
                properties=properties,
                geometry=wgs_frame.geometry.iloc[position].wkt,
                lat=float(centroids.iloc[position].y),
                lon=float(centroids.iloc[position].x),
                vertices=vertices,
                bbox_min_lat=min(latitudes),
                bbox_min_lon=min(longitudes),
                bbox_max_lat=max(latitudes),
                bbox_max_lon=max(longitudes),
            )
        )
    return records


def densified_line_vertices(
    frame: gpd.GeoDataFrame,
) -> list[tuple[tuple[float, float], ...]]:
    # Odległość od drogi liczona jest do wierzchołków, więc zagęszczamy
    # linie w metrycznym PL-1992, żeby odstęp między punktami był realny.
    metric = frame.geometry.to_crs(POLAND_CRS)
    densified = gpd.GeoSeries(
        shapely.segmentize(metric.values, ROAD_VERTEX_SPACING_M),
        index=frame.index,
        crs=POLAND_CRS,
    ).to_crs(WGS84)
    return [
        tuple(
            (float(lat), float(lon))
            for lon, lat in shapely.get_coordinates(geometry)
        )
        for geometry in densified
    ]


def _column_map(frame: gpd.GeoDataFrame) -> dict[str, object]:
    return {str(column).upper(): column for column in frame.columns}


def _require_column(columns: Mapping[str, object], name: str):
    if name not in columns:
        raise DataValidationError(f"Brak wymaganej kolumny {name}")
    return columns[name]


def _first_column(columns: Mapping[str, object], *names: str):
    for name in names:
        if name in columns:
            return columns[name]
    return None


def _prepare_geometry(
    frame: gpd.GeoDataFrame,
) -> tuple[gpd.GeoDataFrame, gpd.GeoSeries]:
    if frame.crs is None:
        raise DataValidationError("Źródło danych nie ma określonego CRS")
    if frame.geometry.isna().any() or frame.geometry.is_empty.any():
        raise DataValidationError("Źródło danych zawiera pustą geometrię")

    wgs_frame = frame.to_crs(WGS84)
    if frame.crs.is_geographic:
        metric_transformer = Transformer.from_crs(
            frame.crs, METRIC_CRS, always_xy=True
        )
        metric_geometries = [
            transform_geometry(
                _coordinate_transformer(metric_transformer), geometry
            )
            for geometry in frame.geometry
        ]
        metric_centroids = [geometry.centroid for geometry in metric_geometries]
    else:
        metric_frame = frame.to_crs(METRIC_CRS)
        metric_centroids = metric_frame.geometry.centroid

    transformer = Transformer.from_crs(
        METRIC_CRS, WGS84, always_xy=True
    )
    centroids = []
    for geometry in metric_centroids:
        longitude, latitude = transformer.transform(
            float(geometry.x), float(geometry.y)
        )
        centroids.append(Point(longitude, latitude))
    centroids = gpd.GeoSeries(centroids, index=frame.index, crs=WGS84)
    return wgs_frame, centroids


def _value(row, column):
    return None if column is None else row[column]


def _required_text(value: object, field_name: str, position: int) -> str:
    value = _native_value(value)
    if value is None or str(value).strip() == "":
        raise DataValidationError(
            f"Wiersz {position} ma pustą wymaganą wartość {field_name}"
        )
    return str(value).strip()


def _optional_text(value: object) -> str | None:
    value = _native_value(value)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_floor(value: object) -> int | None:
    value = _native_value(value)
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise DataValidationError(
            f"Niepoprawna liczba kondygnacji: {value!r}"
        ) from error
    if not number.is_integer():
        raise DataValidationError(
            f"Liczba kondygnacji musi być całkowita: {value!r}"
        )
    return int(number)


def _native_value(value: object):
    if value is None:
        return None
    try:
        missing = pd.isna(value)
        if isinstance(missing, bool) and missing:
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        try:
            value = value.item()
        except ValueError:
            pass
    return value


def _coordinate_transformer(transformer):
    def transform_coordinates(x, y, z=None):
        try:
            pairs = [
                transformer.transform(float(x_value), float(y_value))
                for x_value, y_value in zip(x, y)
            ]
        except TypeError:
            transformed_x, transformed_y = transformer.transform(
                float(x), float(y)
            )
            if z is None:
                return transformed_x, transformed_y
            return transformed_x, transformed_y, z

        if not pairs:
            return (), ()
        transformed_x, transformed_y = zip(*pairs)
        if z is None:
            return transformed_x, transformed_y
        return transformed_x, transformed_y, z

    return transform_coordinates
