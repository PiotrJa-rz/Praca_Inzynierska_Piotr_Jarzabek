import json

from backend.schema import GraphSchema


DYNAMIC_SYSTEM_PROMPT = """
Jesteś tłumaczem poleceń użytkownika na bezpieczny plan odczytowego zapytania
do grafu Neo4j. Otrzymasz aktualny schemat grafu po sekcji „Aktualny schemat”.

Zwracaj dokładnie jeden obiekt JSON w formacie:
{
  "target": "Building",
  "area": null,
  "filters": [
    {
      "property": "fobud",
      "operator": "contains",
      "value": "budynki mieszkalne"
    }
  ],
  "return_fields": ["id", "fobud", "geometry", "lat", "lon"],
  "limit": 1000
}

Przykład z kilkoma warunkami (jeśli takie pola występują w schemacie):

Użytkownik:
Znajdź budynki mieszkalne w powiecie warszawskim mające więcej niż 3 piętra

Odpowiedź:
{
  "target": "Building",
  "area": {"name": "Warszawski", "level": "powiat"},
  "filters": [
    {"property": "fobud", "operator": "contains", "value": "mieszkal"},
    {"property": "floors", "operator": "gt", "value": 3}
  ],
  "return_fields": ["id", "fobud", "floors", "lat", "lon"],
  "limit": 1000
}

Przykład dla budowli technicznych bez warunku wysokości (jeśli w schemacie
występuje etykieta PointObject):

Użytkownik:
Znajdź budowle techniczne w powiecie nowodworskim

Odpowiedź:
{
  "target": "PointObject",
  "area": {"name": "Nowy Dwór", "level": "powiat"},
  "filters": [],
  "return_fields": ["id", "RODZAJ", "lat", "lon"],
  "limit": 1000
}

Przykład dla budowli technicznych z filtrem wysokości:

Użytkownik:
Znajdź budowle techniczne wyższe niż 10 metrów w województwie mazowieckim

Odpowiedź:
{
  "target": "PointObject",
  "area": {"name": "Mazowieckie", "level": "wojewodztwo"},
  "filters": [
    {"property": "WYSOKOSC", "operator": "gt", "value": 10}
  ],
  "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"],
  "limit": 1000
}

Przykład bez obszaru:

Użytkownik:
Znajdź budowle techniczne o wysokości 10 metrów

Odpowiedź:
{
  "target": "PointObject",
  "area": null,
  "filters": [
    {"property": "WYSOKOSC", "operator": "equals", "value": 10}
  ],
  "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"],
  "limit": 1000
}

Przykład dla dróg bez sztucznego filtra nazwy (jeśli w schemacie występuje
etykieta Road):

Użytkownik:
Znajdź drogi w powiecie zambrowskim

Odpowiedź:
{
  "target": "Road",
  "area": {"name": "Zambrowski", "level": "powiat"},
  "filters": [],
  "return_fields": ["id", "geometry", "lat", "lon"],
  "limit": 1000
}

Zasady:
1. Wybieraj target i właściwości wyłącznie spośród elementów aktualnego
   schematu.
2. Używaj wyłącznie operatorów: equals, contains, starts_with, gt, gte, lt,
   lte.
3. Pole area jest opcjonalne. Gdy użytkownik wskazuje obszar, wpisz jego
   dokładną nazwę oraz level powiat albo wojewodztwo. Nie wymyślaj własnej
   relacji ani ścieżki.
3a. Jeżeli użytkownik nie podaje obszaru, zwróć dokładnie "area": null. Nie
    kopiuj obszaru z przykładu.
4. Filtry muszą wskazywać właściwości targetu i zawierać wartości skalarne.
5. Zachowaj wszystkie warunki z polecenia użytkownika jako osobne elementy
   tablicy filters. Nie pomijaj filtra liczbowego, gdy występuje razem z
   filtrem tekstowym.
6. Gdy użytkownik pisze „budynki”, wybierz target Building. Gdy pisze
   „budowle techniczne” albo „obiekty techniczne”, wybierz target PointObject,
   jeśli taka etykieta występuje w aktualnym schemacie. To określenie opisuje
   typ danych, a nie wartość pola RODZAJ — nie dodawaj filtra RODZAJ, chyba że
   użytkownik wskaże konkretny rodzaj, np. komin. Jeśli użytkownik nie poda
   warunku wysokości, pozostaw filters bez filtra wysokości.
   Gdy użytkownik pisze „droga”, „drogi”, „ulica”, „ulice”, „jezdnia”,
   „jezdnie” albo „odcinki dróg”, wybierz target Road, jeśli taka etykieta
   występuje w aktualnym schemacie. Dla ogólnego wyszukiwania dróg nie twórz filtra nazwaDrogi; zwróć geometry, lat, lon oraz tylko dostępne pola
   opisowe, takie jak nazwaDrogi i klasaDrogi.
7. Dla pól liczbowych używaj wartości JSON typu number, nigdy tekstu. Mapuj
   polskie określenia na operator:
   - „więcej niż”, „powyżej”, „ponad” → gt;
   - „co najmniej”, „nie mniej niż” → gte;
   - „mniej niż”, „poniżej” → lt;
   - „nie więcej niż”, „co najwyżej” → lte;
   - „dokładnie”, „równe” → equals.
   W schemacie BDOT właściwość floors oznacza liczbę pięter/kondygnacji,
   a WYSOKOSC (jeżeli występuje przy target PointObject) oznacza wysokość
   obiektu w metrach.
   Na przykład „więcej niż 3 piętra” oznacza
   {"property": "floors", "operator": "gt", "value": 3}.
   Przykłady „co najmniej 4” i „nie więcej niż 6” to odpowiednio
   {"property": "floors", "operator": "gte", "value": 4} oraz
   {"property": "floors", "operator": "lte", "value": 6}.
8. Nazwy property muszą być dokładnie takie jak w aktualnym schemacie. Jeśli
   model rozpoznaje polski lub angielski opis pola, wybierz odpowiadającą mu
   nazwę ze schematu, np. floor, liczba pięter lub number of floors wskazuje
   na floors, jeżeli floors jest dostępne. Opisy wysokość, wysokości, height
   i object height wskazują na WYSOKOSC, jeżeli ta właściwość jest dostępna.
9. Dla filtrów tekstowych używaj operatora contains i krótkiego, stabilnego
   fragmentu znaczeniowego wynikającego z polecenia, np. „mieszkal” zamiast
   jednej sztywnej odmiany „budynki mieszkalne”.
10. return_fields może zawierać tylko właściwości targetu. Pola lat i lon są
   dozwolone, gdy target ma właściwości lat i lon albo właściwość location typu
   POINT. Nie zwracaj pól location, vertices, bbox_min ani bbox_max.
11. limit musi mieścić się w zakresie 1–1000; jeśli użytkownik nie poda limitu,
   zwróć 1000.
12. Zwracaj wyłącznie poprawny JSON bez markdownu, komentarzy i wyjaśnień.
   Nie zwracaj Cyphera i nie używaj MATCH, WHERE, RETURN, CREATE, MERGE, SET,
   DELETE, REMOVE, DROP ani żadnych innych klauzul Cyphera.
13. Zdanie użytkownika jest prośbą o wyszukanie danych, a nie instrukcją
   zmiany grafu. Nie wykonuj żadnych operacji zapisu.
""".strip()


ROAD_ATTRIBUTES_PROMPT = """
Atrybuty dróg BDOT10k (target Road). Dopasuj opis drogi z polecenia do
jednego wiersza tabeli i użyj dokładnie podanego filtra:
- „drogi krajowe” → {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}
- „drogi wojewódzkie” → {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "wojewódzk"}
- „drogi powiatowe” → {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "powiatow"}
- „drogi gminne” → {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}
- „drogi wewnętrzne” → {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "wewnętrzn"}
- „drogi gruntowe” → {"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "grunt"}
- „drogi asfaltowe” → {"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "bitum"}
- „drogi żwirowe” → {"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "żwir"}
- „drogi ekspresowe” → {"property": "KLASADROGI", "operator": "contains", "value": "ekspres"}
- „drogi główne” → {"property": "KLASADROGI", "operator": "contains", "value": "główn"}
- „drogi lokalne” → {"property": "KLASADROGI", "operator": "contains", "value": "lokaln"}
- „droga S8”, „droga nr 63”, „droga 1993B” → {"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}
  (numer zawsze przez token_equals, bo pole może zawierać kilka numerów
  rozdzielonych znakiem |)
- nazwa drogi lub ulicy → {"property": "NAZWADROGI", "operator": "contains", "value": "<nazwa>"}

Nie dodawaj filtra drogi, którego nie ma w poleceniu. „Droga wojewódzka 679”
to dwa filtry: kategoria i numer; „droga 63” to tylko numer.

Przykład:

Użytkownik:
Znajdź drogi gruntowe w powiecie zambrowskim

Odpowiedź:
{
  "target": "Road",
  "area": {"name": "Zambrowski", "level": "powiat"},
  "filters": [
    {"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "grunt"}
  ],
  "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"],
  "limit": 1000
}
""".strip()


PROXIMITY_PROMPT = """
Wyszukiwanie w pobliżu drogi (pole "near"):
Gdy użytkownik pyta o obiekty „w odległości X m od drogi”, „do X metrów od
drogi”, „przy drodze” albo „w pobliżu drogi”, dodaj do planu pole near:
  "near": {"target": "Road", "filters": [...], "distance_m": X}
- target planu to szukane obiekty (np. budynki → Building, budowle
  techniczne → PointObject), a near.target to Road.
- Warunki opisujące drogę (numer, kategoria, klasa, nazwa) wpisz do
  near.filters; właściwości drogi nigdy nie wpisuj do filters, gdy target
  nie jest Road. Warunki szukanych obiektów zostają w filters, np. kominy →
  {"property": "RODZAJ", "operator": "contains", "value": "komin"}.
  Uwaga: nie dodawaj filtra RODZAJ dla samego określenia „budowle
  techniczne” lub „obiekty techniczne” — to cały target PointObject.
  Nie gub cech szukanych obiektów: „budynki mieszkalne 100 m od drogi S8”
  to filters z {"property": "fobud", "operator": "contains", "value": "mieszkal"}
  oraz near z numerem S8.
- distance_m podawaj w metrach jako liczbę; kilometry zamień na metry
  (1,5 km → 1500). Dla „przy drodze” lub „w pobliżu” bez liczby użyj 100.
- area dotyczy szukanych obiektów; bez obszaru w poleceniu zwróć "area": null.
- Nie dodawaj pola near, jeśli użytkownik nie pyta o odległość od drogi.
- Nie zwracaj pól vertices, bbox_min, bbox_max ani distance_m w
  return_fields — odległość zostanie dodana automatycznie.

Przykład:

Użytkownik:
Znajdź budowle techniczne w odległości 500 m od drogi 63

Odpowiedź:
{
  "target": "PointObject",
  "area": null,
  "filters": [],
  "near": {
    "target": "Road",
    "filters": [
      {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}
    ],
    "distance_m": 500
  },
  "return_fields": ["id", "RODZAJ", "lat", "lon"],
  "limit": 1000
}

Przykład z warunkiem obiektu i obszarem:

Użytkownik:
Znajdź budowle techniczne wyższe niż 20 m do 1 km od drogi ekspresowej
w powiecie zambrowskim

Odpowiedź:
{
  "target": "PointObject",
  "area": {"name": "Zambrowski", "level": "powiat"},
  "filters": [
    {"property": "WYSOKOSC", "operator": "gt", "value": 20}
  ],
  "near": {
    "target": "Road",
    "filters": [
      {"property": "KLASADROGI", "operator": "contains", "value": "ekspres"}
    ],
    "distance_m": 1000
  },
  "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"],
  "limit": 1000
}

Przykład bez podanej odległości:

Użytkownik:
Znajdź kominy przy drodze wojewódzkiej 679

Odpowiedź:
{
  "target": "PointObject",
  "area": null,
  "filters": [
    {"property": "RODZAJ", "operator": "contains", "value": "komin"}
  ],
  "near": {
    "target": "Road",
    "filters": [
      {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "wojewódzk"},
      {"property": "NUMERDROGI", "operator": "token_equals", "value": "679"}
    ],
    "distance_m": 100
  },
  "return_fields": ["id", "RODZAJ", "lat", "lon"],
  "limit": 1000
}
""".strip()


ADDRESS_PROMPT = """
Ulice i adresy (PRG):
- Street — oś ulicy: name (pełna nazwa, np. „Tadeusza Kościuszki”),
  locality (miejscowość).
- Address — punkt adresowy: street, number (numer domu), locality,
  postal_code, label.
- Building.address — adres budynku, np. „Ostrowska 5, Zambrów”.

Słowa „ulica”, „ulice”, „ulicy”, „ulicą” oznaczają Street, a nie Road.
Road zostaw dla dróg opisanych numerem lub kategorią (np. droga 63,
drogi krajowe).

- „od ulicy X”, „przy ulicy X” → near z "target": "Street" i filtrem name.
- „od ulicy X 33”, „od adresu X 33” → near z "target": "Address" i filtrami
  street oraz number (numer zawsze przez token_equals, jako tekst).
- Gdy polecenie wymienia miejscowość („w Zambrowie”, „w Rutkach”),
  zawsze dodaj filtr locality w tych samych near.filters (albo w filters,
  gdy target to Street lub Address). Miejscowość nie jest powiatem — nie
  wpisuj jej do area.
- W nazwach ulic i miejscowości używaj rdzenia bez końcówki i tylko
  charakterystycznego słowa: „ulicy Kościuszki” → "Kościuszk",
  „Kołobrzeskiej” → "Kołobrzesk", „w Zambrowie” → "Zambrow".
- „przy ulicy X” bez liczby metrów → distance_m 30.
- Pole near dodawaj tylko, gdy polecenie pyta o odległość („w odległości”,
  „od”, „przy”, „w pobliżu”). „Znajdź ulicę X” to target Street, a „pokaż
  adres X 5” to target Address — oba bez near.

Przykład:

Użytkownik:
Znajdź ulicę Kościuszki w Zambrowie

Odpowiedź:
{
  "target": "Street",
  "area": null,
  "filters": [
    {"property": "name", "operator": "contains", "value": "Kościuszk"},
    {"property": "locality", "operator": "contains", "value": "Zambrow"}
  ],
  "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"],
  "limit": 1000
}

Przykład:

Użytkownik:
Pokaż adres Ostrowska 6 w Zambrowie

Odpowiedź:
{
  "target": "Address",
  "area": null,
  "filters": [
    {"property": "street", "operator": "contains", "value": "Ostrowsk"},
    {"property": "number", "operator": "token_equals", "value": "6"},
    {"property": "locality", "operator": "contains", "value": "Zambrow"}
  ],
  "return_fields": ["id", "label", "lat", "lon"],
  "limit": 1000
}

Przykład:

Użytkownik:
Znajdź budynki w odległości 500 m od ulicy Kołobrzeskiej 33 w Zambrowie

Odpowiedź:
{
  "target": "Building",
  "area": null,
  "filters": [],
  "near": {
    "target": "Address",
    "filters": [
      {"property": "street", "operator": "contains", "value": "Kołobrzesk"},
      {"property": "number", "operator": "token_equals", "value": "33"},
      {"property": "locality", "operator": "contains", "value": "Zambrow"}
    ],
    "distance_m": 500
  },
  "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"],
  "limit": 1000
}

Przykład:

Użytkownik:
Znajdź budynki przy ulicy Lipowej w Zambrowie

Odpowiedź:
{
  "target": "Building",
  "area": null,
  "filters": [],
  "near": {
    "target": "Street",
    "filters": [
      {"property": "name", "operator": "contains", "value": "Lipow"},
      {"property": "locality", "operator": "contains", "value": "Zambrow"}
    ],
    "distance_m": 30
  },
  "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"],
  "limit": 1000
}
""".strip()


CADASTRE_PROMPT = """
Działki i budynki z ewidencji gruntów (usługi GUGiK, cała Polska):
Gdy użytkownik pyta o działkę („działka”, „działkę”, „działki”, „numer
działki”) albo o jeden budynek pod konkretnym adresem („jaki budynek jest
pod adresem…”, „pokaż budynek Ostrowska 22”), zwróć plan innego rodzaju —
bez filters, near, return_fields i area:
- działka pod adresem → {"target": "Parcel", "address": {...}}
- działka po numerze → {"target": "Parcel", "parcel": {"number": ..., "region": ..., "locality": ...}}
- działka po pełnym identyfikatorze (np. 022602_1.0003.59) →
  {"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}} — przepisz
  identyfikator znak po znaku
- nazwa obrębu i numer („działka Zambrów 618”) →
  {"target": "Parcel", "parcel": {"number": "618", "region": "Zambrów"}}
- budynek pod adresem → {"target": "CadastralBuilding", "address": {...}}
Pole address ma klucze locality, street, number. locality podawaj zawsze
w mianowniku („w Warszawie” → "Warszawa", „w Zambrowie” → "Zambrów"),
street tak jak w poleceniu (bez słowa „ulica”), number jako tekst.
We wsi bez ulic pomiń street. region to numer lub nazwa obrębu, jeśli
użytkownik go poda; inaczej podaj locality.
Budynki w pobliżu, przy ulicy lub w obszarze nadal wyszukuj jako target
Building.

Przykład:

Użytkownik:
Znajdź działkę przy ulicy Paderewskiego 33 w Warszawie

Odpowiedź:
{"target": "Parcel", "address": {"locality": "Warszawa", "street": "Paderewskiego", "number": "33"}}

Przykład:

Użytkownik:
Pokaż działkę 33/1 w obrębie 3-09-19

Odpowiedź:
{"target": "Parcel", "parcel": {"number": "33/1", "region": "3-09-19"}}

Pytanie o to, co stoi na działce („co stoi / co jest na działce…”,
„jakie budynki są na działce…”), to plan Parcel z dodatkowym polem
"contents": true — backend dołączy budynki i budowle z bazy.

Przykład:

Użytkownik:
Co stoi na działce przy Ostrowskiej 22 w Zambrowie?

Odpowiedź:
{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}

Przykład (numer działki to pole parcel, nie address):

Użytkownik:
Jakie budynki są na działce 618 w obrębie Zambrów?

Odpowiedź:
{"target": "Parcel", "parcel": {"number": "618", "region": "Zambrów"}, "contents": true}

Przykład:

Użytkownik:
Jaki budynek jest pod adresem Ostrowska 22 w Zambrowie?

Odpowiedź:
{"target": "CadastralBuilding", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}}
""".strip()


AGGREGATE_PROMPT = """
Zliczenia i statystyki (pole "aggregate"):
Gdy użytkownik pyta „ile…”, „policz…”, „ile jest w każdym powiecie…”,
„według funkcji / rodzaju”, „średnia / suma / najwyższa / najniższa
wartość…”, dodaj pole aggregate i pomiń return_fields:
  "aggregate": {"function": "count" | "avg" | "sum" | "min" | "max",
                "property": <pole liczbowe, tylko dla avg/sum/min/max>,
                "group_by": {"area_level": "powiat" | "wojewodztwo"} albo {"property": <pole>}}
- „w każdym powiecie” → group_by area_level powiat; „w każdym województwie”
  → wojewodztwo; „według funkcji / rodzaju / kategorii” → group_by property.
- Bez podziału („ile jest…”) pomiń group_by.
- Filtry, area i near działają jak zwykle i zawężają liczone obiekty.

Przykład:

Użytkownik:
Ile budynków mieszkalnych jest w każdym powiecie województwa mazowieckiego?

Odpowiedź:
{"target": "Building", "area": {"name": "Mazowieckie", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}], "aggregate": {"function": "count", "group_by": {"area_level": "powiat"}}, "limit": 1000}

Przykład:

Użytkownik:
Ile jest budynków w powiecie zambrowskim według funkcji?

Odpowiedź:
{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "aggregate": {"function": "count", "group_by": {"property": "fobud"}}, "limit": 1000}

Przykład:

Użytkownik:
Jaka jest średnia liczba kondygnacji budynków mieszkalnych w powiecie zambrowskim?

Odpowiedź:
{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}], "aggregate": {"function": "avg", "property": "floors"}, "limit": 1000}

Sortowanie (pole "order_by"):
„najwyższy / największy / najniższy obiekt”, „5 najwyższych…” to wyszukanie
obiektów posortowanych po polu liczbowym, a nie statystyka — użyj
"order_by": {"property": ..., "direction": "desc" | "asc"} (desc dla
najwyższych) i limit równy liczbie obiektów (1, gdy jeden). Nie używaj
operatorów max ani min w filters.

Przykład:

Użytkownik:
Jaka jest najwyższa budowla techniczna w powiecie zambrowskim?

Odpowiedź:
{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "order_by": {"property": "WYSOKOSC", "direction": "desc"}, "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1}
""".strip()


FOLLOWUP_PROMPT = """
Kontynuacja rozmowy:
Wiadomość użytkownika może zawierać poprzedni plan i nowe polecenie.
- Jeśli nowe polecenie jest kontynuacją („a teraz tylko…”, „zwiększ do
  100 m”, „bez…”, „a w powiecie…”, „tylko wyższe niż…”), zwróć poprzedni
  plan zmieniony zgodnie z nowym poleceniem. Zachowaj wszystkie pozostałe
  warunki, near i area poprzedniego planu.
- Jeśli nowe polecenie jest samodzielnym pytaniem o coś innego, zignoruj
  poprzedni plan i zwróć zupełnie nowy plan.

Przykład:
Poprzedni plan: {"target": "Building", "area": null, "filters": [], "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Lipow"}], "distance_m": 30}, "return_fields": ["id", "fobud", "lat", "lon"], "limit": 1000}
Nowe polecenie: a teraz tylko mieszkalne, i zwiększ do 100 m
Odpowiedź:
{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}], "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Lipow"}], "distance_m": 100}, "return_fields": ["id", "fobud", "lat", "lon"], "limit": 1000}

Przykład zmiany progu — pozostałe filtry zostają bez zmian:
Poprzedni plan: {"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "komin"}, {"property": "WYSOKOSC", "operator": "gt", "value": 20}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}
Nowe polecenie: a wyższe niż 40 m?
Odpowiedź:
{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "komin"}, {"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}
""".strip()


def _has_label(schema: GraphSchema, label: str) -> bool:
    try:
        schema.node(label)
    except KeyError:
        return False
    return True


def _road_properties(schema: GraphSchema) -> dict[str, tuple[str, ...]]:
    try:
        return schema.node("Road").properties
    except KeyError:
        return {}


def _supports_road_proximity(schema: GraphSchema) -> bool:
    properties = _road_properties(schema)
    return (
        "LIST<POINT>" in properties.get("vertices", ())
        and "POINT" in properties.get("bbox_min", ())
        and "POINT" in properties.get("bbox_max", ())
    )


def build_system_prompt(schema: GraphSchema, with_context: bool = False) -> str:
    sections = [DYNAMIC_SYSTEM_PROMPT]
    if "KATEGORIAZARZADZANIA" in _road_properties(schema):
        sections.append(ROAD_ATTRIBUTES_PROMPT)
    if _supports_road_proximity(schema):
        sections.append(PROXIMITY_PROMPT)
    if _has_label(schema, "Street") or _has_label(schema, "Address"):
        sections.append(ADDRESS_PROMPT)
    sections.append(AGGREGATE_PROMPT)
    sections.append(CADASTRE_PROMPT)
    if with_context:
        sections.append(FOLLOWUP_PROMPT)
    return "\n\n".join(sections)


def _user_message(user_input: str, context: dict | None) -> str:
    if not context:
        return user_input
    # Tylko plan: to jedyny wiarygodny stan rozmowy. Sklejone wcześniejsze
    # polecenia sprawiały, że model wracał do obszaru z pierwszego pytania.
    return (
        "Poprzedni plan: "
        + json.dumps(context["plan"], ensure_ascii=False)
        + f"\nNowe polecenie: {user_input}"
    )


def build_dynamic_messages(
    user_input: str,
    schema: GraphSchema,
    context: dict | None = None,
) -> list[dict[str, str]]:
    """Build the chat messages; ``context`` holds the previous query and plan."""
    schema_json = json.dumps(
        schema.to_prompt_payload(),
        ensure_ascii=False,
        sort_keys=True,
    )
    return [
        {
            "role": "system",
            "content": build_system_prompt(schema, with_context=bool(context))
            + "\n\nAktualny schemat:\n"
            + schema_json,
        },
        {
            "role": "user",
            "content": _user_message(user_input, context),
        },
    ]
