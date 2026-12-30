# Dziennik nauki: co przewidziałem, co się stało, co zmieniam

Zasada: wniosek z jednej prognozy to HIPOTEZA, nie reguła. Regułę zmieniam dopiero, gdy
ten sam błąd powtórzy się w co najmniej 5 rozliczonych prognozach albo gdy potwierdzi go backtest.

## Rozliczenie 2026-12-09 (raport z 2026-12-03, okno 3.12 16:00 do 8.12 20:00 UTC)

Dane: świece 4H BYBIT z TradingView (`dane/`), skrypt `rozlicz.py`. Ceny 9.12 ok. 15:45 UTC z TradingView (get-symbol-data-batch).

| Aktywo | Decyzja 3.12 | Cena 3.12 | Cena 9.12 | Zmiana | Co się stało z planem |
|---|---|---|---|---|---|
| BTC | brak trade'u (0,50), plan short po reteście 56,8 do 58,3 tys. | 51 809 | 50 659 | −2,2% | retest nie nastąpił (max +6,3%), potem spadek do 40 850 (−21%) |
| ETH | brak trade'u (0,52), plan short po reteście 1640 do 1700 | 1 516 | 1 534 | +1,2% | retest i wyzwalacz w tej samej świecy 20:00; limit 1670 nie wypełniony (max 1665,17) |
| SOL | brak trade'u (0,40) | 63,36 | 62,75 | −1,0% | bez planu |
| ZEC | brak trade'u (0,35), long dopiero nad EMA200 ok. 860 | 699,7 | 778,5* | +11,3% | warunek nie spełniony (778 < EMA200 859) |
| LINK | brak trade'u (0,35) | 8,332 | 7,637 | −8,3% | bez planu |
| UNI | brak trade'u (0,38) | 4,331 | 3,984 | −8,0% | bez planu |
| BAT | brak trade'u (0,25) | 0,07078 | 0,05893 | −16,7% | bez planu |

*ZEC 9.12 to cena zagregowana CRYPTO:ZECUSD (TradingView nie znalazł pary na Bybit), więc porównanie jest przybliżone.

### Fakty
- [FAKT] Żaden plan nie dał transakcji, więc wynik w R to 0. Nic nie straciłem i nic nie zarobiłem.
- [FAKT] Kierunek „niedźwiedzi reżim” był trafny dla 5 z 7 aktywów w oknie (spadek ceny po 6 dniach), ale wszystkie pewności były poniżej 0,6.
- [FAKT] Najmocniejszy kontrargument z raportu („odbicie o 10 do 20% z wyprzedania”) się nie zmaterializował przed dalszym spadkiem: BTC odbił max 6,3%, ETH 9,8% i to w pierwszych 8 godzinach.
- [FAKT] ETH: gdyby wejść rynkowo po wyzwalaczu (1614,43), oba TP padły do 5.12 12:00 (+1,28 R). Ale R:R przy takim wejściu wynosił 0,77 i 1,79 (średnio 1,28), czyli poniżej minimum 2:1. Reguły i tak by go odrzuciły, i to było poprawne zachowanie reguł, nawet jeśli tym razem kosztowało zysk.

### Hipotezy do sprawdzenia (nie zmieniam jeszcze reguł)
1. [HIPOTEZA] Strefa retestu BTC była za daleko (+9,6% od ceny przy RSI D1 17). Test: w historii BTC od 2018, po dniach z RSI D1 < 20 w trendzie spadkowym, jak często cena wraca o ≥ 9% przed zrobieniem nowego dołka? Jeśli rzadziej niż w 40% przypadków, strefy retestu liczę z ATR (np. 1,5 ATR D1), a nie z poziomów strukturalnych.
2. [HIPOTEZA] Limit na górnym końcu strefy (ETH 1670 przy strefie 1640 do 1700) jest zbyt chciwy. Alternatywa: limit w połowie dolnej części strefy. Test: rozliczyć w ten sposób co najmniej 10 kolejnych planów warunkowych.
3. [HIPOTEZA] W silnym trendzie spadkowym przeceniam argument „wyprzedanie = odbicie”. Do sprawdzenia przez kalibrację (poniżej), nie na jednym przykładzie.

### Błędy procesu, które naprawiam od razu
- Plan ETH nie mówił, co zrobić, gdy retest i wyzwalacz padną w tej samej świecy, a limit się nie wypełni. Od teraz każdy plan warunkowy ma pole „jeśli wyzwalacz bez wypełnienia: pomiń / wejdź rynkowo i przelicz R:R”.
- Warunek fundingu BTC był niesprawdzalny w moim środowisku (brak danych). Od teraz nie wpisuję do planu warunku, którego nie umiem później zweryfikować, albo oznaczam go jako „niesprawdzalny” od razu.
- Rozliczałem tylko BTC i ETH na świecach. Od teraz `prognozy.json` zawiera każdą decyzję, także „brak trade'u”, z ceną przy publikacji.

### Kalibracja (na razie za mało danych)
Rozliczone prognozy kierunkowe: 7 (wszystkie z pewnością < 0,6). Do sensownej oceny kalibracji (Brier score, wykres pewność vs trafność) potrzebuję co najmniej 30. Do tego czasu nie zmieniam wag warstw.

## Audyt bramek walk forward (2026-12-09)
Odsetek rynków syntetycznych, na których choć jedna (pasująca) strategia przeszła bramki OOS:

| Zestaw bramek | Szum (200 rynków) | Trend ar 0,06 | MR ar −0,06 | Trend ar 0,15 | MR ar −0,15 |
|---|---|---|---|---|---|
| stare (bez t) | 22% | 21% | 9% | 30% | 13% |
| t ≥ 1,5 (WYBRANE) | 5% | 2% | 3% | 7% | 5% |
| t ≥ 2,0 | 2% | 0% | 1% | 0% | 5% |

- [FAKT] Stare bramki przepuszczały 22% czystego szumu.
- [FAKT] Na rynkach z wbudowaną przewagą pasujące strategie przechodziły niewiele częściej niż na szumie.
- [INTERPRETACJA] Bramki nie były jedynym problemem. Strategie w `signals.py` słabo wyłapują autokorelację, a wybór najlepszych parametrów z siatki generuje fałszywe sukcesy.
- [HIPOTEZA] Prawdziwy rynek ma inne źródła przewagi niż AR(1) (zmienność skupiona w czasie, grube ogony). Audyt na syntetyce mówi więc o fałszywych alarmach, ale moc na realnym rynku pozostaje niezmierzona.
- Decyzja: dodaję `min_t_stat = 1.5`. Następny krok to permutacyjny test na prawdziwych danych BTC/ETH (tasowanie zwrotów), gdy będzie dostęp do historii.

## Tabela dzienna cen (do kalibracji)
Źródło: TradingView get-symbol-data-batch, symbole BYBIT:*USDT (ZEC: zagregowany CRYPTO:ZECUSD, bo pary nie ma na Bybit w TradingView).

| Data i czas UTC | BTC | ETH | SOL | ZEC* | LINK | UNI | BAT |
|---|---|---|---|---|---|---|---|
| 2026-12-03 ok. 12:30 | 51 809 | 1 516 | 63,36 | 699,7 | 8,332 | 4,331 | 0,07078 |
| 2026-12-09 ok. 15:45 | 50 659 | 1 533,9 | 62,75 | 778,49 | 7,637 | 3,984 | 0,05893 |
| 2026-12-10 ok. 01:40 | 49 279 | 1 483,94 | 60,83 | 779,43 | 7,399 | 3,857 | 0,05689 |
| 2026-12-10 ok. 06:49 | 48 816,2 | 1 487,73 | 60,87 | 793,02 | 7,467 | 3,92 | 0,05732 |
| 2026-12-11 ok. 06:51 | 46 929,4 | 1 452,61 | 57,81 | 733,56 | 7,049 | 3,695 | 0,05451 |
| 2026-12-12 ok. 06:51 | 47 616,8 | 1 463,55 | 57,95 | 745,17 | 7,289 | 3,818 | 0,0556 |
| 2026-12-13 ok. 06:51 | 48 406,6 | 1 487,83 | 58,03 | 730,57 | 7,251 | 4,019 | 0,05762 |
| 2026-12-14 ok. 06:51 | 47 551,1 | 1 485,51 | 58,05 | 718,4 | 7,331 | 4,046 | 0,05921 |
| 2026-12-15 ok. 06:51 | 43 802,5 | 1 359,88 | 54,93 | 626,18 | 6,767 | 3,744 | 0,05534 |
| 2026-12-16 ok. 06:51 | 44 375,1 | 1 391,86 | 55,36 | 626 | 6,966 | 3,8 | 0,0547 |
| 2026-12-17 ok. 06:51 | 45 273,2 | 1 408,74 | 55,99 | 662,88 | 7,392 | 3,975 | 0,05911 |
| 2026-12-18 ok. 06:51 | 44 947,6 | 1 431,02 | 55,8 | 646,16 | 7,6 | 3,99 | 0,06165 |
| 2026-12-19 ok. 06:51 | 47 080,1 | 1 566,08 | 60,14 | 683,3 | 7,984 | 4,435 | 0,06904 |
| 2026-12-20 ok. 06:51 | 46 586,1 | 1 549,1 | 59,51 | 671,48 | 7,866 | 4,466 | 0,0663 |
| 2026-12-21 ok. 06:51 | 45 854,5 | 1 519,49 | 59,23 | 651,21 | 7,848 | 4,445 | 0,0628 |
| 2026-12-22 ok. 06:52 | 44 733,3 | 1 452,42 | 56,7 | 603,39 | 7,499 | 4,18 | 0,0598 |
| 2026-12-23 ok. 06:51 | 47 218,2 | 1 523,36 | 58,59 | 711,54 | 7,684 | 4,227 | 0,06172 |
| 2026-12-24 ok. 06:51 | 47 646,2 | 1 541,48 | 59,5 | 720,13 | 7,761 | 4,424 | 0,06266 |
| 2026-12-25 ok. 06:51 | 49 700,3 | 1 572,84 | 61,66 | 811,11 | 7,924 | 4,492 | 0,06697 |
| 2026-12-26 ok. 06:51 | 48 928,6 | 1 557,63 | 59,8 | 796,03 | 7,786 | 4,401 | 0,06867 |
| 2026-12-27 ok. 06:51 | 49 329,8 | 1 582,17 | 60,09 | 808,9 | 7,808 | 4,568 | 0,07 |
| 2026-12-28 ok. 06:53 | 48 338,9 | 1 548,72 | 58,97 | 777,32 | 7,562 | 4,451 | 0,06443 |
| 2026-12-29 ok. 06:51 | 48 994,4 | 1 574,2 | 60,14 | 823,9 | 7,665 | 4,708 | 0,06304 |
| 2026-12-30 ok. 06:51 | 48 685,2 | 1 572,67 | 60,08 | 937,5 | 7,477 | 4,617 | 0,06328 |

## Rozliczenie 2026-12-10
- [FAKT] Brak aktywnych prognoz: obie z 3.12 wygasły 8.12 i są rozliczone (wynik 0 R). Rozliczone prognozy kierunkowe: 7, do progu kalibracji brakuje 23.
- [FAKT] Od 9.12 15:45 do 10.12 01:40 UTC (po FOMC 9.12 19:00 UTC): BTC −2,72%, ETH −3,26%, SOL −3,06%, LINK −3,12%, UNI −3,19%, BAT −3,46%, ZEC +0,12% (cena zagregowana). RSI D1 BAT 25, BTC 33, reszta 31 do 44.
- [INTERPRETACJA] Reżim spadkowy trwa. Bez nowego raportu nie ma prognoz do rozliczania, więc pętla nauki stoi. Kolejny krok to nowy raport z planami, które da się sprawdzić na świecach i danych z konektora Bybit.
- Błąd procesu złapany przed commitem: pierwsza wersja tej sekcji podawała zmiany „z głowy” (1,2 do 3,1%, wszystkie w dół), a policzone wyszło inaczej. Od teraz każdą liczbę procentową liczę skryptem.
- Test pipeline'u: TradingView dostępny w sesji porannego zadania, rozliczenie i testy uruchomione ręcznie 10.12 01:40 UTC.

## Rozliczenie poranne 2026-12-10 (zadanie zaplanowane, 06:49 UTC)
- [FAKT] Nowych ani aktywnych prognoz brak, wynik 0 R. Rozliczone prognozy kierunkowe: 7, do 30 brakuje 23.
- [FAKT] Zmiana od 01:40 UTC (policzona skryptem): BTC −0,94%, ETH +0,26%, SOL +0,07%, ZEC +1,74%, LINK +0,92%, UNI +1,63%, BAT +0,76%.
- [HIPOTEZA] Brak nowych; z 5 godzin danych nic nie wynika.

## Rozliczenie poranne 2026-12-11 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Nowych ani aktywnych prognoz brak, wynik 0 R. Rozliczone prognozy kierunkowe: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h od 10.12 06:49 UTC (policzona skryptem): BTC −3,87%, ETH −2,36%, SOL −5,03%, ZEC −7,50%, LINK −5,60%, UNI −5,74%, BAT −4,90%. RSI D1: BAT 23,9, LINK 28,5, BTC 30,1, UNI 30,2, SOL 31,4, ETH 33,9, ZEC 41,3 (TradingView).
- [HIPOTEZA] Brak nowych. Spadki trwają, ale bez zapisanej prognozy nie ma czego weryfikować.

## Rozliczenie poranne 2026-12-12 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Nowych ani aktywnych prognoz brak, wynik 0 R. Rozliczone prognozy kierunkowe: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h od 11.12 06:51 UTC (policzona skryptem): BTC +1,46%, ETH +0,75%, SOL +0,24%, ZEC +1,58%, LINK +3,40%, UNI +3,33%, BAT +2,00%. RSI D1: BAT 24,9, LINK 31,8, BTC 32,0, SOL 32,4, UNI 33,0, ETH 35,1, ZEC 42,8 (TradingView).
- [HIPOTEZA] Brak nowych. Pętla nauki czeka na nowy raport z prognozami.

## Rozliczenie poranne 2026-12-13 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Nowych ani aktywnych prognoz brak, wynik 0 R. Rozliczone prognozy kierunkowe: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h od 12.12 06:51 UTC (policzona skryptem): BTC +1,66%, ETH +1,66%, SOL +0,14%, ZEC −1,96%, LINK −0,52%, UNI +5,26%, BAT +3,63%. RSI D1: BAT 28,3, LINK 32,3, SOL 33,0, BTC 34,4, ETH 37,8, UNI 38,7, ZEC 41,8 (TradingView).
- [HIPOTEZA] Brak nowych. Pętla nauki czeka na nowy raport z prognozami.

## Aktualizacja 2026-12-14: nowe prognozy kierunkowe (pętla nauki rusza)
Problem: od 9.12 pętla stała, bo plany warunkowe rzadko się uruchamiają. Rozwiązanie: co tydzień 7 prognoz
„czy za 7 dni cena będzie wyższa”, z liczbową szansą z modelu `nauka/pine/baza7.pine` (TradingView, D1, cała historia,
bez lookahead), ocenianych miarą Briera wobec stopy bazowej i rzutu monetą. Szanse wpisuję z modelu bez ręcznych poprawek.

| Aktywo | Cena odn. (D1 13.12) | Szansa wzrostu 7d (model) | n stanu | Baza (wszystkie dni) | RSI D1 | Od EMA200 | Turtle |
|---|---|---|---|---|---|---|---|
| BTC | 47 600,1 | 51,2% | 344 | 50,6% | 32,0 | −32,9% | short od wybicia dołka 55d |
| ETH | 1 469,9 | 46,0% | 457 | 48,7% | 35,9 | −30,7% | short |
| SOL | 57,48 | 44,4% | 441 | 47,8% | 31,6 | −35,5% | short |
| ZEC* | 721,85 | 48,9% | 1002 | 49,4% | 40,9 | −15,5% | short |
| LINK | 7,209 | 46,6% | 519 | 46,2% | 31,4 | −30,0% | short |
| UNI | 3,963 | 44,3% | 557 | 47,1% | 37,2 | −26,9% | short |
| BAT | 0,05705 | 63,8% | 69 | 47,1% | 27,3 | −43,1% | short |

Rozstrzygnięcie: zamknięcie świecy D1 z 20.12 (21.12 00:00 UTC). *ZEC: CRYPTO:ZECUSD.

- [FAKT] Wszystkie 7 aktywów jest pod EMA200 (od −15,5% do −43,1%) i w aktywnym shorcie Turtle System 2.
- [FAKT] Dla 6 z 7 aktywów model daje 44 do 51%, czyli prawie rzut monetą. Tylko BAT (RSI < 30) ma 63,8%, ale na n=69 nakładających się okien, co realnie znaczy kilkanaście niezależnych przypadków.
- [INTERPRETACJA] Historia nie daje tu przewagi kierunkowej na 7 dni. Brak trade'u nadal jest właściwą decyzją: żadna szansa nie przekracza progu pewności 0,6 poza BAT, a BAT ma za małą próbę.
- [HIPOTEZA] Stan „głęboko pod EMA200 i RSI < 30” (BAT) daje odbicie częściej niż przeciętnie. Sprawdzę to na kolejnych tygodniach, a nie na tej jednej prognozie.
- Uwaga metodyczna: 7 prognoz z jednego tygodnia to w praktyce 1 do 2 niezależnych obserwacji, bo krypto rusza się razem. Próg kalibracji zmieniam na 30 prognoz i co najmniej 8 tygodni.
- Kalendarz USA (TradingView, ważne): PPI 15.12 13:30 UTC (prognoza −0,2% m/m), sprzedaż detaliczna 16.12 13:30 (0,0%), budowy domów 17.12, PCE bazowe i PKB 23.12.

## Rozliczenie poranne 2026-12-14 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Prognozy kierunkowe na 14 do 20.12 czekają na zamknięcie D1 z 20.12. Rozliczone prognozy: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h (skrypt): BTC −1,77%, ETH −0,16%, SOL +0,03%, ZEC −1,67%, LINK +1,10%, UNI +0,67%, BAT +2,76%.
- [FAKT] Stan prognoz kierunkowych wobec ceny odniesienia (tylko podgląd, rozstrzyga zamknięcie 20.12): BTC −0,10%, ETH +1,06%, SOL +0,99%, ZEC −0,48%, LINK +1,69%, UNI +2,09%, BAT +3,79%.
- Poprawka: pole „opublikowano” prognoz z 14.12 miało 10:00 UTC, czyli czas z przyszłości względem commita (04:48 UTC). Poprawione na 04:48 UTC. Na wynik nie wpływa, bo liczy się świeca D1 z 20.12.
- [HIPOTEZA] Brak nowych.

## Rozliczenie poranne 2026-12-15 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Prognozy kierunkowe czekają na zamknięcie D1 z 20.12. Rozliczone prognozy: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h (skrypt): BTC −7,88%, ETH −8,46%, SOL −5,37%, ZEC −12,84%, LINK −7,69%, UNI −7,46%, BAT −6,54%. RSI D1: BTC 26,9, BAT 26,8, LINK 27,4, SOL 28,7, ETH 29,6, UNI 33,8, ZEC 35,0.
- [FAKT] Podgląd prognoz kierunkowych wobec ceny odniesienia: BTC −7,98%, ETH −7,48%, SOL −4,44%, ZEC −13,25%, LINK −6,13%, UNI −5,53%, BAT −3,00%. Rozstrzyga zamknięcie 20.12.
- [FAKT] Pod 55-dniowym dołkiem z 13.12 (nowe wybicie w dół, Turtle): ZEC, LINK.
- [HIPOTEZA] Brak nowych. Dziś o 13:30 UTC PPI, jutro sprzedaż detaliczna; spadek był przed tymi danymi.

## Rozliczenie poranne 2026-12-16 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Prognozy kierunkowe czekają na zamknięcie D1 z 20.12. Rozliczone prognozy: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h (skrypt): BTC +1,31%, ETH +2,35%, SOL +0,78%, ZEC −0,03%, LINK +2,94%, UNI +1,50%, BAT −1,16%. RSI D1: BAT 26,2, BTC 27,8, SOL 30,0, LINK 30,2, ETH 32,0, UNI 34,7, ZEC 35,5.
- [FAKT] Podgląd prognoz kierunkowych wobec ceny odniesienia: BTC −6,78%, ETH −5,31%, SOL −3,69%, ZEC −13,28%, LINK −3,37%, UNI −4,11%, BAT −4,12%. Rozstrzyga zamknięcie 20.12.
- [HIPOTEZA] Brak nowych. Dziś 13:30 UTC sprzedaż detaliczna USA.

## Rozliczenie poranne 2026-12-17 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Prognozy kierunkowe czekają na zamknięcie D1 z 20.12. Rozliczone prognozy: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h (skrypt): BTC +2,02%, ETH +1,21%, SOL +1,14%, ZEC +5,89%, LINK +6,12%, UNI +4,61%, BAT +8,06%. RSI D1: BTC 31,5, SOL 33,0, BAT 33,6, ETH 35,6, ZEC 39,3, LINK 39,5, UNI 40,1.
- [FAKT] Podgląd prognoz kierunkowych wobec ceny odniesienia: BTC −4,89%, ETH −4,16%, SOL −2,59%, ZEC −8,17%, LINK +2,54%, UNI +0,30%, BAT +3,61%. Rozstrzyga zamknięcie 20.12.
- [HIPOTEZA] Brak nowych.

## Rozliczenie poranne 2026-12-18 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Prognozy kierunkowe czekają na zamknięcie D1 z 20.12. Rozliczone prognozy: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h (skrypt): BTC −0,72%, ETH +1,58%, SOL −0,34%, ZEC −2,52%, LINK +2,81%, UNI +0,38%, BAT +4,30%. RSI D1: BTC 30,4, SOL 32,8, ZEC 37,9, ETH 38,3, BAT 38,3, UNI 40,6, LINK 43,4.
- [FAKT] Podgląd prognoz kierunkowych wobec ceny odniesienia: BTC −5,57%, ETH −2,65%, SOL −2,92%, ZEC −10,49%, LINK +5,42%, UNI +0,68%, BAT +8,06%. Rozstrzyga zamknięcie 20.12.
- [HIPOTEZA] Brak nowych.

## Rozliczenie poranne 2026-12-19 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Prognozy kierunkowe czekają na zamknięcie D1 z 20.12. Rozliczone prognozy: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h (skrypt): BTC +4,74%, ETH +9,44%, SOL +7,78%, ZEC +5,75%, LINK +5,05%, UNI +11,15%, BAT +11,99%. RSI D1: BTC 37,7, ZEC 41,7, SOL 43,4, LINK 49,6, BAT 49,8, ETH 50,6, UNI 51,8.
- [FAKT] Podgląd prognoz kierunkowych wobec ceny odniesienia: BTC −1,09%, ETH +6,54%, SOL +4,63%, ZEC −5,34%, LINK +10,75%, UNI +11,91%, BAT +21,02%. Rozstrzyga zamknięcie 20.12.
- [HIPOTEZA] Brak nowych. Od dołka 15.12 szybkie odbicie (RSI wyszło spod 30 na 38 do 52), co pasuje do argumentu „wyprzedanie daje odbicie”, który 3.12 się nie sprawdził. Jedna obserwacja w każdą stronę, więc bez wniosku.

## Rozliczenie poranne 2026-12-20 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Świeca D1 z 20.12, która rozstrzyga prognozy kierunkowe, zamknie się 21.12 00:00 UTC; rozliczenie jutro rano. Rozliczone prognozy: 7, do 30 brakuje 23.
- [FAKT] Zmiana w 24h (skrypt): BTC −1,05%, ETH −1,08%, SOL −1,05%, ZEC −1,73%, LINK −1,48%, UNI +0,70%, BAT −3,97%.
- [FAKT] Podgląd wobec ceny odniesienia (06:51 UTC, świeca w trakcie): BTC −2,13%, ETH +5,39%, SOL +3,53%, ZEC −6,98%, LINK +9,11%, UNI +12,69%, BAT +16,21%.
- [HIPOTEZA] Brak nowych.

## Rozliczenie 2026-12-21: pierwszy tydzień prognoz kierunkowych (14 do 20.12)
Źródło: świece D1 TradingView zapisane w `dane/*_1D_2026-12-13_20.json`, skrypt `rozlicz.py`.

| Aktywo | Szansa wzrostu (model) | Cena odn. | Zamknięcie 20.12 | Wynik | Brier model | Brier baza |
|---|---|---|---|---|---|---|
| BTC | 51,2% | 47 600,1 | 46 444,3 | spadek | 0,2617 | 0,2559 |
| ETH | 46,0% | 1 469,9 | 1 541,52 | wzrost | 0,2921 | 0,2628 |
| SOL | 44,4% | 57,48 | 59,5 | wzrost | 0,3087 | 0,2729 |
| ZEC | 48,9% | 721,85 | 667,38 | spadek | 0,2391 | 0,2444 |
| LINK | 46,6% | 7,209 | 7,863 | wzrost | 0,2848 | 0,2890 |
| UNI | 44,3% | 3,963 | 4,417 | wzrost | 0,3098 | 0,2803 |
| BAT | 63,8% | 0,05705 | 0,06355 | wzrost | 0,1313 | 0,2798 |
| **Średnio** | | | | 5 z 7 w górę | **0,2611** | **0,2693** |

Rzut monetą: 0,2500.

- [FAKT] Model był lepszy od stopy bazowej (0,2611 wobec 0,2693), ale gorszy od rzutu monetą (0,2500).
- [FAKT] Całą przewagę nad bazą dała jedna prognoza BAT (63,8%, trafiona). Bez BAT model byłby gorszy od bazy.
- [FAKT] Kierunek 6 z 7 aktywów był taki sam w środku tygodnia (wszystkie w dół do 15.12), a potem prawie wszystkie odbiły. To jedna wspólna fala rynku, czyli w praktyce jedna obserwacja.
- [INTERPRETACJA] Jeden tydzień nic nie rozstrzyga. Nie zmieniam modelu.
- [HIPOTEZA] Stan „RSI < 30 i głęboko pod EMA200” (BAT) daje odbicie częściej niż przeciętnie: 1 trafienie z 1. Sprawdzam dalej.
- Licznik: rozliczone prognozy 14 (7 decyzji z 3.12 i 7 kierunkowych), do 30 brakuje 16. Tygodnie prognoz kierunkowych: 1 z wymaganych 8.

## Nowe prognozy kierunkowe na 21 do 27.12 (model baza7.pine, bez ręcznych poprawek)
Rozstrzygnięcie: zamknięcie świecy D1 z 27.12 (28.12 00:00 UTC). Cena odniesienia: zamknięcie D1 z 20.12.

| Aktywo | Cena odn. | Szansa wzrostu 7d | n stanu | Baza | Stan | RSI D1 |
|---|---|---|---|---|---|---|
| BTC | 46 444,3 | 50,4% | 349 | 50,4% | pod EMA200, RSI 30-45 | 36,5 |
| ETH | 1 541,52 | 50,4% | 411 | 48,7% | pod EMA200, RSI > 45 | 48,6 |
| SOL | 59,5 | 44,5% | 447 | 47,7% | pod EMA200, RSI 30-45 | 42,4 |
| ZEC* | 667,38 | 48,6% | 1008 | 49,3% | pod EMA200, RSI 30-45 | 40,3 |
| LINK | 7,863 | 45,7% | 565 | 46,3% | pod EMA200, RSI > 45 | 47,7 |
| UNI | 4,417 | 50,0% | 536 | 47,1% | pod EMA200, RSI > 45 | 51,0 |
| BAT | 0,06355 | 43,6% | 624 | 47,2% | pod EMA200, RSI 30-45 | 42,9 |

- [FAKT] Wszystkie nadal pod EMA200 i w shorcie Turtle. Szanse 44 do 50%: brak przewagi kierunkowej, brak trade'u.
- Kalendarz USA: 23.12 13:30 UTC PCE bazowe, PKB, zamówienia dóbr trwałych.

## Rozliczenie poranne 2026-12-22 (zadanie zaplanowane, 06:52 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Prognozy na 21 do 27.12 czekają na świecę D1 z 27.12 (zamknięcie 28.12 00:00 UTC). Rozliczone prognozy: 14, do 30 brakuje 16. Tygodnie: 1 z 8.
- [FAKT] Zmiana w 24h (skrypt): BTC −2,45%, ETH −4,41%, SOL −4,27%, ZEC −7,34%, LINK −4,45%, UNI −5,96%, BAT −4,78%.
- [FAKT] Podgląd wobec ceny odniesienia (06:52 UTC, świeca w trakcie): BTC −3,68%, ETH −5,78%, SOL −4,71%, ZEC −9,59%, LINK −4,63%, UNI −5,37%, BAT −5,90%. Wszystkie 7 pod ceną odniesienia.
- [FAKT] RSI D1 (świeca w trakcie): BTC 33,2, ETH 41,8, SOL 37,6, ZEC 35,3, LINK 42,1, UNI 45,8, BAT 38,8.
- [FAKT] Testy bota: `pytest tests` 40/40. Pełne `pytest` w katalogu głównym pada na zbieraniu `typer/tests` (brak modułu scipy); to osobny projekt w repo, nie dotyczy prognoz krypto.
- [INTERPRETACJA] Znów jedna wspólna fala rynku: wszystkie aktywa spadają razem. Do rozstrzygnięcia zostało 6 dni, więc podgląd nic nie przesądza.
- [HIPOTEZA] Brak nowych.

## Rozliczenie poranne 2026-12-23 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. 7 prognoz na 21 do 27.12 czeka na świecę D1 z 27.12. Rozliczone prognozy: 14, do 30 brakuje 16. Tygodnie: 1 z 8.
- [FAKT] Zmiana w 24h (skrypt): BTC +5,55%, ETH +4,88%, SOL +3,33%, ZEC +17,92%, LINK +2,47%, UNI +1,12%, BAT +3,21%.
- [FAKT] Podgląd wobec ceny odniesienia (06:51 UTC, świeca w trakcie): BTC +1,67%, ETH −1,18%, SOL −1,53%, ZEC +6,62%, LINK −2,28%, UNI −4,30%, BAT −2,88%.
- [FAKT] RSI D1 (świeca w trakcie): BTC 41,6, ETH 47,7, SOL 42,2, ZEC 47,2, LINK 45,3, UNI 46,8, BAT 41,9.
- [FAKT] Testy bota: `pytest tests` 40/40. Dziś 13:30 UTC dane z USA (PCE bazowe, PKB, zamówienia dóbr trwałych).
- [INTERPRETACJA] Wczorajszy spadek odrobiony w jeden dzień, ZEC najmocniej. Przy takiej zmienności podgląd na 4 dni przed rozstrzygnięciem jest szumem.
- [HIPOTEZA] Brak nowych.

## Rozliczenie poranne 2026-12-24 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. 7 prognoz na 21 do 27.12 czeka na świecę D1 z 27.12. Rozliczone prognozy: 14, do 30 brakuje 16. Tygodnie: 1 z 8.
- [FAKT] Zmiana w 24h (skrypt): BTC +0,91%, ETH +1,19%, SOL +1,55%, ZEC +1,21%, LINK +1,00%, UNI +4,66%, BAT +1,52%.
- [FAKT] Podgląd wobec ceny odniesienia (06:51 UTC, świeca w trakcie): BTC +2,59%, ETH −0,00% (1 541,48 wobec 1 541,52), SOL 0,00% (59,5 wobec 59,5), ZEC +7,90%, LINK −1,30%, UNI +0,16%, BAT −1,40%.
- [FAKT] RSI D1 (świeca w trakcie): BTC 43,1, ETH 49,3, SOL 44,0, ZEC 47,9, LINK 46,7, UNI 51,4, BAT 43,2.
- [FAKT] Testy bota: `pytest tests` 40/40.
- [INTERPRETACJA] ETH, SOL i UNI stoją praktycznie na cenie odniesienia, więc ich wynik rozstrzygnie się na ostatnich świecach. Okres świąteczny zwykle oznacza mniejszą płynność; to wiedza ogólna, nie zmierzona tutaj.
- [HIPOTEZA] Brak nowych.

## Rozliczenie poranne 2026-12-25 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. 7 prognoz na 21 do 27.12 czeka na świecę D1 z 27.12. Rozliczone prognozy: 14, do 30 brakuje 16. Tygodnie: 1 z 8.
- [FAKT] Zmiana w 24h (skrypt): BTC +4,31%, ETH +2,03%, SOL +3,63%, ZEC +12,63%, LINK +2,10%, UNI +1,54%, BAT +6,88%.
- [FAKT] Podgląd wobec ceny odniesienia (06:51 UTC, świeca w trakcie): BTC +7,01%, ETH +2,03%, SOL +3,63%, ZEC +21,54%, LINK +0,78%, UNI +1,70%, BAT +5,38%. Wszystkie 7 nad ceną odniesienia.
- [FAKT] RSI D1 (świeca w trakcie): BTC 48,6, ETH 51,9, SOL 48,9, ZEC 54,5, LINK 49,6, UNI 53,1, BAT 49,8.
- [FAKT] Testy bota: `pytest tests` 40/40.
- [INTERPRETACJA] Gdyby tak zostało do 27.12, wszystkie 7 skończyłoby wzrostem, a model dawał 44 do 50%. To byłby gorszy wynik od rzutu monetą w tym tygodniu. Jedna wspólna fala rynku nadal oznacza w praktyce jedną obserwację; do rozstrzygnięcia 3 dni.
- [HIPOTEZA] Brak nowych. Do sprawdzenia po 8 tygodniach: czy model w stanie „pod EMA200” systematycznie zaniża szansę wzrostu (w obu tygodniach większość aktywów poszła w górę).

## Rozliczenie poranne 2026-12-26 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. 7 prognoz na 21 do 27.12 czeka na świecę D1 z 27.12 (zamknięcie 28.12 00:00 UTC). Rozliczone prognozy: 14, do 30 brakuje 16. Tygodnie: 1 z 8.
- [FAKT] Zmiana w 24h (skrypt): BTC −1,55%, ETH −0,97%, SOL −3,02%, ZEC −1,86%, LINK −1,74%, UNI −2,03%, BAT +2,54%.
- [FAKT] Podgląd wobec ceny odniesienia (06:51 UTC, świeca w trakcie): BTC +5,35%, ETH +1,05%, SOL +0,50%, ZEC +19,28%, LINK −0,98%, UNI −0,36%, BAT +8,06%.
- [FAKT] RSI D1 (świeca w trakcie): BTC 46,7, ETH 50,3, SOL 45,0, ZEC 53,2, LINK 47,1, UNI 50,6, BAT 51,7.
- [FAKT] Testy bota: `pytest tests` 40/40.
- [INTERPRETACJA] SOL, LINK i UNI są w granicach 1% od ceny odniesienia, więc ich wynik może się jeszcze odwrócić. Jutro ostatni dzień tygodnia, w poniedziałek rozliczenie i prognozy na 3. tydzień.
- [HIPOTEZA] Brak nowych.

## Rozliczenie poranne 2026-12-27 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. Dziś trwa ostatnia świeca D1 tygodnia (zamknięcie 28.12 00:00 UTC); jutro rozliczenie 7 prognoz i nowe prognozy na 28.12 do 3.01. Rozliczone prognozy: 14, do 30 brakuje 16. Tygodnie: 1 z 8.
- [FAKT] Zmiana w 24h (skrypt): BTC +0,82%, ETH +1,58%, SOL +0,48%, ZEC +1,62%, LINK +0,28%, UNI +3,79%, BAT +1,94%.
- [FAKT] Podgląd wobec ceny odniesienia (06:51 UTC, świeca w trakcie): BTC +6,21%, ETH +2,64%, SOL +0,99%, ZEC +21,21%, LINK −0,70%, UNI +3,42%, BAT +10,15%.
- [FAKT] RSI D1 (świeca w trakcie): BTC 47,7, ETH 52,6, SOL 45,6, ZEC 54,3, LINK 47,4, UNI 55,1, BAT 53,2.
- [FAKT] Testy bota: `pytest tests` 40/40.
- [INTERPRETACJA] Wynik rozstrzyga zamknięcie dzisiejszej świecy, nie ten podgląd. SOL i LINK są w granicach 1% od ceny odniesienia.
- [HIPOTEZA] Brak nowych.

## Rozliczenie 2026-12-28: drugi tydzień prognoz kierunkowych (21 do 27.12)
Źródło: świece D1 TradingView zapisane w `dane/*_1D_2026-12-20_27.json`, skrypt `rozlicz.py`.

| Aktywo | Szansa wzrostu (model) | Cena odn. | Zamknięcie 27.12 | Zmiana | Wynik | Brier model | Brier baza |
|---|---|---|---|---|---|---|---|
| BTC | 50,4% | 46 444,3 | 49 274,7 | +6,09% | wzrost | 0,2457 | 0,2461 |
| ETH | 50,4% | 1 541,52 | 1 578,73 | +2,41% | wzrost | 0,2464 | 0,2631 |
| SOL | 44,5% | 59,5 | 59,79 | +0,49% | wzrost | 0,3078 | 0,2731 |
| ZEC | 48,6% | 667,38 | 794,93 | +19,11% | wzrost | 0,2641 | 0,2566 |
| LINK | 45,7% | 7,863 | 7,701 | −2,06% | spadek | 0,2085 | 0,2142 |
| UNI | 50,0% | 4,417 | 4,55 | +3,01% | wzrost | 0,2500 | 0,2798 |
| BAT | 43,6% | 0,06355 | 0,06644 | +4,55% | wzrost | 0,3182 | 0,2787 |
| **Średnio** | | | | | 6 z 7 w górę | **0,2630** | **0,2588** |

Rzut monetą: 0,2500. Narastająco (14 prognoz, 2 tygodnie): model 0,2620, baza 0,2641, moneta 0,2500.

- [FAKT] W tym tygodniu model był gorszy i od stopy bazowej (0,2630 wobec 0,2588), i od rzutu monetą (0,2500).
- [FAKT] Narastająco model jest minimalnie lepszy od bazy (0,2620 wobec 0,2641), ale gorszy od monety. Różnice są w trzecim miejscu po przecinku.
- [FAKT] W dwóch tygodniach 11 z 14 prognoz skończyło się wzrostem, a średnia szansa wzrostu w modelu wynosiła 48,5%.
- [FAKT] Hipoteza BAT (RSI < 30 głęboko pod EMA200) nie dostała nowego przypadku: w tym tygodniu żadne aktywo nie miało RSI < 30.
- [INTERPRETACJA] To nadal 2 wspólne fale rynku, czyli w praktyce 2 obserwacje. Za mało, żeby cokolwiek zmieniać. Model nie zmieniony.
- [HIPOTEZA] Model w stanie „pod EMA200” zaniża szansę wzrostu w okresach odbicia (11 z 14 w górę przy średniej 48,5%). Sprawdzę po 8 tygodniach; jeśli się potwierdzi, kandydat na poprawkę to dodanie warunku nachylenia EMA200 lub zmiany z ostatnich 7 dni do stanu, przetestowane z podziałem IS/OOS ustalonym przed testem.
- Licznik: rozliczone prognozy 21 (7 decyzji z 3.12 i 14 kierunkowych), do 30 brakuje 9. Tygodnie prognoz kierunkowych: 2 z wymaganych 8.

## Nowe prognozy kierunkowe na 28.12 do 3.01 (model baza7.pine, bez ręcznych poprawek)
Rozstrzygnięcie: zamknięcie świecy D1 z 3.01 (4.01 00:00 UTC). Cena odniesienia: zamknięcie D1 z 27.12. Opublikowano 2026-12-28 06:53 UTC.

| Aktywo | Cena odn. | Szansa wzrostu 7d | n stanu | Baza | Stan | RSI D1 | Turtle |
|---|---|---|---|---|---|---|---|
| BTC | 49 274,7 | 51,0% | 363 | 50,5% | pod EMA200, RSI > 45 | 47,5 | short |
| ETH | 1 578,73 | 50,7% | 414 | 48,9% | pod EMA200, RSI > 45 | 52,3 | short |
| SOL | 59,79 | 44,8% | 451 | 47,9% | pod EMA200, RSI 30-45 | 44,9 | short |
| ZEC* | 794,93 | 50,1% | 820 | 49,4% | pod EMA200, RSI > 45 | 53,1 | short |
| LINK | 7,701 | 45,6% | 568 | 46,4% | pod EMA200, RSI > 45 | 45,5 | short |
| UNI | 4,55 | 50,1% | 539 | 47,3% | pod EMA200, RSI > 45 | 54,6 | short |
| BAT | 0,06644 | 50,9% | 566 | 47,4% | pod EMA200, RSI > 45 | 48,8 | brak pozycji |

\* ZEC: CRYPTO:ZECUSD (cena zagregowana).

- [FAKT] Wszystkie nadal pod EMA200. BAT wyszedł z shortu Turtle (zamknięcie powyżej 20-dniowego szczytu), pozostałe 6 w shorcie. ZEC jest tylko 4,8% pod EMA200.
- [FAKT] Szanse 44,8 do 51,0%: brak przewagi kierunkowej, brak trade'u.
- [FAKT] Zmiana w 24h do 06:53 UTC (skrypt): BTC −2,01%, ETH −2,11%, SOL −1,86%, ZEC −3,90%, LINK −3,15%, UNI −2,56%, BAT −7,96%.
- [FAKT] Testy bota: `pytest tests` 40/40.

## Rozliczenie poranne 2026-12-29 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. 7 prognoz na 28.12 do 3.01 czeka na świecę D1 z 3.01 (zamknięcie 4.01 00:00 UTC). Rozliczone prognozy: 21, do 30 brakuje 9. Tygodnie: 2 z 8.
- [FAKT] Zmiana w 24h (skrypt): BTC +1,36%, ETH +1,65%, SOL +1,98%, ZEC +5,99%, LINK +1,36%, UNI +5,77%, BAT −2,16%.
- [FAKT] Podgląd wobec ceny odniesienia (06:51 UTC, świeca w trakcie): BTC −0,57%, ETH −0,29%, SOL +0,59%, ZEC +3,64%, LINK −0,47%, UNI +3,47%, BAT −5,12%.
- [FAKT] RSI D1 (świeca w trakcie): BTC 46,7, ETH 51,8, SOL 45,8, ZEC 55,4, LINK 45,2, UNI 58,9, BAT 44,8.
- [FAKT] Testy bota: `pytest tests` 40/40.
- [INTERPRETACJA] Pierwszy dzień tygodnia, podgląd to szum. BTC, ETH, SOL i LINK są w granicach 0,6% od ceny odniesienia.
- [HIPOTEZA] Brak nowych.

## Rozliczenie poranne 2026-12-30 (zadanie zaplanowane, 06:51 UTC)
- [FAKT] Rozliczone: nic nowego, wynik 0 R. 7 prognoz na 28.12 do 3.01 czeka na świecę D1 z 3.01 (zamknięcie 4.01 00:00 UTC). Rozliczone prognozy: 21, do 30 brakuje 9. Tygodnie: 2 z 8.
- [FAKT] Zmiana w 24h (skrypt): BTC −0,63%, ETH −0,10%, SOL −0,10%, ZEC +13,79%, LINK −2,45%, UNI −1,93%, BAT +0,38%.
- [FAKT] Podgląd wobec ceny odniesienia (06:51 UTC, świeca w trakcie): BTC −1,20%, ETH −0,38%, SOL +0,49%, ZEC +17,93%, LINK −2,91%, UNI +1,47%, BAT −4,76%.
- [FAKT] RSI D1 (świeca w trakcie): BTC 46,3, ETH 51,6, SOL 46,2, ZEC 63,5, LINK 42,1, UNI 55,8, BAT 45,3.
- [FAKT] Testy bota: `pytest tests` 40/40.
- [INTERPRETACJA] ZEC odkleił się od reszty rynku (+13,8% w dobę przy pozostałych blisko zera). Przy dystansie 4,8% pod EMA200 z 27.12 cena ZEC jest teraz prawdopodobnie nad EMA200; nie sprawdziłem tego skryptem, więc to przypuszczenie.
- [HIPOTEZA] Brak nowych.
