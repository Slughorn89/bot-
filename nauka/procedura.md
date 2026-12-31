# Codzienna procedura nauki (ok. 15 minut)

1. **Rozlicz wczorajsze i wygasłe prognozy.** Pobierz świece 4H dla aktywów z `prognozy.json`
   (TradingView get-ohlcv, od daty publikacji), zapisz w `dane/`, uruchom:
   `python nauka/rozlicz.py nauka/prognozy.json`
1b. **Prognozy kierunkowe (`typ: kierunek`):** po zamknięciu świecy D1 z pola `rozstrzygniecie`
   pobierz świece D1 (get-ohlcv, interwał 1D, symbol z pola `symbol`) i zapisz w pliku z pola `dane`
   (format kolumnowy t,o,h,l,c). Zapisz też świecę z następnego dnia (w trakcie), a w polu `zrodlo` czas pobrania
   jako `pobrane RRRR-MM-DD GG:MM UTC`; bez żadnego z tych dowodów zamknięcia skrypt nie rozliczy prognozy
   (status `świeca niepotwierdzona`) i dane trzeba pobrać ponownie. Skrypt policzy Brier dla modelu, stopy bazowej i rzutu monetą.
   Nowe prognozy tego typu wystawiaj co tydzień skryptem `nauka/pine/baza7.pine`, bez ręcznych poprawek.
2. **Wpisz wynik do `wnioski.md`:** fakty osobno, hipotezy osobno. Jedna prognoza to nigdy nie reguła.
3. **Zmień regułę tylko gdy:** ten sam błąd w ≥ 5 rozliczeniach albo potwierdzenie backtestem
   z podziałem IS/OOS ustalonym PRZED testem.
4. **Nowe prognozy dopisz do `prognozy.json`** od razu przy publikacji raportu, z ceną przy
   publikacji, ważnością i tylko takimi warunkami, które da się potem sprawdzić na danych.
5. **Raz w tygodniu:** `pytest -q` i audyt bramek (`audyt_bramek.py`) po każdej zmianie strategii.
6. **Po 30 rozliczonych prognozach (i co najmniej 8 tygodniach, bo aktywa w jednym tygodniu ruszają się razem):** kalibracja pewności (Brier score). Dopiero wtedy zmiana wag warstw.
