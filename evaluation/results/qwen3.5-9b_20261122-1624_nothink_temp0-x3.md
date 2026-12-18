# Ewaluacja modelu qwen3.5:9b (temp0-x3)

- Myślenie (think): wyłączone
- Okno kontekstu: 12288, temperatura: 0
- Prompt: aktualny, korekty intencji: tak
- Polecenia: 324
- Poprawny plan (dokładność): **92.6%**
- Plan poprawny składniowo: 99.1%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 3.08 s, mediana 2.94 s, p95 4.45 s (318 wywołań)
- Powtórzenia: 3 na polecenie; identyczny plan we wszystkich: 96.3%; średnio 1.04 różnych planów na polecenie

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 36 | 91.7% | 100.0% | — |
| budowle | 36 | 83.3% | 100.0% | — |
| drogi | 39 | 100.0% | 100.0% | — |
| odleglosc_od_drogi | 36 | 91.7% | 100.0% | — |
| ulice_adresy | 36 | 100.0% | 100.0% | — |
| dzialki | 36 | 91.7% | 91.7% | — |
| statystyki | 36 | 83.3% | 100.0% | — |
| kontynuacja | 33 | 100.0% | 100.0% | — |
| odpornosc_jezykowa | 36 | 91.7% | 100.0% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 99.1% |
| target | 100.0% |
| area | 100.0% |
| filters | 94.7% |
| near | 95.8% |
| address | 100.0% |
| contents | 91.7% |
| parcel | 100.0% |
| aggregate | 100.0% |
| order_by | 100.0% |

## Błędne odpowiedzi (24)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "opieka zdrowotn"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P06 | Pokaż wieże przeciwpożarowe | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| N05 | Znajdź budynki przy drodze 66 | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "66"}], "distance_m": 30}}` |
| D10 | Pokaż budynek z ewidencji pod adresem Ostrowska 5, Zambrów | kind | `Unknown plan fields: address` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "limit": 1000, "aggregate": {"function": "count"}}` |
| L11 | dzialka przy ostrowskiej 22 w zambrowie | contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "opieka zdrowotn"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P06 | Pokaż wieże przeciwpożarowe | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| N05 | Znajdź budynki przy drodze 66 | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "66"}], "distance_m": 30}}` |
| D10 | Pokaż budynek z ewidencji pod adresem Ostrowska 5, Zambrów | kind | `Unknown plan fields: address` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "limit": 1000, "aggregate": {"function": "count"}}` |
| L11 | dzialka przy ostrowskiej 22 w zambrowie | contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "opieka zdrowotn"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P06 | Pokaż wieże przeciwpożarowe | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| N05 | Znajdź budynki przy drodze 66 | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "66"}], "distance_m": 30}}` |
| D10 | Pokaż budynek z ewidencji pod adresem Ostrowska 5, Zambrów | kind | `Unknown plan fields: address` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "limit": 1000, "aggregate": {"function": "count"}}` |
| L11 | dzialka przy ostrowskiej 22 w zambrowie | contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}` |
