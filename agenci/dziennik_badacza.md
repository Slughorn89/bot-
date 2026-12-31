# Dziennik badacza

## Runda 1, 2026-12-31

**Hipoteza:** proste metody trendowe dają na 7 monetach więcej niż stałe trzymanie tej samej ekspozycji.

**Fakty** (źródło: publiczne archiwum Binance, świece 4H od 2020-01 do 2026-12-30 20:00 UTC, prowizja 0,1% i poślizg 0,02% do 0,05% na stronę, ryzyko 1% na transakcję, funding nieliczony):

| Próba | Okres | Zwrot | Obsunięcie | PF | t nadwyżki |
|---|---|---|---|---|---|
| EMA 20/100, 4H, oba kierunki | uczący, do 06.2025 | 90,9% | 8,0% | 1,84 | 2,35 |
| EMA 20/100, 4H, oba kierunki | odłożony, od 07.2025 | 32,8% | 5,8% | 2,37 | 2,05 |
| to samo bez ZEC | odłożony | 13,6% | 7,6% | 1,53 | 1,30 |
| Flip Zones, ocena 65, 4H | uczący | 34,9% | 6,4% | 1,39 | 1,83 |
| Flip Zones, ocena 65, 4H | odłożony | 19,4% | 6,4% | 1,88 | 1,73 |
| to samo bez ZEC | odłożony | 6,9% | 7,1% | 1,31 | 0,86 |

52 próby, próg t = 3,10. **Żadna nie przeszła.** Oba sprawdziany zrobiono mimo to: pierwszy według reguły zapisanej w rundzie, drugi dlatego, że to wskaźnik użytkownika. Od teraz program odmawia sprawdzianu próbom, które nie przeszły uczenia.

**Zgodność z TradingView** (BTC 4H, 5.07.2021 do 30.06.2025): SuperTrend 195 transakcji i 35,7% u nas, 197 i 35,3% tam. Flip Zones 114 i 32,8% u nas, 116 i 32,9% tam.

**Confluence V3** (BTC 1H, ten sam okres, TradingView): 46 transakcji, PF 0,48, wynik -0,98%. Po naprawie działa, ale traci. Nie rozwijać.

**Dlaczego nie przeszło:** trafność EMA to około 27%, więc wynik niesie kilka dużych trendów. Przy tak rzadkich zyskach 5,5 roku to za mało, żeby odróżnić przewagę od szczęścia.

**Zastrzeżenie:** parametry Flip Zones 2.0 mogły być dobierane na danych, które tu są "odłożone". Nie wiemy tego, więc ten wynik może być zawyżony.

**Co dalej:** obie próby są obserwowane na danych od 2027-01-01 (`nazywo`), których nikt jeszcze nie widział.
