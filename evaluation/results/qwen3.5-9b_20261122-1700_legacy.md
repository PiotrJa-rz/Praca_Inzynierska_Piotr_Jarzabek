# Ewaluacja modelu qwen3.5:9b (legacy)

- Myślenie (think): domyślnie
- Okno kontekstu: 12288, temperatura: 0
- Prompt: pierwsza wersja (tylko budynki), korekty intencji: tak
- Polecenia: 12
- Poprawny plan (dokładność): **33.3%**
- Plan poprawny składniowo: 91.7%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 16.18 s, mediana 13.62 s, p95 27.74 s (12 wywołań)

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 12 | 33.3% | 91.7% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 91.7% |
| target | 100.0% |
| area | 100.0% |
| filters | 36.4% |

## Błędne odpowiedzi (8)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B04 | Znajdź budynki mające więcej niż 4 kondygnacje w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B05 | Znajdź budynki mieszkalne z co najmniej 5 piętrami w województwie mazowieckim | filters | `{"target": "Building", "area": {"name": "Mazowieckie", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | kind | `Legacy answer is not a valid plan` |
| B08 | Znajdź budynki magazynowe w powiecie bolesławieckim | filters | `{"target": "Building", "area": {"name": "Bolesławiecki", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki przemysłow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B09 | Znajdź budynki mające nie więcej niż 2 kondygnacje w powiecie kłodzkim | filters | `{"target": "Building", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B10 | Pokaż budynki oświaty w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B11 | Znajdź budynki z dokładnie 3 piętrami w powiecie olsztyńskim | filters | `{"target": "Building", "area": {"name": "Olsztyński", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki przemysłow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
