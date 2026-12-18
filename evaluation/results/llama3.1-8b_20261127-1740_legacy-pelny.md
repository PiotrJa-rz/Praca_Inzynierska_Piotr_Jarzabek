# Ewaluacja modelu llama3.1:8b (legacy-pelny)

- Myślenie (think): domyślnie
- Okno kontekstu: 12288, temperatura: 0
- Prompt: pierwsza wersja (tylko budynki), korekty intencji: tak
- Polecenia: 108
- Poprawny plan (dokładność): **11.1%**
- Plan poprawny składniowo: 75.9%
- Zgodność wyników w Neo4j: —
- Czas odpowiedzi modelu: średnio 0.75 s, mediana 0.69 s, p95 0.88 s (106 wywołań)

## Kategorie

| Kategoria | Polecenia | Poprawny plan | Poprawny JSON | Wyniki Neo4j |
|---|---:|---:|---:|---:|
| budynki | 12 | 58.3% | 91.7% | — |
| budowle | 12 | 0.0% | 66.7% | — |
| drogi | 13 | 0.0% | 92.3% | — |
| odleglosc_od_drogi | 12 | 0.0% | 33.3% | — |
| ulice_adresy | 12 | 0.0% | 83.3% | — |
| dzialki | 12 | 16.7% | 91.7% | — |
| statystyki | 12 | 0.0% | 100.0% | — |
| kontynuacja | 11 | 0.0% | 36.4% | — |
| odpornosc_jezykowa | 12 | 25.0% | 83.3% | — |

## Składowe planu

| Składowa | Trafność |
|---|---:|
| kind | 66.7% |
| target | 45.8% |
| area | 64.3% |
| filters | 34.3% |
| near | 0.0% |
| parcel | 100.0% |
| contents | 100.0% |
| aggregate | 0.0% |
| order_by | 0.0% |

## Błędne odpowiedzi (96)

| Id | Polecenie | Błędne składowe | Plan modelu |
|---|---|---|---|
| B04 | Znajdź budynki mające więcej niż 4 kondygnacje w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B05 | Znajdź budynki mieszkalne z co najmniej 5 piętrami w województwie mazowieckim | filters | `{"target": "Building", "area": {"name": "Mazowieckie", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B07 | Znajdź budynki szpitali i opieki zdrowotnej | kind | `Legacy answer is not a valid plan` |
| B09 | Znajdź budynki mające nie więcej niż 2 kondygnacje w powiecie kłodzkim | filters | `{"target": "Building", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| B11 | Znajdź budynki z dokładnie 3 piętrami w powiecie olsztyńskim | filters | `{"target": "Building", "area": {"name": "Olsztyński", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P01 | Znajdź kominy w powiecie zambrowskim | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki przemysłow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P02 | Pokaż budowle techniczne w powiecie kłodzkim | target, filters | `{"target": "Building", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki techniczn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P03 | Znajdź budowle techniczne wyższe niż 50 metrów | kind | `Legacy answer is not a valid plan` |
| P04 | Znajdź wieże widokowe w województwie dolnośląskim | target, filters | `{"target": "Building", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "wieża widokow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P05 | Znajdź maszty telekomunikacyjne | kind | `Legacy answer is not a valid plan` |
| P06 | Pokaż wieże przeciwpożarowe | kind | `Legacy answer is not a valid plan` |
| P07 | Znajdź kominy wyższe niż 40 m w powiecie zambrowskim | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "komin"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P08 | Znajdź słupy energetyczne w powiecie oleśnickim | target, filters | `{"target": "Building", "area": {"name": "Oleśnicki", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki przemysłow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P09 | Pokaż budowle techniczne o wysokości co najmniej 100 metrów w województwie dolnośląskim | target, filters | `{"target": "Building", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki techniczn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P10 | Znajdź wieże obserwacyjne w powiecie zambrowskim | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki obserwacyjn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P11 | Pokaż obiekty techniczne niższe niż 15 m w powiecie strzelińskim | target, filters | `{"target": "Building", "area": {"name": "Strzeliński", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki techniczn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| P12 | Znajdź wieże szybów kopalnianych | kind | `Legacy answer is not a valid plan` |
| R01 | Znajdź drogi krajowe w powiecie zambrowskim | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "drogi krajow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R02 | Pokaż drogi wojewódzkie | target, area, filters | `{"target": "Building", "area": {"name": "Drogi wojewódzkie", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R03 | Pokaż wszystkie drogi gruntowe | target, area, filters | `{"target": "Building", "area": {"name": "wszystkie", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "drogi gruntow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R04 | Znajdź drogi asfaltowe w powiecie zambrowskim | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "drogi asfaltow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R05 | Pokaż drogę S8 | target, area, filters | `{"target": "Building", "area": {"name": "S8", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R06 | Znajdź drogę krajową numer 63 | target, area, filters | `{"target": "Building", "area": {"name": "63", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R07 | Znajdź drogi ekspresowe | target, area, filters | `{"target": "Building", "area": {"name": "Droga ekspresowa", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R08 | Pokaż drogi powiatowe o nawierzchni żwirowej | target, area, filters | `{"target": "Building", "area": {"name": "...", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R09 | Znajdź drogi gminne w powiecie zambrowskim | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "drogi gminn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R10 | Pokaż drogę wojewódzką 679 | target, area, filters | `{"target": "Building", "area": {"name": "679", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R11 | Znajdź drogi wewnętrzne w powiecie zambrowskim | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "drogi wewnętrzn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R12 | Pokaż drogę 1993B | target, area, filters | `{"target": "Building", "area": {"name": "Miński", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki handlowo usługow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| R13 | Znajdź drogi główne o nawierzchni bitumicznej | kind | `Legacy answer is not a valid plan` |
| N01 | Znajdź budynki w odległości 200 m od drogi S8 | kind | `Legacy answer is not a valid plan` |
| N02 | Znajdź kominy do 1 km od drogi 63 | kind | `Legacy answer is not a valid plan` |
| N03 | Pokaż budynki mieszkalne w odległości 50 metrów od drogi krajowej 63 | area, near | `{"target": "Building", "area": {"name": "63", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| N04 | Znajdź budowle techniczne w promieniu 2 km od drogi ekspresowej | kind | `Legacy answer is not a valid plan` |
| N05 | Znajdź budynki przy drodze 66 | kind | `Legacy answer is not a valid plan` |
| N06 | Pokaż budynki przemysłowe w pobliżu drogi S8 | kind | `Legacy answer is not a valid plan` |
| N07 | Znajdź budynki w odległości 1,5 km od drogi wojewódzkiej 679 | area, near | `{"target": "Building", "area": {"name": "679", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| N08 | Znajdź budowle techniczne wyższe niż 30 m w odległości 3 km od drogi S8 | kind | `Legacy answer is not a valid plan` |
| N09 | Znajdź budynki z więcej niż 2 kondygnacjami w odległości 300 m od drogi 63 w powiecie zambrowskim | filters, near | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| N10 | Pokaż kominy w pobliżu dróg gruntowych | kind | `Legacy answer is not a valid plan` |
| N11 | Znajdź budynki do 250 m od drogi powiatowej 2025B | kind | `Legacy answer is not a valid plan` |
| N12 | Znajdź budynki handlowo-usługowe w odległości 500 m od drogi krajowej | area, near | `{"target": "Building", "area": {"name": "nieokreślony", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki handlowo usługow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A01 | Znajdź ulicę Ostrowską w Zambrowie | target, area, filters | `{"target": "Building", "area": {"name": "Zambrow", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A02 | Pokaż adres Białostocka 49 w Zambrowie | target, area, filters | `{"target": "Building", "area": {"name": "Zambrów", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A03 | Znajdź budynki przy ulicy Kościelnej w Zambrowie | area, near | `{"target": "Building", "area": {"name": "Zambrow", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A04 | Znajdź budynki w odległości 100 m od ulicy Mazowieckiej w Zambrowie | area, near | `{"target": "Building", "area": {"name": "Zambrow", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A05 | Znajdź budynki w odległości 200 m od adresu Ostrowska 22 w Zambrowie | area, near | `{"target": "Building", "area": {"name": "Zambrów", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A06 | Pokaż ulice w miejscowości Rutki-Kossaki | kind | `Legacy answer is not a valid plan` |
| A07 | Znajdź budynki mieszkalne przy ulicy Sadowej w Zambrowie | area, near | `{"target": "Building", "area": {"name": "Zambrow", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A08 | Znajdź kominy w odległości 500 m od ulicy Elektrycznej w Zambrowie | target, area, filters, near | `{"target": "Building", "area": {"name": "Zambrow", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "komin"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A09 | Pokaż ulicę Henryka Sienkiewicza w Zambrowie | target, area, filters | `{"target": "Building", "area": {"name": "Zambrów", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A10 | Znajdź ulice w Szumowie | target, area, filters | `{"target": "Building", "area": {"name": "Szumów", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| A11 | Pokaż budynki przy ulicy Targowej | kind | `Legacy answer is not a valid plan` |
| A12 | Znajdź adres Białostocka 26 w Zambrowie | target, area, filters | `{"target": "Building", "area": {"name": "Zambrów", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D01 | Znajdź działkę przy ulicy Ostrowskiej 22 w Zambrowie | kind | `{"target": "Building", "area": {"name": "Zambrów", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D02 | Pokaż działkę 618 w obrębie Zambrów | kind | `{"target": "Building", "area": {"name": "Zambrów", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D05 | Jaki budynek jest pod adresem Białostocka 49 w Zambrowie? | kind | `{"target": "Building", "area": {"name": "Zambrów", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D06 | Pokaż działkę pod adresem Marszałkowska 10 w Warszawie | kind | `{"target": "Building", "area": {"name": "Warszawa", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D07 | Co jest na działce przy Kościelnej 5 w Zambrowie? | kind | `{"target": "Building", "area": {"name": "Zambrów", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D08 | Pokaż działkę numer 1270/6 w Zambrowie | kind | `{"target": "Building", "area": {"name": "Zambrow", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D09 | Jakie obiekty są na działce 1270/6 w obrębie Zambrów? | kind | `{"target": "Building", "area": {"name": "Zambrów", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D10 | Pokaż budynek z ewidencji pod adresem Ostrowska 5, Zambrów | kind | `{"target": "Building", "area": {"name": "Zambrów", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| D11 | Znajdź działkę numer 120 w miejscowości Kołaki Kościelne | kind | `Legacy answer is not a valid plan` |
| D12 | Pokaż działkę 15/2 w obrębie Szumowo | kind | `{"target": "Building", "area": {"name": "Szumowo", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S01 | Ile jest budynków mieszkalnych w powiecie zambrowskim? | aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S02 | Ile kominów jest w każdym powiecie województwa dolnośląskiego? | target, filters, aggregate | `{"target": "Building", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "komin"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S03 | Policz budowle techniczne według rodzaju w powiecie kłodzkim | target, filters, aggregate | `{"target": "Building", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki techniczn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S04 | Jaka jest średnia wysokość kominów w powiecie zambrowskim? | target, filters, aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S05 | Jaka jest maksymalna liczba kondygnacji budynków w powiecie zambrowskim? | aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S06 | Pokaż 5 najwyższych kominów w województwie dolnośląskim | target, filters, order_by | `{"target": "Building", "area": {"name": "Dolnośląskie", "level": "wojewodztwo"}, "filters": [{"property": "fobud", "operator": "contains", "value": "komin"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S07 | Jaki jest najniższy obiekt techniczny w powiecie zambrowskim? | target, filters, order_by | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "obiekt techniczn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S08 | Ile jest dróg krajowych w powiecie zambrowskim? | target, filters, aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "droga krajow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S09 | Ile dróg jest w powiecie zambrowskim według kategorii zarządzania? | target, filters, aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "drog"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S10 | Ile budynków jest w każdym województwie? | area, aggregate | `{"target": "Building", "area": {"name": "Województwo 1", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S11 | Ile budynków ma więcej niż 3 kondygnacje w powiecie zambrowskim? | filters, aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| S12 | Pokaż 10 budynków z największą liczbą kondygnacji w powiecie zambrowskim | order_by | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| K01 | a teraz tylko mieszkalne | kind | `Legacy answer is not a valid plan` |
| K02 | zwiększ do 100 m | kind | `Legacy answer is not a valid plan` |
| K03 | a wyższe niż 30 m? | kind | `Legacy answer is not a valid plan` |
| K04 | a w powiecie kłodzkim? | target, filters | `{"target": "Building", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| K05 | a do 2 km? | kind | `Legacy answer is not a valid plan` |
| K06 | tylko kominy | kind | `Legacy answer is not a valid plan` |
| K07 | a w powiecie augustowskim? | aggregate | `{"target": "Building", "area": {"name": "Augustowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| K08 | a teraz gminne | kind | `Legacy answer is not a valid plan` |
| K09 | a ile ich jest? | area, aggregate | `{"target": "Building", "area": {"name": "Miński", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| K10 | Znajdź drogę S8 | target, area, filters | `{"target": "Building", "area": {"name": "S8", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| K11 | a bez warunku pięter | kind | `Legacy answer is not a valid plan` |
| L02 | pokaz kominy w powiecie zambrowskim wyzsze niz 40 m | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki przemysłow"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| L04 | budynki mieszkalne zambrowski | area | `{"target": "Building", "area": {"name": "Zambrów", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| L05 | Interesują mnie obiekty techniczne w powiecie kłodzkim, które mają ponad 60 metrów | target, filters | `{"target": "Building", "area": {"name": "Kłodzki", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki techniczn"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| L07 | Gdzie są budynki przemysłowe w okolicy drogi S8? (do 500 m) | kind | `Legacy answer is not a valid plan` |
| L08 | Wyszukaj drogi o nawierzchni gruntowej w powiecie zambrowskim | target, filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| L09 | Budynki mieszkalne powyżej trzech pięter w powiecie zambrowskim | filters | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "budynki mieszkaln"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| L10 | Ile jest kominów w pow. zambrowskim? | target, filters, aggregate | `{"target": "Building", "area": {"name": "Zambrowski", "level": "powiat"}, "filters": [{"property": "fobud", "operator": "contains", "value": "komin"}], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| L11 | dzialka przy ostrowskiej 22 w zambrowie | kind | `{"target": "Building", "area": {"name": "Zambrów", "level": "wojewodztwo"}, "filters": [], "return_fields": ["id", "fobud", "fsbud", "pfbud", "floors", "geometry", "lat", "lon"], "limit": 1000}` |
| L12 | Pokaż budynki w odległości pół kilometra od drogi 63 | kind | `Legacy answer is not a valid plan` |
