# Ewaluacja modelu qwen3.5:9b (bazowy-think)

- Myślenie (think): włączone
- Okno kontekstu: 12288, temperatura: 0
- Prompt: aktualny, korekty intencji: tak
- Polecenia: 108
- Poprawny plan (dokładność): **91.7%**
- Plan poprawny składniowo: 97.2%
- Zgodność wyników w Neo4j: 95.8%
- Czas odpowiedzi modelu: średnio 20.91 s, mediana 12.81 s, p95 81.50 s (106 wywołań)

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 12 | 83.3% | 100.0% | 83.3% |
| budowle | 12 | 83.3% | 100.0% | 83.3% |
| drogi | 13 | 92.3% | 100.0% | 100.0% |
| odleglosc_od_drogi | 12 | 100.0% | 100.0% | 100.0% |
| ulice_adresy | 12 | 100.0% | 100.0% | 100.0% |
| dzialki | 12 | 66.7% | 75.0% | — |
| statystyki | 12 | 100.0% | 100.0% | 100.0% |
| kontynuacja | 11 | 100.0% | 100.0% | 100.0% |
| odpornosc_jezykowa | 12 | 100.0% | 100.0% | 100.0% |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 96.3% |
| target | 100.0% |
| area | 98.0% |
| filters | 95.8% |
| near | 100.0% |
| address | 100.0% |
| contents | 100.0% |
| parcel | 100.0% |
| aggregate | 100.0% |
| order_by | 100.0% |

## Błędne odpowiedzi (9)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "opieka zdrowotn"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| B08 | Znajdź budynki magazynowe w powiecie bolesławieckim | area | `{"target": "Building", "area": {"name": "Bolesławiec", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "magazynow"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P05 | Znajdź maszty telekomunikacyjne | filters | `{"target": "PointObject", "area": null, "filters": [], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000}` |
| P06 | Pokaż wieże przeciwpożarowe | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000}` |
| R11 | Znajdź drogi wewnętrzne w powiecie zambrowskim | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KLASADROGI", "operator": "contains", "value": "wewnętrzn"}], "return_fields": ["id", "geometry", "NAZWADROGI", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| D05 | Jaki budynek jest pod adresem Białostocka 49 w Zambrowie? | kind | `{"target": "Building", "area": null, "filters": [{"property": "address", "operator": "contains", "value": "Bialostocka 49 w Zambrów"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| D07 | Co jest na działce przy Kościelnej 5 w Zambrowie? | kind | `Unknown plan fields: address, contents` |
| D09 | Jakie obiekty są na działce 1270/6 w obrębie Zambrów? | kind | `Unknown plan fields: contents, parcel` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | kind | `Ollama response is not valid JSON` |
