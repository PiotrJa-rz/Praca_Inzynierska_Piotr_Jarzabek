# Ewaluacja modelu llama3.1:8b (ctx2048)

- Myślenie (think): domyślnie
- Okno kontekstu: 2048, temperatura: 0
- Prompt: aktualny, korekty intencji: tak
- Polecenia: 108
- Poprawny plan (dokładność): **8.3%**
- Plan poprawny składniowo: 12.0%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 71.30 s, mediana 7.46 s, p95 297.61 s (106 wywołań)

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 12 | 0.0% | 0.0% | — |
| budowle | 12 | 0.0% | 0.0% | — |
| drogi | 13 | 0.0% | 0.0% | — |
| odleglosc_od_drogi | 12 | 0.0% | 0.0% | — |
| ulice_adresy | 12 | 0.0% | 0.0% | — |
| dzialki | 12 | 33.3% | 33.3% | — |
| statystyki | 12 | 0.0% | 0.0% | — |
| kontynuacja | 11 | 45.5% | 81.8% | — |
| odpornosc_jezykowa | 12 | 0.0% | 0.0% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 12.0% |
| target | 100.0% |
| parcel | 100.0% |
| contents | 100.0% |
| address | 100.0% |
| filters | 66.7% |
| near | 100.0% |
| area | 50.0% |
| aggregate | 100.0% |

## Błędne odpowiedzi (99)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B01 | Znajdź budynki mieszkalne w powiecie zambrowskim | kind | `Unknown plan fields: nodes, relationships` |
| B02 | Pokaż budynki przemysłowe w powiecie piotrkowskim | kind | `Unknown plan fields: edges, nodes, queries` |
| B03 | Znajdź budynki biurowe w województwie dolnośląskim | kind | `Ollama response is not valid JSON` |
| B04 | Znajdź budynki mające więcej niż 4 kondygnacje w powiecie zambrowskim | kind | `Unknown plan fields: nodes, relationships` |
| B05 | Znajdź budynki mieszkalne z co najmniej 5 piętrami w województwie mazowieckim | kind | `Ollama response is not valid JSON` |
| B06 | Pokaż budynki handlowo-usługowe w powiecie augustowskim | kind | `Unknown plan fields: nodes, relationships` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | kind | `Unknown plan fields: nodes` |
| B08 | Znajdź budynki magazynowe w powiecie bolesławieckim | kind | `Ollama response is not valid JSON` |
| B09 | Znajdź budynki mające nie więcej niż 2 kondygnacje w powiecie kłodzkim | kind | `Ollama response is not valid JSON` |
| B10 | Pokaż budynki oświaty w powiecie zambrowskim | kind | `Unknown plan fields: nodes, relationships` |
| B11 | Znajdź budynki z dokładnie 3 piętrami w powiecie olsztyńskim | kind | `Unknown plan fields: nodes, relationships` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | kind | `Ollama response is not valid JSON` |
| P01 | Znajdź kominy w powiecie zambrowskim | kind | `Unknown plan fields: nodes, relationships` |
| P02 | Pokaż budowle techniczne w powiecie kłodzkim | kind | `Unknown plan fields: nodes, relationships` |
| P03 | Znajdź budowle techniczne wyższe niż 50 metrów | kind | `Unknown plan fields: nodes, relationships` |
| P04 | Znajdź wieże widokowe w województwie dolnośląskim | kind | `Ollama response is not valid JSON` |
| P05 | Znajdź maszty telekomunikacyjne | kind | `Unknown plan fields: nodes` |
| P06 | Pokaż wieże przeciwpożarowe | kind | `Unknown plan fields: nodes, relationships` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | kind | `ResponseError: prediction aborted, token repeat limit reached (status code: 500)` |
| P08 | Znajdź słupy energetyczne w powiecie oleśnickim | kind | `Unknown plan fields: filter` |
| P09 | Pokaż budowle techniczne o wysokości co najmniej 100 metrów w województwie dolnośląskim | kind | `Unknown plan fields: edges, nodes, relationships` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | kind | `Unknown plan fields: nodes, relationships` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | kind | `Ollama response is not valid JSON` |
| P12 | Znajdź wieże szybów kopalnianych | kind | `Unknown plan fields: nodes, relationships` |
| R01 | Znajdź drogi krajowe w powiecie zambrowskim | kind | `Unknown plan fields: nodes` |
| R02 | Pokaż drogi wojewódzkie | kind | `Unknown plan fields: nodes` |
| R03 | Pokaż wszystkie drogi gruntowe | kind | `Unknown plan fields: nodes, relationships` |
| R04 | Znajdź drogi asfaltowe w powiecie zambrowskim | kind | `ResponseError: prediction aborted, token repeat limit reached (status code: 500)` |
| R05 | Pokaż drogę S8 | kind | `Unknown plan fields: properties` |
| R06 | Znajdź drogę krajową numer 63 | kind | `Unknown plan fields: properties` |
| R07 | Znajdź drogi ekspresowe | kind | `Unknown plan fields: nodes, relationships` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | kind | `Unknown plan fields: nodes, relationships` |
| R09 | Znajdź drogi gminne w powiecie zambrowskim | kind | `Unknown plan fields: nodes, relationships` |
| R10 | Pokaż drogę wojewódzką 679 | kind | `Unknown plan fields: properties` |
| R11 | Znajdź drogi wewnętrzne w powiecie zambrowskim | kind | `Unknown plan fields: nodes` |
| R12 | Pokaż drogę 1993B | kind | `Unknown plan fields: geometry, id, name` |
| R13 | Znajdź drogi główne o nawierzchni bitumicznej | kind | `Unknown plan fields: nodes, relationships` |
| N01 | Znajdź budynki w odległości 200 m od drogi S8 | kind | `Ollama response is not valid JSON` |
| N02 | Znajdź kominy do 1 km od drogi 63 | kind | `ResponseError: prediction aborted, token repeat limit reached (status code: 500)` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | kind | `Ollama response is not valid JSON` |
| N04 | Znajdź budowle techniczne w promieniu 2 km od drogi ekspresowej | kind | `Unknown plan fields: edges, nodes, queries` |
| N05 | Znajdź budynki przy drodze 66 | kind | `ResponseError: prediction aborted, token repeat limit reached (status code: 500)` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | kind | `Ollama response is not valid JSON` |
| N07 | Znajdź budynki w odległości 1,5 km od drogi wojewódzkiej 679 | kind | `Unknown plan fields: nodes, relationships` |
| N08 | Znajdź budowle techniczne wyższe niż 30 m w odległości 3 km od drogi S8 | kind | `Unknown plan fields: edges, nodes, queries, relationships` |
| N09 | Znajdź budynki z więcej niż 2 kondygnacjami w odległości 300 m od drogi 63 w powiecie zambrowskim | kind | `Ollama response is not valid JSON` |
| N10 | Pokaż kominy w pobliżu dróg gruntowych | kind | `Unknown plan fields: nodes, relationships` |
| N11 | Znajdź budynki do 250 m od drogi powiatowej 2025B | kind | `Unknown plan fields: nodes, relationships` |
| N12 | Znajdź budynki handlowo-usługowe w odległości 500 m od drogi krajowej | kind | `Unknown plan fields: nodes, relationships` |
| A01 | Znajdź ulicę Ostrowską w Zambrowie | kind | `Unknown plan fields: properties` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A03 | Znajdź budynki przy ulicy Kościelnej w Zambrowie | kind | `ResponseError: prediction aborted, token repeat limit reached (status code: 500)` |
| A04 | Znajdź budynki w odległości 100 m od ulicy Mazowieckiej w Zambrowie | kind | `ResponseError: prediction aborted, token repeat limit reached (status code: 500)` |
| A05 | Znajdź budynki w odległości 200 m od adresu Ostrowska 22 w Zambrowie | kind | `Unknown plan fields: nodes, relationships` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Ollama response is not valid JSON` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | kind | `Ollama response is not valid JSON` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | kind | `Ollama response is not valid JSON` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | kind | `Unknown plan fields: properties` |
| A10 | Znajdź ulice w Szumowie | kind | `Unknown plan fields: nodes, relationships` |
| A11 | Pokaż budynki przy ulicy Targowej | kind | `Unknown plan fields: edges, nodes, queries, relationships` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| D01 | Znajdź działkę przy ulicy Ostrowskiej 22 w Zambrowie | kind | `Unknown plan fields: address` |
| D02 | Pokaż działkę 618 w obrębie Zambrów | kind | `Ollama response is not valid JSON` |
| D06 | Pokaż działkę pod adresem Marszałkowska 10 w Warszawie | kind | `Unknown plan fields: address` |
| D07 | Co jest na działce przy Kościelnej 5 w Zambrowie? | kind | `Unknown plan fields: address` |
| D08 | Pokaż działkę numer 1270/6 w Zambrowie | kind | `Unknown plan fields: address, id` |
| D09 | Jakie obiekty są na działce 1270/6 w obrębie Zambrów? | kind | `Ollama response is not valid JSON` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | kind | `Unknown plan fields: address, id` |
| D12 | Pokaż działkę 15/2 w obrębie Szumowo | kind | `Unknown plan fields: address, id` |
| S01 | Ile jest budynków mieszkalnych w powiecie zambrowskim? | kind | `Unknown plan fields: result` |
| S02 | Ile kominów jest w każdym powiecie województwa dolnośląskiego? | kind | `Unknown plan fields: result` |
| S03 | Policz budowle techniczne według rodzaju w powiecie kłodzkim | kind | `ResponseError: prediction aborted, token repeat limit reached (status code: 500)` |
| S04 | Jaka jest średnia wysokość kominów w powiecie zambrowskim? | kind | `Unknown plan fields: description, source, unit, value` |
| S05 | Jaka jest maksymalna liczba kondygnacji budynków w powiecie zambrowskim? | kind | `Unknown plan fields: max_floors` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | kind | `Unknown plan fields: response` |
| S07 | Jaki jest najniższy obiekt techniczny w powiecie zambrowskim? | kind | `Ollama response is not valid JSON` |
| S08 | Ile jest dróg krajowych w powiecie zambrowskim? | kind | `Unknown plan fields: properties` |
| S09 | Ile dróg jest w powiecie zambrowskim według kategorii zarządzania? | kind | `Ollama response is not valid JSON` |
| S10 | Ile budynków jest w każdym województwie? | kind | `Unknown plan fields: nodes, relationships` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | kind | `Unknown plan fields: count` |
| S12 | Pokaż 10 budynków z największą liczbą kondygnacji w powiecie zambrowskim | kind | `Unknown plan fields: nodes, relationships` |
| K04 | a w powiecie kłodzkim? | area, filters | `{"target": "PointObject", "area": {"name": "Kłodzko", "level": "powiat"}, "filters": [{"property": "TERYT", "operator": "contains", "value": "4223"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| K06 | tylko kominy | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "KATEGORIAISTNIENIA", "operator": "contains", "value": "komin"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}], "distance_m": 500}}` |
| K07 | a w powiecie augustowskim? | area | `{"target": "Building", "area": {"name": "Augustów", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}], "limit": 1000, "aggregate": {"function": "count"}}` |
| K08 | a teraz gminne | kind | `Area level is not supported` |
| K09 | a ile ich jest? | kind | `Unknown plan fields: return_type` |
| K10 | Znajdź drogę S8 | filters | `{"target": "Road", "area": null, "filters": [{"property": "NAZWADROGI", "operator": "equals", "value": "S8"}], "return_fields": ["id", "NAZWADROGI", "KATEGORIAZARZADZANIA", "KLASADROGI", "NUMERDROGI"], "limit": 1000}` |
| L01 | znajdz budynki mieszkalne w powiecie zambrowskim | kind | `Ollama response is not valid JSON` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | kind | `Unknown plan fields: nodes, relationships` |
| L03 | Chcę zobaczyć wszystkie budynki biurowe w województwie mazowieckim | kind | `Ollama response is not valid JSON` |
| L04 | budynki mieszkalne zambrowski | kind | `Ollama response is not valid JSON` |
| L05 | Interesują mnie obiekty techniczne w powiecie kłodzkim, które mają ponad 60 metrów | kind | `Ollama response is not valid JSON` |
| L06 | Find residential buildings in Zambrowski county | kind | `Ollama response is not valid JSON` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | kind | `Ollama response is not valid JSON` |
| L08 | Wyszukaj drogi o nawierzchni gruntowej w powiecie zambrowskim | kind | `Unknown plan fields: nodes, relationships` |
| L09 | Budynki mieszkalne powyżej trzech pięter w powiecie zambrowskim | kind | `Unknown plan fields: edges, nodes, queries, relationships` |
| L10 | Ile jest kominów w pow. zambrowskim? | kind | `Unknown plan fields: count, filter` |
| L11 | dzialka przy ostrowskiej 22 w zambrowie | kind | `Unknown plan fields: code, geometry, id, level, location, name` |
| L12 | Pokaż budynki w odległości pół kilometra od drogi 63 | kind | `Unknown plan fields: edges, nodes, relationships` |
