# Lena: plan treści 21.12.2026 – 3.01.2027 (Instagram, TikTok, X)

**Kalendarz do pipeline'u:** `kalendarz-lena-2026-12-21_2027-01-03.csv` (46 wierszy, status `pending`, 19 kolumn: `data, godzina, platforma, format, filar, okazja, sesja, kadr, swiatlo, hook, caption, hashtagi, prompt_obrazu, prompt_wideo, cta, oznaczenie_ai, reklama, status, uwagi`). Przeszedł kontrolę narzędziem (`check` z kartą Leny): 0 błędów, 0 ostrzeżeń.

## Założenia
- **Cel:** +400 obserwujących na IG w 2 tygodnie i 1,5% kliknięć w link w bio z postów afiliacyjnych. Okres świąteczny ma niższe zasięgi, więc cel jest skromniejszy niż zwykle.
- **Rytm:** Instagram 10 publikacji w feedzie (2 posty, 4 karuzele, 4 reelsy) i stories codziennie (14), TikTok 8, X 14 (1 dziennie).
- **Filary (bez stories, 32 publikacje):** styl/nisza 12 (38%), codzienność 9 (28%), kulisy AI 5 (16%), interakcja 3 (9%), sprzedaż 3 (9%). Karta pozwala na 1 sprzedaż na 6 postów, a tu jest mniej więcej 1 na 10.
- **Lejek:** link w bio do Wełniak.pl (afiliacja, kod LENA10). Sprzedaż tylko 22.12 (X), 27.12 (IG reel) i 3.01 (TikTok), za każdym razem z `[reklama]` na początku opisu.
- **Sesje zdjęciowe:** 6 (S01–S06) według miejsc i strojów z karty. Trigger `lnx_woman`, stałe cechy w każdym prompcie, na którym widać twarz.

## Okazje w okresie
21.12 najkrótszy dzień roku · 24.12 Wigilia · 25–26.12 Święta · 27.12 start poświątecznych wyprzedaży · 31.12 Sylwester · 1.01 Nowy Rok. Narzędzie nie wskazało w tym okresie dni delikatnych. Mimo to 24–26.12 nie ma sprzedaży i treści są spokojniejsze.

## 3 najmocniejsze hooki
1. „Jeden sweter z lumpeksu, cztery świąteczne wyjścia” (IG karuzela, 21.12)
2. „Cekiny z lumpeksu? Mam cztery pomysły” (IG karuzela, 30.12)
3. „Dlaczego AI tak bardzo nie lubi cekinów” (TikTok, kulisy, 30.12)

## Co wygenerować najpierw (z zapasem, najlepiej do 18.12)
- **S01:** kawiarnia na Kazimierzu, beżowy sweter oversize, blue hour, świąteczne światełka. Z tej sesji są posty 21–23.12 (karuzela, 2 reelsy, TikToki, stories).
- **S02:** bulwary wiślane nocą, skórzana kurtka i jeansy, flesz, Wawel w tle. Z niej są posty 23–25.12, w tym wigilijny post i świąteczna karuzela.
Wszystko na okres świąteczny (S01–S04) najlepiej mieć gotowe i zaakceptowane przed 23.12. Między świętami nikt nie ma ochoty poprawiać dłoni w ComfyUI.

## Na co uważać w tym okresie
1. **Godziny.** Wieczorem 24.12, rano 25.12, wieczorem 31.12 i rano 1.01 zasięgi mocno spadają. Dlatego wigilijny post jest o 11:43, sylwestrowy reel o 12:46, a tweety z 25.12 i 1.01 są przesunięte na późniejsze godziny. Ostatnia story 31.12 idzie do 20:00.
2. **Sprzedaż w święta.** Od 24 do 26.12 nie ma żadnej reklamy. Tweet z 22.12 nie obiecuje dostawy przed Wigilią. Sklep musiałby to gwarantować, więc w tekście jest tylko „sprawdź termin dostawy”.
3. **Oznaczenie reklamy (UOKiK).** W każdym poście z LENA10 opis zaczyna się od `[reklama]` i nazwy marki. Do tego włączasz „Płatne partnerstwo” na IG i „Branded content” na TikToku. Reela afiliacyjnego z 27.12 nie przenosimy na TikToka bez oznaczenia, dlatego TikTok ma tego dnia własny klip. Jeśli udostępnisz reel w stories, dopisz [reklama] na tej klatce.
4. **Oznaczenie AI.** Od 2.08.2026 obowiązuje art. 50 AI Act. Od 2.12.2026 dochodzi oznaczanie maszynowe (metadane), więc nie usuwaj metadanych C2PA/IPTC z plików. Na IG musi być włączony „AI-generated profile”, a na TikToku przełącznik „AI-generated content” przy każdym klipie. W każdym opisie jest #AIinfluencer, zgodnie z kartą.
5. **Noworoczne postanowienia a „dieta cud”.** Styczeń przyciąga detoksy, wagę i „nową mnie”. To tematy zakazane w karcie, więc postanowienia Leny dotyczą wyłącznie szafy. W komentarzach nie wchodź w porady dietetyczne.
6. **Sylwester bez promowania alkoholu i petard.** Ankiety są neutralne, np. „fajerwerki czy cisza”, i nie zachęcają do picia.
7. **Słowo „polityka”.** Narzędzie wyłapuje je jako temat zakazany, więc przy wyprzedażach pisz „zasady zwrotów”, a nie „polityka zwrotów”.
8. **Hashtagi.** Na IG maksymalnie 5, licząc razem z komentarzami. Wszystkie posty na IG mają 4–5, więc nie dopisuj więcej w pierwszym komentarzu.
9. **Komentarze w święta.** Ruch jest mniejszy, ale pytania typu „czy jesteś prawdziwa?” wciąż przychodzą. Szkice odpowiedzi przegląda człowiek, także 24–26.12. Ustal, kto ma wtedy dyżur.

## Po okresie
Wyeksportuj wyniki z IG i TikToka (Meta Business Suite / TikTok Studio) za 21.12–3.01. Puszczę je przez `stats` z tym kalendarzem i ustawimy godziny oraz filary na styczeń.
