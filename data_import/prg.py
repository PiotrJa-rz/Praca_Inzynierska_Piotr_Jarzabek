"""Streets and address points from the PRG register (OGC API Features)."""

from collections import defaultdict
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import time
from typing import Callable, Iterable, Iterator, Mapping, Sequence
import urllib.error
import urllib.request

import geopandas as gpd
from neo4j import GraphDatabase
import shapely
from shapely.geometry import Point, shape

from .areas import AreaRegistry
from .errors import DataImportError
from .neo4j_writer import Neo4jWriter
from .transform import POLAND_CRS, WGS84, densified_line_vertices, normalize_teryt


ADDRESS_API_URL = "https://ogcapi.geoportal.gov.pl/res/ims/maps/prg_ad/apiFeatures"
BOUNDARY_API_URL = "https://ogcapi.geoportal.gov.pl/res/ims/maps/PRG/apiFeatures"
DEFAULT_BBOXES = Path(__file__).resolve().parents[1] / "data" / "area_bboxes.json"
PAGE_LIMIT = 100
BUILDING_MATCH_DISTANCE_M = 10
_FETCH_ATTEMPTS = 3
_FETCH_TIMEOUT_SECONDS = 120


@dataclass(frozen=True)
class StreetRecord:
    id: str
    area_code: str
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


@dataclass(frozen=True)
class AddressRecord:
    id: str
    area_code: str
    properties: Mapping[str, object]
    geometry: str
    lat: float
    lon: float

    def as_row(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class AddressImportSummary:
    area_code: str
    streets: int
    addresses: int
    linked_buildings: int


def fetch_json(url: str) -> dict:
    for attempt in range(1, _FETCH_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(url, timeout=_FETCH_TIMEOUT_SECONDS) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            if attempt == _FETCH_ATTEMPTS:
                raise DataImportError(
                    f"Nie udało się pobrać {url}: {error}"
                ) from error
            time.sleep(2 * attempt)
    raise AssertionError("unreachable")


def iter_features(
    base_url: str,
    collection: str,
    bbox: Sequence[float] | None = None,
    fetch: Callable[[str], dict] | None = None,
) -> Iterator[dict]:
    """Yield every feature of a collection, following the ``next`` links."""
    fetch = fetch or fetch_json
    url = f"{base_url}/collections/{collection}/items?f=json&limit={PAGE_LIMIT}"
    if bbox is not None:
        url += "&bbox=" + ",".join(str(float(value)) for value in bbox)
    while url:
        page = fetch(url)
        yield from page.get("features", [])
        url = next(
            (
                link["href"]
                for link in page.get("links", [])
                if link.get("rel") == "next"
            ),
            None,
        )


def generate_area_bboxes(
    output_path: Path,
    base_url: str = BOUNDARY_API_URL,
    fetch: Callable[[str], dict] | None = None,
) -> dict[str, object]:
    """Save [min_lon, min_lat, max_lon, max_lat] of every county boundary."""
    bboxes = {}
    for feature in iter_features(base_url, "GranicaPowiatu", fetch=fetch):
        code = normalize_teryt(feature["properties"]["kod"])
        bboxes[code] = list(shape(feature["geometry"]).bounds)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(dict(sorted(bboxes.items())), indent=1) + "\n",
        encoding="utf-8",
    )
    return {"output": str(output_path), "areas": len(bboxes)}


def _county_features(features: Iterable[dict], area_code: str) -> list[dict]:
    return [
        feature
        for feature in features
        if str(feature["properties"].get("terytGminy") or "")[:4] == area_code
    ]


def build_street_records(
    features: Iterable[dict],
    area_code: str,
) -> list[StreetRecord]:
    selected = _county_features(features, area_code)
    if not selected:
        return []

    frame = gpd.GeoDataFrame.from_features(selected, crs=WGS84)
    vertices_by_street = densified_line_vertices(frame)
    centroids = frame.geometry.to_crs(POLAND_CRS).centroid.to_crs(WGS84)
    records = []
    for position, feature in enumerate(selected):
        properties = feature["properties"]
        vertices = vertices_by_street[position]
        latitudes = [lat for lat, _ in vertices]
        longitudes = [lon for _, lon in vertices]
        records.append(
            StreetRecord(
                id=f"street:{area_code}:{properties['idLokalny']}",
                area_code=area_code,
                properties={
                    "name": properties.get("nazwaUlicy"),
                    "locality": properties.get("nazwaMiejscowosci"),
                    "street_type": properties.get("rodzaj"),
                    "gmina_teryt": properties.get("terytGminy"),
                    "simc": properties.get("idSIMCNazwyMiejscowosci"),
                    "ulic": properties.get("idULICNazwyUlicy"),
                },
                geometry=frame.geometry.iloc[position].wkt,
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


def _address_label(street, number, locality) -> str:
    place = " ".join(str(part) for part in (street or locality, number) if part)
    if street and locality:
        return f"{place}, {locality}"
    return place


def build_address_records(
    features: Iterable[dict],
    area_code: str,
) -> list[AddressRecord]:
    records = []
    for feature in _county_features(features, area_code):
        properties = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"][:2]
        street = properties.get("nazwaUlicy")
        number = properties.get("numerPorzadkowy")
        locality = properties.get("nazwaMiejscowosci")
        records.append(
            AddressRecord(
                id=f"address:{area_code}:{properties['idLokalny']}",
                area_code=area_code,
                properties={
                    "street": street,
                    "number": number,
                    "locality": locality,
                    "postal_code": properties.get("kodPocztowy"),
                    "gmina_teryt": properties.get("terytGminy"),
                    "simc": properties.get("idSIMCNazwyMiejscowosci"),
                    "ulic": properties.get("idULICNazwyUlicy"),
                    "label": _address_label(street, number, locality),
                },
                geometry=Point(lon, lat).wkt,
                lat=float(lat),
                lon=float(lon),
            )
        )
    return records


def match_addresses_to_buildings(
    addresses: Sequence[AddressRecord],
    buildings: Sequence[tuple[str, str]],
    max_distance_m: float = BUILDING_MATCH_DISTANCE_M,
) -> dict[str, str]:
    """Assign each address to the building containing it, or the nearest one.

    Address points are sometimes placed just outside the footprint, so an
    address without a containing building goes to the nearest building
    within ``max_distance_m`` metres (measured in PL-1992).
    """
    parsed = [
        (building_id, shapely.from_wkt(wkt, on_invalid="ignore"))
        for building_id, wkt in buildings
        if wkt
    ]
    parsed = [(building_id, geometry) for building_id, geometry in parsed if geometry is not None]
    if not addresses or not parsed:
        return {}

    building_ids = [building_id for building_id, _ in parsed]
    polygons = gpd.GeoSeries(
        [geometry for _, geometry in parsed], crs=WGS84
    ).to_crs(POLAND_CRS)
    points = gpd.GeoSeries(
        [Point(address.lon, address.lat) for address in addresses], crs=WGS84
    ).to_crs(POLAND_CRS)
    tree = shapely.STRtree(polygons.values)

    matches = {}
    inside_points, inside_buildings = tree.query(points.values, predicate="within")
    for point_index, building_index in zip(inside_points, inside_buildings):
        matches.setdefault(addresses[point_index].id, building_ids[building_index])

    unmatched = [
        index for index, address in enumerate(addresses) if address.id not in matches
    ]
    if unmatched:
        near_points, near_buildings = tree.query_nearest(
            points.values[unmatched],
            max_distance=max_distance_m,
        )
        for point_index, building_index in zip(near_points, near_buildings):
            address_id = addresses[unmatched[point_index]].id
            matches.setdefault(address_id, building_ids[building_index])
    return matches


def _building_address_rows(
    addresses: Sequence[AddressRecord],
    matches: Mapping[str, str],
) -> list[dict[str, object]]:
    by_building = defaultdict(list)
    for address in addresses:
        building_id = matches.get(address.id)
        if building_id is not None:
            by_building[building_id].append(address)
    return [
        {
            "building_id": building_id,
            "address_ids": [address.id for address in linked],
            "address": "; ".join(address.properties["label"] for address in linked),
        }
        for building_id, linked in sorted(by_building.items())
    ]


def _load_bbox(bboxes_path: Path, area_code: str) -> list[float]:
    hint = "Uruchom najpierw: python main.py generate-area-bboxes"
    try:
        bboxes = json.loads(Path(bboxes_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise DataImportError(
            f"Nie można odczytać {bboxes_path}: {error}. {hint}"
        ) from error
    bbox = bboxes.get(area_code)
    if bbox is None:
        raise DataImportError(
            f"Brak prostokąta dla powiatu {area_code} w {bboxes_path}. {hint}"
        )
    return bbox


def import_addresses(
    area_code: str,
    areas_path: Path,
    bboxes_path: Path = DEFAULT_BBOXES,
    neo4j_uri: str | None = None,
    neo4j_user: str | None = None,
    neo4j_password: str | None = None,
    base_url: str = ADDRESS_API_URL,
    fetch: Callable[[str], dict] | None = None,
    driver_factory: Callable | None = None,
    batch_size: int = 1000,
    link_buildings: bool = True,
) -> AddressImportSummary:
    code = normalize_teryt(area_code)
    county, voivodeship = AreaRegistry.from_file(Path(areas_path)).hierarchy_for(code)
    bbox = _load_bbox(bboxes_path, code)

    streets = build_street_records(
        iter_features(base_url, "Ulica", bbox=bbox, fetch=fetch), code
    )
    addresses = build_address_records(
        iter_features(base_url, "PunktAdresowy", bbox=bbox, fetch=fetch), code
    )

    uri = neo4j_uri or os.getenv("NEO4J_URI", "bolt://neo4j:7687")
    user = neo4j_user or os.getenv("NEO4J_USER", "neo4j")
    password = neo4j_password or os.getenv("NEO4J_PASSWORD", "Piotris123")
    factory = driver_factory or GraphDatabase.driver
    driver = factory(uri, auth=(user, password))
    writer = Neo4jWriter(driver, batch_size=batch_size)
    try:
        writer.ensure_indexes()
        writer.write_area_hierarchy(county, voivodeship)
        writer.write_streets([record.as_row() for record in streets])
        writer.write_addresses([record.as_row() for record in addresses])
        link_rows = []
        if link_buildings:
            matches = match_addresses_to_buildings(
                addresses, writer.read_area_buildings(code)
            )
            link_rows = _building_address_rows(addresses, matches)
            writer.link_building_addresses(link_rows)
    finally:
        driver.close()

    return AddressImportSummary(
        area_code=code,
        streets=len(streets),
        addresses=len(addresses),
        linked_buildings=len(link_rows),
    )
