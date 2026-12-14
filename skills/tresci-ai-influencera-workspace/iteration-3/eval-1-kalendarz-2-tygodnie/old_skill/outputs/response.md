# Lena: kalendarz na 2 tygodnie (Instagram, TikTok, X)

**Plik do pipeline'u:** `outputs/kalendarz-lena-2026-11-04_2026-11-17.csv`
45 wierszy, wszystkie mają status `pending`. Kolumny: `data, godzina, platforma, format, filar, okazja, sesja, kadr, swiatlo, hook, caption, hashtagi, prompt_obrazu, prompt_wideo, cta, oznaczenie_ai, reklama, status, uwagi`. Każde pole jest w cudzysłowie (UTF-8), więc import do Sheets i n8n przechodzi bez problemów z przecinkami w promptach. Kontrola `infl_tool.py check` z Twoją kartą: **0 błędów, 0 ostrzeżeń**.

## Ważne: przesunęłam start na 4.11
Prosiłeś o plan od 2.11, ale dziś jest 4.11, więc 2 i 3 listopada już minęły. Pipeline wziąłby wiersze `pending` z przeszłymi datami, dlatego kalendarz obejmuje pełne 14 dni od dziś: **4.11-17.11.2026**. 2.11 (Zaduszki) i tak byłby dniem bez normalnych publikacji. Jeśli wolisz trzymać się 2-15.11 i tylko pominąć dwa pierwsze dni, daj znać, przytnę plik.

## Założenia
- **Cel:** +600 obserwujących na IG w 2 tygodnie, min. 25 zapisań na karuzelę i 1,5% kliknięć w link w bio (Wełniak.pl).
- **Rytm (tygodniowo):** Instagram 1 post, 2 karuzele, 2 reelsy i stories codziennie; TikTok 4; X 1 tweet dziennie.
  W sumie: IG 2 posty, 4 karuzele, 4 reelsy, 13 sekwencji stories; TikTok 8; X 14.
- **Filary (bez stories, 32 publikacje):** styl/nisza 13 (41%), codzienność 10 (31%), kulisy AI 4 (13%), sprzedaż 3 (9%), interakcja 2 (6%). Interakcję robią też wszystkie stories z naklejkami (ankiety, quizy, suwaki, pytania).
- **Lejek:** link w bio do Wełniak.pl, kod LENA10. Sprzedaż to 3 z 32 publikacji (7.11 X, 10.11 IG reel, 15.11 TikTok), czyli mniej niż limit z karty (1 na 6). Każda z nich zaczyna się od `[reklama]`, ma nazwaną markę i dopisek „link afiliacyjny”, a w kolumnie `reklama` jest `afiliacja: Wełniak.pl`.
- **Oznaczenie AI:** w każdym opisie IG, TikToka i X jest `#AIinfluencer`, tak jak wymaga karta. Głos zgodnie z kartą: krótkie zdania, na „ty”, „serio”, „mały hack”, „no i pięknie”, najwyżej 3 emoji z ☕ 🍂 ✨ 🧶.

## Okazje w okresie
- **11.11 Narodowe Święto Niepodległości (dzień delikatny).** Tego dnia jest tylko jeden spokojny post na IG (Lena przy oknie, biało-czerwone kwiaty na parapecie, bez CTA) i neutralny tweet „Dziś cisza w publikacjach”. Stories są wstrzymane, a TikToka przeniosłam na 12.11. Bez sprzedaży i żartów, a Lena nie mówi o patriotycznych uczuciach w pierwszej osobie.
- Black Friday (27.11) i Andrzejki (29.11) wypadają już po tym okresie. Warto je wziąć pod uwagę w następnym planie, bo to dobre okazje do promocji Wełniaka.

## 3 najmocniejsze hooki
1. **„5 swetrów z second handu, które wyglądają drogo”** (karuzela IG 4.11): hook z liczbą, który ludzie zapisują.
2. **„Jestem AI. Kawa z tego zdjęcia jest prawdziwa”** (reel IG 14.11): kulisy połączone z jawnością, czyli najmocniejsza strona wirtualnej persony.
3. **„Zgadnij, ile kosztowała ta stylizacja”** (reel IG 17.11, potem TikTok): prowokuje komentarze, a odpowiedź następnego dnia daje kolejny post.

## Co wygenerować najpierw
Kalendarz jest ułożony w 6 sesji zdjęciowych. Każda sesja to jedno miejsce, jeden strój i jedno światło: seed stały w ramach sesji, 2-3 warianty na wiersz.
1. **S01: Kazimierz café, oversized beige knit sweater, blue hour (od razu, dziś).** Z tej sesji są stories i karuzela na dziś 19:11, TikTok na dziś 19:33 i reel 6.11. Na dziś zostało mało czasu, więc najpierw wygeneruj story z 8:26 i karuzelę.
2. **S02: Wisła boulevards, black leather jacket and jeans, flash snapshot at night (do 5.11).** Z niej są stories z 6-8.11, post z 7.11, TikTok i karuzela z 8.11.
Potem generuj co 3-5 dni z wyprzedzeniem: S03 loft z trenczem (9-11.11), S04 vintage shop z zielonym kardiganem (12-14.11), S05 Kazimierz z trenczem w porannym słońcu (14-17.11), S06 bulwary ze swetrem (17.11).
TikToki z 6.11 i 17.11 to repurpose klipów z reelsów IG z tego samego dnia. Mają ten sam prompt i nie trzeba ich generować drugi raz, wystarczy nowy hook i dźwięk, bez znaku wodnego.

Ustawienia Flux: guidance 3-3,5, 20-30 kroków, LoRA `lnx_woman` 0,8-1,0, PuLID albo FaceID z referencją Leny i FaceDetailer na koniec. Proporcje: feed i karuzele 4:5, reels, stories i TikTok 9:16. Tekst na slajdach karuzel (jest w `uwagi`) nakładasz w edytorze, nie w prompcie.

## Co włączyć na platformach
- **Instagram:** w profilu przełącznik „AI-generated profile”. Zostaw metadane C2PA w plikach, wtedy posty dostaną „AI info”. Przy reelu z 10.11 włącz „Płatne partnerstwo” z oznaczeniem Wełniak.pl, jeśli marka ma konto.
- **TikTok:** przełącznik „AI-generated content” przy **każdym** poście, a przy 15.11 dodatkowo „Branded content”.
- **X:** w bio dopisek o wirtualnej postaci AI. Tweet z 7.11 ma `[reklama]` na początku.
- Odpowiedzi w stories (Q&A 8.11 i 15.11) przegląda człowiek. Na „czy jesteś prawdziwa?” Lena zawsze odpowiada zgodnie z prawdą.

## Pipeline
n8n czyta wiersze `pending` i generuje grafiki z `prompt_obrazu` (slajdy karuzel są oddzielone ` || `), a potem wideo z `prompt_wideo`. Ty zmieniasz status na `approved`, a po publikacji na `published`. Godziny są rozrzucone o kilka minut (Europe/Warsaw). Po 2 tygodniach wrzuć eksport wyników, a ustawię pory i filary na kolejny okres.
