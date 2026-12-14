# Nela z Gdańska: karta persony i plan na pierwszy tydzień

Przygotowałam dwa pliki:
- **Karta persony:** `karta-nela.md` (dokument do zachowania, z niego wychodzą wszystkie teksty i prompty)
- **Kalendarz na pierwszy tydzień:** `kalendarz-nela-2026-12-28_2027-01-03.csv` (16 wierszy, gotowy do arkusza i pipeline'u n8n + ComfyUI/Higgsfield, wszystkie wiersze mają status `pending`)

Narzędzie kontrolne przeszło bez błędów i bez ostrzeżeń: limity znaków i hashtagów, oznaczenia AI i reklamy, trigger i stałe cechy w każdym prompcie, zgodność promptów z sesjami oraz dni tygodnia w hookach. Nie ma też dat z przeszłości.

## Karta w skrócie
- **Nela, 27 lat, Gdańsk (Wrzeszcz, Brzeźno).** Jawnie wirtualna postać AI. Linia do bio: *"Wirtualna Nela z Gdańska 🌊 trening w domu i proste zdrowe gotowanie | postać i zdjęcia generowane przez AI"*
- **Obietnica:** krótkie treningi, które da się zrobić po pracy, i przepisy na 20 minut z produktów z osiedlowego warzywniaka. Bez spiny i bez liczenia czegokolwiek.
- **Głos:** krótkie zdania, mówi na "ty", maks. 2 emoji (🌊 💪 🥣 🍋 ✨), autoironia i żarty z gdańskiego wiatru. Nie używa słów "musisz", "bez wymówek", "spalanie", "detoks" ani "płaski brzuch".
- **Wygląd (stałe słowa do promptów):** `long dark blonde hair; hazel eyes; light freckles across the nose; athletic build`. Paleta: szałwia, krem, terakota, granat.
- **3 stałe miejsca i stroje:** osiedlowa siłownia z kettlebellami (strój sportowy w kolorze szałwii), jasna kuchnia w kamienicy na Wrzeszczu (lniana koszula i terakotowy fartuch), plaża na Brzeźnie z molo (granatowa kurtka do biegania i szara czapka).
- **Tematy zakazane:** odchudzanie, liczenie kalorii, waga ciała, suplementy, leczenie, polityka. Przy bólu, kontuzji czy ciąży Nela odsyła do lekarza albo fizjoterapeuty. Ten zakaz jest ważny, bo persony AI z poradami zdrowotnymi łatwo tracą zasięgi i monetyzację.
- **Afiliacja sprzętu:** maks. 1 na 6 postów. Oznaczenie `[reklama] link afiliacyjny: [sklep]` na początku opisu i przełącznik płatnego partnerstwa. Nela nigdy nie pisze, że czegoś używa, coś testowała albo kupiła, bo jest AI. Mówi tylko o tym, na co patrzeć przy wyborze.

## Założenia (przyjęłam je sama, zmień, jeśli coś nie pasuje)
- **Start: poniedziałek 28.12.2026, tydzień do 3.01.2027.** Daje to 2 tygodnie na wytrenowanie LoRA i wygenerowanie sesji z zapasem. Start wypada też tuż przed Nowym Rokiem, kiedy zainteresowanie treningiem jest najwyższe w roku.
- **Rytm:** Instagram 5 postów w feedzie (2 karuzele, 2 reelsy, 1 zdjęcie) + stories codziennie, TikTok 4 filmy (2 z nich to przeróbki reelsów z IG z nowym hookiem).
- **Filary:** trening 30%, zdrowe gotowanie 30%, codzienność w Gdańsku 15%, kulisy AI 15%, afiliacja sprzętu 10%.
- **Cel na tydzień 1:** opublikować wszystkie 16 pozycji na czas i zdobyć 150 obserwujących łącznie na IG i TikToku. Na karuzelach celujemy w co najmniej 10 zapisań na 1000 kont zasięgu. To punkt odniesienia na kolejne tygodnie.
- **Lejek:** link w bio prowadzi do strony z linkami (np. Linktree) z dwiema sekcjami: "Sprzęt do treningu w domu (linki afiliacyjne)" i "Przepisy z postów".
- **Trigger LoRA `nla_gdn`:** to propozycja słowa, którego użyjesz przy trenowaniu LoRA. Jeśli wybierzesz inne, podmień je w karcie i w kolumnie `prompt_obrazu`.

## Plan tygodnia
| Dzień | IG feed | TikTok | Stories |
|---|---|---|---|
| pon 28.12 | **Karuzela, trening:** "Poniedziałek po świętach: 4 ćwiczenia, 1 kettlebell" | **Kulisy AI:** "Tak powstaje moje zdjęcie z siłowni, krok po kroku" | przedstawienie się + quiz |
| wt 29.12 | brak | brak | ankieta: o której ćwiczysz |
| śr 30.12 | **Reel, gotowanie:** "Wiatr znad Zatoki? Zupa z soczewicy w 20 minut" | ten sam klip: "Najprostsza zupa na zimę: 1 garnek, 20 minut" | słoiki z zupą + pytanie |
| czw 31.12 (Sylwester) | **Zdjęcie:** "Sylwester bez spiny: deska z warzywniaka" | brak | plan dnia + ankieta |
| pt 1.01 (Nowy Rok) | **Karuzela, afiliacja:** "Pierwszy kettlebell do domu: 4 rzeczy przed zakupem" | "POV: AI na noworocznym spacerze w Brzeźnie" | jedno małe postanowienie (pytanie) |
| sob 2.01 | brak | brak | kulisy: wersja A czy B |
| nd 3.01 | **Reel, trening:** "Trening na plaży w styczniu: 3 ćwiczenia, 10 minut" | ten sam klip: "Plaża w styczniu to najlepsza siłownia w Gdańsku" | poranek na Brzeźnie + suwak |

Do każdego wiersza w CSV wpisałam gotowy opis, hashtagi (na IG maks. 5), CTA, prompt Flux i prompt wideo. W kolumnie `uwagi` są teksty slajdów i scenariusze reelsów z rozpisaniem na sekundy.

**Rozkład filarów (bez stories):** trening 3, zdrowe gotowanie 3, kulisy AI 1, codzienność Gdańsk 1, afiliacja 1. Kulisy AI pojawiają się też w stories z 28.12 i 2.01.

**3 najmocniejsze hooki:**
1. "Poniedziałek po świętach: 4 ćwiczenia, 1 kettlebell": konkret w dniu, w którym wszyscy wracają do formy. Karuzelę ludzie zapisują.
2. "Tak powstaje moje zdjęcie z siłowni, krok po kroku": jawność AI to atut i dobry pierwszy kontakt z odbiorcą.
3. "Trening na plaży w styczniu: 3 ćwiczenia, 10 minut": Gdańsk, morze i zima. Tego nie podrobi konto z dowolnego innego miasta.

**Okazje w tym tygodniu:** Sylwester (31.12) i Nowy Rok (1.01). Żaden dzień nie jest delikatny. Afiliacja w Nowy Rok jest celowa, bo wtedy ludzie szukają sprzętu.

## Co wygenerować najpierw
Pracuj sesjami: jedna sesja to jedno miejsce, jeden strój, jedno światło i stały seed (warianty to seed+1, seed+2).
1. **S01, siłownia** (seed 122801, `soft morning window light`): 2 stories, karuzela treningowa (6 slajdów), kadr do TikToka o kulisach oraz karuzela afiliacyjna (5 slajdów). Te materiały muszą być gotowe najwcześniej, bo pokrywają 28-29.12 i 1.01.
2. **S02, kuchnia** (seed 122802, `warm late-afternoon lamp light`): reel z zupą, zdjęcie z deską na Sylwestra i 3 stories.
3. S03, plaża (seed 122803) może powstać jako ostatnia, do 30.12.

Ustawienia: Flux dev, guidance 3-3.5, 20-30 kroków, LoRA 0.8-1.0. Na koniec PuLID albo IP-Adapter FaceID z referencją Neli i FaceDetailer. Sprawdź dłonie na kettlebellu, bo AI psuje je najczęściej. Proporcje: feed 4:5 (896×1120), reels i stories 9:16 (768×1344). Generuj 3-5 dni przed publikacją.

## Do zrobienia przed startem
- **Instagram:** Edytuj profil, włącz "AI-generated profile" i wpisz linię do bio z karty. Przy karuzeli z 1.01 włącz "Płatne partnerstwo".
- **TikTok:** przy **każdym** filmie włącz "AI-generated content", a przy karuzeli sprzętowej, jeśli pójdzie też na TikToka, także "Branded content".
- **Afiliacja:** w kolumnie `reklama` i w opisie z 1.01 podmień `[nazwa sklepu]` na konkretny sklep z programu partnerskiego. UOKiK wymaga, żeby marka była nazwana. Sprzęt na slajdach najlepiej wziąć ze zdjęć sklepu. Jeśli generujesz go na Neli, to tylko z referencją zdjęcia produktu, a w opisie zostaje dopisek "wizualizacja AI" (już jest w tekście).
- **Metadane:** nie usuwaj metadanych C2PA i AI z plików przy eksporcie. W UE od 2.12.2026 jest to wymóg.
- **Komentarze:** odpowiadaj w pierwszej godzinie po publikacji. Na pytanie "czy jesteś prawdziwa?" gotowa odpowiedź jest w karcie. Odpowiedzi zawsze przegląda człowiek.

Higgsfield jest podłączony w tej sesji, więc mogę od razu wygenerować postać i sesję S01. To kosztuje kredyty, więc zanim cokolwiek uruchomię, pokażę liczbę generacji i koszt. Po 2-4 tygodniach wrzuć eksport wyników z IG i TikToka: ustawię wtedy godziny i proporcje filarów według danych.
