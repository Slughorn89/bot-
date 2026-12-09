"""Historical OHLCV download with pagination and a CSV cache."""
import os
import time

import ccxt
import numpy as np
import pandas as pd

from backtest import TF_SECONDS


def _plan_fetch_start(start_ms: int, cached_first_ms: int, cached_last_ms: int, step_ms: int) -> int:
    """Od kiedy pobierać. Jeśli cache nie sięga początku zakresu, pobierz cały zakres
    (wcześniej cache blokował dociągnięcie starszej historii przy większym --days)."""
    if cached_first_ms > start_ms + step_ms:
        return start_ms
    return max(start_ms, cached_last_ms + step_ms)


def _drop_forming(df: pd.DataFrame, step_ms: int, now_ms: int) -> pd.DataFrame:
    """Usuń ostatnią świecę tylko wtedy, gdy jeszcze się formuje (wcześniej każde wywołanie
    obcinało jedną już zamkniętą świecę z cache)."""
    if len(df) and int(df.index[-1].timestamp() * 1000) + step_ms > now_ms:
        return df.iloc[:-1]
    return df


def fetch_history(exchange_id: str, symbol: str, timeframe: str, days: int,
                  cache_dir: str = "data") -> pd.DataFrame:
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"{exchange_id}_{symbol.replace('/', '')}_{timeframe}.csv")
    ex = getattr(ccxt, exchange_id)({"enableRateLimit": True})
    step = TF_SECONDS[timeframe] * 1000
    now = int(time.time() * 1000)
    start = now - days * 86_400_000
    since = start
    frames = []
    if os.path.exists(path):
        cached = pd.read_csv(path, index_col=0, parse_dates=True)
        if len(cached):
            frames.append(cached)
            since = _plan_fetch_start(start, int(cached.index[0].timestamp() * 1000),
                                      int(cached.index[-1].timestamp() * 1000), step)
    rows = []
    while since < now:
        batch = ex.fetch_ohlcv(symbol, timeframe, since=since, limit=1000)
        if not batch:
            break
        rows += batch
        since = batch[-1][0] + step
        if len(batch) < 2:
            break
    if rows:
        new = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
        new["timestamp"] = pd.to_datetime(new["timestamp"], unit="ms")
        frames.append(new.set_index("timestamp"))
    df = pd.concat(frames) if frames else pd.DataFrame()
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = _drop_forming(df, step, now)
    df.to_csv(path)
    return df[df.index >= pd.Timestamp(start, unit="ms")]


def synthetic(days: int, timeframe: str, seed: int = 0, drift: float = 0.00002,
              ar: float = 0.0, vol: float = 0.004) -> pd.DataFrame:
    """Random-walk OHLCV for smoke tests ONLY - proves nothing about profitability.

    drift: średni zwrot na świecę; ar: autokorelacja zwrotów (ar>0 = rynek trendowy z
    prawdziwą przewagą dla strategii trendowych, ar<0 = powrót do średniej). Używane przez
    audyt_bramek.py do pomiaru fałszywych alarmów (ar=0, drift=0) i mocy testu (ar!=0).
    """
    rng = np.random.default_rng(seed)
    n = int(days * 86_400 / TF_SECONDS[timeframe])
    eps = rng.normal(0.0, vol, n)
    if ar:
        ret = np.empty(n)
        prev = 0.0
        for i in range(n):
            prev = ar * prev + eps[i]
            ret[i] = prev
        ret += drift
    else:
        ret = eps + drift
    close = 30_000 * np.exp(np.cumsum(ret))
    open_ = np.concatenate([[close[0]], close[:-1]])
    spread = np.abs(rng.normal(0, 0.003, n))
    idx = pd.date_range("2024-01-01", periods=n, freq=f"{TF_SECONDS[timeframe]}s")
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * (1 + spread),
                         "low": np.minimum(open_, close) * (1 - spread),
                         "close": close, "volume": rng.uniform(1, 10, n)}, index=idx)
