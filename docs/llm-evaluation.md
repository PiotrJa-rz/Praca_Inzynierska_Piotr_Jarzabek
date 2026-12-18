# Ewaluacja modeli językowych

Zestaw testów porównuje modele (Ollama) w zadaniu, które model wykonuje
w aplikacji: przetłumaczenie polecenia po polsku na plan zapytania (JSON).

## Zawartość

| Plik | Rola |
|---|---|
| `evaluation/commands.json` | 108 poleceń z planami wzorcowymi, 9 kategorii |
| `evaluation/schema_snapshot.json` | zamrożony schemat grafu — każdy model dostaje identyczny prompt |
| `evaluation/scoring.py` | porównanie planów składowymi i metryki zbiorcze |
| `evaluation/run_evaluation.py` | uruchomienie modelu na zestawie i zapis raportu |
| `evaluation/results/` | raporty `.md` i pełne wyniki `.json` z każdego przebiegu |

Kategorie: `budynki`, `budowle`, `drogi`, `odleglosc_od_drogi`,
`ulice_adresy`, `dzialki`, `statystyki`, `kontynuacja` (z poprzednim planem
rozmowy), `odpornosc_jezykowa` (brak polskich znaków, styl telegraficzny,
liczby słownie, angielski).

## Uruchomienie

```bash
python -m evaluation.run_evaluation --model llama3.1:8b --execute
```

- `--model` — dowolny model pobrany do Ollamy (`ollama pull …`).
- `--no-think` / `--think` — tryb „myślenia” w modelach, które go mają (Qwen3).
- `--execute` — dodatkowo wykonuje plan wzorcowy i plan modelu w Neo4j
  i porównuje wyniki (wymaga uruchomionej bazy; poza Dockerem ustaw
  `NEO4J_URI=bolt://localhost:7687`).
- `--category`, `--ids` — przebieg tylko na części zestawu.

Pierwsze wywołanie (rozgrzewka, ładowanie modelu do pamięci) nie jest
wliczane do czasu. Polecenia z pełnym identyfikatorem działki trafiają na
szybką ścieżkę bez modelu — liczą się do dokładności, ale nie do czasu.

## Jak liczona jest poprawność

Oceniany jest plan, którego aplikacja faktycznie by użyła: odpowiedź modelu
po walidacji względem schematu i po regułach uzgadniania z treścią polecenia
(usunięcie wymyślonego obszaru itp.). Dzięki temu wynik mierzy cały system
model + walidacja, tak jak działa w aplikacji.

Plan jest poprawny, gdy zgadzają się wszystkie składowe:

- `kind` — zapytanie do grafu albo do ewidencji (ULDK),
- `target` — etykieta (Building, PointObject, Road, Street, Address) lub
  Parcel/CadastralBuilding,
- `area` — nazwa i poziom obszaru (brak obszaru też musi się zgadzać),
- `filters` — dokładnie te same warunki, bez brakujących i dodatkowych,
- `near` — obiekt odniesienia, jego warunki i odległość,
- `aggregate`, `order_by` (+ `limit`) — statystyka lub sortowanie,
- dla działek: `address`, `parcel` (identyfikator, numer i obręb/miejscowość)
  oraz `contents`.

Wartości tekstowe porównuje się po słowach z tolerancją odmiany i polskich
znaków („Ostrowskiej” = „Ostrowska”, „wieża widokowa” zawiera „widokow”).
Liczby, numery dróg, domów i działek muszą być identyczne. Warunki
liczbowe są porównywane semantycznie („> 2” = „>= 3” dla liczb całkowitych),
a tekstowe operatory `contains`/`equals`/`starts_with`/`token_equals` są
równoważne. Gdy kilka planów jest równie dobrych (np. „maksymalna liczba
kondygnacji” jako statystyka albo sortowanie), polecenie ma kilka planów
wzorcowych i liczy się najlepiej dopasowany.

## Metryki w raporcie

- **dokładność planu** — odsetek poleceń z poprawnym planem (główna metryka),
- **poprawny JSON** — odsetek odpowiedzi, które przeszły walidację,
- **zgodność wyników** (z `--execute`) — czy plan modelu zwraca w Neo4j te
  same obiekty co plan wzorcowy (po id; statystyki — całe wiersze),
- dokładność w kategoriach i dla każdej składowej planu,
- czas odpowiedzi modelu: średnia, mediana, 95. percentyl.

## Uwagi

- Kilka poleceń jest zbliżonych do przykładów z promptu (np. drogi gruntowe,
  kominy przy drodze) — to celowe pytania kontrolne. Większość zestawu
  używa innych obszarów, ulic, numerów i sformułowań niż przykłady.
- Ustawienia modelu są wspólne dla wszystkich: `temperature 0`,
  `num_ctx 12288`, `format json` — przebiegi są powtarzalne.
- Na karcie RTX 3070 (8 GB VRAM) w całości mieszczą się modele do ok. 9–11 B
  parametrów w kwantyzacji Q4 (llama3.1:8b, qwen3.5:9b, Bielik 7B/11B).
  Większe (np. Qwen 3.6 27B) działają częściowo na CPU i są wielokrotnie
  wolniejsze — wtedy porównanie czasu nie jest miarodajne.

## Eksperymenty (rozdział 6 pracy)

Każdy przebieg zapisuje osobny raport; `--tag` trafia do nazwy pliku.

| Przełącznik | Co zmienia |
|---|---|
| `--num-ctx N` | okno kontekstu modelu (aplikacja: 12288) |
| `--temperature T` | temperatura (aplikacja: 0) |
| `--repeat N` | każde polecenie N razy; raport podaje, jak często plan był identyczny |
| `--no-reconcile` | ocenia plan bez korekt intencji serwera (wymyślony obszar, miejscowość, grupowanie, flaga contents) |
| `--legacy` | pierwsza wersja promptu (obszar + funkcja budynku); sens ma tylko dla kategorii `budynki` |

```bash
python -m evaluation.run_evaluation --model llama3.1:8b --num-ctx 2048 --tag ctx2048
python -m evaluation.run_evaluation --model llama3.1:8b --temperature 0.8 --repeat 5 --tag temp0.8
python -m evaluation.run_evaluation --model llama3.1:8b --no-reconcile --tag bez-korekt
python -m evaluation.run_evaluation --model llama3.1:8b --legacy --category budynki --tag legacy
```

## Dokładność analiz przestrzennych i wydajność (rozdziały 6.6–6.7)

`evaluation/spatial_accuracy.py` porównuje odległość budynku od drogi liczoną
przez system (centroid budynku → najbliższy wierzchołek drogi zagęszczonej co
20 m, `point.distance` w WGS-84) z odległością dokładną w PL-1992 (EPSG:2180):
od centroidu do linii (błąd algorytmu) i od obrysu do linii. Próba dróg jest
warstwowa według klasy drogi i powtarzalna (`--seed`).

`evaluation/performance.py` mierzy:

| Przełącznik | Pomiar |
|---|---|
| `--neo4j` | czas zapytań z planów wzorcowych (rozgrzewka + `--repeat` powtórzeń, mediana) |
| `--e2e` | pełne `POST /query` w procesie z podziałem na model, Neo4j, usługi ewidencji i resztę |
| `--cold-start` | czas wczytania modelu przez Ollamę po zwolnieniu pamięci (`--models`) |

Pomiarów czasu nie należy uruchamiać równolegle z ewaluacją modelu.

```bash
python -m evaluation.spatial_accuracy --roads-per-class 8
python -m evaluation.performance --neo4j --e2e --cold-start --models llama3.1:8b qwen3.5:9b
```
