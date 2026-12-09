"""Regresje dla błędów znalezionych w przeglądzie 2026-12-09.

Każdy test odtwarza konkretny błąd, który wcześniej przechodził niezauważony.
"""
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data import _drop_forming, _plan_fetch_start
from risk_manager import RiskManager
from strategy import Signal, StrategyResult


def _bot(tmp_path, exchange):
    from bot import TradingBot
    from config import Config
    from trade_log import trade_log
    trade_log.path = str(tmp_path / "log.json")
    bot = TradingBot.__new__(TradingBot)
    bot.cfg, bot.pair, bot.exchange = Config(), "BTC/USDT", exchange
    bot.cfg.RISK_PER_TRADE, bot.cfg.MAX_ALLOC = 0.02, 0.5
    bot.risk = RiskManager(0.1, 0.02, 0.04, 3)
    bot.state_path = str(tmp_path / "state.json")
    return bot


class LiveLikeExchange:
    """Zachowuje się jak ccxt na żywo: market order zwraca price=None, cena jest w 'average'."""

    def __init__(self, usdt=10_000.0, base=0.0, fee_in_base=0.001):
        self.usdt, self.base, self.fee = usdt, base, fee_in_base
        self.sold = []

    def get_free_balance(self, cur="USDT"):
        return self.usdt if cur == "USDT" else self.base

    def amount_to_precision(self, pair, amount):
        return float(f"{int(amount * 10_000) / 10_000:.4f}")

    def place_market_order(self, pair, side, amount):
        px = 100.0
        if side == "buy":
            self.usdt -= amount * px
            self.base += amount * (1 - self.fee)          # Binance pobiera prowizję w BTC
        else:
            if amount > self.base + 1e-12:
                return None                               # giełda odrzuca: za mało BTC
            self.base -= amount
            self.usdt += amount * px
            self.sold.append(amount)
        return {"id": "1", "price": None, "average": px, "amount": amount,
                "filled": amount, "status": "closed"}


# ------------------------------------------------------------ B1: price=None z ccxt
def test_open_long_survives_ccxt_price_none(tmp_path):
    ex = LiveLikeExchange()
    bot = _bot(tmp_path, ex)
    bot._open_long(100.0, StrategyResult(Signal.BUY, "x", stop_distance=2.0, target_distance=4.0))
    pos = bot.risk.positions["BTC/USDT"]
    assert pos.entry_price == 100.0
    assert abs(pos.stop_loss - 98.0) < 1e-9 and abs(pos.take_profit - 104.0) < 1e-9


# ------------------------------------------------------------ B2: prowizja w walucie bazowej
def test_close_sells_what_is_actually_held(tmp_path):
    ex = LiveLikeExchange()
    bot = _bot(tmp_path, ex)
    bot._open_long(100.0, StrategyResult(Signal.BUY, "x", stop_distance=2.0))
    held = ex.base
    bot._close_trade(98.0, "stop_loss")
    assert ex.sold, "sprzedaż została odrzucona, pozycja wisi otwarta"
    assert ex.sold[0] <= held + 1e-12
    assert "BTC/USDT" not in bot.risk.positions


# ------------------------------------------------------------ B3: papierowy kapitał stał w miejscu
def test_dry_run_balance_follows_trades():
    from exchange import ExchangeClient
    ex = ExchangeClient.__new__(ExchangeClient)
    ex.dry_run, ex.client = True, None
    ex._init_paper(1000.0, fee=0.001)
    ex.fetch_ticker = lambda pair: {"last": 100.0}
    o = ex.place_market_order("BTC/USDT", "buy", 5.0)
    assert o["filled"] == 5.0
    assert abs(ex.get_free_balance("USDT") - (1000 - 500 * 1.001)) < 1e-9
    assert abs(ex.get_free_balance("BTC") - 5.0) < 1e-12
    ex.fetch_ticker = lambda pair: {"last": 110.0}
    ex.place_market_order("BTC/USDT", "sell", 5.0)
    assert abs(ex.get_free_balance("USDT") - (1000 - 500.5 + 550 * 0.999)) < 1e-9
    assert ex.get_free_balance("BTC") == 0.0


def test_dry_run_cannot_spend_more_than_it_has():
    from exchange import ExchangeClient
    ex = ExchangeClient.__new__(ExchangeClient)
    ex.dry_run, ex.client = True, None
    ex._init_paper(100.0, fee=0.001)
    ex.fetch_ticker = lambda pair: {"last": 100.0}
    o = ex.place_market_order("BTC/USDT", "buy", 5.0)      # chce 500 USDT, ma 100
    assert o["filled"] < 1.0 and ex.get_free_balance("USDT") >= -1e-9


# ------------------------------------------------------------ B6: pozycja ginęła po restarcie
def test_position_state_survives_restart(tmp_path):
    rm = RiskManager(0.1, 0.02, 0.04, 3)
    rm.open_position("BTC/USDT", "long", 100.0, 1.5, stop_loss=95.0, take_profit=None,
                     custom_exits=True)
    path = tmp_path / "state.json"
    rm.save(str(path))
    rm2 = RiskManager(0.1, 0.02, 0.04, 3)
    rm2.load(str(path))
    p = rm2.positions["BTC/USDT"]
    assert (p.entry_price, p.amount, p.stop_loss, p.take_profit) == (100.0, 1.5, 95.0, None)
    rm2.close_position("BTC/USDT")
    rm2.save(str(path))
    rm3 = RiskManager(0.1, 0.02, 0.04, 3)
    rm3.load(str(path))
    assert rm3.positions == {}


def test_bot_persists_after_open_and_close(tmp_path):
    ex = LiveLikeExchange()
    bot = _bot(tmp_path, ex)
    bot._open_long(100.0, StrategyResult(Signal.BUY, "x", stop_distance=2.0))
    assert "BTC/USDT" in json.load(open(bot.state_path))
    bot._close_trade(99.0, "x")
    assert json.load(open(bot.state_path)) == {}


# ------------------------------------------------------------ B4: optimize padał przy braku zwycięzcy
def test_final_selection_none_safe():
    from optimize import final_params

    class Ev:
        combos = [{"a": 1}]
        def best_on(self, a, b, m): return None, float("-inf")
    assert final_params(Ev(), 1000, 365, 15) is None


# ------------------------------------------------------------ B5: cache danych
def test_drop_forming_only_drops_open_candle():
    idx = pd.date_range("2026-01-01", periods=3, freq="1h")
    df = pd.DataFrame({"close": [1, 2, 3]}, index=idx)
    step = 3600 * 1000
    last_open_ms = int(idx[-1].timestamp() * 1000)
    assert len(_drop_forming(df, step, now_ms=last_open_ms + step // 2)) == 2   # świeca trwa
    assert len(_drop_forming(df, step, now_ms=last_open_ms + step + 1)) == 3    # już zamknięta


def test_cache_backfills_when_longer_history_requested():
    day = 86_400_000
    now = 1000 * day
    cached_first, cached_last = 900 * day, 999 * day
    # prośba o 365 dni, cache ma tylko 100 -> trzeba pobrać od początku zakresu
    assert _plan_fetch_start(now - 365 * day, cached_first, cached_last, 3600_000) == now - 365 * day
    # cache pokrywa zakres -> dociągamy tylko nowe świece
    assert _plan_fetch_start(now - 50 * day, cached_first, cached_last, 3600_000) == cached_last + 3600_000


def test_gates_reject_low_t_stat():
    from optimize import passes
    good = {"return": 0.1, "profit_factor": 1.5, "trades": 40, "max_dd": 0.1,
            "fold_hit_rate": 0.7, "t_stat": 2.1}
    assert passes(good)
    assert not passes({**good, "t_stat": 0.9})
