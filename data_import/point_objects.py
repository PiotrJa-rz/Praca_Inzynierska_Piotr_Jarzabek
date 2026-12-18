import geopandas as gpd

from .transform import PointObjectRecord, build_point_records


class ObiektPunktowy:
    object_class = "PointObject"

    def records_from_frame(
        self,
        frame: gpd.GeoDataFrame,
        area_code: str | None = None,
    ) -> list[PointObjectRecord]:
        return build_point_records(
            frame,
            self.object_class,
            area_code=area_code,
        )


class ObiektPunktowyBudowlaTechniczna(ObiektPunktowy):
    object_class = "OT_BUWT_P"
