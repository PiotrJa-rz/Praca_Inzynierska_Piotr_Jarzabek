# Ewaluacja modelu llama3.1:8b (temp0.8-x5)

- Myślenie (think): domyślnie
- Okno kontekstu: 12288, temperatura: 0.8
- Prompt: aktualny, korekty intencji: tak
- Polecenia: 540
- Poprawny plan (dokładność): **82.4%**
- Plan poprawny składniowo: 96.5%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 1.51 s, mediana 1.52 s, p95 2.20 s (530 wywołań)
- Powtórzenia: 5 na polecenie; identyczny plan we wszystkich: 36.1%; średnio 2.28 różnych planów na polecenie

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 60 | 95.0% | 100.0% | — |
| budowle | 60 | 81.7% | 100.0% | — |
| drogi | 65 | 76.9% | 100.0% | — |
| odleglosc_od_drogi | 60 | 81.7% | 95.0% | — |
| ulice_adresy | 60 | 41.7% | 76.7% | — |
| dzialki | 60 | 95.0% | 98.3% | — |
| statystyki | 60 | 93.3% | 100.0% | — |
| kontynuacja | 55 | 90.9% | 100.0% | — |
| odpornosc_jezykowa | 60 | 86.7% | 98.3% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 96.5% |
| target | 99.0% |
| area | 98.0% |
| filters | 87.1% |
| near | 89.6% |
| address | 93.8% |
| contents | 100.0% |
| parcel | 94.1% |
| aggregate | 96.4% |
| order_by | 100.0% |

## Błędne odpowiedzi (95)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelecki", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "KATEGORIAZARZADZANIA", "NUMERDROGI", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "żwir"}], "return_fields": ["id", "geometry", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| N02 | Znajdź kominy do 1 km od drogi 63 | filters | `{"target": "PointObject", "area": null, "filters": [], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}], "distance_m": 1000}}` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}], "distance_m": 50}}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | kind | `Unknown filter property: fobud` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A03 | Znajdź budynki przy ulicy Kościelnej w Zambrowie | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Kościel"}], "distance_m": 30}}` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}, {"property": "locality", "operator": "contains", "value": "Zambrów"}], "distance_m": 30}}` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | near | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "komin"}], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "locality", "operator": "contains", "value": "Zambrow"}], "distance_m": 500}}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A11 | Pokaż budynki przy ulicy Targowej | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Targow"}], "distance_m": 100}}` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | kind | `Unknown plan fields: address, parcel` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| K10 | Znajdź drogę S8 | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "geometry", "lat", "lon"], "limit": 1000}` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| L06 | Find residential buildings in Zambrowski county | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "rolnictw"}, {"property": "fsbud", "operator": "contains", "value": "gospodarcz"}], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelecki", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R13 | Znajdź drogi główne o nawierzchni bitumicznej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "bitum"}], "return_fields": ["id", "geometry", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | target, filters, near | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemyslow"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 1000}}` |
| N10 | Pokaż kominy w pobliżu dróg gruntowych | filters | `{"target": "PointObject", "area": null, "filters": [], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "grunt"}], "distance_m": 100}}` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A03 | Znajdź budynki przy ulicy Kościelnej w Zambrowie | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Kościel"}], "distance_m": 30}}` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}, {"property": "locality", "operator": "contains", "value": "Zambrow"}], "distance_m": 30}}` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "name", "operator": "contains", "value": "Sienkiewicz"}], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "floors", "operator": "gt", "value": 3}], "return_fields": ["id", "floors", "address", "geometry", "lat", "lon"], "limit": 1000}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | kind | `Unknown filter property: fobud` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "rolnictw"}, {"property": "fsbud", "operator": "contains", "value": "gospodarcz"}], "return_fields": ["id", "fobud", "fsbud", "geometry", "lat", "lon"], "limit": 1000}` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P08 | Znajdź słupy energetyczne w powiecie oleśnickim | filters | `{"target": "PointObject", "area": {"name": "Oleśnicki", "level": "powiat"}, "filters": [{"property": "KATEGORIAISTNIENIA", "operator": "contains", "value": "słup"}], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelecki", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "żwir"}], "return_fields": ["id", "geometry", "KLASADROGI", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| R10 | Pokaż drogę wojewódzką 679 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "wojewódzk"}], "return_fields": ["id", "geometry", "NUMERDROGI"], "limit": 1000}` |
| R13 | Znajdź drogi główne o nawierzchni bitumicznej | filters | `{"target": "Road", "area": null, "filters": [{"property": "KLASADROGI", "operator": "contains", "value": "główn"}], "return_fields": ["id", "geometry", "MATERIALNAWIERZCHNI", "KLASADROGI", "lat", "lon"], "limit": 1000}` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "distance_m": 50}}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | kind | `Unknown filter property: fobud` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A04 | Znajdź budynki w odległości 100 m od ulicy Mazowieckiej w Zambrowie | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Mazowieck"}], "distance_m": 100}}` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters, near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}], "distance_m": 30}}` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | near | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "komin"}], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Elektr"}], "distance_m": 500}}` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "name", "operator": "contains", "value": "Sienkiewicz"}], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A11 | Pokaż budynki przy ulicy Targowej | near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Targow"}], "distance_m": 100}}` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | address, parcel | `{"target": "Parcel", "address": {"locality": "Kołaki Kościelne", "street": null, "number": "120"}}` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| L06 | Find residential buildings in Zambrowski county | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysłow"}], "return_fields": ["id", "RODZAJ", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
| B12 | Znajdź budynki gospodarcze dla rolnictwa w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "rolnictw"}, {"property": "fsbud", "operator": "contains", "value": "gospodarcz"}], "return_fields": ["id", "fobud", "fsbud", "geometry", "lat", "lon"], "limit": 1000}` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelecko-Drezdeneński", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "powiatow"}, {"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "ziem"}], "return_fields": ["id", "geometry", "MATERIALNAWIERZCHNI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R13 | Znajdź drogi główne o nawierzchni bitumicznej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "bitum"}], "return_fields": ["id", "geometry", "KLASADROGI", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | filters, near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "distance_m": 50}}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | kind | `Unknown filter property: fobud` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}, {"property": "locality", "operator": "contains", "value": "Zambrow"}], "distance_m": 30}}` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "name", "operator": "contains", "value": "Sienkiewicz"}], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | address, parcel | `{"target": "Parcel", "address": {"locality": "Kołaki Kościelne", "street": null, "number": "120"}}` |
| K05 | a do 2 km? | near | `{"target": "PointObject", "area": null, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | filters | `{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "gt", "value": 40}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | area | `{"target": "PointObject", "area": {"name": "Strzelin", "level": "powiat"}, "filters": [{"property": "WYSOKOSC", "operator": "lt", "value": 15}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | filters | `{"target": "Road", "area": null, "filters": [{"property": "KLASADROGI", "operator": "contains", "value": "powiatow"}], "return_fields": ["id", "geometry", "KLASADROGI", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| R10 | Pokaż drogę wojewódzką 679 | filters | `{"target": "Road", "area": null, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "wojewódzk"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| R13 | Znajdź drogi główne o nawierzchni bitumicznej | filters | `{"target": "Road", "area": null, "filters": [{"property": "MATERIALNAWIERZCHNI", "operator": "contains", "value": "bitum"}], "return_fields": ["id", "geometry", "KATEGORIAZARZADZANIA", "MATERIALNAWIERZCHNI", "lat", "lon"], "limit": 1000}` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | filters | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "NUMERDROGI", "operator": "token_equals", "value": "63"}], "distance_m": 50}}` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | target, filters | `{"target": "PointObject", "area": null, "filters": [{"property": "RODZAJ", "operator": "contains", "value": "przemysłow"}], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 100}}` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | kind | `Unknown plan fields: address` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Area level is not supported` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | filters, near | `{"target": "Building", "area": null, "filters": [], "return_fields": ["id", "fobud", "address", "geometry", "lat", "lon"], "limit": 1000, "near": {"target": "Street", "filters": [{"property": "name", "operator": "contains", "value": "Sadow"}], "distance_m": 30}}` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | kind | `Unknown near fields: locality` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | filters | `{"target": "Street", "area": null, "filters": [{"property": "name", "operator": "contains", "value": "Sienkiewicz"}], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | filters | `{"target": "Street", "area": null, "filters": [], "return_fields": ["id", "name", "locality", "geometry", "lat", "lon"], "limit": 1000}` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | kind | `Unknown plan fields: address` |
| S05 | Jaka jest maksymalna liczba kondygnacji budynków w powiecie zambrowskim? | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}], "return_fields": ["floors"], "limit": 1, "order_by": {"property": "floors", "direction": "desc"}}` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | filters | `{"target": "PointObject", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 5, "order_by": {"property": "WYSOKOSC", "direction": "desc"}}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "floors", "operator": "gt", "value": 3}], "return_fields": ["id", "fobud", "floors", "lat", "lon"], "limit": 1000}` |
| K08 | a teraz gminne | filters | `{"target": "Road", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "krajow"}, {"property": "KATEGORIAZARZADZANIA", "operator": "contains", "value": "gminn"}], "return_fields": ["id", "geometry", "NUMERDROGI", "KATEGORIAZARZADZANIA", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | target, filters | `{"target": "PointObject", "area": null, "filters": [], "return_fields": ["id", "RODZAJ", "lat", "lon"], "limit": 1000, "near": {"target": "Road", "filters": [{"property": "NUMERDROGI", "operator": "token_equals", "value": "S8"}], "distance_m": 500}}` |
