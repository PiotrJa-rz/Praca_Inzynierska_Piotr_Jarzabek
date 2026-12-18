# Ewaluacja modelu llama3.1:8b (temp0-x3)

- Myślenie (think): domyślnie
- Okno kontekstu: 12288, temperatura: 0
- Prompt: aktualny, korekty intencji: tak
- Polecenia: 324
- Poprawny plan (dokładność): **82.4%**
- Plan poprawny składniowo: 97.2%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 1.55 s, mediana 1.55 s, p95 2.31 s (318 wywołań)
- Powtórzenia: 3 na polecenie; identyczny plan we wszystkich: 94.4%; średnio 1.06 różnych planów na polecenie

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 36 | 91.7% | 100.0% | — |
| budowle | 36 | 83.3% | 100.0% | — |
| drogi | 39 | 84.6% | 100.0% | — |
| odleglosc_od_drogi | 36 | 83.3% | 100.0% | — |
| ulice_adresy | 36 | 36.1% | 75.0% | — |
| dzialki | 36 | 91.7% | 100.0% | — |
| statystyki | 36 | 97.2% | 100.0% | — |
| kontynuacja | 33 | 90.9% | 100.0% | — |
| odpornosc_jezykowa | 36 | 83.3% | 100.0% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 97.2% |
| target | 99.0% |
| area | 98.0% |
| filters | 88.0% |
| near | 84.7% |
| address | 85.7% |
| contents | 100.0% |
| parcel | 85.7% |
| aggregate | 97.0% |
| order_by | 100.0% |

## Błędne odpowiedzi (57)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "rolnictw"}, {"property": "fsbud", "operator": "contains", "value": "gospodarcz"}], "return_fields": ["id", "fobud", "fsbud", "geometry", "lat", "lon"], "limit": 1000}` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelecki", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "żwir"}], "return_fields": ["id", "geometry", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}], "distance_m": 50}}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | near | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "przemys"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 1000}}` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A04 | Znajdź budynki w odległości 100 m od ulicy Mazowieckiej w Zambrowie | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Mazowieck"}], "distance_m": 100}}` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters, near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}], "distance_m": 30}}` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "name", "operator": "contains", "value": "Sienkiewicz"}], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | address, parcel | `{"target": "Parcel", "address": {"locality": "Kołaki Kościelne", "street": null, "number": "120"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "floors", "operator": "gt", "value": 3}], "return_fields": ["id", "fobud", "floors", "lat", "lon"], "limit": 1000}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysłow"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "rolnictw"}, {"property": "fsbud", "operator": "contains", "value": "gospodarcz"}], "return_fields": ["id", "fobud", "fsbud", "geometry", "lat", "lon"], "limit": 1000}` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelecki", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "żwir"}], "return_fields": ["id", "geometry", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}], "distance_m": 50}}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | near | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "przemys"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 1000}}` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A04 | Znajdź budynki w odległości 100 m od ulicy Mazowieckiej w Zambrowie | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Mazowieck"}], "distance_m": 100}}` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters, near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}], "distance_m": 30}}` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | near | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "komin"}], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Elektr"}], "distance_m": 500}}` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "name", "operator": "contains", "value": "Sienkiewicz"}], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | address, parcel | `{"target": "Parcel", "address": {"locality": "Kołaki Kościelne", "street": null, "number": "120"}}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysłow"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "rolnictw"}, {"property": "fsbud", "operator": "contains", "value": "gospodarcz"}], "return_fields": ["id", "fobud", "fsbud", "geometry", "lat", "lon"], "limit": 1000}` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelecki", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "żwir"}], "return_fields": ["id", "geometry", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}], "distance_m": 50}}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | near | `{"target": "Building", "area": null, "filters": [{"property": "fobud", "operator": "contains", "value": "przemys"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 1000}}` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A04 | Znajdź budynki w odległości 100 m od ulicy Mazowieckiej w Zambrowie | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Mazowieck"}], "distance_m": 100}}` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters, near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}], "distance_m": 30}}` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | near | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "komin"}], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Elektr"}], "distance_m": 500}}` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "name", "operator": "contains", "value": "Sienkiewicz"}], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | address, parcel | `{"target": "Parcel", "address": {"locality": "Kołaki Kościelne", "street": null, "number": "120"}}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysłow"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
