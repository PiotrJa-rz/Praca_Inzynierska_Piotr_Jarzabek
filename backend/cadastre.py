"""Parcels and cadastral buildings from GUGiK services (UUG geocoder + ULDK).

Nothing is imported into Neo4j: the geocoder turns an address into a point
and ULDK returns the parcel or building at that point (or by parcel number).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import json
import re
from typing import Callable
import urllib.parse
import urllib.request

import shapely


UUG_URL = "https://services.gugik.gov.pl/uug/"
ULDK_URL = "https://uldk.gugik.gov.pl/"
ULDK_FIELDS = "id,voivodeship,county,commune,region,parcel,geom_wkt"
MAX_PARCELS = 20
_TIMEOUT_SECONDS = 20
_MAX_TEXT_LENGTH = 80
_PARCEL_NUMBER = re.compile(r"^[0-9]+[A-Za-z]?(/[0-9]+[A-Za-z]?)*$")
_HOUSE_NUMBER = re.compile(r"^[0-9]+[A-Za-z]?(/[0-9]+[A-Za-z]?)?$")
_STREET_PREFIXES = (("ulica ", "ul. "), ("aleja ", "al. "), ("plac ", "pl. "))
# Identyfikator działki: TERYT gminy_rodzaj.obręb.[arkusz.]numer, np.
# 022602_1.0003.59, 146509_8.0919.33/1, 146509_8.0919.AR_12.33/1.
_PARCEL_ID_BODY = (
    r"\d{6}_\d\.\d{4}\.(?:AR_\d+\.)?\d+[A-Za-z]?(?:/\d+[A-Za-z]?)*"
)
_PARCEL_ID = re.compile(rf"^{_PARCEL_ID_BODY}$")
_PARCEL_ID_IN_TEXT = re.compile(rf"(?<![\w.]){_PARCEL_ID_BODY}(?![\w/])")

CADASTRE_TARGETS = {"Parcel": "parcel", "CadastralBuilding": "building"}


class CadastrePlanError(ValueError):
    """The model returned an unusable parcel or building request."""


class CadastreServiceError(RuntimeError):
    """A GUGiK service could not be reached or answered unexpectedly."""


@dataclass(frozen=True)
class AddressQuery:
    locality: str
    street: str | None
    number: str

    def label(self) -> str:
        place = f"{self.street} {self.number}" if self.street else self.number
        return f"{place}, {self.locality}" if self.street else f"{self.locality} {place}"


@dataclass(frozen=True)
class CadastrePlan:
    kind: str
    address: AddressQuery | None = None
    parcel_number: str | None = None
    region: str | None = None
    locality: str | None = None
    parcel_id: str | None = None
    # „Co stoi na działce” — do działki dołączamy budynki i budowle z Neo4j.
    contents: bool = False


@dataclass(frozen=True)
class CadastreResult:
    results: list[dict]
    notice: str | None = None


def _text(value: object, name: str, required: bool = True) -> str | None:
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip():
        raise CadastrePlanError(f"{name} must be a non-empty string")
    value = value.strip()
    if len(value) > _MAX_TEXT_LENGTH:
        raise CadastrePlanError(f"{name} is too long")
    return value


def _check_keys(value: dict, allowed: set[str], name: str) -> None:
    if not isinstance(value, dict):
        raise CadastrePlanError(f"{name} must be an object")
    unexpected = set(value) - allowed
    if unexpected:
        raise CadastrePlanError(f"Unknown {name} fields: {', '.join(sorted(unexpected))}")


def parse_cadastre_plan(raw_response: str) -> CadastrePlan | None:
    """Return a cadastral plan, or None when the plan is meant for Neo4j."""
    try:
        data = json.loads(raw_response)
    except (TypeError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("target") not in CADASTRE_TARGETS:
        return None

    kind = CADASTRE_TARGETS[data["target"]]
    _check_keys(data, {"target", "address", "parcel", "contents"}, "plan")
    contents = data.get("contents", False)
    if not isinstance(contents, bool):
        raise CadastrePlanError("contents must be true or false")
    if contents and kind != "parcel":
        raise CadastrePlanError("contents is only available for parcels")
    plan = _parse_location(data, kind)
    return replace(plan, contents=contents)


def _misplaced_parcel_number(address: object) -> dict | None:
    """Model sometimes puts a parcel number into ``address``.

    A region key, or a number with a slash and no street (1484/24), cannot
    be a postal address, so it is read as a parcel number instead.
    """
    if not isinstance(address, dict) or address.get("street"):
        return None
    number = address.get("number")
    if "region" not in address and not (isinstance(number, str) and "/" in number):
        return None
    return {
        key: address[key]
        for key in ("number", "region", "locality")
        if address.get(key) is not None
    }


def _parse_location(data: dict, kind: str) -> CadastrePlan:
    parcel_from_address = (
        _misplaced_parcel_number(data.get("address")) if kind == "parcel" else None
    )
    if parcel_from_address is not None:
        data = {**data, "address": None, "parcel": parcel_from_address}
    if data.get("address") is not None:
        address = data["address"]
        _check_keys(address, {"locality", "street", "number"}, "address")
        number = _text(address.get("number"), "address.number")
        if not _HOUSE_NUMBER.fullmatch(number):
            raise CadastrePlanError("address.number is not a house number")
        return CadastrePlan(
            kind=kind,
            address=AddressQuery(
                locality=_text(address.get("locality"), "address.locality"),
                street=_text(address.get("street"), "address.street", required=False),
                number=number,
            ),
        )

    if kind == "parcel" and data.get("parcel") is not None:
        parcel = data["parcel"]
        _check_keys(parcel, {"id", "number", "region", "locality"}, "parcel")
        if parcel.get("id") is not None:
            parcel_id = _text(parcel.get("id"), "parcel.id")
            if not _PARCEL_ID.fullmatch(parcel_id):
                raise CadastrePlanError("parcel.id is not a parcel identifier")
            return CadastrePlan(kind=kind, parcel_id=parcel_id)
        number = _text(parcel.get("number"), "parcel.number")
        if not _PARCEL_NUMBER.fullmatch(number):
            raise CadastrePlanError("parcel.number is not a parcel number")
        region = _text(parcel.get("region"), "parcel.region", required=False)
        locality = _text(parcel.get("locality"), "parcel.locality", required=False)
        if region is None and locality is None:
            raise CadastrePlanError("parcel needs region or locality")
        return CadastrePlan(
            kind=kind, parcel_number=number, region=region, locality=locality
        )

    raise CadastrePlanError("Cadastral plan needs an address or a parcel number")


def serialize_cadastre_plan(plan: CadastrePlan) -> str:
    target = next(name for name, kind in CADASTRE_TARGETS.items() if kind == plan.kind)
    payload: dict[str, object] = {"target": target}
    if plan.address is not None:
        payload["address"] = {
            "locality": plan.address.locality,
            "street": plan.address.street,
            "number": plan.address.number,
        }
    else:
        payload["parcel"] = {
            key: value
            for key, value in (
                ("id", plan.parcel_id),
                ("number", plan.parcel_number),
                ("region", plan.region),
                ("locality", plan.locality),
            )
            if value is not None
        }
    if plan.contents:
        payload["contents"] = True
    return json.dumps(payload, ensure_ascii=False)


_CONTENTS_CUES = re.compile(
    r"co\s+(?:tam\s+)?(?:stoi|jest|znajduje\s+si[eę]|si[eę]\s+znajduje)"
    r"|jakie\s+(?:budynki|obiekty|budowle)"
    r"|zabudow",
    re.IGNORECASE,
)


def wants_parcel_contents(text: str) -> bool:
    """True when the user asks what stands on a parcel, not for the parcel."""
    return bool(_CONTENTS_CUES.search(text or ""))


def find_parcel_id(text: str) -> str | None:
    """Return a full parcel identifier typed by the user, if any."""
    match = _PARCEL_ID_IN_TEXT.search(text or "")
    return match.group(0) if match else None


def parse_uldk_rows(text: str) -> list[list[str]]:
    """ULDK answers with a status line followed by ``|``-separated rows."""
    lines = [line.strip() for line in (text or "").strip().splitlines()]
    if not lines or lines[0].startswith("-1"):
        return []
    return [line.split("|") for line in lines[1:] if line]


def _fetch_text(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "praca-inzynierska"})
    with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
        return response.read().decode("utf-8", "replace")


def _short_street(street: str) -> str:
    for prefix, short in _STREET_PREFIXES:
        if street.lower().startswith(prefix):
            return short + street[len(prefix):]
    return street


class CadastreService:
    def __init__(self, fetch: Callable[[str], object] | None = None):
        self.fetch = fetch or _fetch_text

    def _get(self, url: str) -> object:
        try:
            return self.fetch(url)
        except CadastreServiceError:
            raise
        except Exception as error:
            raise CadastreServiceError(f"Usługa GUGiK nie odpowiada: {error}") from error

    def _uldk(self, request: str, **parameters: str) -> list[list[str]]:
        query = "&".join(
            f"{name}={urllib.parse.quote(value, safe=',')}"
            for name, value in parameters.items()
        )
        url = (
            f"{ULDK_URL}?request={request}&{query}"
            f"&result={ULDK_FIELDS}&srid=4326"
        )
        text = self._get(url)
        if not isinstance(text, str):
            raise CadastreServiceError("ULDK zwróciło nieoczekiwaną odpowiedź")
        return parse_uldk_rows(text)

    def geocode(self, address: AddressQuery) -> dict | None:
        text = f"{address.locality}, {address.street} {address.number}" if address.street \
            else f"{address.locality} {address.number}"
        response = self._get(
            f"{UUG_URL}?request=GetAddress&address={urllib.parse.quote(text, safe='')}"
        )
        if isinstance(response, (str, bytes)):
            try:
                response = json.loads(response)
            except json.JSONDecodeError as error:
                raise CadastreServiceError("Geokoder zwrócił niepoprawny JSON") from error
        results = response.get("results") if isinstance(response, dict) else None
        if not results:
            return None
        first = results.get("1") if isinstance(results, dict) else results[0]
        street = first.get("street")
        place = f"{_short_street(street)} {first.get('number')}" if street \
            else f"{first.get('city')} {first.get('number')}"
        return {
            "x": str(first["x"]),
            "y": str(first["y"]),
            "label": f"{place}, {first.get('city')}" if street else place,
        }

    @staticmethod
    def _row(fields: list[str], kind: str, address: str | None = None) -> dict:
        identifier, voivodeship, county, commune, region, number, wkt = fields[:7]
        geometry = wkt.split(";", 1)[1] if wkt.upper().startswith("SRID=") else wkt
        centroid = shapely.from_wkt(geometry).centroid
        row = {
            "kind": kind,
            "id": identifier,
            "region": region,
            "commune": commune,
            "county": county,
            "voivodeship": voivodeship,
            "geometry": geometry,
            "lat": centroid.y,
            "lon": centroid.x,
            "address": address,
        }
        row["parcel" if kind == "parcel" else "building"] = number
        return row

    def parcel_at(self, lat: float, lon: float) -> dict | None:
        rows = self._uldk("GetParcelByXY", xy=f"{lon},{lat},4326")
        return self._row(rows[0], "parcel") if rows else None

    def lookup(self, plan: CadastrePlan) -> CadastreResult:
        if plan.address is not None:
            geocoded = self.geocode(plan.address)
            if geocoded is None:
                return CadastreResult(
                    [],
                    f"Nie znalazłem adresu {plan.address.label()} w rejestrze adresów.",
                )
            request = "GetParcelByXY" if plan.kind == "parcel" else "GetBuildingByXY"
            kind = "parcel" if plan.kind == "parcel" else "cadastral_building"
            rows = self._uldk(request, xy=f"{geocoded['x']},{geocoded['y']}")
            if not rows:
                what = "działki ewidencyjnej" if plan.kind == "parcel" \
                    else "budynku w ewidencji gruntów"
                return CadastreResult(
                    [], f"Pod adresem {geocoded['label']} nie znalazłem {what}."
                )
            return CadastreResult([self._row(rows[0], kind, geocoded["label"])])

        if plan.parcel_id is not None:
            rows = self._uldk("GetParcelByIdOrNr", id=plan.parcel_id)
            if not rows:
                return CadastreResult(
                    [],
                    f"Nie znalazłem działki o identyfikatorze {plan.parcel_id}.",
                )
            return CadastreResult([self._row(rows[0], "parcel")])

        place = plan.region or plan.locality
        rows = self._uldk("GetParcelByIdOrNr", id=f"{place} {plan.parcel_number}")
        if not rows:
            where = f"w obrębie {plan.region}" if plan.region \
                else f"w miejscowości {plan.locality}"
            return CadastreResult(
                [], f"Nie znalazłem działki {plan.parcel_number} {where}."
            )
        return CadastreResult(
            [self._row(fields, "parcel") for fields in rows[:MAX_PARCELS]]
        )
