"""Regresje: restart w tej samej świecy oraz trwałość i rozdział dzienników."""
import json
import sys

import pytest

from strategy import Signal
from trade_log import TradeLog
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


# ------------------------------------------------- 2: dziennik: zapis atomowy, uszkodzony plik zostaje
@pytest.fixture
def errors(monkeypatch):
    seen = []
    log = getattr(sys.modules["trade_log"], "log", None)
    if log:
        monkeypatch.setattr(log, "error", seen.append)
    return seen


def add(tl, pnl=1.0):
    tl.add_trade("long", 1.0, 2.0, 1.0, pnl, 100.0, "x")


def test_interrupted_write_keeps_previous_journal(tmp_path, monkeypatch):
    path = tmp_path / "log.json"
    tl = TradeLog(str(path))
    add(tl)

    def cut(obj, f, **kw):
        f.write('{"trades": [')
        raise Killed
    with monkeypatch.context() as m:
        m.setattr("trade_log.json.dump", cut)
        with pytest.raises(Killed):
            add(tl, 2.0)
    assert [t["pnl_usdt"] for t in TradeLog(str(path)).get_state()["trades"]] == [1.0]


@pytest.mark.parametrize("bad", [b'{"trades": [{"pnl_us', b"", b"\xff\xfe\x00", b"[1, 2]", b'{"trades": 5}'])
def test_corrupt_journal_is_set_aside_and_reported(tmp_path, errors, bad):
    path = tmp_path / "log.json"
    for _ in range(2):                                        # druga awaria nie kasuje pierwszej kopii
        path.write_bytes(bad)
        add(TradeLog(str(path)))
    copies = list(tmp_path.glob("log.json.uszkodzony-*"))
    assert [c.read_bytes() for c in copies] == [bad, bad]
    assert len(errors) == 2 and "uszkodzony" in errors[0]
    assert len(TradeLog(str(path)).get_state()["trades"]) == 1


@pytest.mark.parametrize("broken", ["open", "rename"])
def test_journal_that_cannot_be_read_or_moved_is_not_overwritten(tmp_path, errors, monkeypatch, broken):
    path = tmp_path / "log.json"
    path.write_bytes(b'{"trades": [')

    def denied(*a, **k):
        raise PermissionError("brak dostepu")
    with monkeypatch.context() as m:
        m.setattr({"open": "builtins.open", "rename": "trade_log.os.rename"}[broken], denied)
        tl = TradeLog(str(path))
    add(tl)
    assert path.read_bytes() == b'{"trades": [' and len(errors) == 1
    assert len(tl.get_state()["trades"]) == 1


def test_journal_write_error_does_not_break_closing(tmp_path, journal, errors, monkeypatch):
    client = Client({"BTC": entry(1.0)})
    bot = make_bot(tmp_path, False, client)
    bot.risk.open_position(PAIR, "long", 100.0, 1.0)
    bot.strategy, client.price = Strategy(), 90.0
    good, journal.path = journal.path, str(tmp_path / "nie-ma" / "log.json")
    bot.tick()
    assert client.orders == [("sell", 1.0)] and bot.risk.positions == {} and errors
    journal.path = good
    bot.tick()
    assert len(TradeLog(good).get_state()["trades"]) == 1     # wpis dotarł do pliku później
