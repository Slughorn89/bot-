"""Klient publicznego API Bybit V5: TYLKO ODCZYT danych rynkowych.

Celowo nie ma tu kluczy API, podpisów ani żadnego endpointu składającego zlecenia.
Same publiczne dane: ceny, świece, funding, open interest, long/short ratio, księga zleceń.
Bez zależności zewnętrznych (urllib), żeby dało się to uruchomić na każdym laptopie.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

BASE_URL = os.environ.get("BYBIT_BASE_URL", "https://api.bybit.com")

# Mapowanie interwałów w stylu "4h" na format Bybit.
INTERVALS = {"1m": "1", "3m": "3", "5m": "5", "15m": "15", "30m": "30", "1h": "60",
             "2h": "120", "4h": "240", "6h": "360", "12h": "720", "1d": "D", "1w": "W", "1M": "M"}
# Okresy dla open interest i long/short ratio.
PERIODS = {"5m": "5min", "15m": "15min", "30m": "30min", "1h": "1h", "4h": "4h", "1d": "1d"}
CATEGORIES = ("linear", "spot", "inverse")


class BybitError(RuntimeError):
    pass


def _http_get(url: str, timeout: float = 10.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "bybit-readonly-mcp/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        raise BybitError(f"HTTP {e.code}: {e.read()[:200]!r}") from e
    except urllib.error.URLError as e:
        raise BybitError(f"Brak połączenia z {url.split('?')[0]}: {e.reason}") from e
    try:
        return json.loads(body)
    except json.JSONDecodeError as e:
        # Bybit/CloudFront przy blokadzie regionu zwraca tekst zamiast JSON
        raise BybitError(f"Odpowiedź nie jest JSON (blokada regionu?): {body[:150]}") from e


class BybitClient:
    def __init__(self, base_url: str = BASE_URL, fetch: Callable[[str], dict] | None = None,
                 retries: int = 2):
        self.base_url = base_url.rstrip("/")
        self._fetch = fetch or _http_get
        self.retries = retries

    def _get(self, path: str, **params) -> dict:
        params = {k: v for k, v in params.items() if v is not None}
        url = f"{self.base_url}{path}?{urllib.parse.urlencode(params)}"
        last = None
        for attempt in range(self.retries + 1):
            try:
                data = self._fetch(url)
                break
            except BybitError as e:
                last = e
                if attempt < self.retries:
                    time.sleep(0.5 * 2 ** attempt)
        else:
            raise last
        if data.get("retCode") != 0:
            raise BybitError(f"Bybit retCode={data.get('retCode')}: {data.get('retMsg')}")
        return data["result"]

    # ---------- endpointy ----------
    def server_time(self) -> int:
        return int(self._get("/v5/market/time")["timeSecond"])

    def tickers(self, category: str = "linear", symbol: str | None = None) -> list[dict]:
        _check_cat(category)
        rows = self._get("/v5/market/tickers", category=category, symbol=symbol)["list"]
        return [_ticker(r, category) for r in rows]

    def klines(self, symbol: str, interval: str = "4h", limit: int = 200,
               category: str = "linear", start_ms: int | None = None,
               end_ms: int | None = None) -> dict:
        _check_cat(category)
        iv = INTERVALS.get(interval, interval)
        if iv not in INTERVALS.values():
            raise BybitError(f"Nieznany interwał {interval}. Dozwolone: {', '.join(INTERVALS)}")
        rows = self._get("/v5/market/kline", category=category, symbol=symbol, interval=iv,
                         limit=_clamp(limit, 1, 1000), start=start_ms, end=end_ms)["list"]
        rows = sorted(rows, key=lambda r: int(r[0]))  # Bybit zwraca od najnowszej
        return {
            "symbol": symbol, "interval": interval, "category": category,
            "t": [int(r[0]) // 1000 for r in rows],
            "o": [float(r[1]) for r in rows], "h": [float(r[2]) for r in rows],
            "l": [float(r[3]) for r in rows], "c": [float(r[4]) for r in rows],
            "v": [float(r[5]) for r in rows],
            "uwaga": "ostatnia świeca może być jeszcze w trakcie",
        }

    def funding_history(self, symbol: str, limit: int = 50, category: str = "linear") -> list[dict]:
        if category == "spot":
            raise BybitError("Funding istnieje tylko dla kontraktów (linear/inverse)")
        rows = self._get("/v5/market/funding/history", category=category, symbol=symbol,
                         limit=_clamp(limit, 1, 200))["list"]
        out = [{"t": int(r["fundingRateTimestamp"]) // 1000, "funding_rate": float(r["fundingRate"])}
               for r in rows]
        return sorted(out, key=lambda r: r["t"])

    def open_interest(self, symbol: str, period: str = "4h", limit: int = 50,
                      category: str = "linear") -> list[dict]:
        p = PERIODS.get(period, period)
        rows = self._get("/v5/market/open-interest", category=category, symbol=symbol,
                         intervalTime=p, limit=_clamp(limit, 1, 200))["list"]
        out = [{"t": int(r["timestamp"]) // 1000, "open_interest": float(r["openInterest"])}
               for r in rows]
        return sorted(out, key=lambda r: r["t"])

    def long_short_ratio(self, symbol: str, period: str = "4h", limit: int = 50,
                         category: str = "linear") -> list[dict]:
        p = PERIODS.get(period, period)
        rows = self._get("/v5/market/account-ratio", category=category, symbol=symbol,
                         period=p, limit=_clamp(limit, 1, 500))["list"]
        out = [{"t": int(r["timestamp"]) // 1000, "buy_ratio": float(r["buyRatio"]),
                "sell_ratio": float(r["sellRatio"])} for r in rows]
        return sorted(out, key=lambda r: r["t"])

    def orderbook_summary(self, symbol: str, depth: int = 50, category: str = "linear") -> dict:
        _check_cat(category)
        r = self._get("/v5/market/orderbook", category=category, symbol=symbol,
                      limit=_clamp(depth, 1, 200))
        bids = [(float(p), float(q)) for p, q in r["b"]]
        asks = [(float(p), float(q)) for p, q in r["a"]]
        if not bids or not asks:
            raise BybitError(f"Pusta księga dla {symbol}")
        bid, ask = bids[0][0], asks[0][0]
        mid = (bid + ask) / 2
        bid_val = sum(p * q for p, q in bids)
        ask_val = sum(p * q for p, q in asks)
        return {"symbol": symbol, "t": int(r["ts"]) // 1000, "best_bid": bid, "best_ask": ask,
                "spread_bps": round((ask - bid) / mid * 1e4, 3),
                "bid_value": round(bid_val, 2), "ask_value": round(ask_val, 2),
                "imbalance": round((bid_val - ask_val) / (bid_val + ask_val), 4), "depth": depth}

    def snapshot(self, symbols: list[str], category: str = "linear") -> dict:
        """Jedno wywołanie tickers dla całej kategorii, przefiltrowane do listy symboli."""
        wanted = {s.upper() for s in symbols}
        rows = {r["symbol"]: r for r in self.tickers(category)}
        return {"category": category, "t": int(time.time()),
                "dane": {s: rows[s] for s in sorted(wanted) if s in rows},
                "brak": sorted(wanted - rows.keys())}


def _ticker(r: dict, category: str) -> dict:
    f = lambda k: float(r[k]) if r.get(k) not in (None, "") else None  # noqa: E731
    out = {"symbol": r["symbol"], "last": f("lastPrice"), "change_24h_pct":
           None if f("price24hPcnt") is None else round(f("price24hPcnt") * 100, 3),
           "high_24h": f("highPrice24h"), "low_24h": f("lowPrice24h"),
           "turnover_24h": f("turnover24h")}
    if category != "spot":
        out.update({"mark": f("markPrice"), "index": f("indexPrice"),
                    "funding_rate": f("fundingRate"), "open_interest": f("openInterest"),
                    "open_interest_value": f("openInterestValue"),
                    "next_funding_t": int(r["nextFundingTime"]) // 1000 if r.get("nextFundingTime") else None})
    return out


def _check_cat(category: str) -> None:
    if category not in CATEGORIES:
        raise BybitError(f"Kategoria {category!r} nieobsługiwana. Dozwolone: {CATEGORIES}")


def _clamp(x: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, int(x)))
