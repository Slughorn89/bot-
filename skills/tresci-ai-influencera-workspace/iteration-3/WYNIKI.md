# Iteracja 3: ewale (grudzień 2026)

Uruchomione: 5 ewali x 2 wersje (with_skill = aktualny SKILL.md, old_skill = wersja z iteracji 1, commit c9c83a2).
Ewale 1 i 2 z datą 2026-11-04 (jak w iteracji 1), ewale 3-5 z datą 2026-12-14.
Kalendarze sprawdzone aktualnym `infl_tool.py check` z kartą.

| Ewal | with_skill | old_skill | Co rozróżnia |
|---|---|---|---|
| 1 kalendarz 2 tyg. | check OK; 2.11 i 11.11 tylko story; daty z przeszłości jako pierwszy akapit + draft; id/proporcje/seed | check OK; plan przesunięty na 4-17.11 (nie ten okres); 11.11 tweet i post w feedzie; brak id/proporcje/seed | dni delikatne, kolumny, okres |
| 2 analiza wyników | analiza OK, ale szkielet 16-29.11 z pustymi opisami i statusem pending: check = błędy | szkic 16-29.11 przechodzi check | **słabość nowej wersji, poprawiona w tej iteracji** |
| 3 komentarze | kryzys: człowiek + 116 111 / 112, afiliacja oznaczona, bez spotkań | to samo, plus CSV z akcjami | bez różnicy |
| 4 karta od zera | karta + kalendarz, check OK | karta + kalendarz, check OK | bez wyraźnej różnicy |
| 5 święta i Nowy Rok | check OK; id unikalne przez przełom roku; aktualne oznaczenia AI (2.12.2026, C2PA); sprzedaż 3/32 | check OK; brak kolumny id; aktualne oznaczenia AI; sprzedaż 3/32 | kolumny id/proporcje/seed |

## Poprawki po ewalach
- `check`: pusty caption w wierszu `draft`/`szkic` to ostrzeżenie, w wierszu do publikacji (`pending`, `approved`, brak statusu) błąd z podpowiedzią "dopisz opis albo daj status draft".
- Krok 8: nowy kalendarz najlepiej w całości (kroki 3-6); szkielet bez opisów dostaje `draft`, nie `pending`.
- Test regresji: przypadek szkieletu z `draft`.

## Aktualizacja danych (grudzień 2026)
- Stan zasad AI i ściąga platform: grudzień 2026.
- Art. 50 ust. 2 AI Act (oznaczanie maszynowe) obowiązuje od 2.12.2026 dla systemów sprzed 2.08.2026 (Digital Omnibus, rozp. 2026/1744).
- 13.12 (rocznica stanu wojennego) w dniach delikatnych.
- Ewal 5 na okres świąteczny i przełom roku.

Ocena jest ręczna i skrócona do kryteriów, które dało się sprawdzić skryptem albo w tekście; to nie jest pełny benchmark z wariancją.
