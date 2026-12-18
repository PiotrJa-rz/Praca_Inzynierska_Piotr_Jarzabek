from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
import json
import math
import re
from numbers import Real
import unicodedata

from backend.query import CypherQuery
from backend.schema import GraphSchema


IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
ALLOWED_OPERATORS = frozenset(
    {
        "equals",
        "contains",
        "starts_with",
        "token_equals",
        "gt",
        "gte",
        "lt",
        "lte",
    }
)
STRING_OPERATORS = frozenset({"contains", "starts_with", "token_equals"})
STRING_TYPES = frozenset({"STRING", "TEXT"})
NUMBER_TYPES = frozenset({"INTEGER", "LONG", "INT", "FLOAT", "DOUBLE", "NUMBER"})
NON_RETURNABLE_TYPES = frozenset({"POINT", "LIST<POINT>"})
MAX_NEAR_DISTANCE_M = 50_000
METRES_PER_DEGREE = 111_320
REFERENCE_DESCRIPTIVE_FIELDS = (
    "NAZWADROGI",
    "NUMERDROGI",
    "KATEGORIAZARZADZANIA",
    "KLASADROGI",
    "MATERIALNAWIERZCHNI",
    "name",
    "locality",
    "street",
    "number",
    "label",
    "address",
    "RODZAJ",
    "fobud",
)
REFERENCE_LIMIT = 1000
_POLISH_LETTERS = (
    ("ą", "a"),
    ("ć", "c"),
    ("ę", "e"),
    ("ł", "l"),
    ("ń", "n"),
    ("ó", "o"),
    ("ś", "s"),
    ("ź", "z"),
    ("ż", "z"),
)


FOLDED_OPERATORS = frozenset({"contains", "starts_with"})


def _fold_text(expression: str) -> str:
    """Lower-case a Cypher text expression and strip Polish diacritics.

    The letter pairs come from the ``$polish_letters`` parameter, which keeps
    the query short enough to read in the chat's Cypher preview.
    """
    return (
        f"reduce(t = toLower({expression}), "
        "l IN $polish_letters | replace(t, l[0], l[1]))"
    )


_TEXT_COLUMN = 'toString(coalesce({variable}.{property_name}, ""))'


_OPERATOR_ALIASES = {
    "=": "equals",
    "eq": "equals",
    "equal": "equals",
    "equals_to": "equals",
    "is": "equals",
    "rowna": "equals",
    "rowne": "equals",
    "rowny": "equals",
    "contain": "contains",
    "contains": "contains",
    "has": "contains",
    "include": "contains",
    "includes": "contains",
    "zawiera": "contains",
    "begin": "starts_with",
    "begins_with": "starts_with",
    "prefix": "starts_with",
    "starts": "starts_with",
    "starts_with": "starts_with",
    "zaczyna_sie_od": "starts_with",
    "token_equals": "token_equals",
    "has_token": "token_equals",
    "token": "token_equals",
    "code_equals": "token_equals",
    "number_equals": "token_equals",
    "one_of": "token_equals",
    ">": "gt",
    "above": "gt",
    "greater": "gt",
    "greater_than": "gt",
    "greaterthan": "gt",
    "more_than": "gt",
    "over": "gt",
    "ponad": "gt",
    "powyzej": "gt",
    "wiecej_niz": "gt",
    "wieksze_niz": "gt",
    ">=": "gte",
    "at_least": "gte",
    "greater_or_equal": "gte",
    "greater_than_or_equal": "gte",
    "greater_than_or_equal_to": "gte",
    "not_less_than": "gte",
    "co_najmniej": "gte",
    "nie_mniej_niz": "gte",
    "<": "lt",
    "below": "lt",
    "less": "lt",
    "less_than": "lt",
    "lessthan": "lt",
    "under": "lt",
    "mniej_niz": "lt",
    "mniejsze_niz": "lt",
    "ponizej": "lt",
    "<=": "lte",
    "at_most": "lte",
    "less_or_equal": "lte",
    "less_than_or_equal": "lte",
    "less_than_or_equal_to": "lte",
    "not_greater_than": "lte",
    "co_najwyzej": "lte",
    "nie_wiecej_niz": "lte",
}

_PROPERTY_ALIASES = {
    "floor": "floors",
    "floors": "floors",
    "floor_count": "floors",
    "kondygnacja": "floors",
    "kondygnacje": "floors",
    "kondygnacji": "floors",
    "liczba_pieter_budynku": "floors",
    "liczba_kondygnacji": "floors",
    "liczba_kondygnacji_budynku": "floors",
    "ilosc_kondygnacji": "floors",
    "ilosc_pieter": "floors",
    "liczba_pieter": "floors",
    "number_of_floors": "floors",
    "number_of_floor": "floors",
    "number_of_storeys": "floors",
    "pietro": "floors",
    "pieter": "floors",
    "pietra": "floors",
    "stories": "floors",
    "storey": "floors",
    "storeys": "floors",
    "building_function": "fobud",
    "function": "fobud",
    "funkcja": "fobud",
    "funkcja_budynku": "fobud",
    "funkcja_ogolna_budynku": "fobud",
    "main_function": "fobud",
    "height": "WYSOKOSC",
    "heights": "WYSOKOSC",
    "wysokosc": "WYSOKOSC",
    "wysokosci": "WYSOKOSC",
    "wysokosc_obiektu": "WYSOKOSC",
    "object_height": "WYSOKOSC",
    "numer": ("NUMERDROGI", "number"),
    "numer_drogi": "NUMERDROGI",
    "nr_drogi": "NUMERDROGI",
    "road_number": "NUMERDROGI",
    "kategoria": "KATEGORIAZARZADZANIA",
    "kategoria_drogi": "KATEGORIAZARZADZANIA",
    "kategoria_zarzadzania": "KATEGORIAZARZADZANIA",
    "kat_zarzadzania": "KATEGORIAZARZADZANIA",
    "road_category": "KATEGORIAZARZADZANIA",
    "klasa": "KLASADROGI",
    "klasa_drogi": "KLASADROGI",
    "road_class": "KLASADROGI",
    "nawierzchnia": "MATERIALNAWIERZCHNI",
    "material_nawierzchni": "MATERIALNAWIERZCHNI",
    "surface": "MATERIALNAWIERZCHNI",
    "nazwa_drogi": "NAZWADROGI",
    "nazwa_ulicy": ("NAZWADROGI", "name", "street"),
    "ulica": ("NAZWADROGI", "name", "street"),
    "road_name": "NAZWADROGI",
    "szerokosc": "SZEROKOSCNAWIERZCHNI",
    "szerokosc_nawierzchni": "SZEROKOSCNAWIERZCHNI",
    "szerokosc_drogi": "SZEROKOSCNAWIERZCHNI",
    "width": "SZEROKOSCNAWIERZCHNI",
    "street": ("street", "name"),
    "street_name": ("street", "name"),
    "nazwa": ("name", "NAZWADROGI"),
    "miejscowosc": "locality",
    "miasto": "locality",
    "wies": "locality",
    "town": "locality",
    "city": "locality",
    "numer_domu": "number",
    "numer_budynku": "number",
    "nr_domu": "number",
    "numer_porzadkowy": "number",
    "numer_adresowy": "number",
    "house_number": "number",
    "kod_pocztowy": "postal_code",
    "kod": "postal_code",
    "postcode": "postal_code",
    "adres": "address",
}

_NUMERIC_TEXT = re.compile(
    r"^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)$"
)
_AREA_REFERENCE = re.compile(
    r"(?:^|_)(?:powiat\w*|powieci\w*|wojewodztw\w*)(?:_|$)"
)


class DynamicPlanError(ValueError):
    """The model response is not a safe, supported query plan."""


@dataclass(frozen=True)
class AreaFilter:
    name: str
    level: str


@dataclass(frozen=True)
class DynamicFilter:
    property: str
    operator: str
    value: object


@dataclass(frozen=True)
class NearFilter:
    """Reference objects (e.g. roads) that results must lie close to."""

    target: str
    filters: tuple[DynamicFilter, ...]
    distance_m: int | float


@dataclass(frozen=True)
class AggregateSpec:
    """Count or numeric statistic, optionally grouped by area or property."""

    function: str
    property: str | None = None
    group_by_area: str | None = None
    group_by_property: str | None = None


@dataclass(frozen=True)
class OrderSpec:
    """Sorted search, e.g. the tallest structures first."""

    property: str
    direction: str


@dataclass(frozen=True)
class DynamicPlan:
    target: str
    area: AreaFilter | None
    filters: tuple[DynamicFilter, ...]
    return_fields: tuple[str, ...]
    limit: int
    near: NearFilter | None = None
    aggregate: AggregateSpec | None = None
    order_by: OrderSpec | None = None


_DIRECTION_ALIASES = {
    "desc": "desc",
    "descending": "desc",
    "malejaco": "desc",
    "max": "desc",
    "asc": "asc",
    "ascending": "asc",
    "rosnaco": "asc",
    "min": "asc",
}
# Model czasem wyraża „najwyższy” jako filtr z operatorem max — to sortowanie.
_EXTREMUM_OPERATORS = {
    "max": "desc",
    "maximum": "desc",
    "highest": "desc",
    "najwyzszy": "desc",
    "najwyzsza": "desc",
    "najwiekszy": "desc",
    "najwieksza": "desc",
    "min": "asc",
    "minimum": "asc",
    "lowest": "asc",
    "najnizszy": "asc",
    "najnizsza": "asc",
    "najmniejszy": "asc",
    "najmniejsza": "asc",
}
_GROUPING_CUES = re.compile(
    r"(?:^|_)(?:kazd\w*|wedlug|wg|podzial\w*|poszczegoln\w*|rozbici\w*)(?:_|$)"
)


AGGREGATE_FUNCTIONS = frozenset({"count", "avg", "sum", "min", "max"})
_AGGREGATE_ALIASES = {
    "count": "count",
    "ile": "count",
    "liczba": "count",
    "policz": "count",
    "avg": "avg",
    "average": "avg",
    "mean": "avg",
    "srednia": "avg",
    "sum": "sum",
    "suma": "sum",
    "total": "sum",
    "min": "min",
    "minimum": "min",
    "najmniejsza": "min",
    "max": "max",
    "maximum": "max",
    "maksimum": "max",
    "najwieksza": "max",
}


OPERATOR_CLAUSES = {
    "equals": "{variable}.{property_name} = ${parameter_name}",
    "contains": (
        f"{_fold_text(_TEXT_COLUMN)} CONTAINS "
        f"{_fold_text('${parameter_name}')}"
    ),
    "starts_with": (
        f"{_fold_text(_TEXT_COLUMN)} STARTS WITH "
        f"{_fold_text('${parameter_name}')}"
    ),
    "token_equals": (
        "toUpper(${parameter_name}) IN [token IN split(toString(coalesce("
        '{variable}.{property_name}, "")), "|") | toUpper(trim(token))]'
    ),
    "gt": "{variable}.{property_name} > ${parameter_name}",
    "gte": "{variable}.{property_name} >= ${parameter_name}",
    "lt": "{variable}.{property_name} < ${parameter_name}",
    "lte": "{variable}.{property_name} <= ${parameter_name}",
}


def _safe_identifier(value: object, description: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise DynamicPlanError(f"Invalid {description}")
    return value


def _normalise_token(value: str) -> str:
    # „ł” nie rozkłada się w NFKD na literę i znak diakrytyczny.
    decomposed = unicodedata.normalize("NFKD", value.casefold().replace("ł", "l"))
    without_marks = "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character)
    )
    return re.sub(r"[^a-z0-9]+", "_", without_marks).strip("_")


def _normalise_words(value: str) -> tuple[str, ...]:
    return tuple(
        word
        for word in _normalise_token(value).split("_")
        if word
    )


def _area_word_variants(word: str) -> tuple[str, ...]:
    variants = {word}
    for suffix in ("ie", "ia", "a", "e", "i", "y", "o"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            variants.add(word[: -len(suffix)])
    return tuple(variants)


def _area_name_matches(
    query_words: tuple[str, ...],
    area_name: str,
) -> bool:
    area_words = _normalise_words(area_name)
    if not area_words or len(area_words) > len(query_words):
        return False

    for start in range(len(query_words) - len(area_words) + 1):
        query_slice = query_words[start : start + len(area_words)]
        if all(
            any(
                query_word.startswith(area_variant)
                for area_variant in _area_word_variants(area_word)
            )
            for query_word, area_word in zip(query_slice, area_words)
        ):
            return True
    return False


def user_query_mentions_area(
    user_input: str,
    area_names: Iterable[str] = (),
) -> bool:
    """Return whether a query explicitly scopes the search to an area.

    Administrative level words cover inflected Polish phrases such as
    ``w powiecie`` and ``w województwie``. Known area names additionally
    support short natural-language forms such as ``w Mazowieckiem``.
    """
    if not isinstance(user_input, str) or not user_input.strip():
        return False

    normalised_query = _normalise_token(user_input)
    if _AREA_REFERENCE.search(normalised_query):
        return True

    query_words = _normalise_words(user_input)
    return any(
        _area_name_matches(query_words, area_name)
        for area_name in area_names
        if isinstance(area_name, str) and area_name.strip()
    )


def _normalise_operator(value: object) -> object:
    if not isinstance(value, str):
        return value
    candidate = value.strip()
    return _OPERATOR_ALIASES.get(
        candidate,
        _OPERATOR_ALIASES.get(_normalise_token(candidate), candidate),
    )


def _normalise_property_name(
    value: object,
    node_properties: Mapping[str, tuple[str, ...]],
) -> str:
    if not isinstance(value, str):
        raise DynamicPlanError("Invalid filter property")

    candidate = value.strip()
    if candidate in node_properties:
        return _safe_identifier(candidate, "filter property")

    casefolded = [
        name for name in node_properties if name.casefold() == candidate.casefold()
    ]
    if len(casefolded) == 1:
        return _safe_identifier(casefolded[0], "filter property")

    aliases = _PROPERTY_ALIASES.get(_normalise_token(candidate), ())
    if isinstance(aliases, str):
        aliases = (aliases,)
    for alias in aliases:
        matches = [
            name for name in node_properties if name.casefold() == alias.casefold()
        ]
        if len(matches) == 1:
            return _safe_identifier(matches[0], "filter property")

    safe_candidate = _safe_identifier(candidate, "filter property")
    raise DynamicPlanError(f"Unknown filter property: {safe_candidate}")


def _coerce_numeric_text(
    value: object,
    property_types: tuple[str, ...],
    operator: str,
) -> object:
    numeric_types = set(property_types) & NUMBER_TYPES
    if not numeric_types or not isinstance(value, str):
        return value
    if operator in {"contains", "starts_with"}:
        return value
    if operator == "equals" and any(
        property_type in STRING_TYPES for property_type in property_types
    ):
        return value

    candidate = value.strip().replace(" ", "").replace("\u00a0", "")
    if not _NUMERIC_TEXT.fullmatch(candidate):
        return value
    try:
        number = Decimal(candidate.replace(",", "."))
    except InvalidOperation:
        return value
    if not number.is_finite():
        return value
    if number == number.to_integral_value():
        return int(number)
    return float(number)


_POLISH_ENDINGS = (
    "ych", "ich", "ymi", "imi", "ego", "emu",
    "iej", "ej", "ie",
    "y", "a", "e", "i", "o", "ą", "ę",
)
_MIN_STEM_LENGTH = 4


def _stem_contains_value(value: str) -> str:
    """Drop the Polish inflection of the last word of a contains value.

    The model writes the form used in the question ("mieszkalny", "kominy"),
    while the data stores another form ("budynki mieszkalne", "komin").
    Searching by the stem matches all of them.
    """
    head, separator, last_word = value.rstrip().rpartition(" ")
    lowered = last_word.lower()
    for ending in _POLISH_ENDINGS:
        if (
            lowered.endswith(ending)
            and len(last_word) - len(ending) >= _MIN_STEM_LENGTH
        ):
            return head + separator + last_word[: -len(ending)]
    return value


def _mapping(value: object, description: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise DynamicPlanError(f"{description} must be an object")
    return value


def _check_keys(
    value: Mapping[str, object],
    allowed: set[str],
    description: str,
) -> None:
    unexpected = set(value) - allowed
    if unexpected:
        names = ", ".join(sorted(str(name) for name in unexpected))
        raise DynamicPlanError(f"Unknown {description} fields: {names}")


def _scalar(value: object) -> bool:
    if value is None or isinstance(value, (list, tuple, dict, set)):
        return False
    if isinstance(value, float) and not math.isfinite(value):
        return False
    return isinstance(value, (str, int, float, bool))


def _property_accepts_value(
    property_types: tuple[str, ...],
    value: object,
) -> bool:
    for property_type in property_types:
        if property_type in STRING_TYPES and isinstance(value, str):
            return True
        if (
            property_type in {"INTEGER", "LONG", "INT"}
            and isinstance(value, int)
            and not isinstance(value, bool)
        ):
            return True
        if (
            property_type in {"FLOAT", "DOUBLE", "NUMBER"}
            and isinstance(value, Real)
            and not isinstance(value, bool)
        ):
            return True
        if property_type == "BOOLEAN" and isinstance(value, bool):
            return True
        if property_type in {
            "DATE",
            "TIME",
            "LOCALTIME",
            "DATETIME",
            "LOCALDATETIME",
            "DURATION",
        } and isinstance(value, str):
            return True
    return False


def _validate_filter(
    raw_filter: object,
    node_properties: Mapping[str, tuple[str, ...]],
) -> DynamicFilter:
    value = _mapping(raw_filter, "filter")
    _check_keys(value, {"property", "operator", "value"}, "filter")
    if set(value) != {"property", "operator", "value"}:
        raise DynamicPlanError("Filter must contain property, operator and value")

    property_name = _normalise_property_name(
        value["property"],
        node_properties,
    )
    if property_name not in node_properties:
        raise DynamicPlanError(f"Unknown filter property: {property_name}")

    operator = _normalise_operator(value["operator"])
    if not isinstance(operator, str) or operator not in ALLOWED_OPERATORS:
        raise DynamicPlanError("Unsupported filter operator")
    # token_equals służy do kodów (63, S8, 33a). Nazwa bez cyfr, np. ulicy,
    # musi być wyszukiwana po rdzeniu, inaczej odmiana nic by nie znalazła.
    if (
        operator == "token_equals"
        and isinstance(value["value"], str)
        and not any(character.isdigit() for character in value["value"])
    ):
        operator = "contains"

    property_types = tuple(node_properties[property_name])
    filter_value = _coerce_numeric_text(
        value["value"],
        property_types,
        operator,
    )
    if not _scalar(filter_value):
        raise DynamicPlanError("Filter value must be a scalar")

    if "UNKNOWN" in property_types:
        raise DynamicPlanError(f"Unknown type for filter property: {property_name}")

    if operator in STRING_OPERATORS:
        if not any(item in STRING_TYPES for item in property_types):
            raise DynamicPlanError(
                f"Operator {operator} requires a string property"
            )
        if not isinstance(filter_value, str):
            raise DynamicPlanError(
                f"Operator {operator} requires a string value"
            )
        if operator == "contains":
            filter_value = _stem_contains_value(filter_value)
    elif operator in {"gt", "gte", "lt", "lte"}:
        if not any(item in NUMBER_TYPES for item in property_types):
            raise DynamicPlanError(
                f"Operator {operator} requires a numeric property"
            )
        if not isinstance(filter_value, Real) or isinstance(filter_value, bool):
            raise DynamicPlanError(
                f"Operator {operator} requires a numeric value"
            )
    elif not _property_accepts_value(property_types, filter_value):
        raise DynamicPlanError(
            f"Filter value does not match property {property_name}"
        )

    return DynamicFilter(
        property=property_name,
        operator=operator,
        value=filter_value,
    )


_TYPE_WORD_STEMS = {
    "Address": ("adres",),
    "Building": ("budyn",),
    "PointObject": ("budowl", "obiekt", "techniczn"),
    "Road": ("drog", "odcin"),
    "Street": ("ulic",),
}


def _without_generic_type_filters(
    label: str,
    filters: tuple[DynamicFilter, ...],
) -> tuple[DynamicFilter, ...]:
    """Drop text filters that only restate the label, e.g. RODZAJ "budowle
    techniczne" for PointObject — such a filter would match nothing."""
    stems = _TYPE_WORD_STEMS.get(label)
    if not stems:
        return filters

    def restates_type(query_filter: DynamicFilter) -> bool:
        if query_filter.operator not in {"contains", "starts_with"}:
            return False
        words = _normalise_words(str(query_filter.value))
        return bool(words) and all(
            any(word.startswith(stem) for stem in stems) for word in words
        )

    return tuple(item for item in filters if not restates_type(item))


def _has_point_location(properties: Mapping[str, tuple[str, ...]]) -> bool:
    return "POINT" in properties.get("location", ())


def _is_line_reference(properties: Mapping[str, tuple[str, ...]]) -> bool:
    return (
        "LIST<POINT>" in properties.get("vertices", ())
        and "POINT" in properties.get("bbox_min", ())
        and "POINT" in properties.get("bbox_max", ())
    )


def _validate_distance(value: object) -> int | float:
    distance = _coerce_numeric_text(value, ("FLOAT",), "lte")
    if (
        not isinstance(distance, Real)
        or isinstance(distance, bool)
        or not math.isfinite(distance)
    ):
        raise DynamicPlanError("near.distance_m must be a number")
    if not 1 <= distance <= MAX_NEAR_DISTANCE_M:
        raise DynamicPlanError(
            f"near.distance_m must be between 1 and {MAX_NEAR_DISTANCE_M}"
        )
    return distance


def _validate_near(
    raw_near: object,
    schema: GraphSchema,
    target_properties: Mapping[str, tuple[str, ...]],
) -> NearFilter:
    value = _mapping(raw_near, "near")
    _check_keys(value, {"target", "filters", "distance_m"}, "near")

    reference = _safe_identifier(value.get("target"), "near target label")
    try:
        reference_node = schema.node(reference)
    except KeyError as error:
        raise DynamicPlanError(f"Unknown near target: {reference}") from error
    reference_properties = reference_node.properties
    if not (
        _is_line_reference(reference_properties)
        or _has_point_location(reference_properties)
    ):
        raise DynamicPlanError(
            f"{reference} has neither vertices nor a POINT location"
        )
    if not _has_point_location(target_properties):
        raise DynamicPlanError("near requires a target with a POINT location")

    raw_filters = value.get("filters", [])
    if not isinstance(raw_filters, list):
        raise DynamicPlanError("near.filters must be an array")
    filters = _without_generic_type_filters(
        reference,
        tuple(
            _validate_filter(raw_filter, reference_properties)
            for raw_filter in raw_filters
        ),
    )
    return NearFilter(
        target=reference,
        filters=filters,
        distance_m=_validate_distance(value.get("distance_m")),
    )


def _validate_area_level(level: object, schema: GraphSchema, target: str) -> str:
    if level not in {"powiat", "wojewodztwo"}:
        raise DynamicPlanError("Area level is not supported")
    try:
        area_node = schema.node("Area")
    except KeyError as error:
        raise DynamicPlanError("Schema does not contain Area") from error
    for required_property in ("name", "level"):
        if required_property not in area_node.properties:
            raise DynamicPlanError(f"Area does not contain {required_property}")
    if not schema.has_relationship("WITHIN", target, "Area"):
        raise DynamicPlanError(f"Schema does not allow WITHIN from {target} to Area")
    return level


def _validate_aggregate(
    raw_aggregate: object,
    schema: GraphSchema,
    target: str,
    properties: Mapping[str, tuple[str, ...]],
) -> AggregateSpec:
    value = _mapping(raw_aggregate, "aggregate")
    _check_keys(value, {"function", "property", "group_by"}, "aggregate")

    raw_function = value.get("function")
    function = (
        _AGGREGATE_ALIASES.get(_normalise_token(raw_function))
        if isinstance(raw_function, str)
        else None
    )
    if function not in AGGREGATE_FUNCTIONS:
        raise DynamicPlanError("Unsupported aggregate function")

    measured = None
    if function != "count":
        if value.get("property") is None:
            raise DynamicPlanError(f"Aggregate {function} needs a property")
        measured = _normalise_property_name(value["property"], properties)
        if not set(properties[measured]) & NUMBER_TYPES:
            raise DynamicPlanError(f"Aggregate {function} needs a numeric property")

    group_by_area = None
    group_by_property = None
    raw_group = value.get("group_by")
    if raw_group is not None:
        group = _mapping(raw_group, "aggregate.group_by")
        _check_keys(group, {"area_level", "property"}, "aggregate.group_by")
        if len(group) != 1:
            raise DynamicPlanError("group_by needs exactly one of area_level, property")
        if "area_level" in group:
            group_by_area = _validate_area_level(group["area_level"], schema, target)
        else:
            group_by_property = _normalise_property_name(group["property"], properties)
            if set(properties[group_by_property]) & NON_RETURNABLE_TYPES:
                raise DynamicPlanError("Cannot group by a point property")

    return AggregateSpec(
        function=function,
        property=measured,
        group_by_area=group_by_area,
        group_by_property=group_by_property,
    )


def _validate_order_by(
    raw_order: object,
    properties: Mapping[str, tuple[str, ...]],
) -> OrderSpec:
    value = _mapping(raw_order, "order_by")
    _check_keys(value, {"property", "direction"}, "order_by")
    raw_direction = value.get("direction", "desc")
    direction = (
        _DIRECTION_ALIASES.get(_normalise_token(raw_direction))
        if isinstance(raw_direction, str)
        else None
    )
    if direction is None:
        raise DynamicPlanError("order_by.direction must be asc or desc")
    property_name = _normalise_property_name(value.get("property"), properties)
    if set(properties[property_name]) & NON_RETURNABLE_TYPES:
        raise DynamicPlanError("Cannot sort by a point property")
    return OrderSpec(property=property_name, direction=direction)


def _split_extremum_filters(raw_filters: list) -> tuple[list, dict | None]:
    """Turn a filter like {"operator": "max"} into an order_by request."""
    kept = []
    order = None
    for raw_filter in raw_filters:
        operator = raw_filter.get("operator") if isinstance(raw_filter, Mapping) else None
        direction = (
            _EXTREMUM_OPERATORS.get(_normalise_token(operator))
            if isinstance(operator, str)
            else None
        )
        if direction is None:
            kept.append(raw_filter)
        elif order is None:
            order = {"property": raw_filter.get("property"), "direction": direction}
    return kept, order


def validate_dynamic_plan(
    data: Mapping[str, object],
    schema: GraphSchema,
) -> DynamicPlan:
    value = _mapping(data, "plan")
    allowed_keys = {
        "target", "area", "filters", "near", "return_fields", "limit", "aggregate",
        "order_by",
    }
    _check_keys(value, allowed_keys, "plan")

    target = _safe_identifier(value.get("target"), "target label")
    try:
        target_node = schema.node(target)
    except KeyError as error:
        raise DynamicPlanError(f"Unknown target label: {target}") from error

    area = None
    raw_area = value.get("area")
    if raw_area is not None:
        area_value = _mapping(raw_area, "area")
        _check_keys(area_value, {"name", "level"}, "area")
        if set(area_value) != {"name", "level"}:
            raise DynamicPlanError("Area must contain name and level")
        area_name = area_value["name"]
        area_level = area_value["level"]
        if not isinstance(area_name, str) or not area_name.strip():
            raise DynamicPlanError("Area name must be a non-empty string")
        if area_level not in {"powiat", "wojewodztwo"}:
            raise DynamicPlanError("Area level is not supported")
        try:
            area_node = schema.node("Area")
        except KeyError as error:
            raise DynamicPlanError("Schema does not contain Area") from error
        for required_property in ("name", "level"):
            if required_property not in area_node.properties:
                raise DynamicPlanError(
                    f"Area does not contain {required_property}"
                )
        if not schema.has_relationship("WITHIN", target, "Area"):
            raise DynamicPlanError(
                f"Schema does not allow WITHIN from {target} to Area"
            )
        area = AreaFilter(name=area_name, level=area_level)

    raw_filters = value.get("filters", [])
    if not isinstance(raw_filters, list):
        raise DynamicPlanError("filters must be an array")
    raw_filters, extremum_order = _split_extremum_filters(raw_filters)
    filters = _without_generic_type_filters(
        target,
        tuple(
            _validate_filter(raw_filter, target_node.properties)
            for raw_filter in raw_filters
        ),
    )

    raw_order = value.get("order_by") or extremum_order
    order_by = (
        _validate_order_by(raw_order, target_node.properties)
        if raw_order is not None
        else None
    )

    raw_aggregate = value.get("aggregate")
    aggregate = (
        _validate_aggregate(raw_aggregate, schema, target, target_node.properties)
        if raw_aggregate is not None
        else None
    )

    # Przy statystykach wynik to wiersze {group, value}, więc pola obiektu
    # nie są potrzebne.
    raw_return_fields = [] if aggregate else value.get("return_fields")
    if aggregate is None and (
        not isinstance(raw_return_fields, list) or not raw_return_fields
    ):
        raise DynamicPlanError("return_fields must be a non-empty array")
    return_fields = []
    for raw_field in raw_return_fields:
        field = _safe_identifier(raw_field, "return field")
        if field in target_node.properties:
            # Punkty i listy punktów nie nadają się do wyniku; pomijamy je
            # zamiast odrzucać cały plan przez drobny błąd modelu.
            if not set(target_node.properties[field]) & NON_RETURNABLE_TYPES:
                return_fields.append(field)
            continue
        if field in {"lat", "lon"} and "location" in target_node.properties:
            location_types = target_node.properties["location"]
            if "POINT" in location_types:
                return_fields.append(field)
                continue
        raise DynamicPlanError(f"Unknown return field: {field}")
    if aggregate is None and not return_fields:
        raise DynamicPlanError("return_fields has no scalar fields")
    if len(return_fields) != len(set(return_fields)):
        raise DynamicPlanError("return_fields must not contain duplicates")

    raw_limit = value.get("limit", 1000)
    if not isinstance(raw_limit, int) or isinstance(raw_limit, bool):
        raise DynamicPlanError("limit must be an integer")
    limit = max(1, min(raw_limit, 1000))

    raw_near = value.get("near")
    near = (
        _validate_near(raw_near, schema, target_node.properties)
        if raw_near is not None
        else None
    )

    return DynamicPlan(
        target=target,
        area=area,
        filters=filters,
        return_fields=tuple(return_fields),
        limit=limit,
        near=near,
        aggregate=aggregate,
        # Statystyka zwraca jedną liczbę na grupę — sortowanie obiektów
        # nie ma wtedy znaczenia.
        order_by=None if aggregate is not None else order_by,
    )


def parse_dynamic_plan(
    raw_response: str,
    schema: GraphSchema,
) -> DynamicPlan:
    try:
        data = json.loads(raw_response)
    except (TypeError, json.JSONDecodeError) as error:
        raise DynamicPlanError("Ollama response is not valid JSON") from error
    try:
        return validate_dynamic_plan(data, schema)
    except DynamicPlanError:
        raise
    except (TypeError, ValueError, KeyError) as error:
        raise DynamicPlanError("Ollama response is not a valid query plan") from error


def reconcile_plan_with_user_intent(
    plan: DynamicPlan,
    user_input: str,
    area_names: Iterable[str] = (),
) -> DynamicPlan:
    """Discard an area that the model added without user intent.

    The model is still responsible for extracting a requested area, but it
    must not be allowed to turn a global query into a search limited to a
    random area copied from a prompt example.
    """
    if not isinstance(plan, DynamicPlan):
        raise DynamicPlanError("Expected a DynamicPlan")
    plan = replace(
        plan,
        filters=_without_invented_localities(plan.filters, user_input),
    )
    aggregate = plan.aggregate
    if (
        aggregate is not None
        and (aggregate.group_by_area or aggregate.group_by_property)
        and not _GROUPING_CUES.search(_normalise_token(user_input or ""))
    ):
        # Podział na grupy tylko wtedy, gdy użytkownik o niego prosi.
        plan = replace(
            plan,
            aggregate=replace(aggregate, group_by_area=None, group_by_property=None),
        )
    if plan.near is not None:
        plan = replace(
            plan,
            near=replace(
                plan.near,
                filters=_without_invented_localities(plan.near.filters, user_input),
            ),
        )
    if plan.area is None or user_query_mentions_area(user_input, area_names):
        return plan
    return replace(plan, area=None)


_MAX_INFLECTION_LENGTH = 3


def _user_mentions_locality(user_input: str, value: str) -> bool:
    # Odmiana miejscowości dodaje krótką końcówkę („Zambrowie”), a przymiotnik
    # powiatu dłuższą („zambrowskim”), więc ten drugi nie liczy się jako nazwa.
    stem_words = _normalise_words(value)
    query_words = _normalise_words(user_input)
    if not stem_words:
        return True
    for start in range(len(query_words) - len(stem_words) + 1):
        if all(
            word.startswith(stem)
            and len(word) - len(stem) <= _MAX_INFLECTION_LENGTH
            for word, stem in zip(query_words[start:], stem_words)
        ):
            return True
    return False


def _without_invented_localities(
    filters: tuple[DynamicFilter, ...],
    user_input: str,
) -> tuple[DynamicFilter, ...]:
    """Drop a locality filter that the user did not ask for."""
    return tuple(
        item
        for item in filters
        if item.property != "locality"
        or not isinstance(item.value, str)
        or _user_mentions_locality(user_input, item.value)
    )


def _filters_payload(filters: object) -> list[dict[str, object]]:
    if not isinstance(filters, (tuple, list)):
        raise DynamicPlanError("filters must be an array")
    payload = []
    for query_filter in filters:
        if not isinstance(query_filter, DynamicFilter):
            raise DynamicPlanError("Invalid filter")
        payload.append(
            {
                "property": query_filter.property,
                "operator": query_filter.operator,
                "value": query_filter.value,
            }
        )
    return payload


def _plan_payload(plan: DynamicPlan) -> dict[str, object]:
    if plan.area is None:
        area = None
    elif isinstance(plan.area, AreaFilter):
        area = {
            "name": plan.area.name,
            "level": plan.area.level,
        }
    else:
        raise DynamicPlanError("Invalid area")

    if not isinstance(plan.return_fields, (tuple, list)):
        raise DynamicPlanError("return_fields must be an array")

    payload = {
        "target": plan.target,
        "area": area,
        "filters": _filters_payload(plan.filters),
        "return_fields": list(plan.return_fields),
        "limit": plan.limit,
    }
    if plan.aggregate is not None:
        if not isinstance(plan.aggregate, AggregateSpec):
            raise DynamicPlanError("Invalid aggregate")
        del payload["return_fields"]
        aggregate: dict[str, object] = {"function": plan.aggregate.function}
        if plan.aggregate.property is not None:
            aggregate["property"] = plan.aggregate.property
        if plan.aggregate.group_by_area is not None:
            aggregate["group_by"] = {"area_level": plan.aggregate.group_by_area}
        elif plan.aggregate.group_by_property is not None:
            aggregate["group_by"] = {"property": plan.aggregate.group_by_property}
        payload["aggregate"] = aggregate
    if plan.order_by is not None:
        if not isinstance(plan.order_by, OrderSpec):
            raise DynamicPlanError("Invalid order_by")
        payload["order_by"] = {
            "property": plan.order_by.property,
            "direction": plan.order_by.direction,
        }
    if plan.near is not None:
        if not isinstance(plan.near, NearFilter):
            raise DynamicPlanError("Invalid near")
        payload["near"] = {
            "target": plan.near.target,
            "filters": _filters_payload(plan.near.filters),
            "distance_m": plan.near.distance_m,
        }
    return payload


def serialize_dynamic_plan(plan: DynamicPlan) -> str:
    """Serialize the effective plan returned by the API for diagnostics."""
    if not isinstance(plan, DynamicPlan):
        raise DynamicPlanError("Expected a DynamicPlan")
    return json.dumps(_plan_payload(plan), ensure_ascii=False)


def _check_builder_plan(
    plan: DynamicPlan,
    schema: GraphSchema,
) -> DynamicPlan:
    return validate_dynamic_plan(_plan_payload(plan), schema)


def _filter_clauses(
    filters: tuple[DynamicFilter, ...],
    variable: str,
    parameter_prefix: str,
    parameters: dict[str, object],
) -> list[str]:
    clauses = []
    for index, query_filter in enumerate(filters):
        parameter_name = f"{parameter_prefix}{index}"
        clauses.append(
            OPERATOR_CLAUSES[query_filter.operator].format(
                variable=variable,
                property_name=query_filter.property,
                parameter_name=parameter_name,
            )
        )
        parameters[parameter_name] = query_filter.value
        if query_filter.operator in FOLDED_OPERATORS:
            parameters["polish_letters"] = [
                [letter, replacement] for letter, replacement in _POLISH_LETTERS
            ]
    return clauses


def _where_lines(clauses: list[str]) -> list[str]:
    if not clauses:
        return []
    lines = ["WHERE"]
    for index, clause in enumerate(clauses):
        suffix = " AND" if index < len(clauses) - 1 else ""
        lines.append(f"    {clause}{suffix}")
    return lines


def _target_match(
    plan: DynamicPlan,
    parameters: dict[str, object],
) -> list[str]:
    if plan.area is None:
        return [f"MATCH (n:{plan.target})"]
    parameters["area_name"] = plan.area.name
    parameters["area_level"] = plan.area.level
    return [
        f"MATCH (n:{plan.target})-[:WITHIN*]->(a:Area {{",
        "    name: $area_name,",
        "    level: $area_level",
        "})",
    ]


def _near_lines(
    plan: DynamicPlan,
    schema: GraphSchema,
    parameters: dict[str, object],
) -> list[str]:
    near = plan.near
    is_line = _is_line_reference(schema.node(near.target).properties)
    parameters["near_distance_m"] = near.distance_m
    parameters["near_lat_margin"] = near.distance_m / METRES_PER_DEGREE
    # Linię opisuje prostokąt bbox_min/bbox_max, punkt — jego położenie.
    lower = "r.bbox_min" if is_line else "r.location"
    upper = "r.bbox_max" if is_line else "r.location"
    lon_margin = (
        f"$near_distance_m / ({METRES_PER_DEGREE}.0 * "
        f"cos(radians({upper}.latitude)))"
    )

    lines = [f"MATCH (r:{near.target})"]
    lines.extend(
        _where_lines(
            _filter_clauses(near.filters, "r", "near_filter_", parameters)
        )
    )
    lines.extend(_target_match(plan, parameters))
    # Prostokąt odniesienia powiększony o szukaną odległość pozwala użyć
    # indeksu punktowego; dokładną odległość liczymy dopiero potem.
    bbox_clause = "\n".join(
        [
            "point.withinBBox(",
            "        n.location,",
            "        point({",
            f"            latitude: {lower}.latitude - $near_lat_margin,",
            f"            longitude: {lower}.longitude - {lon_margin}",
            "        }),",
            "        point({",
            f"            latitude: {upper}.latitude + $near_lat_margin,",
            f"            longitude: {upper}.longitude + {lon_margin}",
            "        })",
            "    )",
        ]
    )
    clauses = [bbox_clause]
    if near.target == plan.target:
        clauses.append("n <> r")
    clauses.extend(_filter_clauses(plan.filters, "n", "filter_", parameters))
    lines.extend(_where_lines(clauses))
    if is_line:
        lines.extend(
            [
                "WITH n, reduce(",
                "    best = -1.0,",
                "    vertex IN r.vertices |",
                "    CASE",
                "        WHEN best < 0 OR point.distance(vertex, n.location) < best",
                "        THEN point.distance(vertex, n.location)",
                "        ELSE best",
                "    END",
                ") AS distance",
            ]
        )
    else:
        lines.append("WITH n, point.distance(r.location, n.location) AS distance")
    lines.extend(
        [
            "WHERE distance <= $near_distance_m",
            "WITH n, min(distance) AS distance_m",
        ]
    )
    return lines


def _return_expressions(
    plan: DynamicPlan,
    schema: GraphSchema,
) -> list[str]:
    target_properties = schema.node(plan.target).properties
    has_point_location = _has_point_location(target_properties)
    expressions = []
    for field in plan.return_fields:
        if field == "lat" and has_point_location:
            expressions.append("    n.location.latitude AS lat")
        elif field == "lon" and has_point_location:
            expressions.append("    n.location.longitude AS lon")
        else:
            expressions.append(f"    n.{field} AS {field}")
    return expressions


def _aggregate_query(
    plan: DynamicPlan,
    schema: GraphSchema,
    parameters: dict[str, object],
) -> CypherQuery:
    aggregate = plan.aggregate
    if plan.near is None:
        lines = _target_match(plan, parameters)
        lines.extend(
            _where_lines(_filter_clauses(plan.filters, "n", "filter_", parameters))
        )
    else:
        lines = _near_lines(plan, schema, parameters)

    if aggregate.function == "count":
        value = "count(DISTINCT n)"
    else:
        # Ścieżki WITHIN* mogą zwrócić ten sam obiekt kilka razy; średnia
        # i suma muszą liczyć każdy obiekt raz.
        lines.append("WITH DISTINCT n")
        value = f"{aggregate.function}(n.{aggregate.property})"

    if aggregate.group_by_area is not None:
        parameters["group_level"] = aggregate.group_by_area
        lines.append("MATCH (n)-[:WITHIN*1..2]->(g:Area {level: $group_level})")
        group = "g.name"
    elif aggregate.group_by_property is not None:
        group = f"n.{aggregate.group_by_property}"
    else:
        del parameters["limit"]
        lines.append(f"RETURN {value} AS value")
        return CypherQuery(text="\n".join(lines), parameters=parameters)

    lines.append(f"RETURN {group} AS group, {value} AS value")
    lines.append("ORDER BY value DESC, group")
    lines.append("LIMIT $limit")
    return CypherQuery(text="\n".join(lines), parameters=parameters)


def build_dynamic_query(
    plan: DynamicPlan,
    schema: GraphSchema,
) -> CypherQuery:
    if not isinstance(plan, DynamicPlan):
        raise DynamicPlanError("Expected a DynamicPlan")
    plan = _check_builder_plan(plan, schema)

    parameters: dict[str, object] = {"limit": plan.limit}
    if plan.aggregate is not None:
        return _aggregate_query(plan, schema, parameters)
    return_expressions = _return_expressions(plan, schema)
    order = plan.order_by
    order_clause = (
        f"ORDER BY n.{order.property} {order.direction.upper()}" if order else None
    )
    # Bez wartości sortowanej obiekt trafiłby na początek listy (null przy DESC).
    not_null = f"WHERE n.{order.property} IS NOT NULL" if order else None
    if plan.near is None:
        lines = _target_match(plan, parameters)
        lines.extend(
            _where_lines(
                _filter_clauses(plan.filters, "n", "filter_", parameters)
            )
        )
        if order is None:
            lines.append("RETURN DISTINCT")
        else:
            # Po RETURN DISTINCT nie da się sortować po polu spoza wyniku,
            # więc sortujemy wcześniej, na unikalnych obiektach.
            lines.extend(["WITH DISTINCT n", not_null, order_clause, "LIMIT $limit"])
            lines.append("RETURN")
            lines.append(",\n".join(return_expressions))
            return CypherQuery(text="\n".join(lines), parameters=parameters)
    else:
        lines = _near_lines(plan, schema, parameters)
        if order is not None:
            lines.append(not_null)
        lines.append("RETURN")
        return_expressions.append("    round(distance_m) AS distance_m")
    lines.append(",\n".join(return_expressions))
    if plan.near is not None:
        lines.append(order_clause or "ORDER BY distance_m")
    lines.append("LIMIT $limit")

    return CypherQuery(text="\n".join(lines), parameters=parameters)


def build_reference_query(
    plan: DynamicPlan,
    schema: GraphSchema,
) -> CypherQuery:
    """Build a query returning the reference objects of a proximity plan."""
    if not isinstance(plan, DynamicPlan):
        raise DynamicPlanError("Expected a DynamicPlan")
    plan = _check_builder_plan(plan, schema)
    if plan.near is None:
        raise DynamicPlanError("Plan has no near reference")

    near = plan.near
    reference_properties = schema.node(near.target).properties
    parameters: dict[str, object] = {"limit": REFERENCE_LIMIT}
    lines = [f"MATCH (r:{near.target})"]
    lines.extend(
        _where_lines(
            _filter_clauses(near.filters, "r", "near_filter_", parameters)
        )
    )
    expressions = [
        f"    r.{field} AS {field}"
        for field in ("id", "geometry", *REFERENCE_DESCRIPTIVE_FIELDS)
        if field in reference_properties
    ]
    if _has_point_location(reference_properties):
        expressions.extend(
            [
                "    r.location.latitude AS lat",
                "    r.location.longitude AS lon",
            ]
        )
    lines.append("RETURN DISTINCT")
    lines.append(",\n".join(expressions))
    lines.append("LIMIT $limit")
    return CypherQuery(text="\n".join(lines), parameters=parameters)
