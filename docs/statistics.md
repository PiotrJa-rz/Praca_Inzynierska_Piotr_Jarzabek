# Zliczenia, statystyki i sortowanie

## Przykładowe polecenia

~~~text
ile budynków mieszkalnych jest w każdym powiecie województwa mazowieckiego
ile jest budynków w powiecie zambrowskim według funkcji
policz budowle techniczne w powiecie zambrowskim według rodzaju
ile budynków jest w każdym województwie
ile kominów jest w odległości 2 km od drogi 63
jaka jest średnia liczba kondygnacji budynków mieszkalnych w powiecie zambrowskim
jaka jest najwyższa budowla techniczna w powiecie zambrowskim
pokaż 5 najwyższych kominów w powiecie zambrowskim
~~~

Pytania uzupełniające działają także tu, np. po pierwszym poleceniu
„a w województwie podlaskim?”.

## Plan zapytania

Statystyka to pole `aggregate` (bez `return_fields`):

~~~json
{"target": "Building",
 "area": {"name": "Mazowieckie", "level": "wojewodztwo"},
 "filters": [{"property": "fobud", "operator": "contains", "value": "mieszkal"}],
 "aggregate": {"function": "count", "group_by": {"area_level": "powiat"}},
 "limit": 1000}
~~~

- `function`: `count`, `avg`, `sum`, `min`, `max` (poza `count` wymagane
  pole liczbowe `property`),
- `group_by`: `{"area_level": "powiat" | "wojewodztwo"}` albo
  `{"property": <pole>}`; brak — jedna wartość dla wszystkich obiektów.

Filtry, obszar i `near` działają jak zwykle i zawężają liczone obiekty.

Backend usuwa `group_by`, jeśli w pytaniu nie ma słów takich jak „każdy”,
„według”, „w podziale”, „poszczególne” (model czasem dopisywał podział
sam z siebie).

„Najwyższy / 5 najwyższych” to nie statystyka, lecz wyszukanie posortowane
(`order_by`), bo użytkownik chce zobaczyć obiekt na mapie:

~~~json
{"target": "PointObject", "area": {"name": "Zambrowski", "level": "powiat"},
 "filters": [], "order_by": {"property": "WYSOKOSC", "direction": "desc"},
 "return_fields": ["id", "RODZAJ", "WYSOKOSC", "lat", "lon"], "limit": 1}
~~~

Filtr z operatorem `max`/`min`, który model czasem zwraca, backend
zamienia na `order_by`.

## Cypher

~~~cypher
MATCH (n:Building)-[:WITHIN*]->(a:Area {name: $area_name, level: $area_level})
WHERE <filtry>
MATCH (n)-[:WITHIN*1..2]->(g:Area {level: $group_level})
RETURN g.name AS group, count(DISTINCT n) AS value
ORDER BY value DESC, group
LIMIT $limit
~~~

Dla `avg`/`sum`/`min`/`max` przed agregacją jest `WITH DISTINCT n`, żeby
każdy obiekt liczył się raz niezależnie od liczby ścieżek `WITHIN*`.

## Czat

Wynik z podziałem jest pokazywany jako tabela z paskami (12 największych
grup, pełna lista w odpowiedzi JSON). Mapa nie rysuje wierszy statystyk
i zostaje w bieżącym widoku.
