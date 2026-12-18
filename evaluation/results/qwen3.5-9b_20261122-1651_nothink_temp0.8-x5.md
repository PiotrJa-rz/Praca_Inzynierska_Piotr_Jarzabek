# Ewaluacja modelu qwen3.5:9b (temp0.8-x5)

- Myślenie (think): wyłączone
- Okno kontekstu: 12288, temperatura: 0.8
- Prompt: aktualny, korekty intencji: tak
- Polecenia: 540
- Poprawny plan (dokładność): **86.9%**
- Plan poprawny składniowo: 97.0%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 3.12 s, mediana 2.99 s, p95 4.56 s (530 wywołań)
- Powtórzenia: 5 na polecenie; identyczny plan we wszystkich: 28.7%; średnio 2.35 różnych planów na polecenie

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 60 | 86.7% | 100.0% | — |
| budowle | 60 | 75.0% | 98.3% | — |
| drogi | 65 | 100.0% | 100.0% | — |
| odleglosc_od_drogi | 60 | 90.0% | 100.0% | — |
| ulice_adresy | 60 | 96.7% | 100.0% | — |
| dzialki | 60 | 75.0% | 81.7% | — |
| statystyki | 60 | 78.3% | 96.7% | — |
| kontynuacja | 55 | 87.3% | 98.2% | — |
| odpornosc_jezykowa | 60 | 91.7% | 98.3% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 97.0% |
| target | 99.2% |
| area | 99.2% |
| filters | 90.4% |
| near | 98.3% |
| address | 100.0% |
| contents | 90.7% |
| parcel | 100.0% |
| aggregate | 98.3% |
| order_by | 100.0% |

## Błędne odpowiedzi (71)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B04 | Znajdź budynki mające więcej niż 4 kondygnacje w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}, {"property": "floors", "operator": "gt", "value": 4}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpit"}, {"property": "fobud", "operator": "contains", "value": "opiek"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P04 | Znajdź wieże widokowe w województwie dolnośląskim | kind | `Area level is not supported` |
| P06 | Pokaż wieże przeciwpożarowe | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wiez"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P08 | Znajdź słupy energetyczne w powiecie oleśnickim | filters | `{"target": "PointObject", "area": {"name": "Oleśnicki", "level": "powiat"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelewski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| D01 | Znajdź działkę przy ulicy Ostrowskiej 22 w Zambrowie | contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}` |
| D02 | Pokaż działkę 618 w obrębie Zambrów | kind | `Unknown plan fields: parcel` |
| D09 | Jakie obiekty są na działce 1270/6 w obrębie Zambrów? | kind | `Unknown plan fields: contents, parcel` |
| D10 | Pokaż budynek z ewidencji pod adresem Ostrowska 5, Zambrów | kind | `Unknown plan fields: address, contents` |
| S03 | Policz budowle techniczne według rodzaju w powiecie kłodzkim | kind | `Filter value must be a scalar` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | kind | `Area level is not supported` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "limit": 1000, "aggregate": {"function": "count"}}` |
| S12 | Pokaż 10 budynków z największą liczbą kondygnacji w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "floors", "operator": "gt", "value": 0}], "return_fields": ["id", "fobud", "floors", "geometry", "lat", "lon"], "limit": 10, "order_by": {"property": "floors", "direction": "desc"}}` |
| K07 | a w powiecie augustowskim? | filters | `{"target": "Building", "area": {"name": "Augustowski", "level": "powiat"}, "filters": [], "limit": 1000, "aggregate": {"function": "count"}}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysł"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
| L11 | dzialka przy ostrowskiej 22 w zambrowie | contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}` |
| B06 | Pokaż budynki handlowo-usługowe w powiecie augustowskim | filters | `{"target": "Building", "area": {"name": "Augustowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "usługow"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "opiek"}], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wiez"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P12 | Znajdź wieże szybów kopalnianych | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| N05 | Znajdź budynki przy drodze 66 | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "66"}], "distance_m": 30}}` |
| N08 | Znajdź budowle techniczne wyższe niż 30 m w odległości 3 km od drogi S8 | filters | `{"target": "PointObject", "area": null, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 3000}}` |
| N12 | Znajdź budynki handlowo-usługowe w odległości 500 m od drogi krajowej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "usługow"}], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "distance_m": 500}}` |
| D01 | Znajdź działkę przy ulicy Ostrowskiej 22 w Zambrowie | contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}` |
| D02 | Pokaż działkę 618 w obrębie Zambrów | kind | `Unknown plan fields: parcel` |
| D05 | Jaki budynek jest pod adresem Białostocka 49 w Zambrowie? | kind | `Unknown plan fields: address` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "limit": 1000, "aggregate": {"function": "count"}}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysł"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "pielęgnacj"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P04 | Znajdź wieże widokowe w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "widelic"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| N12 | Znajdź budynki handlowo-usługowe w odległości 500 m od drogi krajowej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "usługow"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "distance_m": 500}}` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| D01 | Znajdź działkę przy ulicy Ostrowskiej 22 w Zambrowie | kind | `Unknown plan fields: address, contents` |
| D05 | Jaki budynek jest pod adresem Białostocka 49 w Zambrowie? | kind | `Unknown plan fields: address` |
| D08 | Pokaż działkę numer 1270/6 w Zambrowie | kind | `Unknown plan fields: address, contents, parcel` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}, {"property": "floors", "operator": "gt", "value": 3}], "limit": 1000, "aggregate": {"function": "count"}}` |
| K07 | a w powiecie augustowskim? | kind | `return_fields must be a non-empty array` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "opieka zdrowotn"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P04 | Znajdź wieże widokowe w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "widel"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P06 | Pokaż wieże przeciwpożarowe | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P12 | Znajdź wieże szybów kopalnianych | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| N05 | Znajdź budynki przy drodze 66 | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "66"}], "distance_m": 30}}` |
| N12 | Znajdź budynki handlowo-usługowe w odległości 500 m od drogi krajowej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "usługow"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "distance_m": 500}}` |
| D10 | Pokaż budynek z ewidencji pod adresem Ostrowska 5, Zambrów | target, contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "5"}, "contents": true}` |
| D12 | Pokaż działkę 15/2 w obrębie Szumowo | kind | `Unknown plan fields: parcel` |
| S05 | Jaka jest maksymalna liczba kondygnacji budynków w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}], "limit": 1000, "aggregate": {"function": "max", "property": "floors"}}` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}, {"property": "floors", "operator": "gt", "value": 3}], "limit": 1000, "aggregate": {"function": "count"}}` |
| K07 | a w powiecie augustowskim? | filters | `{"target": "Building", "area": {"name": "Augustowski", "level": "powiat"}, "filters": [], "limit": 1000, "aggregate": {"function": "count"}}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| L03 | Chcę zobaczyć wszystkie budynki biurowe w województwie mazowieckim | kind | `Area level is not supported` |
| L11 | dzialka przy ostrowskiej 22 w zambrowie | contents | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "22"}, "contents": true}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | filters | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "szpital"}, {"property": "fobud", "operator": "contains", "value": "opieka zdrowotn"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "gospodarcz"}, {"property": "pfbud", "operator": "contains", "value": "rolnictw"}], "return_fields": ["id", "fobud", "address", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P06 | Pokaż wieże przeciwpożarowe | filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "wież"}], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzeleńskie", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| A01 | Znajdź ulicę Ostrowską w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "ulic", "operator": "contains", "value": "ostrowsk"}, {"property": "locality", "operator": "contains", "value": "zambrow"}], "return_fields": ["id", "name", "ulic", "geometry", "lat", "lon"], "limit": 1000}` |
| D02 | Pokaż działkę 618 w obrębie Zambrów | kind | `Unknown plan fields: parcel` |
| D10 | Pokaż budynek z ewidencji pod adresem Ostrowska 5, Zambrów | target | `{"target": "Parcel", "address": {"locality": "Zambrów", "street": "Ostrowska", "number": "5"}}` |
| D12 | Pokaż działkę 15/2 w obrębie Szumowo | kind | `Unknown plan fields: parcel` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters, aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}, {"property": "floors", "operator": "gt", "value": 3}], "return_fields": ["id", "fobud", "floors", "lat", "lon"], "limit": 1000}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
