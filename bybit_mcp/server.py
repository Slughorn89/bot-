"""Serwer MCP z danymi Bybit (tylko odczyt). Uruchom: python -m bybit_mcp

Każda odpowiedź ma pole "zrodlo" z czasem pobrania, żeby raporty mogły podać znacznik czasu i źródło.
"""
from __future__ import annotations

from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from .client import BybitClient, BybitError

mcp = FastMCP("bybit-readonly")
_client = BybitClient()


def _src(endpoint: str) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    return f"Bybit V5 {endpoint}, pobrane {now}"


def _wrap(endpoint: str, fn, *args, **kw) -> dict:
    try:
        return {"ok": True, "zrodlo": _src(endpoint), "dane": fn(*args, **kw)}
    except BybitError as e:
        return {"ok": False, "zrodlo": _src(endpoint), "blad": str(e)}


@mcp.tool()
def bybit_snapshot(symbols: list[str], category: str = "linear") -> dict:
    """Cena, zmiana 24h, funding, open interest dla listy symboli (np. ["BTCUSDT","ETHUSDT"]) jednym zapytaniem."""
    return _wrap("/v5/market/tickers", _client.snapshot, symbols, category)


@mcp.tool()
def bybit_ticker(symbol: str, category: str = "linear") -> dict:
    """Ticker jednego symbolu: last, mark, index, funding_rate, next_funding_t, open_interest. category: linear|spot|inverse."""
    return _wrap("/v5/market/tickers", _client.tickers, category, symbol)


@mcp.tool()
def bybit_klines(symbol: str, interval: str = "4h", limit: int = 200, category: str = "linear",
                 start_ms: int | None = None, end_ms: int | None = None) -> dict:
    """Świece OHLCV w kolumnach t,o,h,l,c,v (t w sekundach UTC, rosnąco). interval: 1m..1h,4h,1d,1w. limit do 1000."""
    return _wrap("/v5/market/kline", _client.klines, symbol, interval, limit, category, start_ms, end_ms)


@mcp.tool()
def bybit_funding_history(symbol: str, limit: int = 50, category: str = "linear") -> dict:
    """Historia stóp fundingu (co 8h na większości par). 0.0001 = 0,01%."""
    return _wrap("/v5/market/funding/history", _client.funding_history, symbol, limit, category)


@mcp.tool()
def bybit_open_interest(symbol: str, period: str = "4h", limit: int = 50, category: str = "linear") -> dict:
    """Historia open interest. period: 5m,15m,30m,1h,4h,1d."""
    return _wrap("/v5/market/open-interest", _client.open_interest, symbol, period, limit, category)


@mcp.tool()
def bybit_long_short_ratio(symbol: str, period: str = "4h", limit: int = 50, category: str = "linear") -> dict:
    """Odsetek kont long vs short na Bybit (buy_ratio, sell_ratio)."""
    return _wrap("/v5/market/account-ratio", _client.long_short_ratio, symbol, period, limit, category)


@mcp.tool()
def bybit_orderbook_summary(symbol: str, depth: int = 50, category: str = "linear") -> dict:
    """Spread w punktach bazowych i nierównowaga wartości bid/ask w top N poziomach księgi."""
    return _wrap("/v5/market/orderbook", _client.orderbook_summary, symbol, depth, category)


def main() -> None:
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
