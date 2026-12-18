"""What stands on a parcel: BDOT10k objects from Neo4j inside a ULDK outline.

Neo4j only narrows the search with the point index (the parcel's bounding
box plus a margin); the exact test runs in shapely in PL-1992:
a building counts when at least 20% of its footprint lies on the parcel,
a technical structure when its point lies inside the parcel.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Callable

import geopandas as gpd
import shapely
from shapely.geometry import Point


METRES_PER_DEGREE = 111_320
CANDIDATE_MARGIN_M = 50
NEARBY_DATA_MARGIN_M = 500
MIN_BUILDING_OVERLAP = 0.2
_WGS84 = "EPSG:4326"
_POLAND = "EPSG:2180"

_BBOX = """point.withinBBox(
    n.location,
    point({latitude: $min_lat, longitude: $min_lon}),
    point({latitude: $max_lat, longitude: $max_lon})
)"""

BUILDINGS_ON_PARCEL_QUERY = f"""MATCH (n:Building)
WHERE {_BBOX}
RETURN n.id AS id, n.fobud AS fobud, n.fsbud AS fsbud, n.floors AS floors,
       n.address AS address, n.geometry AS geometry,
       n.location.latitude AS lat, n.location.longitude AS lon"""

POINTS_ON_PARCEL_QUERY = f"""MATCH (n:PointObject)
WHERE {_BBOX}
RETURN n.id AS id, n.RODZAJ AS RODZAJ, n.WYSOKOSC AS WYSOKOSC,
       n.location.latitude AS lat, n.location.longitude AS lon"""

NEARBY_BUILDINGS_QUERY = f"""MATCH (n:Building)
WHERE {_BBOX}
RETURN 1 AS found
LIMIT 1"""


@dataclass
class ParcelContents:
    buildings: list[dict] = field(default_factory=list)
    points: list[dict] = field(default_factory=list)
    has_data: bool = True
    cypher: str = ""
    parameters: dict = field(default_factory=dict)


def _bbox_parameters(bounds: tuple[float, float, float, float], margin_m: float) -> dict:
    min_lon, min_lat, max_lon, max_lat = bounds
    lat_margin = margin_m / METRES_PER_DEGREE
    lon_margin = margin_m / (METRES_PER_DEGREE * math.cos(math.radians(max_lat)))
    return {
        "min_lat": min_lat - lat_margin,
        "min_lon": min_lon - lon_margin,
        "max_lat": max_lat + lat_margin,
        "max_lon": max_lon + lon_margin,
    }


def _to_poland(geometries: list) -> list:
    return list(gpd.GeoSeries(geometries, crs=_WGS84).to_crs(_POLAND).values)


def find_objects_on_parcel(
    parcel_wkt: str,
    run: Callable[[str, dict], list[dict]],
) -> ParcelContents:
    """Return buildings and structures on the parcel; ``run`` executes Cypher."""
    parcel = shapely.from_wkt(parcel_wkt)
    parcel_metric = _to_poland([parcel])[0]
    # Oba zapytania dostają ten sam prostokąt z zapasem — dokładny test
    # (obrys, punkt w działce) i tak robimy niżej w shapely.
    parameters = _bbox_parameters(parcel.bounds, CANDIDATE_MARGIN_M)

    building_rows = run(BUILDINGS_ON_PARCEL_QUERY, parameters)
    point_rows = run(POINTS_ON_PARCEL_QUERY, parameters)

    buildings = []
    footprints = [
        (row, shapely.from_wkt(row["geometry"], on_invalid="ignore"))
        for row in building_rows
        if row.get("geometry")
    ]
    footprints = [(row, shape) for row, shape in footprints if shape is not None]
    if footprints:
        metric_shapes = _to_poland([shape for _, shape in footprints])
        for (row, _), shape in zip(footprints, metric_shapes):
            if shape.area <= 0:
                continue
            overlap = shape.intersection(parcel_metric).area / shape.area
            if overlap >= MIN_BUILDING_OVERLAP:
                buildings.append({**row, "kind": "building", "overlap": round(overlap, 2)})
    buildings.sort(key=lambda building: -building["overlap"])

    points = [
        {**row, "kind": "point_object"}
        for row in point_rows
        if row.get("lat") is not None
        and row.get("lon") is not None
        and parcel.covers(Point(row["lon"], row["lat"]))
    ]

    has_data = bool(building_rows or point_rows)
    if not has_data:
        # Pusta działka czy brak zaimportowanych danych w tej okolicy?
        nearby = run(
            NEARBY_BUILDINGS_QUERY, _bbox_parameters(parcel.bounds, NEARBY_DATA_MARGIN_M)
        )
        has_data = bool(nearby)

    return ParcelContents(
        buildings=buildings,
        points=points,
        has_data=has_data,
        cypher=f"{BUILDINGS_ON_PARCEL_QUERY}\n\n{POINTS_ON_PARCEL_QUERY}",
        parameters=parameters,
    )
