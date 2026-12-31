"""Regresje: saldo monet nie zgadza się z zapisaną pozycją (LIVE i DRY_RUN po restarcie)."""
import json
import os
import sys

import ccxt
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot import TradingBot
from config import Config
from exchange import ExchangeClient
from trade_log import TradeLog

PAIR = "BTC/USDT"


class FakeCcxt:
    """Klient ccxt bez sieci: krok 0.001, minimum 5 USDT, liczy wysłane zlecenia."""
    markets = {PAIR: {"limits": {"amount": {"min": 0.001}, "cost": {"min": 5.0}}}}

    def __init__(self, balance, price=90.0):
        self.balance, self.price = balance, price
        self.orders, self.balance_error, self.response = [], None, {}

    def market(self, pair):
        return self.markets[pair]

    def fetch_ticker(self, pair):
        return {"last": self.price}

    def fetch_ohlcv(self, pair, timeframe, limit):
        raise AssertionError("przy aktywnym stopie strategia nie jest liczona")

    def fetch_balance(self):
        if self.balance_error:
            raise self.balance_error
        return self.balance

    def amount_to_precision(self, pair, amount):
        steps = int(amount * 1000 + 1e-9)
        if steps == 0:
            raise ccxt.InvalidOrder("amount must be greater than minimum amount precision")
        return f"{steps / 1000:.3f}"

    def create_market_order(self, pair, side, amount):
        self.orders.append((side, amount))
        free = (self.balance.get("BTC") or {}).get("free") or 0.0
        if amount > free + 1e-9 or amount * self.price < 5.0:
            raise ccxt.InsufficientFunds("odrzucone")
        order = {"id": "1", "price": None, "average": self.price, "amount": amount,
                 "filled": amount, **self.response}
        self.balance["BTC"]["free"] = free - (order["filled"] or 0.0)
        return order


@pytest.fixture
def journal(tmp_path, monkeypatch):
    tl = TradeLog(str(tmp_path / "log.json"))
    monkeypatch.setattr("bot.trade_log", tl)
    return tl


def make_bot(tmp_path, dry_run, client):
    cfg = Config()
    cfg.DRY_RUN, cfg.WHALE_MODE, cfg.STRATEGY = dry_run, "off", "MA_CROSSOVER"
    cfg.TRADING_PAIR, cfg.PAPER_BALANCE = PAIR, 1000.0
    cfg.EXCHANGE, cfg.API_KEY, cfg.API_SECRET = "binance", "", ""
    cfg.STATE_FILE = str(tmp_path / "state.json")
    bot = TradingBot(cfg)
    bot.exchange.client = client
    return bot


def live_bot(tmp_path, client, amount=1.0):
    bot = make_bot(tmp_path, False, client)
    bot.risk.open_position(PAIR, "long", 100.0, amount)      # stop 98, cena 90 -> stop_loss
    bot._save_state()
    return bot


def entry(free, used=0.0):
    return {"free": free, "used": used, "total": free + used}


# ------------------------------------------------------------------ A: LIVE
@pytest.mark.parametrize("balance, word", [
    ({}, "nie ma tylu BTC"),                                       # brak wpisu
    ({"BTC": entry(0.0)}, "nie ma tylu BTC"),
    ({"BTC": entry(0.0, used=1.0)}, "zablokowane"),           # zlecenie oczekujące
    ({"BTC": entry(0.0004)}, "nie ma tylu BTC"),                   # pył poniżej kroku
    ({"BTC": entry(0.01)}, "nie ma tylu BTC"),                     # pył poniżej minimum 5 USDT
])
def test_live_no_free_coins_sends_nothing_and_keeps_position(tmp_path, journal, balance, word):
    client = FakeCcxt(balance)
    bot = live_bot(tmp_path, client)
    for _ in range(5):
        bot.tick()
    state = journal.get_state()
    assert client.orders == []
    assert state["trades"] == []
    assert [s["signal"] for s in state["signals"]] == ["NO_BALANCE"]     # raz, nie co tick
    assert word in state["signals"][0]["reason"]
    assert bot.risk.positions[PAIR].amount == 1.0
    assert PAIR in json.load(open(bot.state_path))


def test_live_sells_when_locked_coins_come_back(tmp_path, journal):
    client = FakeCcxt({"BTC": entry(0.0, used=1.0)})
    bot = live_bot(tmp_path, client)
    bot.tick()
    client.balance["BTC"] = entry(1.0)
    bot.tick()
    assert client.orders == [("sell", 1.0)]
    assert PAIR not in bot.risk.positions
    assert journal.get_state()["trades"][0]["pnl_usdt"] == pytest.approx(-10.0 - 0.1 - 0.09)    # prowizje 0,1%


def test_live_network_error_is_not_zero_balance(tmp_path, journal):
    client = FakeCcxt({"BTC": entry(1.0)})
    bot = live_bot(tmp_path, client)
    client.balance_error = ccxt.NetworkError("timeout")
    bot.tick()
    assert client.orders == [] and journal.get_state()["signals"] == []
    assert PAIR in bot.risk.positions
    client.balance_error = None
    bot.tick()
    assert PAIR not in bot.risk.positions


def test_live_missing_part_books_only_what_was_sold(tmp_path, journal):
    client = FakeCcxt({"BTC": entry(0.4)})
    bot = live_bot(tmp_path, client)
    for _ in range(3):
        bot.tick()
    trades = journal.get_state()["trades"]
    assert client.orders == [("sell", 0.4)]
    assert [(t["amount"], round(t["pnl_usdt"], 6)) for t in trades] == [(0.4, -4.076)]    # -4 i prowizje 0,04 + 0,036
    assert json.load(open(bot.state_path))[PAIR]["amount"] == pytest.approx(0.6)


def test_live_partial_fill_keeps_rest_and_sells_it_later(tmp_path, journal):
    client = FakeCcxt({"BTC": entry(0.999)})                  # prowizja 0,1% pobrana w BTC
    bot = live_bot(tmp_path, client)
    client.response = {"filled": 0.9}
    bot.tick()
    assert bot.risk.positions[PAIR].amount == pytest.approx(0.099)
    client.response = {}
    bot.tick()
    assert PAIR not in bot.risk.positions
    assert sum(t["amount"] for t in journal.get_state()["trades"]) == pytest.approx(0.999)


def test_live_zero_fill_books_nothing(tmp_path, journal):
    client = FakeCcxt({"BTC": entry(1.0)})
    bot = live_bot(tmp_path, client)
    client.response = {"filled": 0.0}
    bot.tick()
    assert journal.get_state()["trades"] == [] and PAIR in bot.risk.positions


def test_live_rounding_dust_still_closes(tmp_path, journal):
    client = FakeCcxt({"BTC": entry(0.9995)})
    bot = live_bot(tmp_path, client)
    bot.tick()
    assert client.orders == [("sell", 0.999)]
    assert PAIR not in bot.risk.positions


def test_live_unknown_fill_is_treated_as_accepted(tmp_path, journal):
    client = FakeCcxt({"BTC": entry(1.0)})
    bot = live_bot(tmp_path, client)
    client.response = {"filled": None, "amount": None, "average": None}
    bot.tick()
    assert PAIR not in bot.risk.positions
    assert journal.get_state()["trades"][0]["amount"] == 1.0


# ------------------------------------------------------------------ B: DRY_RUN
def buy_on_paper(bot, amount=2.0):
    o = bot.exchange.place_market_order(PAIR, "buy", amount)
    bot.risk.open_position(PAIR, "long", o["average"], o["filled"])
    bot._save_state()


def test_paper_balance_survives_restart_with_position(tmp_path, journal):
    bot = make_bot(tmp_path, True, FakeCcxt({}, price=100.0))
    buy_on_paper(bot)
    before = dict(bot.exchange.paper)

    bot = make_bot(tmp_path, True, FakeCcxt({}, price=90.0))
    assert bot.exchange.paper == before
    bot.tick()                                                # stop_loss
    expected = 1000 - 200 * 1.001 + 180 * 0.999
    assert bot.exchange.get_free_balance("USDT") == pytest.approx(expected)
    assert journal.get_state()["trades"][0]["pnl_usdt"] == pytest.approx(expected - 1000)

    bot = make_bot(tmp_path, True, FakeCcxt({}))              # restart już bez pozycji
    assert bot.risk.positions == {}
    assert bot.exchange.get_free_balance("USDT") == pytest.approx(expected)


def test_old_state_file_without_balance_still_loads(tmp_path, journal):
    pos = {"pair": PAIR, "side": "long", "entry_price": 100.0, "amount": 2.0,
           "stop_loss": 98.0, "take_profit": 104.0, "cost": 200.0}
    (tmp_path / "state.json").write_text(json.dumps({PAIR: pos}))
    bot = make_bot(tmp_path, True, FakeCcxt({}, price=90.0))
    assert bot.exchange.paper == pytest.approx({"USDT": 1000 - 200 * 1.001, "BTC": 2.0})
    bot.tick()
    assert bot.exchange.get_free_balance("USDT") == pytest.approx(1000 - 200 * 1.001 + 180 * 0.999)
    assert PAIR not in bot.risk.positions


def test_paper_sale_of_nothing_books_no_pnl(tmp_path, journal):
    bot = make_bot(tmp_path, True, FakeCcxt({}, price=90.0))
    bot.risk.open_position(PAIR, "long", 100.0, 2.0)          # pozycja bez monet na papierze
    bot.tick()
    assert journal.get_state()["trades"] == [] and PAIR in bot.risk.positions


def test_live_state_file_has_no_paper_balance(tmp_path, journal):
    bot = live_bot(tmp_path, FakeCcxt({}))
    assert set(json.load(open(bot.state_path))) == {PAIR}
    assert isinstance(bot.exchange, ExchangeClient)
