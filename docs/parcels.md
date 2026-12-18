# Działki i budynki z ewidencji gruntów

Działki nie są importowane do Neo4j. Backend pyta na żywo usługi GUGiK:

| Usługa | Do czego | Adres |
|---|---|---|
| UUG (geokoder) | adres → punkt (PL-1992) | https://services.gugik.gov.pl/uug/ |
| ULDK | punkt lub numer → działka / budynek z obrysem | https://uldk.gugik.gov.pl/ |
| WMS KIEG | tło: granice i numery wszystkich działek | https://integracja.gugik.gov.pl/cgi-bin/KrajowaIntegracjaEwidencjiGruntow |

## Przykładowe polecenia

~~~text
znajdź działkę przy ulicy Paderewskiego 33 w Warszawie
znajdź działkę o numerze 022602_1.0003.59
znajdź działkę Zambrów 618
pokaż działkę 33/1 w obrębie 3-09-19
znajdź działkę przy Ostrowskiej 22 w Zambrowie
jaki budynek jest pod adresem Ostrowska 22 w Zambrowie
~~~

## Jak to działa

0. Jeśli polecenie zawiera pełny identyfikator działki (TERYT, np.
   `022602_1.0003.59`, `146509_8.0919.33/1`, `146509_8.0919.AR_12.33/1`),
   backend rozpoznaje go wyrażeniem regularnym i od razu pyta ULDK — bez
   modelu językowego i bez Neo4j (ok. 0,3 s, bez ryzyka przekręcenia cyfr).
1. W pozostałych przypadkach model zwraca plan `{"target": "Parcel", "address": {...}}`,
   `{"target": "Parcel", "parcel": {"number", "region" | "locality"}}` albo
   `{"target": "CadastralBuilding", "address": {...}}` (backend/prompts.py).
2. `backend/cadastre.py` waliduje plan i:
   - dla adresu: UUG `GetAddress` → ULDK `GetParcelByXY` / `GetBuildingByXY`,
   - dla numeru: ULDK `GetParcelByIdOrNr` z tekstem „obręb numer”.
3. Odpowiedź `/query` ma `mode: "cadastre"`, `layers: ["parcels"]` i ewentualny
   `notice` (np. „Nie znalazłem adresu …”).
4. Frontend włącza warstwę WMS KIEG (`dzialki,numery_dzialek`) tylko wtedy,
   gdy odpowiedź zawiera `layers: ["parcels"]`; każde inne zapytanie ją
   wyłącza.
5. Gdy warstwa jest widoczna, kliknięcie w mapę wywołuje
   `GET /parcel-at?lat=…&lon=…` i pokazuje działkę pod kursorem.

## Co stoi na działce

~~~text
co stoi na działce przy Ostrowskiej 22 w Zambrowie
co stoi na działce 201401_1.0001.1270/6
jakie budynki są na działce 1484/24 w obrębie Zambrów
~~~

Plan działki dostaje pole `"contents": true` (backend ustawia je też sam,
gdy w pytaniu jest „co stoi / co jest / jakie budynki / zabudowa”, nawet
jeśli model o nim zapomni). Po znalezieniu działki w ULDK
`backend/parcel_contents.py`:

1. pyta Neo4j o budynki i budowle w prostokącie działki powiększonym
   o 50 m (indeks punktowy na `location`),
2. w shapely (PL-1992) zostawia budynki, których co najmniej 20% obrysu
   leży na działce (popup: „Na działce: 61% obrysu”), oraz budowle, których
   punkt leży w działce,
3. gdy w pobliżu (500 m) nie ma żadnego budynku w bazie, zgłasza brak
   zaimportowanych danych BDOT10k zamiast „działka jest pusta”.

Przykład: działka 201401_1.0001.1270/6 (Zambrowskie Ciepłownictwo) —
8 budynków i komin 48 m. Działka w Warszawie — komunikat o braku danych
BDOT10k, bo zaimportowano tylko część kraju.

## Ograniczenia

- Geokoder wymaga dokładnego numeru porządkowego i nazwy miejscowości
  w mianowniku (model zamienia „w Warszawie” na „Warszawa”).
- Usługi zwracają dane jawne: numer, obręb, gminę i obrys; bez danych
  właścicieli.
- Działanie zależy od dostępności usług GUGiK — przy awarii API zwraca 502
  z czytelnym komunikatem.
