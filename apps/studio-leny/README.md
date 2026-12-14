# Studio Leny

Aplikacja w jednym pliku HTML: kalendarz treści Leny (15-28.12.2026), karta każdej publikacji z kopiowaniem opisu i promptów, statusy (zapisywane w przeglądarce), eksport CSV do schowka, wyniki z listopada i zasady persony.

Przebudowa po nowym kalendarzu albo nowych wynikach:

```bash
cd apps/studio-leny
python3 build.py ../../skills/tresci-ai-influencera-workspace/kalendarze/lena-2026-12-15_28.csv stats-listopad.json index.html
```

`stats-listopad.json` to wynik `infl_tool.py stats ... --json`.
