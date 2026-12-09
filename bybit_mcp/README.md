# Konektor Bybit (MCP), tylko odczyt

Lokalny serwer MCP, który daje Claude publiczne dane rynkowe z Bybit V5:

| Narzędzie | Co zwraca |
|---|---|
| `bybit_snapshot` | cena, zmiana 24h, funding, open interest dla listy symboli jednym zapytaniem |
| `bybit_ticker` | pełny ticker jednego symbolu (last, mark, index, funding, następny funding, OI) |
| `bybit_klines` | świece OHLCV (t,o,h,l,c,v), interwały 1m do 1w, do 1000 świec |
| `bybit_funding_history` | historia stóp fundingu |
| `bybit_open_interest` | historia open interest |
| `bybit_long_short_ratio` | odsetek kont long i short |
| `bybit_orderbook_summary` | spread i nierównowaga księgi zleceń |

**Bezpieczeństwo:** brak kluczy API, brak podpisów, brak endpointów do zleceń i pozycji
(pilnuje tego test `test_no_trading_endpoints_exist`). Konektor nie może niczego kupić ani sprzedać.

## Dlaczego lokalnie, a nie w chmurze
Bybit blokuje zapytania z regionu serwerów chmurowych Claude (CloudFront zwraca 403 „block access
from your country”). Z Polski API działa, więc serwer uruchamiasz na swoim komputerze.
Konsekwencja: zaplanowane zadanie w chmurze nadal korzysta z TradingView, a Bybit jest dostępny
w Claude Desktop i Claude Code na Twoim laptopie.

## Instalacja (Windows)
```powershell
cd C:\sciezka\do\bot-
py -m pip install -r bybit_mcp\requirements.txt
py -m bybit_mcp   # test: serwer czeka na stdin, zamknij Ctrl+C
```

**Claude Code:**
```powershell
claude mcp add bybit --scope user -e PYTHONPATH=C:\sciezka\do\bot- -- py -m bybit_mcp
```

**Claude Desktop:** w `%APPDATA%\Claude\claude_desktop_config.json` dodaj:
```json
{
  "mcpServers": {
    "bybit": {
      "command": "py",
      "args": ["-m", "bybit_mcp"],
      "env": {"PYTHONPATH": "C:\\sciezka\\do\\bot-"}
    }
  }
}
```
Zrestartuj Claude Desktop. W nowej rozmowie zapytaj: „pokaż funding i OI BTCUSDT z Bybit”.

## Test bez sieci
`python -m pytest -q tests/test_bybit_mcp.py` (10 testów na odpowiedziach w formacie API V5).
