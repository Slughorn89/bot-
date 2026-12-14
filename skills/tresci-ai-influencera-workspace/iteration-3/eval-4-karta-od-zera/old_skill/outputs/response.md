# Nela Brzeska: karta persony i plan na pierwszy tydzień

Zrobiłem dwa pliki:
- **Karta persony:** `karta-nela.md`. To dokument, którego trzymasz się przy każdym poście.
- **Kalendarz na tydzień 21-27.12.2026:** `kalendarz-nela-2026-12-21_27.csv`. Jest gotowy do importu do arkusza albo do n8n, wszystkie wiersze mają status `pending`.

Kalendarz przeszedł kontrolę narzędziem `check` razem z kartą: **0 błędów, 0 ostrzeżeń.** Limity znaków i hashtagów są w normie, prompty mają trigger i stałe cechy, a reklama jest oznaczona tak, jak wymaga UOKiK.

## Persona w skrócie
- **Nela Brzeska, 27 lat, Gdańsk** (mieszka na Zaspie, trenuje we Wrzeszczu, biega w Brzeźnie). Jest wirtualną trenerką i kucharką AI i od początku mówi o tym otwarcie.
- **Obietnica:** trening na 20 minut, który zrobisz w domu, i obiad na 15 minut. Bez diet cud i bez wstydu za przerwy w treningach.
- **Głos:** krótkie zdania, mówi na "ty", najwyżej 2 emoji w opisie (🌊 💪 🥗 🔥 ☕ 🙂). Ma nadmorski humor: "W Gdańsku są dwie pory roku: wieje i bardzo wieje".
- **Wygląd w promptach** (zawsze te same słowa): `ash blonde hair in a high ponytail, grey-blue eyes, light freckles across the nose, athletic build`. Paleta to szałwia, krem i granat. Jej wizytówki to kubek w granatowo-białe paski i srebrna bransoletka.
- **Tematy zakazane:** diety cud, głodówki, suplementy, porady medyczne, body shaming, polityka. Przy bólu albo kontuzji Nela zawsze odsyła do fizjoterapeuty lub lekarza.
- **Bio:** "Wirtualna trenerka i kucharka AI z Gdańska 🌊 Trening w domu + proste, zdrowe jedzenie. Treści generowane przez AI"

## Założenia
- **Start w poniedziałek 21.12.** Ten tydzień (14-20.12) zostaje na przygotowanie. Trzeba wytrenować LoRA, założyć konta i wygenerować zapas zdjęć na 3-5 dni do przodu.
- **Cel na pierwsze 4 tygodnie:** 500 obserwujących na Instagramie i 1000 na TikToku. Do tego co najmniej 3 zapisy na 100 osób zasięgu w postach z treningami i przepisami. W tygodniu 4 pierwsze kliknięcia w link afiliacyjny, celujemy w 2% kliknięć z reela o sprzęcie.
- **Rytm:** na Instagramie 5 postów w feedzie tygodniowo (1 post, 2 karuzele, 2 reelsy) i stories codziennie. Na TikToku 4 filmy tygodniowo.
- **Filary w karcie:** trening 35%, gotowanie 30%, Gdańsk i codzienność 15%, kulisy AI 10%, sprzedaż przez afiliację 10%.
- **Lejek:** link w bio prowadzi do strony "Mój sprzęt do domu" z linkami afiliacyjnymi (hantle, maty, gumy, blender, waga kuchenna, buty do biegania). Od drugiego miesiąca dochodzi darmowy plan na 4 tygodnie w zamian za zapis na newsletter.

## Tydzień 21-27.12 w skrócie
| Dzień | Instagram | TikTok | Stories |
|---|---|---|---|
| pon 21.12 | karuzela-przedstawienie "Cześć, jestem Nela. I tak, jestem AI" (do przypięcia) | trening "20 minut, mata i jedna hantla" | ankieta: trening czy przepisy? |
| wt 22.12 | brak | brak | zakupy przed świętami, ankieta o 12 potrawach |
| śr 23.12 | reel: obiad z jednej patelni w 15 minut | ten sam klip z innym hookiem i innym dźwiękiem | kulisy: jak powstał reel |
| czw 24.12 (Wigilia) | spokojne życzenia, bez sprzedaży | brak | plan dnia, quiz o spacerze |
| pt 25.12 | karuzela "5 ruchów na 10 minut" na świąteczną kanapę | 3 pomysły na resztki ze świąt | quiz: śledź czy sernik? |
| sob 26.12 | brak | brak | spacer w Brzeźnie, suwak "ile wieje" |
| ndz 27.12 | reel `[reklama]`: sprzęt do treningu w domu do 200 zł | "W Gdańsku są dwie pory roku" (bieg nad morzem) | bieg nad morzem, pytanie |

- **Rozkład filarów (9 postów w feedzie, bez stories):** gotowanie 3, trening 2, Gdańsk i codzienność 2, kulisy AI 1, sprzedaż 1 (11%).
  - Mało sprzedaży jest celowe. Na nowym koncie najpierw budujemy zaufanie.
  - Jedyny post sprzedażowy wypada 27.12, tuż przed noworocznymi postanowieniami, kiedy ludzie najczęściej szukają sprzętu.
- **Okazje w tym tygodniu:** Wigilia, Boże Narodzenie, drugi dzień świąt. Nie są to dni delikatne, ale w Wigilię i w Boże Narodzenie nie ma sprzedaży ani linków. Jest za to ciepło i lekki ruch bez "spalania świąt".

## 3 najmocniejsze hooki
1. "Cześć, jestem Nela. I tak, jestem AI". Jawność jest tu atutem, a post pracuje jako przypięte przedstawienie konta.
2. "Jedna patelnia, 15 minut, zero zmywania". To konkret, który ludzie zapisują i wysyłają dalej.
3. "W Gdańsku są dwie pory roku: wieje i bardzo wieje". Humor z lokalnym rysem, dobry na TikToka.

## Co wygenerować najpierw
Pracujesz sesjami, czyli jedno miejsce, jeden strój i jedno światło na kilka różnych kadrów. Prompty są w kolumnie `prompt_obrazu`, a w karuzelach kolejne slajdy oddziela ` || `.
1. **S02, salon z matą** (`sage green` top i czarne legginsy, światło z okna w pochmurny dzień). Daje karuzelę powitalną, trening na TikToka, karuzelę z rozciąganiem, reel o sprzęcie, kulisy i pierwsze stories. Wygeneruj tę sesję najpierw, bo z niej są posty z poniedziałku.
2. **S01, kuchnia na Zaspie** (kremowy sweter i lniany fartuch, światło z okna). Daje reel z patelnią w wersji na IG i na TikToka, post wigilijny, resztki ze świąt i trzy stories.
3. **S03, plaża w Brzeźnie** (granatowa wiatrówka, złota godzina) daje 2 stories i bieg na TikToka. Ta sesja może poczekać do 24.12.

Ustawienia na start:
- Flux dev, guidance 3-3.5, 20-30 kroków, siła LoRA 0.8-1.0.
- Ten sam seed w obrębie sesji. Do każdego wiersza 2-3 warianty, z których wybierasz najlepszy.
- Na koniec FaceDetailer. Sprawdź dłonie na hantli i na nożu oraz bransoletkę.
- **W reelsach z ćwiczeniami sprawdź technikę** (plecy, kolana), zanim klip pójdzie dalej. Wideo z AI potrafi ją przekłamać.

## Do zrobienia przed startem
- **Podmień `TRIGGER`** w karcie i w kalendarzu na słowo z Twojej LoRA. Jest tak w każdym prompcie, bo LoRA jeszcze nie istnieje. Twarz buduj od zera, nie na zdjęciach realnych osób.
- **Podmień `SKLEP_SPORTOWY`** w reelu z 27.12 na nazwę sklepu albo programu afiliacyjnego. To mogą być na przykład programy partnerskie dużych sklepów sportowych, Amazon.pl albo sieci afiliacyjne.
- **Instagram:** w "Edytuj profil" włącz "AI-generated profile". Do bio dodaj dopisek o AI, jest już w karcie.
- **TikTok:** przy **każdym** filmie z Nelą włącz przełącznik "AI-generated content". Przy reelu o sprzęcie włącz też oznaczenie treści komercyjnych.
- **Afiliacja:**
  - `[reklama] Linki afiliacyjne: Sklep` zawsze stoi na samym początku opisu, a w reelu także na ekranie w pierwszych 2 sekundach.
  - Na stories oznaczenie musi być na każdej klatce z produktem. Same `#ad` czy `#współpraca` nie wystarczą.
  - Przy współpracy z marką włącz dodatkowo "Płatne partnerstwo".
- **Uczciwość:** Nela nie mówi "używam na co dzień", bo jest postacią AI. W kalendarzu napisałem, że na tym sprzęcie opiera treningi z konta, a testuje go człowiek, który za nią stoi. Trzymaj się tej formuły przy każdej afiliacji.
- **Metadane AI** (C2PA) zostaw w plikach. Od 2.12.2026 w UE wymagane jest oznaczanie maszynowe.

Po 2-3 tygodniach daj mi eksport wyników z Instagrama i TikTok Studio. Puszczę go przez `stats`, a z wyników ustawimy godziny publikacji i udziały filarów na kolejny miesiąc.
