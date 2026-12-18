# Drogi BDOT10k — powiat zambrowski

## Zakres

Obsługiwane są odcinki dróg z klasy OT_SKDR_L. Plik GeoParquet udostępniany
przez Geoportal jest krajowy, dlatego może być duży. Import zapisuje wyłącznie
rekordy z kodem TERYT 2014, czyli powiatem zambrowskim.

Brak nazwy drogi w danych źródłowych jest prawidłowy. Na mapie taki odcinek
otrzyma etykietę „Droga bez nazwy”, a gdy dostępna jest klasa drogi — zostanie
ona użyta jako etykieta zastępcza.

## Uruchomienie Neo4j

Z katalogu repozytorium uruchom bazę:

~~~powershell
docker compose up -d neo4j
~~~

Przy imporcie uruchamianym z Windows hosta używaj portu Bolt wystawionego przez
Docker:

~~~text
bolt://localhost:7687
~~~

Domyślne dane logowania z docker-compose.yml to użytkownik neo4j i hasło
Piotris123. Jeżeli importer działa wewnątrz kontenera backendu, używa nazwy
usługi bolt://neo4j:7687.

## Pobranie danych drogowych

Pobierz klasę dróg do lokalnego katalogu:

~~~powershell
python main.py download --output-dir D:/BDOT10k/zambrowski --class OT_SKDR_L
~~~

Downloader pobiera krajowy plik:

~~~text
https://opendata.geoportal.gov.pl/bdot10k/schemat2021/GeoParquet/OT_SKDR_L.parquet
~~~

Jeżeli plik już istnieje i nie jest pusty, zostanie wykorzystany ponownie.
--force wymusza pobranie go od początku.

## Import tylko powiatu zambrowskiego

Pełna komenda dla main.py uruchomionego na hoście:

~~~powershell
python main.py import --data-dir D:/BDOT10k/zambrowski --areas data/areas.json --area-code 2014 --neo4j-uri bolt://localhost:7687 --neo4j-user neo4j --neo4j-password Piotris123
~~~

Wariant skrócony, zgodny z domyślnymi parametrami aplikacji:

~~~powershell
python main.py import --data-dir D:/BDOT10k/zambrowski --areas data/areas.json --area-code 2014
~~~

Wariant skrócony jest przeznaczony dla importu wykonywanego w środowisku,
w którym nazwa hosta neo4j jest rozwiązywana, na przykład w kontenerze
backendu. Bez --area-code 2014 importer nie ogranicza krajowego pliku do
powiatu.

W podsumowaniu JSON sprawdź pole roads. Powinno zawierać liczbę zapisanych
odcinków, a areas powinno obejmować powiaty faktycznie zapisane w tej
operacji.

## Sprawdzenie w Neo4j Browser

Po imporcie można sprawdzić liczbę dróg i relacje:

~~~cypher
MATCH (r:Road)-[:WITHIN]->(a:Area {code: "2014", level: "powiat"})
RETURN count(r) AS roads, a.name AS county
~~~

Przykładowe odcinki:

~~~cypher
MATCH (r:Road)-[:WITHIN]->(a:Area {code: "2014", level: "powiat"})
RETURN r.NUMERDROGI AS number,
       r.KATEGORIAZARZADZANIA AS category,
       r.KLASADROGI AS road_class,
       size(r.vertices) AS vertices
LIMIT 20
~~~

Kolumny GeoParquet są zapisywane w Neo4j pod oryginalnymi nazwami
(wielkimi literami), m.in. NUMERDROGI, KATEGORIAZARZADZANIA, KLASADROGI,
MATERIALNAWIERZCHNI i NAZWADROGI. W powiecie zambrowskim nazwa drogi jest
wypełniona tylko dla kilkunastu odcinków, dlatego drogi wyszukuje się głównie
po numerze i kategorii.

## Sprawdzenie przez aplikację

Uruchom API lokalnie, jeżeli nie działa już w Dockerze:

~~~powershell
python main.py serve
~~~

Następnie w aplikacji wpisz:

~~~text
znajdź drogi w powiecie zambrowskim
~~~

Dynamiczny prompt wybiera target Road, a mapa rysuje geometrię LINESTRING
lub MULTILINESTRING i przybliża widok do znalezionych odcinków. Nazwa drogi
nie jest automatycznie używana jako filtr, więc ogólne wyszukanie nie odrzuca
odcinków bez nazwy.

## Zapytania o atrybuty dróg

Przykładowe polecenia:

~~~text
znajdź drogi krajowe w powiecie zambrowskim
znajdź drogę S8
znajdź drogi gruntowe w powiecie zambrowskim
pokaż drogi powiatowe o nawierzchni asfaltowej
~~~

Numer drogi jest porównywany operatorem token_equals: pole NUMERDROGI może
zawierać kilka numerów rozdzielonych znakiem |, np. E67|S8. Dzięki temu S8
znajduje ten odcinek, a 63 nie trafia w 1963B.

## Zapytania o odległość od drogi

Przykładowe polecenia:

~~~text
znajdź budowle techniczne w odległości 500 m od drogi 63
znajdź maszty w odległości do 2 km od drogi S8
znajdź kominy przy drodze wojewódzkiej 679
znajdź budynki mieszkalne 200 metrów od drogi krajowej 66 w powiecie zambrowskim
~~~

„Przy drodze” lub „w pobliżu” bez liczby oznacza 100 m. Wynik zawiera pole
distance_m (odległość w metrach), a odpowiedź API dodatkowo pole reference
z odcinkami dróg, które mapa rysuje na pomarańczowo.

Jak to działa:

1. Importer zagęszcza każdą linię drogi co 20 m w układzie PL-1992 i zapisuje
   punkty jako r.vertices oraz prostokąt ograniczający jako r.bbox_min
   i r.bbox_max.
2. Zapytanie wybiera drogi pasujące do filtrów, a następnie obiekty, których
   location leży w prostokącie drogi powiększonym o szukaną odległość. Tu
   działa indeks punktowy na location.
3. Dokładna odległość to minimum point.distance() do wierzchołków drogi.
   Błąd przybliżenia wynosi maksymalnie 10 m tuż przy drodze i spada poniżej
   0,5 m przy 500 m.

Drogi zaimportowane przed tą zmianą nie mają vertices. Import dróg trzeba
powtórzyć, a dzięki MERGE nie powstaną duplikaty:

~~~powershell
python main.py import --data-dir D:/BDOT10k/zambrowski --areas data/areas.json --area-code 2014 --neo4j-uri bolt://localhost:7687 --neo4j-user neo4j --neo4j-password Piotris123 --skip-preflight
~~~

Wyniki pojawią się tylko wtedy, gdy w bazie są budynki i budowle techniczne
z tego samego obszaru:

~~~powershell
python main.py import --data-dir D:/BDOT10k/2026-09-06 --areas data/areas.json --area-code 2014 --neo4j-uri bolt://localhost:7687 --neo4j-user neo4j --neo4j-password Piotris123 --skip-preflight
~~~

Po imporcie zrestartuj backend, bo schemat Neo4j jest cache'owany do
restartu procesu.
