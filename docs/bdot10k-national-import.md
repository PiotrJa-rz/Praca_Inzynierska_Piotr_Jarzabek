# Ogólnopolskie dane BDOT10k

Importer obsługuje aktualnie dwie klasy danych:

- `OT_BUBD_A` — budynki,
- `OT_BUWT_P` — obiekty punktowe.

Oficjalne pliki GeoParquet:

```text
https://opendata.geoportal.gov.pl/bdot10k/schemat2021/GeoParquet/OT_BUBD_A.parquet
https://opendata.geoportal.gov.pl/bdot10k/schemat2021/GeoParquet/OT_BUWT_P.parquet
```

## Pobranie danych

Uruchom w katalogu projektu:

```text
python main.py download --output-dir D:\BDOT10k\2026-09-06
```

Polecenie zapisuje oba pliki oraz `manifest.json` z rozmiarem i SHA-256. Ponowne uruchomienie wykorzystuje istniejące niepuste pliki; aby wymusić pobranie od nowa, dodaj `--force`.

Pliki Parquet są celowo przechowywane poza repozytorium, ponieważ mają rozmiar ogólnopolski i nie powinny być wersjonowane w Git.

## Rejestr TERYT

Pobierz pełny podstawowy TERC CSV z eTERYT GUS, a następnie wygeneruj rejestr projektu:

```text
python main.py generate-areas --terc D:\BDOT10k\2026-09-06\TERC_Urzedowy_2026-09-06.csv --output data\areas.json
```

Generator sprawdza, czy plik zawiera 16 województw i 380 powiatów, również miast na prawach powiatu.

## Import do Neo4j

Po uruchomieniu Neo4j wykonaj:

```text
python main.py import --data-dir D:\BDOT10k\2026-09-06 --areas data\areas.json --batch-size 1000
```

Pipeline najpierw waliduje wszystkie partie i kody TERYT, a dopiero potem otwiera połączenie z Neo4j. Import można uruchomić ponownie — writer używa `MERGE` i stabilnych identyfikatorów rekordów.

### Indeksy i czas importu

Przed pierwszym zapisem importer tworzy (`IF NOT EXISTS`) indeksy i czeka, aż będą gotowe:

- `building_id_lookup` — `Building(id)`
- `point_object_id_lookup` — `PointObject(id)`
- `road_id_lookup` — `Road(id)`
- `area_lookup` — `Area(code, level)`

Bez nich każdy `MERGE` przeszukiwał wszystkie węzły danej etykiety, więc import zwalniał wraz ze wzrostem bazy (ok. 140 tys. rekordów na godzinę, czyli kilka dni dla całej Polski). Z indeksami czas zapisu jednej partii jest stały. Odczyt i transformacja Parquet po stronie Pythona to ok. 6 tys. rekordów/s, więc pełny import 16,5 mln rekordów z `--skip-preflight` trwa orientacyjnie 1,5–3 godziny, zależnie od szybkości Neo4j i dysku. Pełny preflight dodaje jeszcze jeden odczyt całego pliku.

### Import częściowy

Jeśli nie chcesz czekać na pełny preflight 16,3 mln rekordów, ogranicz liczbę rekordów z każdego pliku:

```text
python main.py import --data-dir D:\BDOT10k\2026-09-06 --areas data\areas.json --neo4j-uri bolt://localhost:7687 --max-records 100000
```

Opcja `--skip-preflight` zaczyna zapisywać partie od razu. Wcześniej zapisane partie pozostają w Neo4j po przerwaniu polecenia przez `Ctrl+C`:

```text
python main.py import --data-dir D:\BDOT10k\2026-09-06 --areas data\areas.json --neo4j-uri bolt://localhost:7687 --skip-preflight
```

`--max-records N` dotyczy każdego wykrytego pliku osobno. Domyślny import bez tych opcji nadal wykonuje pełną walidację przed zapisem.

Jeżeli Neo4j działa pod innym adresem, ustaw `NEO4J_URI`, `NEO4J_USER` i `NEO4J_PASSWORD` albo przekaż odpowiednie opcje CLI.
