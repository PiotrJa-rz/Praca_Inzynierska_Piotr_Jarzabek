# Dokładność odległości od drogi

- Odcinki dróg w próbie: 56 (po 8 z każdej klasy, seed 42)
- Par budynek–droga do 500 m: 5910 (4748 budynków)

## Różnica odległości systemu i dokładnej [m]

| Porównanie | Średnia (ze znakiem) | Śr. bezwzględna | Mediana | p95 | Maks. |
|---|---:|---:|---:|---:|---:|
| system − centroid do linii (błąd algorytmu) | -0.23 | 0.30 | 0.20 | 0.83 | 2.42 |
| system − obrys do linii | +8.29 | 8.29 | 6.68 | 18.76 | 112.04 |

## Zgodność decyzji „w odległości ≤ X” (odniesienie: centroid budynku)

| Próg | Wg dokładnej | Wg systemu | Pominięte | Nadmiarowe | Zgodność |
|---:|---:|---:|---:|---:|---:|
| 50 m | 218 | 217 | 2 | 1 | 98.63% |
| 100 m | 582 | 582 | 1 | 1 | 99.66% |
| 200 m | 1446 | 1450 | 0 | 4 | 99.72% |
| 500 m | 5901 | 5910 | 0 | 9 | 99.85% |

## Zgodność decyzji „w odległości ≤ X” (odniesienie: obrys budynku)

| Próg | Wg dokładnej | Wg systemu | Pominięte | Nadmiarowe | Zgodność |
|---:|---:|---:|---:|---:|---:|
| 50 m | 272 | 217 | 55 | 0 | 79.78% |
| 100 m | 651 | 582 | 69 | 0 | 89.40% |
| 200 m | 1546 | 1450 | 96 | 0 | 93.79% |
| 500 m | 6076 | 5910 | 166 | 0 | 97.27% |
