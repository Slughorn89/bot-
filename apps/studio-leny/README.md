# Studio Leny

Aplikacja w jednym pliku HTML: kalendarz treści Leny (obecnie 4-17.01.2027, daty w nagłówku liczą się z CSV), karta każdej publikacji z kopiowaniem opisu i promptów, statusy (zapisywane w przeglądarce), eksport CSV do schowka, wyniki z listopada i zasady persony.

Przebudowa po nowym kalendarzu albo nowych wynikach:

```bash
cd apps/studio-leny
python3 build.py ../../skills/tresci-ai-influencera-workspace/kalendarze/lena-2027-01-04_17.csv stats-listopad.json index.html
```

`stats-listopad.json` to wynik `infl_tool.py stats ... --json`.

Poprzedni kalendarz: `kalendarze/lena-2026-12-15_28.csv`. Żeby go zobaczyć, podaj go w tym samym poleceniu. Wiersze `draft` to szkice (np. miejsca na współpracę), nie do publikacji.
