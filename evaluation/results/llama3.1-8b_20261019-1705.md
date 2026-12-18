# Ewaluacja modelu llama3.1:8b

- Myślenie (think): domyślnie
- Polecenia: 108
- Poprawny plan (dokładność): **82.4%**
- Plan poprawny składniowo: 97.2%
- Zgodność wyników w Neo4j: 83.2%
- Czas odpowiedzi modelu: średnio 1.58 s, mediana 1.57 s, p95 2.36 s (106 wywołań)

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 12 | 91.7% | 100.0% | 91.7% |
| budowle | 12 | 83.3% | 100.0% | 75.0% |
| drogi | 13 | 84.6% | 100.0% | 84.6% |
| odleglosc_od_drogi | 12 | 83.3% | 100.0% | 83.3% |
| ulice_adresy | 12 | 33.3% | 75.0% | 58.3% |
| dzialki | 12 | 91.7% | 100.0% | — |
| statystyki | 12 | 91.7% | 100.0% | 91.7% |
| kontynuacja | 11 | 100.0% | 100.0% | 100.0% |
| odpornosc_jezykowa | 12 | 83.3% | 100.0% | 81.8% |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 97.2% |
| target | 98.1% |
| area | 98.0% |
| filters | 88.0% |
| near | 87.5% |
| address | 85.7% |
| contents | 100.0% |
| parcel | 85.7% |
| aggregate | 90.9% |
| order_by | 100.0% |

## Błędne odpowiedzi (19)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "rolnictw"}, {"property": "fsbud", "operator": "contains", "value": "gospodarcz"}], "return_fields": ["id", "fobud", "fsbud", "geometry", "lat", "lon"], "limit": 1000}` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelecki", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "żwir"}], "return_fields": ["id", "geometry", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}], "distance_m": 50}}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysłow"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 100}}` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A04 | Znajdź budynki w odległości 100 m od ulicy Mazowieckiej w Zambrowie | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Mazowieck"}], "distance_m": 100}}` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters, near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}], "distance_m": 30}}` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | near | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "komin"}], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Elektr"}], "distance_m": 500}}` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "name", "operator": "contains", "value": "Sienkiewicz"}], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | address, parcel | `{"target": "Parcel", "address": {"locality": "Kołaki Kościelne", "street": null, "number": "120"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "floors", "operator": "gt", "value": 3}], "return_fields": ["id", "fobud", "floors", "lat", "lon"], "limit": 1000}` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysłow"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
