import csv
from dataclasses import dataclass
import json
from pathlib import Path

from .areas import Area, AreaRegistry
from .errors import DataImportError


EXPECTED_VOIVODESHIPS = 16
EXPECTED_COUNTIES = 380


@dataclass(frozen=True)
class AreaGenerationSummary:
    output_path: Path
    voivodeships: int
    counties: int


def parse_terc(path: Path) -> list[Area]:
    path = Path(path)
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter=";")
            headers = {
                _header_name(header): header
                for header in reader.fieldnames or []
                if header is not None
            }
            missing = {"WOJ", "POW", "GMI", "NAZWA"} - set(headers)
            if missing:
                raise DataImportError(
                    f"Plik TERC {path} nie ma kolumn: "
                    f"{', '.join(sorted(missing))}"
                )

            areas = []
            seen = set()
            for row_number, raw_row in enumerate(reader, start=2):
                row = {
                    name: _clean(raw_row.get(original))
                    for name, original in headers.items()
                }
                woj = row.get("WOJ")
                powiat = row.get("POW")
                gmina = row.get("GMI")
                if not woj:
                    if not any(row.values()):
                        continue
                    raise DataImportError(
                        f"Wiersz {row_number} w TERC {path} ma pusty kod WOJ"
                    )

                woj_code = _normalize_component(woj, 2, "WOJ", path, row_number)
                if not powiat and not gmina:
                    code = woj_code
                    level = "wojewodztwo"
                    parent_code = None
                elif powiat and not gmina:
                    pow_code = _normalize_component(
                        powiat, 2, "POW", path, row_number
                    )
                    code = woj_code + pow_code
                    level = "powiat"
                    parent_code = woj_code
                else:
                    continue

                name = _display_name(row.get("NAZWA") or "")
                if not name:
                    raise DataImportError(
                        f"Wiersz {row_number} w TERC {path} ma pustą nazwę"
                    )
                if (code, level) in seen:
                    raise DataImportError(
                        f"Zduplikowany kod {code} w TERC {path}"
                    )
                seen.add((code, level))
                areas.append(
                    Area(
                        code=code,
                        name=name,
                        level=level,
                        parent_code=parent_code,
                    )
                )
    except OSError as error:
        raise DataImportError(
            f"Nie można odczytać pliku TERC {path}: {error}"
        ) from error
    except csv.Error as error:
        raise DataImportError(
            f"Niepoprawny CSV TERC {path}: {error}"
        ) from error

    return areas


def generate_areas_from_terc(
    terc_path: Path,
    output_path: Path,
) -> AreaGenerationSummary:
    terc_path = Path(terc_path)
    output_path = Path(output_path)
    areas = parse_terc(terc_path)
    voivodeships = [area for area in areas if area.level == "wojewodztwo"]
    counties = [area for area in areas if area.level == "powiat"]
    if len(voivodeships) != EXPECTED_VOIVODESHIPS or len(counties) != EXPECTED_COUNTIES:
        raise DataImportError(
            f"Plik TERC {terc_path} musi zawierać "
            f"{EXPECTED_VOIVODESHIPS} województw i {EXPECTED_COUNTIES} "
            f"powiatów; znaleziono {len(voivodeships)} i {len(counties)}"
        )

    areas = sorted(
        areas,
        key=lambda area: (0 if area.level == "wojewodztwo" else 1, area.code),
    )
    payload = {
        "areas": [
            {
                "code": area.code,
                "name": area.name,
                "level": area.level,
                **(
                    {"parent_code": area.parent_code}
                    if area.parent_code is not None
                    else {}
                ),
            }
            for area in areas
        ]
    }
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as error:
        raise DataImportError(
            f"Nie można zapisać rejestru obszarów {output_path}: {error}"
        ) from error

    AreaRegistry.from_file(output_path)
    return AreaGenerationSummary(
        output_path=output_path,
        voivodeships=len(voivodeships),
        counties=len(counties),
    )


def _header_name(value: str) -> str:
    return str(value).replace("\ufeff", "").strip().upper().replace(" ", "")


def _clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def _normalize_component(
    value: str,
    length: int,
    field_name: str,
    path: Path,
    row_number: int,
) -> str:
    if not value.isdigit():
        raise DataImportError(
            f"Wiersz {row_number} w TERC {path} ma niepoprawny kod "
            f"{field_name}: {value!r}"
        )
    normalized = value.zfill(length)
    if len(normalized) != length:
        raise DataImportError(
            f"Wiersz {row_number} w TERC {path} ma niepoprawny kod "
            f"{field_name}: {value!r}"
        )
    return normalized


def _display_name(value: str) -> str:
    if value.isupper():
        return value.title()
    if value and value[0].islower():
        return value[0].upper() + value[1:]
    return value
