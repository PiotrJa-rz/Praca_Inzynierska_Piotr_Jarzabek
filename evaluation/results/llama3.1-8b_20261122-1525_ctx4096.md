# Ewaluacja modelu llama3.1:8b (ctx4096)

- Myślenie (think): domyślnie
- Okno kontekstu: 4096, temperatura: 0
- Prompt: aktualny, korekty intencji: tak
- Polecenia: 108
- Poprawny plan (dokładność): **20.4%**
- Plan poprawny składniowo: 50.9%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 1.51 s, mediana 1.63 s, p95 2.31 s (106 wywołań)

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 12 | 0.0% | 66.7% | — |
| budowle | 12 | 0.0% | 75.0% | — |
| drogi | 13 | 0.0% | 38.5% | — |
| odleglosc_od_drogi | 12 | 0.0% | 0.0% | — |
| ulice_adresy | 12 | 0.0% | 0.0% | — |
| dzialki | 12 | 100.0% | 100.0% | — |
| statystyki | 12 | 8.3% | 41.7% | — |
| kontynuacja | 11 | 72.7% | 81.8% | — |
| odpornosc_jezykowa | 12 | 8.3% | 58.3% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 50.9% |
| target | 80.0% |
| area | 87.9% |
| filters | 40.5% |
| order_by | 3.2% |
| address | 100.0% |
| contents | 100.0% |
| parcel | 100.0% |
| aggregate | 16.7% |
| near | 100.0% |

## Błędne odpowiedzi (86)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B01 | Znajdź budynki mieszkalne w powiecie zambrowskim | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "BUDYNKI MIESZKALNE"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| B02 | Pokaż budynki przemysłowe w powiecie piotrkowskim | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Piotrkowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "przemysłowy"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| B03 | Znajdź budynki biurowe w województwie dolnośląskim | target, area, filters, order_by | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "budynek biurowy"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 10, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| B04 | Znajdź budynki mające więcej niż 4 kondygnacje w powiecie zambrowskim | kind | `Unknown filter property: floors` |
| B05 | Znajdź budynki mieszkalne z co najmniej 5 piętrami w województwie mazowieckim | kind | `Area level is not supported` |
| B06 | Pokaż budynki handlowo-usługowe w powiecie augustowskim | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Augustowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "handlowo-usługowy"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | kind | `Filter must contain property, operator and value` |
| B08 | Znajdź budynki magazynowe w powiecie bolesławieckim | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Bolesławiecki", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "magazyn"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| B09 | Znajdź budynki mające nie więcej niż 2 kondygnacje w powiecie kłodzkim | kind | `Unknown filter property: floors` |
| B10 | Pokaż budynki oświaty w powiecie zambrowskim | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "budynek oświaty"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| B11 | Znajdź budynki z dokładnie 3 piętrami w powiecie olsztyńskim | area, filters, order_by | `{"target": "Building", "area": null, "filters": [{"property": "floors", "operator": "equals", "value": 3}, {"property": "address", "operator": "contains", "value": "Olsztyn"}], "return_fields": ["id", "floors", "address"], "limit": 1000, "order_by": {"property": "floors", "direction": "asc"}}` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "budynki gospodarcze dla rolnictwa"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| P01 | Znajdź kominy w powiecie zambrowskim | order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "komina"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| P02 | Pokaż budowle techniczne w powiecie kłodzkim | filters, order_by | `{"target": "PointObject", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "budowla techniczna"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 10, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| P03 | Znajdź budowle techniczne wyższe niż 50 metrów | order_by | `{"target": "PointObject", "area": null, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 50}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 10, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| P04 | Znajdź wieże widokowe w województwie dolnośląskim | kind | `Area level is not supported` |
| P05 | Znajdź maszty telekomunikacyjne | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "KOD10K", "operator": "equals", "value": "MST"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 100}` |
| P06 | Pokaż wieże przeciwpożarowe | kind | `Filter must contain property, operator and value` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| P08 | Znajdź słupy energetyczne w powiecie oleśnickim | order_by | `{"target": "PointObject", "area": {"name": "Oleśnicki", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "słup energetyczny"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| P09 | Pokaż budowle techniczne o wysokości co najmniej 100 metrów w województwie dolnośląskim | kind | `Area level is not supported` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "wieża obserwacyjna"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area, order_by | `{"target": "PointObject", "area": {"name": "Strzelin", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 100, "order_by": {"property": "WYSOKOSC", "direction": "asc"}}` |
| P12 | Znajdź wieże szybów kopalnianych | filters, order_by | `{"target": "PointObject", "area": null, "filters": [{"property": "KOD10K", "operator": "equals", "value": "A.1.1.1"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| R01 | Znajdź drogi krajowe w powiecie zambrowskim | filters, order_by | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KLASADROGI", "operator": "equals", "value": "droga krajowa"}], "return_fields": ["id", "NAZWADROGI", "KLASADROGI"], "limit": 10, "order_by": {"property": "NAZWADROGI", "direction": "asc"}}` |
| R02 | Pokaż drogi wojewódzkie | kind | `Filter must contain property, operator and value` |
| R03 | Pokaż wszystkie drogi gruntowe | kind | `Filter must contain property, operator and value` |
| R04 | Znajdź drogi asfaltowe w powiecie zambrowskim | filters, order_by | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KLASADROGI", "operator": "equals", "value": "asfaltowa"}], "return_fields": ["id", "NAZWADROGI", "KLASADROGI"], "limit": 10, "order_by": {"property": "NAZWADROGI", "direction": "asc"}}` |
| R05 | Pokaż drogę S8 | kind | `Filter must contain property, operator and value` |
| R06 | Znajdź drogę krajową numer 63 | kind | `Filter must contain property, operator and value` |
| R07 | Znajdź drogi ekspresowe | kind | `return_fields must be a non-empty array` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "KLASADROGI", "operator": "equals", "value": "powiatowa"}, {"property": "MATERIALNAWIERZCHNI", "operator": "equals", "value": "żwirowa"}], "return_fields": ["id", "NAZWADROGI", "NUMERDROGI", "KLASADROGI", "MATERIALNAWIERZCHNI"], "limit": 100}` |
| R09 | Znajdź drogi gminne w powiecie zambrowskim | filters, order_by | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KLASADROGI", "operator": "equals", "value": "droga gminna"}], "return_fields": ["id", "NAZWADROGI", "KLASADROGI", "geometry"], "limit": 10, "order_by": {"property": "NAZWADROGI", "direction": "asc"}}` |
| R10 | Pokaż drogę wojewódzką 679 | kind | `Filter must contain property, operator and value` |
| R11 | Znajdź drogi wewnętrzne w powiecie zambrowskim | filters, order_by | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KLASADROGI", "operator": "equals", "value": "droga wewnętrzna"}], "return_fields": ["id", "NAZWADROGI", "KLASADROGI"], "limit": 10, "order_by": {"property": "NAZWADROGI", "direction": "asc"}}` |
| R12 | Pokaż drogę 1993B | kind | `Filter must contain property, operator and value` |
| R13 | Znajdź drogi główne o nawierzchni bitumicznej | kind | `return_fields must be a non-empty array` |
| N01 | Znajdź budynki w odległości 200 m od drogi S8 | kind | `Unsupported filter operator` |
| N02 | Znajdź kominy do 1 km od drogi 63 | kind | `Filter must contain property, operator and value` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | kind | `Filter must contain property, operator and value` |
| N04 | Znajdź budowle techniczne w promieniu 2 km od drogi ekspresowej | kind | `Unknown near fields: distance, property` |
| N05 | Znajdź budynki przy drodze 66 | kind | `Filter must contain property, operator and value` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | kind | `Filter must contain property, operator and value` |
| N07 | Znajdź budynki w odległości 1,5 km od drogi wojewódzkiej 679 | kind | `Unsupported filter operator` |
| N08 | Znajdź budowle techniczne wyższe niż 30 m w odległości 3 km od drogi S8 | kind | `Unknown near fields: distance, id` |
| N09 | Znajdź budynki z więcej niż 2 kondygnacjami w odległości 300 m od drogi 63 w powiecie zambrowskim | kind | `Unsupported filter operator` |
| N10 | Pokaż kominy w pobliżu dróg gruntowych | kind | `Filter must contain property, operator and value` |
| N11 | Znajdź budynki do 250 m od drogi powiatowej 2025B | kind | `Unknown filter fields: args` |
| N12 | Znajdź budynki handlowo-usługowe w odległości 500 m od drogi krajowej | kind | `Filter must contain property, operator and value` |
| A01 | Znajdź ulicę Ostrowską w Zambrowie | kind | `Unknown plan fields: address` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A03 | Znajdź budynki przy ulicy Kościelnej w Zambrowie | kind | `Unknown plan fields: address` |
| A04 | Znajdź budynki w odległości 100 m od ulicy Mazowieckiej w Zambrowie | kind | `Unknown plan fields: address` |
| A05 | Znajdź budynki w odległości 200 m od adresu Ostrowska 22 w Zambrowie | kind | `Unknown plan fields: address` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | kind | `Unknown plan fields: address` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | kind | `Unknown near fields: geometry, radius` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | kind | `Unknown plan fields: address` |
| A10 | Znajdź ulice w Szumowie | kind | `Area level is not supported` |
| A11 | Pokaż budynki przy ulicy Targowej | kind | `Unknown plan fields: address` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| S01 | Ile jest budynków mieszkalnych w powiecie zambrowskim? | target, filters, aggregate, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "BUDYNKI MIESZKALNE"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S02 | Ile kominów jest w każdym powiecie województwa dolnośląskiego? | kind | `Area level is not supported` |
| S03 | Policz budowle techniczne według rodzaju w powiecie kłodzkim | filters, aggregate, order_by | `{"target": "PointObject", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "budowla techniczna"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "RODZAJ", "direction": "asc"}}` |
| S04 | Jaka jest średnia wysokość kominów w powiecie zambrowskim? | aggregate, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "komin"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "order_by": {"property": "WYSOKOSC", "direction": "asc"}}` |
| S05 | Jaka jest maksymalna liczba kondygnacji budynków w powiecie zambrowskim? | kind | `Unknown filter property: floors` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | kind | `Area level is not supported` |
| S08 | Ile jest dróg krajowych w powiecie zambrowskim? | kind | `Filter must contain property, operator and value` |
| S09 | Ile dróg jest w powiecie zambrowskim według kategorii zarządzania? | area, filters, aggregate, order_by | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "equals", "value": "powiat"}], "return_fields": ["id", "NAZWADROGI", "KATEGORIAZARZADZANIA"], "limit": 1, "order_by": {"property": "KATEGORIAZARZADZANIA", "direction": "asc"}}` |
| S10 | Ile budynków jest w każdym województwie? | kind | `Area level is not supported` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | kind | `Unknown filter property: floors` |
| S12 | Pokaż 10 budynków z największą liczbą kondygnacji w powiecie zambrowskim | kind | `Unknown filter property: floors` |
| K08 | a teraz gminne | kind | `Area level is not supported` |
| K09 | a ile ich jest? | kind | `Unknown return field: count` |
| K10 | Znajdź drogę S8 | filters | `{"target": "Road", "area": null, "filters": [{"property": "NAZWADROGI", "operator": "equals", "value": "S8"}], "return_fields": ["id", "NAZWADROGI", "geometry"], "limit": 1000}` |
| L01 | znajdz budynki mieszkalne w powiecie zambrowskim | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "BUDYNKI MIESZKALNE"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 10, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | filters, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| L03 | Chcę zobaczyć wszystkie budynki biurowe w województwie mazowieckim | kind | `Area level is not supported` |
| L04 | budynki mieszkalne zambrowski | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "BUDYNKI MIESZKALNE"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| L05 | Interesują mnie obiekty techniczne w powiecie kłodzkim, które mają ponad 60 metrów | order_by | `{"target": "PointObject", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 60}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| L06 | Find residential buildings in Zambrowski county | kind | `Filter must contain property, operator and value` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | kind | `Filter must contain property, operator and value` |
| L08 | Wyszukaj drogi o nawierzchni gruntowej w powiecie zambrowskim | kind | `Filter must contain property, operator and value` |
| L09 | Budynki mieszkalne powyżej trzech pięter w powiecie zambrowskim | target, filters, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "BUDYNKI MIESZKALNE"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| L10 | Ile jest kominów w pow. zambrowskim? | aggregate, order_by | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "equals", "value": "komin"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| L12 | Pokaż budynki w odległości pół kilometra od drogi 63 | kind | `Filter must contain property, operator and value` |
