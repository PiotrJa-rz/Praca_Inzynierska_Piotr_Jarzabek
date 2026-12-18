from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Literal

from .errors import AreaRegistryError


@dataclass(frozen=True)
class Area:
    code: str
    name: str
    level: Literal["powiat", "wojewodztwo"]
    parent_code: str | None = None


class AreaRegistry:
    def __init__(self, areas: list[Area]):
        self._areas = {(area.code, area.level): area for area in areas}

    @classmethod
    def from_file(cls, path: Path) -> "AreaRegistry":
        path = Path(path)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except OSError as error:
            raise AreaRegistryError(
                f"Nie można odczytać rejestru obszarów {path}: {error}"
            ) from error
        except json.JSONDecodeError as error:
            raise AreaRegistryError(
                f"Niepoprawny JSON rejestru obszarów {path}: {error}"
            ) from error

        raw_areas = payload.get("areas") if isinstance(payload, dict) else None
        if not isinstance(raw_areas, list):
            raise AreaRegistryError(
                f"Rejestr obszarów {path} musi zawierać listę 'areas'"
            )

        areas = []
        seen = set()
        for index, raw_area in enumerate(raw_areas):
            if not isinstance(raw_area, dict):
                raise AreaRegistryError(
                    f"Wpis obszaru {index} w {path} nie jest obiektem"
                )
            try:
                level = raw_area["level"]
                code = _normalize_code(raw_area["code"], level)
                name = str(raw_area["name"]).strip()
            except (KeyError, TypeError, ValueError) as error:
                raise AreaRegistryError(
                    f"Niepoprawny wpis obszaru {index} w {path}: {error}"
                ) from error

            if level not in ("powiat", "wojewodztwo"):
                raise AreaRegistryError(
                    f"Nieobsługiwany poziom obszaru {level!r} w {path}"
                )
            if not name:
                raise AreaRegistryError(f"Pusta nazwa obszaru {code} w {path}")

            parent_code = raw_area.get("parent_code")
            if level == "wojewodztwo":
                if parent_code is not None:
                    raise AreaRegistryError(
                        f"Województwo {code} nie może mieć parent_code"
                    )
            else:
                if parent_code is None:
                    parent_code = code[:2]
                parent_code = _normalize_code(parent_code, "wojewodztwo")
                if parent_code != code[:2]:
                    raise AreaRegistryError(
                        f"Powiat {code} ma niespójny parent_code {parent_code}"
                    )

            key = (code, level)
            if key in seen:
                raise AreaRegistryError(
                    f"Zduplikowany obszar {code} na poziomie {level}"
                )
            seen.add(key)
            areas.append(
                Area(
                    code=code,
                    name=name,
                    level=level,
                    parent_code=parent_code,
                )
            )

        registry = cls(areas)
        for area in areas:
            if area.level == "powiat" and (
                area.parent_code,
                "wojewodztwo",
            ) not in registry._areas:
                raise AreaRegistryError(
                    f"Brak województwa {area.parent_code} dla powiatu {area.code}"
                )
        return registry

    def hierarchy_for(self, county_code: str) -> tuple[Area, Area]:
        code = _normalize_code(county_code, "powiat")
        county = self._areas.get((code, "powiat"))
        if county is None:
            raise AreaRegistryError(
                f"Brak powiatu o kodzie TERYT {code} w rejestrze obszarów"
            )
        voivodeship = self._areas.get((county.parent_code, "wojewodztwo"))
        if voivodeship is None:
            raise AreaRegistryError(
                f"Brak województwa {county.parent_code} dla powiatu {code}"
            )
        return county, voivodeship


def _normalize_code(value: object, level: str) -> str:
    if isinstance(value, bool) or value is None:
        raise ValueError("kod musi być tekstem lub liczbą")
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError("kod liczbowy nie jest całkowity")
        value = int(value)
    code = str(value).strip()
    expected_length = 4 if level == "powiat" else 2
    if code.isdigit():
        code = code.zfill(expected_length)
    if not re.fullmatch(rf"\d{{{expected_length}}}", code):
        raise ValueError(
            f"kod {code!r} musi mieć {expected_length} cyfr"
        )
    return code
