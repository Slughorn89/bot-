# Lena, Instagram 2-15.11.2026: co działa, co nie, co zmienić

Wyniki przepuściłam przez narzędzie (`stats`, filary dociągnięte z kalendarza). To 14 postów, więc traktuj wnioski jako mocne wskazówki, a nie żelazne reguły. Porównuję z medianą Twojego konta, nie z cudzymi benchmarkami.

**Ogólnie:** zasięg łącznie ok. 49,6 tys., 116 nowych obserwacji (ok. 58 na tydzień, 2,3 na 1000 zasięgu), mediana ER z zasięgu **4,88%**.

## Co działa

| | n | mediana ER | zapisania /1000 | udostępnienia /1000 | obserwacje /1000 |
|---|---|---|---|---|---|
| **kulisy AI** | 2 | **11,41%** | 13,2 | **17,7** | **4,3** |
| styl/nisza | 6 | 5,31% | 6,8 | 5,2 | 2,0 |
| codzienność | 4 | 4,78% | 6,8 | 4,5 | 1,7 |
| interakcja | 1 | 7,69% | 10,0 | 8,1 | 3,2 |
| sprzedaż | 1 | 3,10% | 5,3 | 2,8 | 1,0 |

1. **Kulisy AI to Twój najmocniejszy filar.** Oba posty z tego filaru to dwa najlepsze posty w okresie: "Tak powstaje moje zdjęcie krok po kroku" (ER 12,1%) i "Ile wersji mnie odrzucono…" (10,7%). Mają ponad 3 razy więcej udostępnień na 1000 zasięgu niż styl/nisza i 2 razy więcej obserwacji. To nie jest tylko efekt formatu: pozostałe reelsy mają medianę ok. 6,8%, a reelsy z kulisami ok. 11,4%. Jawność AI jest atutem i ludzie chcą zaglądać za kulisy.
2. **Reelsy biją resztę:** reel 7,48% (udostępnienia 10,4/1000), karuzela 4,78%, zdjęcie 4,03%. Karuzele nadrabiają zapisaniami (8,2/1000). Najlepsza z nich to "Mały hack: podwijanie rękawów oversize" (40 zapisań, 10,7/1000), czyli konkretny poradnik.
3. **Pytanie z wyborem też działa:** "Kawa na mieście czy w domu?" ma 7,69%, ale to tylko 1 post, więc warto to sprawdzić jeszcze raz.

## Co nie działa

1. **Pojedyncze zdjęcia** są najsłabsze w każdym filarze. W styl/nisza zdjęcia mają ok. 4,3%, a reel i karuzela z tego samego filaru 6,3-7,3%. Zdjęcia mają też najniższy zasięg (1,5-2,1 tys.). Najsłabsze posty okresu: "Mój listopadowy rytuał z kawą" (3,18%) i "3 swetry z lumpeksu…" (3,74%).
2. **Post sprzedażowy** ("Ten sweter z Wełniaka noszę od tygodnia") ma najniższy ER (3,10%) i 1 obserwację na 1000. Przy sprzedaży ER nie jest jednak głównym celem. Brakuje kliknięć w link i użyć kodu LENA10, a bez nich nie ocenię, czy post zarobił. Dorzuć je do następnego eksportu.
3. **Duży zasięg, mało głębi:** reel "Miałam wyjść o 8. Wyszłam o 11." miał największy zasięg (6982), ale ER tylko 4,9% i 2,1 obserwacji na 1000. Hook przyciąga, a treść nie daje powodu do zapisu ani obserwacji. Ten sam hook wrócił jako karuzela 13.11 (4,78%). Narzędzie wyłapało to jako powtórkę: hooki w kalendarzu nie powinny się powtarzać.

## Na co uważać przy wnioskach
- **Pora jest pomieszana z formatem.** "Wieczór 19-24" wygrywa (6,32% wobec 4,03%), ale wszystkie zdjęcia szły o 18:29-18:46, a reelsy i karuzele po 19:00. Nie da się stwierdzić, czy zdjęcia słabną przez format, czy przez godzinę, dlatego dałam na to test (niżej).
- **Dni tygodnia pomijam:** to po 2 posty na dzień, a niedziela wygrywa tylko dlatego, że wypadł w nią reel z kulisami.
- **Oznaczenie reklamy:** w kalendarzu post z Wełniakiem ma `reklama: brak`, a to afiliacja z kodem rabatowym. Wymóg UOKiK: na początku opisu `[reklama]` albo `#reklama` z nazwą marki i włączone "Płatne partnerstwo". Jeśli w opublikowanym poście tego nie było, popraw opis.
- **Sesje nie pasują do hooków.** "Kurtka skórzana…" ma w sesji trencz, "Trencz na 4 sposoby" kurtkę skórzaną, "Poniedziałek w Kazimierzu" loft i publikację w sobotę. W wynikach tego nie widać, ale odbiorca to zauważy. W nowym planie dopasowałam hooki do sesji.

## 3 decyzje na kolejny plan (16-29.11)

1. **Więcej:** kulisy AI z 2 do 3 postów na 2 tygodnie (25% udziału), jako seria tylko w reelsach i karuzelach. Więcej reelsów: z 6 do 6-7 na 2 tygodnie i z 4 do 6 karuzel-poradników, które dają zapisania.
2. **Mniej albo inaczej:** zdjęcia z 4 do 2. Codzienność bez sentymentalnego "rytuału", za to z mini historią z konkretem. Sprzedaż tylko 1 raz, na Black Friday (27.11), jako karuzela-poradnik ("jak wybrać dzianinę"), w której produkt pojawia się dopiero na 4-5 slajdzie. Do tego poprawne oznaczenie i pomiar kliknięć oraz kodu.
3. **Jeden test:** oba zdjęcia (18.11 i 21.11) o ok. 19:40 zamiast 18:30. Jeśli dalej będą słabe, to wina formatu i zostawiamy 1 zdjęcie na 2 tygodnie. Jeśli podskoczą, winna była godzina.

**Cel na 16-29.11:** 150 nowych obserwacji (+30% wobec obecnych ok. 116 na 2 tygodnie) i co najmniej 3 obserwacje na 1000 zasięgu.

Nowe ustawienia do `plan`:
```
--rytm "instagram:post=1,karuzela=3,reel=3,story=7"
--filary "styl/nisza:40,kulisy AI:25,codzienność:15,interakcja:10,sprzedaż:10"
```

## Szkic planu 16-29.11 (feed)

| Data | Format | Filar | Hook |
|---|---|---|---|
| pn 16.11 | karuzela | styl/nisza | Beżowy sweter z lumpeksu, 5 stylizacji na tydzień |
| wt 17.11 | reel | kulisy AI | Tak wygląda mój prompt, zanim zostanę zdjęciem |
| śr 18.11 | zdjęcie 19:42 (test) | styl/nisza | Przestań chować oversize sweter pod kurtką, serio |
| czw 19.11 | karuzela | kulisy AI | 5 rzeczy, które AI psuje na moich zdjęciach |
| pt 20.11 | reel | styl/nisza | Wszyscy chowają skórę na zimę. Ja dokładam sweter. |
| sob 21.11 | zdjęcie 19:38 (test) | codzienność | Wyszłam nad Wisłę na 5 minut. Wróciłam po godzinie. |
| nd 22.11 | karuzela | styl/nisza | Trencz po sezonie? Mały hack z grubym swetrem |
| pn 23.11 | reel | interakcja | Trencz czy puchówka? Wybierasz w komentarzu |
| wt 24.11 | karuzela | styl/nisza | 9 rzeczy z lumpeksu, 15 stylizacji na zimę |
| śr 25.11 | reel | codzienność | POV: wchodzisz do lumpeksu na Józefa „tylko popatrzeć” |
| czw 26.11 | karuzela | styl/nisza | Zieleń bez efektu choinki, część 2 |
| pt 27.11 Black Friday | karuzela | sprzedaż [reklama] | Black Friday bez szału: kupuję jedną rzecz, nie dziesięć |
| sob 28.11 | reel | kulisy AI | Jedno zdjęcie, 40 prób. Pokazuję wszystkie. |
| nd 29.11 Andrzejki | reel | codzienność | Andrzejki: lałam wosk i wyszedł… sweter |

Do tego stories codziennie. 24.11 w stories ankieta "trencz czy puchówka", czyli dokończenie reela z 23.11. W okresie nie ma dni delikatnych.

Kontrola narzędziem (`check`): **OK**, 0 błędów. Ostrzeżenia dotyczą tylko tego, że to szkic: prompty mają jeszcze `[CZYNNOŚĆ]`, `[APARAT]` i `[NASTRÓJ]`, a reelsy nie mają jeszcze `prompt_wideo`. Hooki, CTA i scenariusze reelsów oraz karuzel są w kolumnach `hook`, `cta` i `uwagi`.

**Co wygenerować najpierw:** S01 (Kazimierz, beżowy sweter, blue hour) na 16-18.11 i S02 (bulwary, skórzana kurtka, flesz nocą) na 19-21.11. Generuj 3-5 dni przed publikacją.

## Pliki
- `kalendarz-lena-2026-11-16_29-szkic.csv`: szkielet na kolejne 2 tygodnie z hookami, CTA, scenariuszami i poprawnie oznaczoną afiliacją
- `stats-lena-2026-11-02_15.txt`: pełny wynik analizy
- `check-kalendarz-2026-11-16_29.txt`: wynik kontroli nowego kalendarza

Do następnego eksportu dodaj kliknięcia w link w bio, użycia kodu LENA10 i wyświetlenia stories. Wtedy ocenię też lejek, a nie tylko zaangażowanie.
