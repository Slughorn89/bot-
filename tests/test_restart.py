"""Regresje: restart w tej samej świecy oraz trwałość i rozdział dzienników."""
import json

import pytest

from strategy import Signal
from test_saldo_pozycji import PAIR, FakeCcxt, entry, journal, make_bot  # noqa: F401
from test_zlecenia import BuyClient, Client, Strategy, TimeoutClient, no_pause, sold  # noqa: F401


class Killed(BaseException):
    """Ubicie procesu: nie łapie go żadne `except Exception`."""


def paper_bot(tmp_path, client, *signals):
    bot = make_bot(tmp_path, True, client)
    bot.strategy = Strategy(*signals)
    return bot


# ------------------------------------------------- 1: świeca oceniana raz, także po restarcie
def test_restart_after_stop_does_not_buy_on_the_same_candle(tmp_path, journal):
    client = Client({})
    bot = paper_bot(tmp_path, client, Signal.BUY)
    bot.tick()
    client.price = 90.0
    bot.tick()
    assert sold(journal)[0][1] == "stop_loss"

    bot = paper_bot(tmp_path, client, Signal.BUY, Signal.BUY)
    bot.tick()
    assert bot.risk.positions == {} and bot.strategy.calls == 0
    client.candle += 1
    bot.tick()                                                # nowa świeca: strategia działa normalnie
    assert PAIR in bot.risk.positions and bot.strategy.calls == 1


@pytest.mark.parametrize("attr, value", [("TIMEFRAME", "4h"), ("STRATEGY", "RSI"), ("TRADING_PAIR", "ETH/USDT")])
def test_candle_mark_belongs_to_pair_timeframe_and_strategy(tmp_path, journal, monkeypatch, attr, value):
    client = Client({})
    paper_bot(tmp_path, client, Signal.HOLD).tick()
    bot = paper_bot(tmp_path, client, Signal.HOLD)
    setattr(bot.cfg, attr, value)
    if attr == "TRADING_PAIR":
        bot.pair = value
    bot.tick()
    assert bot.strategy.calls == 1


def test_kill_during_buy_loses_it_instead_of_repeating(tmp_path, journal):
    client = Client({})
    bot = paper_bot(tmp_path, client, Signal.BUY)

    def die(*a):
        raise Killed
    bot._open_long = die
    with pytest.raises(Killed):
        bot.tick()
    bot = paper_bot(tmp_path, client, Signal.BUY)
    bot.tick()
    assert bot.strategy.calls == 0 and bot.exchange.paper == {"USDT": 1000.0}


@pytest.mark.parametrize("where", ["analyze", "add_signal", "_close_trade"])
def test_kill_around_sell_never_loses_it(tmp_path, journal, monkeypatch, where):
    client = Client({"BTC": entry(1.0)})
    bot = make_bot(tmp_path, False, client)
    bot.risk.open_position(PAIR, "long", 100.0, 1.0)
    bot._save_state()
    bot.strategy = Strategy(Signal.SELL)

    def die(*a, **k):
        raise Killed
    with monkeypatch.context() as m:
        m.setattr({"analyze": bot.strategy, "add_signal": journal, "_close_trade": bot}[where], where, die)
        with pytest.raises(Killed):
            bot.tick()
    bot = make_bot(tmp_path, False, client)
    bot.strategy = Strategy(Signal.SELL)
    bot.tick()
    assert client.orders == [("sell", 1.0)] and sold(journal) == [(1.0, "strategy_signal")]


def test_sell_during_unconfirmed_buy_closes_it_when_found(tmp_path, journal):
    client = TimeoutClient()
    bot = make_bot(tmp_path, False, client)
    bot.strategy = Strategy(Signal.BUY, Signal.SELL)
    bot.tick()
    client.candle += 1
    bot.tick()
    bot = make_bot(tmp_path, False, client)
    bot.strategy = Strategy()
    client.balance["BTC"] = entry(0.9)
    bot.tick()
    assert sold(journal) == [(pytest.approx(0.9), "strategy_signal")]


def test_no_buy_when_state_cannot_be_saved(tmp_path, journal):
    client = BuyClient({"filled": 1.0}, bought=1.0)
    bot = make_bot(tmp_path, False, client)
    bot.strategy = Strategy(Signal.BUY)
    bot.state_path = str(tmp_path / "nie-ma" / "state.json")
    bot.tick()
    assert client.orders == []


def test_state_file_without_candle_still_loads(tmp_path, journal):
    (tmp_path / "state.paper.json").write_text(json.dumps({"_paper": {"USDT": 500.0}}))
    bot = paper_bot(tmp_path, Client({}), Signal.HOLD)
    bot.tick()
    assert bot.strategy.calls == 1 and bot.exchange.paper == {"USDT": 500.0}
