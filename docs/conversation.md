# Rozmowa z asystentem i wyjaśnienia zapytań

## Pytania uzupełniające

Czat pamięta ostatnie wyszukiwanie, więc można dopytywać:

~~~text
znajdź budynki przy ulicy Lipowej w Zambrowie      → 17 budynków
a teraz tylko mieszkalne                            → 14
zwiększ do 100 m                                    → 45

znajdź budowle techniczne w odległości 500 m od drogi 63 → 50
tylko kominy                                             → 4
a do 2 km?                                               → 9
~~~

Jak to działa:

1. Backend jest bezstanowy — kontekst trzyma frontend czatu. Po odpowiedzi
   w trybie `dynamic` zapamiętuje `{query, plan}` i wysyła je z kolejnym
   pytaniem jako `context`.
2. Backend waliduje poprzedni plan tak samo jak plan z modelu
   (`conversation_context` w backend/main.py), więc zmodyfikowany kontekst
   z przeglądarki nie może przemycić niczego do Cyphera.
3. Model dostaje tylko poprzedni plan i nowe polecenie (sekcja
   „Kontynuacja rozmowy” w prompcie, dodawana wyłącznie przy kontekście).
   Sam decyduje, czy to kontynuacja (zmienia plan), czy nowe pytanie
   (zwraca nowy plan).
4. Intencja obszaru i miejscowości jest sprawdzana na połączonym tekście
   wcześniejszych poleceń i nowego — dzięki temu „a teraz tylko mieszkalne”
   nie gubi „w Zambrowie” z pierwszego pytania.
5. Odpowiedź ma `followup: true`, gdy nowy plan dotyczy tych samych
   obiektów; czat pisze wtedy „Zmieniłem poprzednie wyszukiwanie”.
6. Zapytanie o działkę i przycisk „Nowa rozmowa” (↻ w nagłówku czatu)
   zerują kontekst.

## Wyjaśnienia

Każda odpowiedź zawiera pole `explanation` (backend/explain.py), np.:

~~~text
Szukałem: budynki · funkcja zawiera „mieszkal…” · do 30 m od ulicy
(nazwa zawiera „Lipow…”, miejscowość zawiera „Zambrow…”)
~~~

Opis powstaje z planu, który faktycznie został wykonany (po walidacji
i poprawkach backendu), a nie z tekstu modelu. Wielokropek oznacza
wyszukiwanie po rdzeniu słowa.

Pod odpowiedzią czatu przycisk „Pokaż zapytanie Cypher” rozwija zapytanie
wysłane do Neo4j wraz z parametrami (`$nazwa = wartość`). Przy działkach
przycisk „Pokaż plan zapytania” pokazuje plan wysłany do usług GUGiK.
