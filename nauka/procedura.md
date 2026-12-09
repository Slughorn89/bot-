# Codzienna procedura nauki (ok. 15 minut)

1. **Rozlicz wczorajsze i wygasłe prognozy.** Pobierz świece 4H dla aktywów z `prognozy.json`
   (TradingView get-ohlcv, od daty publikacji), zapisz w `dane/`, uruchom:
   `python nauka/rozlicz.py nauka/prognozy.json`
2. **Wpisz wynik do `wnioski.md`:** fakty osobno, hipotezy osobno. Jedna prognoza to nigdy nie reguła.
3. **Zmień regułę tylko gdy:** ten sam błąd w ≥ 5 rozliczeniach albo potwierdzenie backtestem
   z podziałem IS/OOS ustalonym PRZED testem.
4. **Nowe prognozy dopisz do `prognozy.json`** od razu przy publikacji raportu, z ceną przy
   publikacji, ważnością i tylko takimi warunkami, które da się potem sprawdzić na danych.
5. **Raz w tygodniu:** `pytest -q` i audyt bramek (`audyt_bramek.py`) po każdej zmianie strategii.
6. **Po 30 rozliczonych prognozach:** kalibracja pewności (Brier score). Dopiero wtedy zmiana wag warstw.
