# Ulice i adresy z PRG

Ulice (osie) i punkty adresowe pochodzą z Państwowego Rejestru Granic,
udostępnianego przez usługę OGC API Features:

~~~text
https://ogcapi.geoportal.gov.pl/res/ims/maps/prg_ad/apiFeatures
~~~

Dzięki nim można pytać m.in.:

~~~text
znajdź budynki w odległości 500 m od ulicy Kołobrzeskiej 33 w Zambrowie
znajdź budynki przy ulicy Lipowej w powiecie zambrowskim
znajdź budowle techniczne 1 km od ulicy Ostrowskiej w Zambrowie
znajdź ulicę Kościuszki w Zambrowie
pokaż adres Ostrowska 5 w Zambrowie
~~~

## Przygotowanie (jednorazowo)

Usługa pozwala filtrować tylko prostokątem, dlatego repozytorium zawiera
plik data/area_bboxes.json z prostokątami wszystkich 380 powiatów. Plik
można odtworzyć z warstwy GranicaPowiatu (około 50 MB, kilkanaście sekund):

~~~powershell
python main.py generate-area-bboxes
~~~

## Import dla powiatu

Najpierw zaimportuj budynki powiatu (BDOT10k), bo adresy są do nich
przypisywane:

~~~powershell
python main.py import --data-dir D:/BDOT10k/2026-09-06 --areas data/areas.json --area-code 2014 --neo4j-uri bolt://localhost:7687 --neo4j-user neo4j --neo4j-password Piotris123 --skip-preflight
~~~

Potem ulice i adresy:

~~~powershell
python main.py import-addresses --area-code 2014 --neo4j-uri bolt://localhost:7687 --neo4j-user neo4j --neo4j-password Piotris123
~~~

Importer pobiera obiekty z prostokąta powiatu stronami po 100 (dla powiatu
zambrowskiego ok. 370 zapytań, kilka minut) i zostawia tylko te, których
terytGminy zaczyna się od kodu powiatu. Import można powtarzać — używa MERGE.
Opcja --no-link-buildings pomija przypisywanie adresów do budynków.

## Model danych

~~~text
(:Street {name, locality, street_type, gmina_teryt, simc, ulic,
          geometry, location, vertices, bbox_min, bbox_max})-[:WITHIN]->(:Area)
(:Address {street, number, locality, postal_code, label, gmina_teryt, simc, ulic,
           geometry, location})-[:WITHIN]->(:Area)
(:Building)-[:HAS_ADDRESS]->(:Address)
Building.address = "Ostrowska 5, Zambrów"
~~~

- Oś ulicy jest zagęszczana co 20 m jak drogi BDOT10k, więc odległość od
  ulicy liczy się tym samym mechanizmem co odległość od drogi.
- Odległość od adresu to odległość między punktem adresowym a położeniem
  (środkiem) obiektu.
- Adres trafia do budynku, w którego obrysie leży punkt adresowy; gdy żaden
  obrys go nie zawiera, do najbliższego budynku w promieniu 10 m.
- We wsiach bez ulic Address.street jest puste, a label ma postać
  „Wola Zambrowska 54”.

## Dopasowanie nazw

- Porównanie tekstów pomija polskie znaki i wielkość liter, a z ostatniego
  słowa usuwana jest końcówka fleksyjna: „Kołobrzeskiej” → „Kołobrzesk”
  trafia w „Kołobrzeska”, „w Zambrowie” → „Zambrow” w „Zambrów”.
- PRG zapisuje pełne nazwy („Tadeusza Kościuszki”), a model wyszukuje
  charakterystyczne słowo („Kościuszk”).
- Gdy ulica o tej nazwie występuje w kilku miejscowościach, czat to zgłasza
  i prosi o dopisanie miejscowości.

## Sprawdzenie w Neo4j Browser

~~~cypher
MATCH (a:Address)-[:WITHIN]->(:Area {code: "2014"}) RETURN count(a);
MATCH (s:Street)-[:WITHIN]->(:Area {code: "2014"}) RETURN count(s);
MATCH (b:Building)-[:HAS_ADDRESS]->(a:Address) RETURN b.address, a.label LIMIT 10;
~~~
