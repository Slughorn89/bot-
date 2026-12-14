**Najpierw jedna ważna rzecz: część planu ma już minione daty.** Plan zaczyna się 2.11, a dziś jest 4.11. Ustawiłam status `draft` na 5 wierszach z 2-3.11 (story z Zaduszek, tweet, story, karuzela „Jeden beżowy sweter, 4 stylizacje” i TikTok „Sweter z lumpeksu…”), więc pipeline je pominie. Masz dwie opcje:
1. **Zostawić `draft`** (tak jest teraz) i, jeśli chcesz, wrzucić karuzelę i TikToka ręcznie w wolny dzień.
2. **Przesunąć cały plan o tydzień** (9-22.11). Wtedy wszystko idzie jako `pending`. Daj znać, a wygeneruję plan od nowa.

Uwaga też na 4.11: tweet o 08:38 jest już po czasie. Jeśli pipeline go jeszcze nie opublikował, przesuń mu godzinę albo zmień status na `draft`.

---

## Co dostajesz
**`kalendarz-lena-2026-11-02_15.csv`**: 44 wiersze w kolumnach pipeline'u (`data … id, proporcje, seed`). Kontrola narzędziem (`check` z kartą Leny) przeszła **bez błędów i bez ostrzeżeń**.

| Platforma | Formaty (2 tyg.) |
|---|---|
| Instagram | 2 posty, 4 karuzele, 4 reelsy, 14 sekwencji stories |
| TikTok | 8 wideo (3 to przeróbki reelsów z nowym otwarciem i hookiem) |
| X | 12 tweetów (11.11 i 2.11 bez wpisów) |

## Założenia
- **Cel:** +400 obserwujących na IG w 2 tygodnie i 2% kliknięć w link w bio przy postach z Wełniakiem. Po okresie sprawdzamy to na eksporcie wyników.
- **Rytm:** IG 5 postów w feedzie tygodniowo + stories codziennie, TikTok 4 tygodniowo, X 1 dziennie.
- **Filary (bez stories):** styl/nisza 12, codzienność 8, kulisy AI 4, sprzedaż 3, interakcja 3. Sprzedaż to 3 z 30 publikacji (10%), czyli mieści się w limicie z karty „maks. 1 na 6”.
- **Lejek:** link w bio prowadzi do Wełniak.pl, kod LENA10 (-10%). Afiliacja jest na X 6.11, TikToku 9.11 i IG 12.11. Każdy z tych wpisów zaczyna się od `[reklama] Afiliacja Wełniak.pl` i zawiera zdanie „kardigan to wizualizacja AI, nie konkretny model ze sklepu”. Lena niczego nie „nosi” ani nie „testuje”, tylko podpowiada, jak to zestawić.
- **Sesje:** 6 sesji po 6 kadrów:
  - S01: Kazimierz, beżowy sweter
  - S02: bulwary, skórzana kurtka
  - S03: loft, trencz
  - S04: vintage shop na Józefa, zielony kardigan
  - S05: Kazimierz, kurtka w porannym słońcu
  - S06: bulwary, trencz. Zmieniłam tu światło na „soft overcast daylight”, bo światło z okna nie pasowało do sceny na zewnątrz.

  Żeby reklama dzianin pokazywała dzianinę, posty sprzedażowe przeniosłam do sesji z kardiganem.

## Okazje w okresie
- **2.11 Zaduszki i 11.11 Narodowe Święto Niepodległości** to dni delikatne. Na każdy z nich zostaje jedna spokojna story bez naklejek, muzyki i sprzedaży. Na 11.11 jest kadr z małą biało-czerwoną flagą w tle i tekstem „Dziś bez stylizacji i porad. Spokojnego dnia.”
- Publikacje z tych dni przeszły na najbliższy zwykły dzień (opis jest w kolumnie `uwagi`).
- **Piątek 13.11** wykorzystałam lekko w karuzeli i na X.
- Black Friday (27.11) i Andrzejki są już po tym okresie.

## 3 najmocniejsze hooki
1. **„AI znowu dała mi sześć palców. Poprawiamy”**: TikTok 13.11, kulisy. Szczerze i z humorem.
2. **„Skórzana kurtka z lumpeksu: 3 błędy przy zakupie”**: karuzela IG 6.11. Dobra do zapisania.
3. **„Trencz czy puchówka? Wybierz za mnie”**: reel IG 15.11. Ludzie głosują w komentarzach, a wynik wraca w kolejnym tygodniu.

## Co wygenerować najpierw
- **S02 (bulwary, skórzana kurtka, seed 110202)**: post 5.11, karuzela i TikTok 6.11, stories 4-6.11. To najbliższe publikacje.
- **S03 (loft, trencz, seed 110203)**: reel i TikTok 8.11, post 9.11, stories 7-9.11.
- Do tego reel kulisowy z S01 na 4.11 wieczorem, jeśli zdążysz. W przeciwnym razie daj mu `draft`.
- Generuj 3-5 dni do przodu, robiąc 2-3 warianty na wiersz. Warianty to seed+1 i seed+2.
- Teksty na slajdy karuzel są w `uwagi`. Nakładasz je w edytorze, nie w prompcie.

## Co włączyć na platformach
- **Instagram:** „AI-generated profile” w edycji profilu. Przy 12.11 włącz „Płatne partnerstwo” i umieść oznaczenie [reklama] także na pierwszym slajdzie.
- **TikTok:** przełącznik „AI-generated content” przy każdym wideo. Przy 9.11 włącz dodatkowo „Branded content” i pokaż [reklama] na ekranie w pierwszych 2 sekundach.
- **X:** dopisek o AI w bio. W każdym tweecie jest #AIinfluencer, zgodnie z kartą.
- **Metadane:** nie usuwaj z plików metadanych AI (C2PA/IPTC). Od 2.12.2026 oznaczanie maszynowe jest obowiązkowe.
- **Muzyka:** trendujące dźwięki dodawaj w aplikacji przy publikacji.

Po 2 tygodniach wrzuć eksport z Meta Business Suite i TikTok Studio. Puszczę go przez `stats` i ustawimy godziny i filary na następny okres.
