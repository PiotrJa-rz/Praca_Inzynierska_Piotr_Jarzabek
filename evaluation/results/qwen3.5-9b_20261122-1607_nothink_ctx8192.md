# Ewaluacja modelu qwen3.5:9b (ctx8192)

- Myślenie (think): wyłączone
- Okno kontekstu: 8192, temperatura: 0
- Prompt: aktualny, korekty intencji: tak
- Polecenia: 108
- Poprawny plan (dokładność): **82.4%**
- Plan poprawny składniowo: 88.9%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 2.66 s, mediana 2.83 s, p95 4.33 s (106 wywołań)

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 12 | 91.7% | 100.0% | — |
| budowle | 12 | 83.3% | 100.0% | — |
| drogi | 13 | 100.0% | 100.0% | — |
| odleglosc_od_drogi | 12 | 91.7% | 100.0% | — |
| ulice_adresy | 12 | 100.0% | 100.0% | — |
| dzialki | 12 | 91.7% | 91.7% | — |
| statystyki | 12 | 83.3% | 100.0% | — |
| kontynuacja | 11 | 0.0% | 0.0% | — |
| odpornosc_jezykowa | 12 | 91.7% | 100.0% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 88.9% |
| target | 100.0% |
| area | 100.0% |
| filters | 94.0% |
| near | 95.0% |
| address | 100.0% |
| contents | 91.7% |
| parcel | 100.0% |
| aggregate | 100.0% |
| order_by | 100.0% |

## Błędne odpowiedzi (19)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "opieka zdrowotn"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P06 | Pokaż wieże przeciwpożarowe | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| N05 | Znajdź budynki przy drodze 66 | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "66"}], "distance_m": 30}}` |
| D10 | Pokaż budynek z ewidencji pod adresem Ostrowska 5, Zambrów | kind | `Unknown plan fields: address` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "limit": 1000, "aggregate": {"function": "count"}}` |
| K01 | a teraz tylko mieszkalne | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K02 | zwiększ do 100 m | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K03 | a wyższe niż 30 m? | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K04 | a w powiecie kłodzkim? | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K05 | a do 2 km? | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K06 | tylko kominy | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K07 | a w powiecie augustowskim? | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K08 | a teraz gminne | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K09 | a ile ich jest? | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K10 | Znajdź drogę S8 | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| K11 | a bez warunku pięter | kind | `ResponseError: the prompt is longer than the context length currently available to the model; shorten the prompt, adjust the context length in settings, or use a model with a longer context length (status code: 400)` |
| L11 | dzialka przy ostrowskiej 22 w zambrowie | contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}` |
