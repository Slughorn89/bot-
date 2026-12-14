# Lena, Instagram 2-15.11.2026: co działa, co nie, co zmienić

## Najpierw dwie pilne sprawy (zanim zaczniesz nowy plan)

**1. Statusy w kalendarzu.** Wszystkie 14 wierszy w `kalendarz-lena-2026-11-02_15.csv` nadal ma status `pending`, chociaż każdy z nich jest już w eksporcie, czyli został opublikowany. Jeśli ten plik jest jeszcze podpięty do pipeline'u, n8n może wziąć te wiersze jeszcze raz. W pliku `kalendarz-lena-2026-11-02_15-po-analizie.csv` dałem im status `published`. Podmień arkusz albo zmień status ręcznie.

**2. Reklama z 4.11 (karuzela „Ten sweter z Wełniaka noszę od tygodnia”).** To afiliacja Wełniak.pl (link w bio, kod LENA10), a w kalendarzu jest `reklama = brak`. Hook mówi też „noszę od tygodnia”, czyli persona AI deklaruje, że używa produktu, a to nieprawda i wprowadza w błąd. Popraw to od razu, niezależnie od nowego planu:
- edytuj opis posta: na początku `[reklama] Link afiliacyjny Wełniak.pl`, a „noszę od tygodnia” zamień np. na „Tak bym go zestawiła na listopad”,
- włącz w poście „Płatne partnerstwo” (oznacz Wełniak),
- sprawdź, czy w opisie jest #AIinfluencer (karta tego wymaga, a z eksportu tego nie widać).

## Liczby (z narzędzia, 14 postów, ER z zasięgu)

Mediana ER konta: **4,88%**. Niżej porównuję wszystko z tą medianą.

| Format | n | mediana ER | zapisania/1000 | udostępnienia/1000 | obserwacje/1000 |
|---|---|---|---|---|---|
| reel | 6 | **7,48%** | 9,9 | 10,4 | 3,2 |
| karuzela | 4 | 4,78% | 8,2 | 4,5 | 1,7 |
| zdjęcie | 4 | 4,03% | 4,4 | 3,6 | 1,3 |

| Filar | n | mediana ER | udostępnienia/1000 | obserwacje/1000 |
|---|---|---|---|---|
| kulisy AI | 2 | **11,41%** | 17,7 | 4,3 |
| interakcja | 1 | 7,69% | 8,1 | 3,2 |
| styl/nisza | 6 | 5,31% | 5,2 | 2,0 |
| codzienność | 4 | 4,78% | 4,5 | 1,7 |
| sprzedaż | 1 | 3,10% | 2,8 | 1,0 |

**Najlepsze:** „Tak powstaje moje zdjęcie krok po kroku” (reel, 12,1%, 17,7 udostępnień na 1000), „Ile wersji mnie odrzucono…” (reel, 10,7%), „Kawa na mieście czy w domu?” (reel, 7,7%), „Mały hack: podwijanie rękawów oversize” (karuzela, 10,7 zapisań na 1000, najwięcej w karuzelach).
**Najsłabsze:** sprzedażowa karuzela z Wełniakiem (3,1%), „Mój listopadowy rytuał z kawą” (3,2%), „3 swetry z lumpeksu…” (3,7%).

Mniej niż 20 postów, a niektóre grupy mają po 1-2 posty. Traktuj to jako wskazówki, nie reguły.

## Co działa

- **Kulisy AI.** Oba reelsy z kulisami są na szczycie, mają ponad 2× medianę i najwięcej udostępnień i obserwacji na 1000 zasięgu. To filar, który zamienia oglądających w obserwujących, a dostał tylko 2 z 14 postów.
- **Reelsy** ogólnie: najwyższe ER, udostępnienia i obserwacje. Największy zasięg też miał reel („Miałam wyjść o 8…”, 6982).
- **Konkretne, praktyczne hooki**: „Mały hack…”, „Kurtka skórzana, ale bez klimatu motocyklisty”, „Jak nosić zieleń…”. Ludzie je zapisują.
- **Pytanie z wyborem** („Kawa na mieście czy w domu?”) dobrze ruszyło komentarze, ale to jeden post.

## Co nie działa i dlaczego (porównanie kalendarza z tym, co wyszło)

Spora część słabych wyników to nie wina filaru ani pory, tylko rozjazdu między hookiem a zdjęciem:

| Data | Hook | Problem | ER |
|---|---|---|---|
| 3.11 (zdjęcie) | „3 swetry z lumpeksu…” | lista w jednym zdjęciu, a sesja ma jeden sweter | 3,74% |
| 6.11 (zdjęcie) | „Trencz na 4 sposoby” | lista w jednym zdjęciu, a sesja S02 to skórzana kurtka, nie trencz | 4,31% |
| 7.11 (karuzela) | „Poniedziałek w Kazimierzu…” | poszło w sobotę, a sesja S03 to loft, nie Kazimierz | 4,71% |
| 8.11 (reel) | „Jak nosić zieleń…” | sesja S03 to kremowy trencz, zielonego kardiganu w niej nie było | 6,35% |
| 14.11 (reel) | „Kurtka skórzana…” | sesja S06 to kremowy trencz | 7,26% |
| 13.11 (karuzela) | „Miałam wyjść o 8. Wyszłam o 11.” | ten sam hook co reel z 5.11; druga wersja ma prawie o połowę mniejszy zasięg (3642 vs 6982) | 4,86% |
| 4.11 (karuzela) | „Ten sweter z Wełniaka noszę od tygodnia” | reklama bez oznaczenia + deklaracja użycia (wyżej) | 3,10% |

Reelsy z rozjazdem (8.11, 14.11) i tak wypadły powyżej mediany, bo reel ciągnie. Ale obietnica z pierwszej linii, której nie widać na zdjęciu, to najprostsza rzecz do naprawienia.

**Zdjęcia (format „post”)** są najsłabsze, ale uwaga: wszystkie poszły o 18:29-18:46, a wszystkie reelsy i karuzele o 19:04-19:53. Narzędzie to wyłapało: pory pokrywają się z formatem, więc **nie wiadomo, czy słabsza jest pora, czy format**. Dni tygodnia: po 2 posty na dzień, to szum.

**Dni delikatne.** 2.11 (Zaduszki) poszedł reel z kulisami, a 11.11 (Święto Niepodległości) lekki reel z pytaniem o kawę. Oba wypadły dobrze, ale zasada persony jest taka, że w te dni jest przerwa albo jedna spokojna story. W planie na grudzień pilnuj 13.12 (rocznica stanu wojennego).

**Sprzedaż:** 1 z 14 postów (7%), mieści się w limicie z karty (1 na 6). Problemem nie była ilość, tylko forma (patrz wyżej).

## 3 decyzje na kolejny plan (16-29.11)

1. **Więcej kulis AI i reelsów.** Filary: styl/nisza 35%, kulisy AI 25% (było 15%), codzienność 15% (było 25%), interakcja 15%, sprzedaż 10%. Rytm IG: 3 reelsy, 2 karuzele, 1 zdjęcie tygodniowo + stories codziennie.
2. **Hook zawsze z sesji.** Lista („na 4 sposoby”, „5 zestawów”) tylko w karuzeli, strój i miejsce w hooku muszą być na zdjęciu, dzień tygodnia zgodny z datą, zero powtórek hooków. Sprzedaż tylko z `[reklama]` na początku opisu i bez „noszę/testowałam”.
3. **Jeden test pory.** Dwa reelsy styl/nisza: 25.11 o 19:34 i 28.11 o 21:05. Zdjęcia przesunąłem z 18:30 na ok. 19:15, żeby w końcu oddzielić porę od formatu.

## Szkielet nowego planu

Plik `kalendarz-lena-2026-11-16_29-szkielet.csv` (26 wierszy: 12 w feedzie, 14 stories, 5 sesji). Wpisałem filary, godziny testu i hooki zgodne z sesją każdego wiersza. `check` nie pokazuje już ostrzeżeń o hookach, dniach tygodnia ani sesjach. Zostają captiony, prompty i stories do dopisania: wiersze mają status `pending` z pustym opisem, więc nie wpuszczaj ich do pipeline'u, dopóki nie są uzupełnione.

Najmocniejsze hooki w szkielecie:
- 16.11 reel, kulisy: „Co AI psuje w zdjęciu z kawiarni i jak to łapię”
- 20.11 reel, kulisy: „POV: jesteś AI i pierwszy raz widzisz flesz nad Wisłą”
- 25.11 reel, styl: „Zielony kardigan z lumpeksu, ale bez efektu choinki” (kontynuacja dobrze zapisywanej „zieleni”, tym razem z kardiganem na zdjęciu)

Okazje: **27.11 Black Friday**. Tam jest jedyna sprzedaż: karuzela „3 dzianiny z Wełniaka, które bym zestawiła”, `reklama: afiliacja: Wełniak.pl`. Opis musi się zaczynać od `[reklama]`, włącz Płatne partnerstwo, a produkt na personie generuj tylko z referencją zdjęcia od marki i z dopiskiem „wizualizacja AI”. **29.11 Andrzejki**: lekki reel z pytaniem.

Co wygenerować najpierw: **S01** (Kazimierz, beżowy sweter, blue hour; reel z kulisami 16.11, karuzela 17.11, zdjęcie 18.11) i **S02** (bulwary, skórzana kurtka, flesz nocą; 20-21.11). Zacznij 3-5 dni wcześniej.

## Założenia

- Eksport obejmuje posty do 15.11, a przyjęta data „dziś” to 4.11. Traktuję eksport jako prawdziwe dane, a kolejny okres zaczynam od 16.11.
- Analiza obejmuje tylko feed IG (stories, TikToka i X nie było w danych).
- Eksport ma tylko pierwszą linię opisu, więc oznaczenie reklamy i #AIinfluencer w pełnych opisach trzeba sprawdzić ręcznie na profilu.

## Pliki

- `outputs/kalendarz-lena-2026-11-02_15-po-analizie.csv`: miniony okres, statusy `published`, reklama przy 4.11, rozjazdy opisane w `uwagi`
- `outputs/kalendarz-lena-2026-11-16_29-szkielet.csv`: szkielet na 16-29.11 z nowymi filarami, hookami i testem pory
- `outputs/stats-lena-2026-11-02_15.json`: pełne tabele z narzędzia (do arkusza albo n8n)
