"""Regresje zleceń: ponawianie zamknięcia, faktyczne wypełnienie zakupu, PnL po prowizji."""
import json

import ccxt
import pytest

from strategy import Signal, StrategyResult
from test_saldo_pozycji import PAIR, FakeCcxt, entry, journal, make_bot  # noqa: F401

NOW = 1_700_000_000_000


class Client(FakeCcxt):
    """FakeCcxt ze świecami; `fail` to kolejka błędów, `executes` mówi, czy mimo błędu zlecenie przeszło."""

    def __init__(self, balance, price=100.0):
        super().__init__(balance, price)
        self.fail, self.executes, self.candle = [], False, 0

    def fetch_ohlcv(self, pair, timeframe, limit):
        return [[NOW + (self.candle + i) * 3_600_000, 100, 100, 100, 100, 1] for i in range(3)]

    def create_market_order(self, pair, side, amount):
        if self.fail:
            err = self.fail.pop(0)
            self.orders.append((side, amount))
            if self.executes:
                self.balance["BTC"] = entry(self.balance["BTC"]["free"] - amount)
            raise err
        return super().create_market_order(pair, side, amount)


class Strategy:
    def __init__(self, *signals):
        self.signals, self.calls = list(signals), 0

    def analyze(self, df):
        self.calls += 1
        return StrategyResult(self.signals.pop(0) if self.signals else Signal.HOLD, "x")


def sell_bot(tmp_path, client):
    """LIVE z pozycją 1 BTC @ 100; cena 100 nie rusza stopa ani targetu, strategia mówi SELL raz."""
    bot = make_bot(tmp_path, False, client)
    bot.risk.open_position(PAIR, "long", 100.0, 1.0)
    bot._save_state()
    bot.strategy = Strategy(Signal.SELL)
    return bot


def sold(journal):
    return [(t["amount"], t["reason"]) for t in journal.get_state()["trades"]]


# ------------------------------------------------- 1: ponawianie zamknięcia z sygnału
@pytest.mark.parametrize("error", [ccxt.ExchangeError("odrzucone"), ccxt.RequestTimeout("timeout")])
def test_failed_signal_close_is_retried_until_done(tmp_path, journal, error):
    client = Client({"BTC": entry(1.0)})
    client.fail = [error, error]
    bot = sell_bot(tmp_path, client)
    for _ in range(5):
        bot.tick()
    assert client.orders == [("sell", 1.0)] * 3               # dwie nieudane, jedna udana, potem cisza
    assert sold(journal) == [(1.0, "strategy_signal")]
    assert PAIR not in bot.risk.positions
    assert bot.strategy.calls == 1                            # świeca oceniona raz


def test_balance_error_on_signal_close_is_retried(tmp_path, journal):
    client = Client({"BTC": entry(1.0)})
    client.balance_error = ccxt.NetworkError("timeout")
    bot = sell_bot(tmp_path, client)
    bot.tick()
    client.balance_error = None
    bot.tick()
    assert sold(journal) == [(1.0, "strategy_signal")] and bot.strategy.calls == 1


def test_close_intent_survives_restart(tmp_path, journal):
    client = Client({"BTC": entry(1.0)})
    client.fail = [ccxt.ExchangeError("odrzucone")]
    sell_bot(tmp_path, client).tick()
    bot = make_bot(tmp_path, False, client)
    bot.strategy = Strategy()                                 # po restarcie strategia już nie mówi SELL
    bot.tick()
    assert sold(journal) == [(1.0, "strategy_signal")]
    assert json.load(open(bot.state_path)) == {}


@pytest.mark.parametrize("free", [1.0, 5.0])                  # 5.0: na koncie są też inne monety
@pytest.mark.parametrize("restart", [False, True])
def test_timeout_of_executed_sale_does_not_sell_twice(tmp_path, journal, free, restart):
    client = Client({"BTC": entry(free)})
    client.fail, client.executes = [ccxt.RequestTimeout("timeout")], True
    bot = sell_bot(tmp_path, client)
    bot.tick()
    if restart:
        bot = make_bot(tmp_path, False, client)
        bot.strategy = Strategy()
    for _ in range(3):
        bot.tick()
    assert client.orders == [("sell", 1.0)]
    assert client.balance["BTC"]["free"] == free - 1.0
    assert sold(journal) == [(1.0, "strategy_signal")]
    assert PAIR not in bot.risk.positions


def test_coins_locked_after_timeout_are_not_booked_as_sold(tmp_path, journal):
    client = Client({"BTC": entry(1.0)})
    client.fail = [ccxt.RequestTimeout("timeout")]
    bot = sell_bot(tmp_path, client)
    bot.tick()
    client.balance["BTC"] = entry(0.0, used=1.0)
    bot.tick()
    assert sold(journal) == [] and bot.risk.positions[PAIR].amount == 1.0
    assert journal.get_state()["signals"][-1]["signal"] == "NO_BALANCE"


def test_partial_signal_close_sells_rest_next_tick(tmp_path, journal):
    client = Client({"BTC": entry(1.0)})
    client.response = {"filled": 0.6}
    bot = sell_bot(tmp_path, client)
    bot.tick()
    assert bot.risk.positions[PAIR].amount == pytest.approx(0.4)
    client.response = {}
    bot.tick()
    assert [a for a, _ in sold(journal)] == pytest.approx([0.6, 0.4])
    assert PAIR not in bot.risk.positions


def test_signal_close_without_coins_reports_once_then_sells(tmp_path, journal):
    client = Client({"BTC": entry(0.0, used=1.0)})
    bot = sell_bot(tmp_path, client)
    for _ in range(4):
        bot.tick()
    assert client.orders == []
    assert [s["signal"] for s in journal.get_state()["signals"]] == ["SELL", "NO_BALANCE"]
    client.balance["BTC"] = entry(1.0)
    bot.tick()
    assert sold(journal) == [(1.0, "strategy_signal")]
