# Zespół agentów tradingowych

| Agent | Zadanie |
|---|---|
| `trading-szef` | przegląd 7 monet, zlecanie pracy, tworzenie nowych agentów w razie potrzeby |
| `trading-wskazniki` | błędy i ulepszenia wskaźników Pine |
| `trading-powiadomienia` | BUY, SELL, koniec pozycji na zamkniętej świecy 4H |
| `trading-badacz` | testy strategii z rosnącym progiem dowodu |

Uruchomienie w rozmowie: "niech trading-szef zrobi przegląd". Całą sesję jako szef: `claude --agent trading-szef`.

## Skrypty w TradingView

| Skrypt | script_id |
|---|---|
| SuperTrend Flip Zones (oryginał użytkownika, nie nadpisywać) | `USER;240f7314af094fd9882e7b15192763b1` |
| Strażnik trendu 7 krypto | `USER;e88917aa23bb4a96b4be649146ff8dc8` |
| Laboratorium strategii | `USER;32f0756e0b524f59af6e2ddce949bc38` |
| Crypto Confluence V3 (naprawiony, ale stratny) | `USER;bf9f9043af9d4778ad4bdacbf49f507d` |

## Pamięć zespołu

- `bledy.json`: błąd, pierwsza przyczyna, zasada i test. Bez działającego testu wpis nie przejdzie.
- `rejestr_prob.json`: każda próba strategii w historii. Nie kasować, bo od liczby prób zależy próg.
- `dziennik_badacza.md`: wnioski z rund.

Dane do badań: `python3 -m agenci.dane` (archiwum Binance, opóźnienie około doby). Testy: `python3 -m pytest -q tests`.
