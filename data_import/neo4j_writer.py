from collections.abc import Mapping, Sequence

from .areas import Area


AREA_QUERY = """
MERGE (p:Area {code: $county_code, level: "powiat"})
SET p.name = $county_name
MERGE (w:Area {code: $voivodeship_code, level: "wojewodztwo"})
SET w.name = $voivodeship_name
MERGE (p)-[:WITHIN]->(w)
"""

BUILDING_QUERY = """
UNWIND $rows AS row
MERGE (b:Building {id: row.id})
SET b.fobud = row.fobud,
    b.fsbud = row.fsbud,
    b.pfbud = row.pfbud,
    b.floors = row.floors,
    b.geometry = row.geometry,
    b.location = point({latitude: row.lat, longitude: row.lon})
WITH b, row
MATCH (p:Area {code: row.area_code, level: "powiat"})
MERGE (b)-[:WITHIN]->(p)
"""

POINT_QUERY = """
UNWIND $rows AS row
MERGE (n:PointObject {id: row.id})
SET n += row.properties,
    n.geometry = row.geometry,
    n.location = point({latitude: row.lat, longitude: row.lon})
WITH n, row
MATCH (p:Area {code: row.area_code, level: "powiat"})
MERGE (n)-[:WITHIN]->(p)
"""

ROAD_QUERY = """
UNWIND $rows AS row
MERGE (r:Road {id: row.id})
SET r += row.properties,
    r.source_class = row.source_class,
    r.geometry = row.geometry,
    r.location = point({latitude: row.lat, longitude: row.lon}),
    r.vertices = [vertex IN row.vertices | point({latitude: vertex[0], longitude: vertex[1]})],
    r.bbox_min = point({latitude: row.bbox_min_lat, longitude: row.bbox_min_lon}),
    r.bbox_max = point({latitude: row.bbox_max_lat, longitude: row.bbox_max_lon})
WITH r, row
MATCH (p:Area {code: row.area_code, level: "powiat"})
MERGE (r)-[:WITHIN]->(p)
"""

INDEX_QUERIES = (
    "CREATE INDEX building_id_lookup IF NOT EXISTS FOR (n:Building) ON (n.id)",
    "CREATE INDEX point_object_id_lookup IF NOT EXISTS "
    "FOR (n:PointObject) ON (n.id)",
    "CREATE INDEX road_id_lookup IF NOT EXISTS FOR (n:Road) ON (n.id)",
    "CREATE INDEX area_lookup IF NOT EXISTS FOR (n:Area) ON (n.code, n.level)",
    "CREATE POINT INDEX building_location IF NOT EXISTS "
    "FOR (n:Building) ON (n.location)",
    "CREATE POINT INDEX point_object_location IF NOT EXISTS "
    "FOR (n:PointObject) ON (n.location)",
    "CREATE POINT INDEX road_location IF NOT EXISTS "
    "FOR (n:Road) ON (n.location)",
    "CREATE INDEX street_id_lookup IF NOT EXISTS FOR (n:Street) ON (n.id)",
    "CREATE INDEX address_id_lookup IF NOT EXISTS FOR (n:Address) ON (n.id)",
    "CREATE POINT INDEX street_location IF NOT EXISTS "
    "FOR (n:Street) ON (n.location)",
    "CREATE POINT INDEX address_location IF NOT EXISTS "
    "FOR (n:Address) ON (n.location)",
)

STREET_QUERY = """
UNWIND $rows AS row
MERGE (s:Street {id: row.id})
SET s += row.properties,
    s.geometry = row.geometry,
    s.location = point({latitude: row.lat, longitude: row.lon}),
    s.vertices = [vertex IN row.vertices | point({latitude: vertex[0], longitude: vertex[1]})],
    s.bbox_min = point({latitude: row.bbox_min_lat, longitude: row.bbox_min_lon}),
    s.bbox_max = point({latitude: row.bbox_max_lat, longitude: row.bbox_max_lon})
WITH s, row
MATCH (p:Area {code: row.area_code, level: "powiat"})
MERGE (s)-[:WITHIN]->(p)
"""

ADDRESS_QUERY = """
UNWIND $rows AS row
MERGE (a:Address {id: row.id})
SET a += row.properties,
    a.geometry = row.geometry,
    a.location = point({latitude: row.lat, longitude: row.lon})
WITH a, row
MATCH (p:Area {code: row.area_code, level: "powiat"})
MERGE (a)-[:WITHIN]->(p)
"""

BUILDINGS_IN_AREA_QUERY = """
MATCH (b:Building)-[:WITHIN]->(:Area {code: $area_code, level: "powiat"})
RETURN b.id AS id, b.geometry AS geometry
"""

BUILDING_ADDRESS_QUERY = """
UNWIND $rows AS row
MATCH (b:Building {id: row.building_id})
SET b.address = row.address
WITH b, row
UNWIND row.address_ids AS address_id
MATCH (a:Address {id: address_id})
MERGE (b)-[:HAS_ADDRESS]->(a)
"""

AWAIT_INDEXES_QUERY = "CALL db.awaitIndexes($timeout)"
INDEX_TIMEOUT_SECONDS = 600


class Neo4jWriter:
    def __init__(self, driver, batch_size: int = 1000):
        if batch_size < 1:
            raise ValueError("batch_size musi być większy od zera")
        self.driver = driver
        self.batch_size = batch_size

    def ensure_indexes(self) -> None:
        # MERGE po id bez indeksu skanuje wszystkie węzły danej etykiety,
        # więc bez tego import spowalnia wraz z rozmiarem bazy.
        with self.driver.session() as session:
            for query in INDEX_QUERIES:
                session.execute_write(lambda tx, q=query: tx.run(q))
            session.execute_write(
                lambda tx: tx.run(
                    AWAIT_INDEXES_QUERY,
                    timeout=INDEX_TIMEOUT_SECONDS,
                )
            )

    def write_area_hierarchy(self, county: Area, voivodeship: Area) -> None:
        def write(tx):
            tx.run(
                AREA_QUERY,
                county_code=county.code,
                county_name=county.name,
                voivodeship_code=voivodeship.code,
                voivodeship_name=voivodeship.name,
            )

        with self.driver.session() as session:
            session.execute_write(write)

    def write_buildings(
        self, rows: Sequence[Mapping[str, object]]
    ) -> None:
        self._write_batches(BUILDING_QUERY, rows)

    def write_points(self, rows: Sequence[Mapping[str, object]]) -> None:
        self._write_batches(POINT_QUERY, rows)

    def write_roads(self, rows: Sequence[Mapping[str, object]]) -> None:
        self._write_batches(ROAD_QUERY, rows)

    def write_streets(self, rows: Sequence[Mapping[str, object]]) -> None:
        self._write_batches(STREET_QUERY, rows)

    def write_addresses(self, rows: Sequence[Mapping[str, object]]) -> None:
        self._write_batches(ADDRESS_QUERY, rows)

    def link_building_addresses(
        self, rows: Sequence[Mapping[str, object]]
    ) -> None:
        self._write_batches(BUILDING_ADDRESS_QUERY, rows)

    def read_area_buildings(self, area_code: str) -> list[tuple[str, str]]:
        def read(tx):
            return [
                (record["id"], record["geometry"])
                for record in tx.run(BUILDINGS_IN_AREA_QUERY, area_code=area_code)
            ]

        with self.driver.session() as session:
            return session.execute_read(read)

    def _write_batches(
        self,
        query: str,
        rows: Sequence[Mapping[str, object]],
    ) -> None:
        if not rows:
            return
        for start in range(0, len(rows), self.batch_size):
            batch = [dict(row) for row in rows[start : start + self.batch_size]]

            def write(tx, current_batch=batch):
                tx.run(query, rows=current_batch)

            with self.driver.session() as session:
                session.execute_write(write)
