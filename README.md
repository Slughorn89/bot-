# Trading Bot

> W katalogu [`typer/`](typer/README.md) jest osobny projekt: **typer piłkarski** (oceny online, bramki jakości, cykl dzienny).

Bot spot (ccxt) z backtestem walk-forward, monitoringiem dużych graczy ("wielorybów")
i dashboardem na żywo. Domyślnie **paper trading** (`DRY_RUN=true`).

> **Uczciwie:** żadna strategia nie gwarantuje zysku. Ten projekt nie obiecuje rentowności –
> daje narzędzia, które pokazują, czy dane ustawienia miały przewagę **poza próbą**
> (na danych, których nie widziały przy doborze), i **nie pozwalają botowi handlować, jeśli jej nie mają**.

## Szybki start (Windows)

```powershell
pip install -r requirements.txt
copy .env.example .env
python optimize.py --symbol BTC/USDT --timeframe 1h --days 1095   # ~minuty, pobiera dane z giełdy
python dashboard.py                                               # http://localhost:5000
```

## 1. Dobór wskaźników i ustawień: `optimize.py`

* Strategie (`signals.py`): `ema_trend` (EMA cross + filtr EMA200), `rsi_revert` (RSI w trendzie), `donchian` (wybicie kanału).
* Każda ma siatkę parametrów + stop/target oparty o ATR.
* **Walk-forward**: parametry wybierane na 365 dniach, oceniane na kolejnych 90 niewidzianych dniach, okno się przesuwa.
  Raportowany jest tylko zszyty wynik **out-of-sample** (OOS) i porównanie z buy&hold.
* Model kosztów: prowizja 0,1%/stronę, poślizg 0,02%, wejście na otwarciu następnej świecy, przy wspólnym
  dotknięciu stopu i targetu wygrywa stop, luka przez stop = fill po cenie otwarcia.
* Sizing: strata przy stopie = 2% kapitału (`--risk`), pozycja ≤ `--max-alloc` kapitału.
* **Bramki jakości** (OOS): zwrot > 0, profit factor ≥ 1,2, ≥ 20 transakcji, max drawdown ≤ 30%, ≥ 50% foldów na plusie, t-statystyka średniej transakcji ≥ 1,5.
  Próg t dodany po audycie (`audyt_bramek.py`, `kalibruj_bramki.py`): bez niego **22% rynków z czystego szumu** przechodziło bramki,
  z nim 5%. Ten sam audyt pokazał, że strategie słabo wykorzystują nawet syntetyczną przewagę, więc PASS to warunek konieczny, a nie dowód.
  Jeśli żadna strategia nie przejdzie, `best_params.json` mówi „brak” i `STRATEGY=OPTIMIZED` **nie handluje**.

Wyniki zależą od okresu i pary – uruchom dla swoich par/interwałów (`--symbol ETH/USDT --timeframe 4h`).
Przeszłość nie gwarantuje przyszłości; wynik OOS to nadal tylko próba historyczna.

`python optimize.py --synthetic` testuje kod na losowych danych (nic nie zapisuje).

## 2. Wieloryby: `whales.py`

Tylko **publiczne** dane (nie widać pojedynczych kont Binance):

| Źródło | Co daje |
|---|---|
| Taśma transakcji giełdy | alerty dla pojedynczych transakcji ≥ `WHALE_MIN_USD`, przepływ netto dużych zleceń z ostatniej godziny |
| Orderbook | nierównowaga głębokości ±1%, duże ściany (mogą być spoofingiem – mała waga) |
| Binance Futures | przesunięcie pozycji "top traderów" (long/short) względem ich historii |
| Hyperliquid | pozycje największych kont z leaderboardu + Twoje `WHALE_ADDRESSES`: otwarcie/zwiększenie/zamknięcie/odwrócenie ≥ `WHALE_MIN_USD` |

Wynik łączny −1…+1 (heurystyka, **nie da się jej cofnąć w czasie ani zbacktestować**).
`WHALE_MODE=filter` blokuje wejścia BUY, gdy wynik ≤ `−WHALE_BLOCK_SCORE`; `alert` tylko loguje.
Zdarzenia widać w panelu dashboardu. Szukanie "pozycji za miliony" na zewnętrznych portfelach
(np. on-chain przez Whale Alert/Arkham) wymaga płatnych kluczy API – nie jest wbudowane.

## 3. Bot

* Strategia reaguje **raz na zamkniętą świecę**, także po restarcie (ostatnia oceniona świeca jest w pliku stanu), tak jak w backteście, bez repaintingu; stopy/targety sprawdzane co `POLL_SECONDS`.
* Stop w trybie LIVE jest sprawdzany co kilkadziesiąt sekund po stronie bota (nie jako zlecenie na giełdzie) – przy gwałtownym ruchu fill może być gorszy niż w backteście.
* Saldo papierowe (DRY_RUN) jest zapisywane w `STATE_FILE` razem z pozycją; `PAPER_BALANCE` działa tylko przy pierwszym starcie (reset: zatrzymaj bota i usuń `bot_state.paper.json` oraz ewentualny stary `bot_state.json`).
* DRY_RUN i LIVE mają osobne pliki stanu: z `STATE_FILE=bot_state.json` powstają `bot_state.paper.json` i `bot_state.live.json`. Jeśli wspólny plik ze starszej wersji ma pozycję nieznanego pochodzenia, bot LIVE nie wystartuje i napisze, co zrobić.
* Nieudane zamknięcie (stop, target albo sygnał strategii) jest ponawiane przy każdym ticku aż do skutku, także po restarcie. Po timeoucie bot najpierw sprawdza saldo, żeby nie sprzedać drugi raz.
* Pozycja powstaje na faktycznie wypełnioną ilość. Gdy giełda jej nie poda, bot pyta o zlecenie, potem sprawdza saldo; jeśli nadal nie wiadomo, zgłasza `UNCONFIRMED_BUY`, zapamiętuje zakup (także po restarcie), sprawdza go w każdym ticku i nie kupuje ponownie.
* Zakup jest zapisywany przed wysłaniem, więc timeout ani ubicie procesu go nie gubią. Gdy giełda nie odpowiedziała (brak ID), bot czeka na przyrost salda; po 5 min udanych odczytów bez przyrostu uznaje, że zakup nie doszedł (`BUY_DROPPED`). W tym czasie nie kupuj ani nie przenoś ręcznie tych samych monet na tym koncie.
* PnL w dzienniku jest netto, po prowizji kupna i sprzedaży: faktycznej, gdy giełda poda ją w walucie pary, inaczej według `FEE_RATE` (np. przy opłacie w BNB). Wpisy bez `fee_usdt` są ze starszej wersji, przed prowizją.
* Gdy przy zamykaniu nie ma wolnych monet, bot nie wysyła zlecenia ani nie księguje PnL: raz zgłasza `NO_BALANCE` i zostawia pozycję do wyjaśnienia (np. monety zablokowane w zleceniu).
* Dziennik też jest osobny: `trade_log.paper.json` i `trade_log.live.json`; panel pokazuje dziennik bieżącego trybu. Wspólny `trade_log.json` ze starszej wersji zostaje nietknięty i nie wlicza się do żadnego z nich.
* Uszkodzony dziennik nie jest nadpisywany: bot odkłada go jako `<nazwa>.uszkodzony-<data>`, zgłasza błąd i zaczyna nowy.
* `python main.py` – konsola, `python dashboard.py` – wykres (lightweight-charts) + panel wielorybów.

## Konektor Bybit (MCP): `bybit_mcp/`

Publiczne dane Bybit dla Claude (funding, OI, świece, księga), tylko odczyt. Instalacja: [`bybit_mcp/README.md`](bybit_mcp/README.md).

## Nauka na prognozach: `nauka/`

Rozliczanie prognoz z raportów (`nauka/rozlicz.py`), dziennik wniosków (`nauka/wnioski.md`) i codzienna procedura (`nauka/procedura.md`).

## Testy

```bash
pip install pytest && python -m pytest -q tests
```

## Architektura

```
signals.py     wspólna logika sygnałów (backtest = live)
backtest.py    silnik backtestu     optimize.py  walk-forward + bramki
data.py        pobieranie historii  whales.py    monitoring dużych graczy
strategy.py    strategie + OPTIMIZED  risk_manager.py  sizing/stopy
bot.py         pętla bota           exchange.py  wrapper ccxt
dashboard.py + static/dashboard.html   trade_log.py   config.py   logger.py
```

**Ostrzeżenie:** handel wiąże się z ryzykiem utraty środków. Zaczynaj od `DRY_RUN=true`.
