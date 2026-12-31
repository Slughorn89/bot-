"""Regresje zleceń: ponawianie zamknięcia, faktyczne wypełnienie zakupu, PnL po prowizji."""
import json

import ccxt
import pytest

from strategy import Signal, StrategyResult
from trade_log import TradeLog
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


def open_state(bot):
    """Pozycje i oczekujący zakup z pliku stanu, bez znacznika ostatniej świecy."""
    data = json.load(open(bot.state_path))
    data.pop("_last_candle", None)
    return data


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
    assert open_state(bot) == {}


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


# ------------------------------------------------- 2: pozycja = faktyczne wypełnienie zakupu
class BuyClient(Client):
    """Zakup: `answer` to odpowiedź na zlecenie, `lookup` na fetch_order, `bought` faktyczny zakup."""

    def __init__(self, answer, lookup=None, bought=0.0, held=0.0):
        super().__init__({"USDT": entry(1000.0), "BTC": entry(held)})
        self.answer, self.lookup, self.bought, self.asked = answer, lookup, bought, []

    def amount_to_precision(self, pair, amount):
        return f"{amount:.4f}"

    def create_market_order(self, pair, side, amount):
        if side == "sell":
            return super().create_market_order(pair, side, amount)
        self.orders.append((side, amount))
        self.balance["BTC"] = entry(self.balance["BTC"]["free"] + self.bought)
        return {"id": "7", **self.answer}

    def fetch_order(self, id, pair, params):
        self.asked.append(id)
        if self.lookup is None:
            raise ccxt.NetworkError("timeout")
        return self.lookup


def buy_bot(tmp_path, client, *signals):
    bot = make_bot(tmp_path, False, client)
    bot.strategy = Strategy(*(signals or [Signal.BUY]))
    return bot


@pytest.fixture(autouse=True)
def no_pause(monkeypatch):
    monkeypatch.setattr("bot.BUY_CHECK_PAUSE", 0, raising=False)


@pytest.mark.parametrize("answer", [{"filled": 0.0}, {"filled": 0.0, "status": "canceled"}])
def test_zero_fill_opens_no_position(tmp_path, journal, answer):
    bot = buy_bot(tmp_path, BuyClient(answer))
    bot.tick()
    assert bot.risk.positions == {} and bot.risk.pending_buy is None


def test_partial_fill_opens_position_for_filled_amount(tmp_path, journal):
    bot = buy_bot(tmp_path, BuyClient({"filled": 0.3, "average": 101.0}, bought=0.3))
    bot.tick()
    pos = bot.risk.positions[PAIR]
    assert (pos.amount, pos.entry_price) == (0.3, 101.0)


def test_open_partial_fill_waits_for_the_rest(tmp_path, journal):
    client = BuyClient({"filled": 0.3, "status": "open"}, {"filled": 0.8, "status": "closed"}, bought=0.8)
    bot = buy_bot(tmp_path, client)
    bot.tick()
    assert bot.risk.positions[PAIR].amount == 0.8


def test_id_only_answer_is_looked_up(tmp_path, journal):
    client = BuyClient({}, {"filled": 0.4, "average": 102.0, "status": "closed", "fees": []}, bought=0.4)
    bot = buy_bot(tmp_path, client)
    bot.tick()
    pos = bot.risk.positions[PAIR]
    assert (pos.amount, pos.entry_price, client.asked) == (0.4, 102.0, ["7"])
    assert pos.stop_loss == pytest.approx(102.0 * 0.98)


@pytest.mark.parametrize("answer", [{}, {"filled": 0.0, "status": "open"}, {"status": "closed"}])
def test_unreadable_order_uses_balance_change(tmp_path, journal, answer):
    client = BuyClient(answer, bought=0.5, held=2.0)          # 2 BTC użytkownika nie należą do pozycji
    bot = buy_bot(tmp_path, client)
    bot.tick()
    assert bot.risk.positions[PAIR].amount == pytest.approx(0.5)


@pytest.mark.parametrize("restart", [False, True])
def test_unknown_buy_is_reported_and_gets_stop_when_visible(tmp_path, journal, restart):
    client = BuyClient({}, held=2.0)
    bot = buy_bot(tmp_path, client, Signal.BUY, Signal.BUY)
    bot.tick()
    client.candle += 1
    bot.tick()                                                # nowa świeca, znów BUY: bez drugiego zakupu
    assert len(client.orders) == 1 and bot.risk.positions == {}
    assert [s["signal"] for s in journal.get_state()["signals"]] == ["BUY", "UNCONFIRMED_BUY", "BUY"]
    if restart:
        bot = buy_bot(tmp_path, client, Signal.HOLD)
    client.lookup = {"filled": 0.9, "average": 100.0, "status": "closed"}
    client.balance["BTC"], client.price = entry(2.9), 90.0
    bot.tick()                                                # odnaleziony zakup jest już pod stopem
    assert client.orders[1:] == [("sell", 0.9)]
    assert sold(journal) == [(0.9, "stop_loss")]
    assert open_state(bot) == {}


def test_unknown_buy_that_was_canceled_is_dropped(tmp_path, journal):
    client = BuyClient({})
    bot = buy_bot(tmp_path, client)
    bot.tick()
    client.lookup = {"filled": 0.0, "status": "canceled"}
    bot.tick()
    assert bot.risk.positions == {} and open_state(bot) == {}


def test_balance_error_after_buy_does_not_lose_it(tmp_path, journal):
    client = BuyClient({}, bought=0.5)
    bot = buy_bot(tmp_path, client)
    place = client.create_market_order

    def place_then_break(*a):
        order = place(*a)
        client.balance_error = ccxt.NetworkError("timeout")
        return order
    client.create_market_order = place_then_break
    bot.tick()
    client.balance_error = None
    bot.tick()
    assert bot.risk.positions[PAIR].amount == pytest.approx(0.5)


def test_bybit_lookup_accepts_its_limit(tmp_path, journal):
    client = BuyClient({}, {"filled": 0.4, "status": "closed"})
    client.id, seen = "bybit", []
    client.fetch_order = lambda id, pair, params: seen.append(params) or client.lookup
    buy_bot(tmp_path, client).tick()
    assert seen == [{"acknowledged": True}]


# ------------------------------------------------- 3: PnL po prowizji
def round_trip(tmp_path, client, buy_fees, sell_fees):
    """Kupno 1 BTC po 100, sprzedaż po 110 (target)."""
    client.answer = {"filled": 1.0, "average": 100.0, **buy_fees}
    client.response = sell_fees
    bot = buy_bot(tmp_path, client)
    bot.tick()
    client.price = 110.0
    bot.tick()
    assert bot.risk.positions == {}


def usdt(cost):
    return {"currency": "USDT", "cost": cost}


@pytest.mark.parametrize("buy, sell, expected", [
    ({"fee": usdt(0.2)}, {"fee": usdt(0.3)}, 10 - 0.5),
    ({"fee": usdt(0.2), "fees": [usdt(0.2)]}, {"fees": [usdt(0.1), usdt(0.2)]}, 10 - 0.5),   # nie podwójnie
    ({"fee": usdt(0.0)}, {"fee": usdt(0.0)}, 10.0),                                          # promocja 0%
    ({}, {}, 10 - 0.1 - 0.11),                                                               # stawka 0,1%
    ({"fee": {"currency": "BNB", "cost": 0.001}}, {"fees": [{"currency": None, "cost": None}]}, 10 - 0.21),
    ({"fees": [usdt(0.05), {"currency": "BNB", "cost": 0.001}]}, {}, 10 - 0.21),             # część nieznana
])
def test_pnl_is_net_of_both_fees(tmp_path, journal, buy, sell, expected):
    round_trip(tmp_path, BuyClient({}, bought=1.0), buy, sell)
    trade, = journal.get_state()["trades"]
    assert trade["pnl_usdt"] == pytest.approx(expected)
    assert trade["fee_usdt"] == pytest.approx(10 - expected)


def test_fee_taken_in_coins_is_counted_once(tmp_path, journal):
    client = BuyClient({}, bought=0.99)                       # 1% prowizji pobrane w BTC
    round_trip(tmp_path, client, {"fee": {"currency": "BTC", "cost": 0.01}}, {"fee": usdt(1.0)})
    trade, = journal.get_state()["trades"]
    assert trade["amount"] == 0.99
    assert trade["pnl_usdt"] == pytest.approx((0.99 * 110 - 1.0) - 100)      # wpływ minus zapłacone 100
    assert trade["pnl_pct"] == pytest.approx(7.9)


def test_partial_closes_split_buy_fee(tmp_path, journal):
    client = Client({"BTC": entry(1.0)})
    bot = make_bot(tmp_path, False, client)
    bot.risk.open_position(PAIR, "long", 100.0, 1.0, buy_fee=1.0)
    bot.strategy = Strategy(Signal.SELL)
    client.response = {"filled": 0.6, "fee": usdt(0.0)}
    bot.tick()
    client.response = {"fee": usdt(0.0)}
    bot.tick()
    assert [t["pnl_usdt"] for t in journal.get_state()["trades"]] == pytest.approx([-0.6, -0.4])


@pytest.mark.parametrize("rate", [0.001, 0.005])
def test_paper_pnl_sum_equals_balance_change(tmp_path, journal, monkeypatch, rate):
    monkeypatch.setenv("FEE_RATE", str(rate))
    client = Client({})
    bot = make_bot(tmp_path, True, client)
    bot.strategy = Strategy(Signal.BUY, Signal.SELL, Signal.BUY, Signal.HOLD)
    for price in (100.0, 101.0, 103.0, 90.0):                 # zysk z sygnału, potem stop
        client.price, client.candle = price, client.candle + 1
        bot.tick()
    trades = journal.get_state()["trades"]
    assert [t["reason"] for t in trades] == ["strategy_signal", "stop_loss"]
    assert sum(t["pnl_usdt"] for t in trades) == pytest.approx(bot.exchange.paper["USDT"] - 1000.0)
    assert bot.exchange.paper["BTC"] == 0.0


def test_old_state_and_old_journal_still_work(tmp_path, journal):
    old_trade = {"timestamp": "2026-01-01T00:00:00+00:00", "side": "long", "entry_price": 1.0, "exit_price": 2.0,
                 "amount": 1.0, "pnl_usdt": 1.0, "pnl_pct": 100.0, "reason": "take_profit"}
    path = tmp_path / "old.json"
    path.write_text(json.dumps({"trades": [old_trade]}))
    assert TradeLog(str(path)).get_state()["trades"] == [old_trade]

    pos = {"pair": PAIR, "side": "long", "entry_price": 100.0, "amount": 2.0,
           "stop_loss": 98.0, "take_profit": 104.0, "cost": 200.0}
    (tmp_path / "state.json").write_text(json.dumps({PAIR: pos}))
    bot = make_bot(tmp_path, True, Client({}, price=90.0))
    bot.tick()
    trade, = journal.get_state()["trades"]
    assert trade["pnl_usdt"] == pytest.approx(bot.exchange.paper["USDT"] - 1000.0)


# ------------------------------------------------- 4: zakup z nieznanym wynikiem (timeout)
class Clock:
    def __init__(self, monkeypatch):
        self.now = 1_000_000.0
        monkeypatch.setattr("bot.time.time", lambda: self.now)


class TimeoutClient(BuyClient):
    """Zakup kończy się wyjątkiem `error`; `bought` monet przychodzi od razu, mimo błędu."""

    def __init__(self, error=None, **kw):
        super().__init__({}, **kw)
        self.error, self.state_path, self.saved = error or ccxt.RequestTimeout("timeout"), None, None

    def create_market_order(self, pair, side, amount):
        if side == "buy":
            super().create_market_order(pair, side, amount)
            self.saved = json.load(open(self.state_path)) if self.state_path else None
            raise self.error
        return super().create_market_order(pair, side, amount)


def signals(journal):
    return [s["signal"] for s in journal.get_state()["signals"]]


@pytest.mark.parametrize("error", [ccxt.RequestTimeout("timeout"), ccxt.BadResponse("-1007 status unknown")])
def test_timed_out_buy_that_executed_gets_stop(tmp_path, journal, error):
    client = TimeoutClient(error, bought=0.9, held=2.0)
    bot = buy_bot(tmp_path, client)
    bot.tick()
    pos = bot.risk.positions[PAIR]
    assert pos.amount == pytest.approx(0.9) and pos.stop_loss == pytest.approx(98.0)
    assert bot.risk.pending_buy is None


@pytest.mark.parametrize("restart", [False, True])
def test_timed_out_buy_visible_later_is_not_repeated(tmp_path, journal, restart):
    client = TimeoutClient(held=2.0)
    bot = buy_bot(tmp_path, client, Signal.BUY, Signal.BUY)
    bot.tick()
    if restart:
        bot = buy_bot(tmp_path, client, Signal.BUY)
    client.candle += 1
    bot.tick()                                                # znów BUY
    assert len(client.orders) == 1 and bot.risk.positions == {}
    report, = [s["reason"] for s in journal.get_state()["signals"] if s["signal"] == "UNCONFIRMED_BUY"]
    assert "brak ID" in report and "None" not in report
    client.balance["BTC"], client.price = entry(2.9), 90.0
    bot.tick()
    assert client.orders[1:] == [("sell", pytest.approx(0.9))] and sold(journal)[0][1] == "stop_loss"


def test_buy_is_saved_before_sending_and_survives_kill(tmp_path, journal):
    client = TimeoutClient(KeyboardInterrupt(), bought=0.9)   # proces ubity w trakcie zlecenia
    bot = buy_bot(tmp_path, client)
    client.state_path = bot.state_path
    with pytest.raises(KeyboardInterrupt):
        bot.tick()
    assert client.saved["_pending_buy"]["held"] == 0.0
    bot = buy_bot(tmp_path, client, Signal.HOLD)
    bot.tick()
    assert bot.risk.positions[PAIR].amount == pytest.approx(0.9)
    assert "_pending_buy" not in json.load(open(bot.state_path))


def test_refused_buy_is_cleared_at_once(tmp_path, journal):
    client = TimeoutClient(ccxt.InsufficientFunds("za malo"))
    bot = buy_bot(tmp_path, client, Signal.BUY, Signal.BUY)
    client.state_path = bot.state_path
    bot.tick()
    assert "_pending_buy" in client.saved
    assert bot.risk.pending_buy is None and open_state(bot) == {}
    client.candle += 1
    bot.tick()
    assert len(client.orders) == 2 and signals(journal) == ["BUY", "BUY"]


def test_buy_that_never_arrived_is_dropped_after_quiet_time(tmp_path, journal, monkeypatch):
    clock, client = Clock(monkeypatch), TimeoutClient()
    bot = buy_bot(tmp_path, client, Signal.BUY, Signal.BUY)
    bot.tick()
    clock.now += 299
    bot.tick()
    assert bot.risk.pending_buy
    clock.now += 1
    client.candle += 1
    bot.tick()                                                # rezygnacja i od razu nowy sygnał BUY
    assert signals(journal) == ["BUY", "UNCONFIRMED_BUY", "BUY_DROPPED", "BUY", "UNCONFIRMED_BUY"]
    assert len(client.orders) == 2


def test_failed_balance_reads_do_not_count_as_quiet_time(tmp_path, journal, monkeypatch):
    clock, client = Clock(monkeypatch), TimeoutClient()
    bot = buy_bot(tmp_path, client)
    bot.tick()
    client.balance_error = ccxt.NetworkError("awaria")
    clock.now += 200
    bot.tick()
    clock.now += 1000
    bot.tick()
    client.balance_error = None
    bot.tick()                                                # pierwszy udany odczyt po awarii
    assert bot.risk.pending_buy and "BUY_DROPPED" not in signals(journal)
    clock.now += 300
    bot.tick()
    assert bot.risk.pending_buy is None and bot.risk.positions == {}


def test_accepted_buy_with_id_is_never_dropped_by_time(tmp_path, journal, monkeypatch):
    clock, client = Clock(monkeypatch), BuyClient({})
    bot = buy_bot(tmp_path, client)
    for _ in range(3):
        bot.tick()
        clock.now += 10_000
    assert bot.risk.pending_buy["id"] == "7"


def test_paper_buy_never_becomes_pending(tmp_path, journal):
    client = Client({})
    bot = make_bot(tmp_path, True, client)
    bot.strategy = Strategy(Signal.BUY)
    prices = iter([{"last": 100.0}])

    def ticker(pair):
        try:
            return next(prices)
        except StopIteration:
            raise ccxt.NetworkError("timeout")
    client.fetch_ticker = ticker                              # błąd dopiero przy papierowym zleceniu
    bot.tick()
    assert bot.risk.pending_buy is None and bot.exchange.paper == {"USDT": 1000.0}
    assert signals(journal) == ["BUY"]


@pytest.mark.parametrize("free", [1.0, 5.0])
def test_sale_with_unknown_status_code_does_not_sell_twice(tmp_path, journal, free):
    client = Client({"BTC": entry(free)})
    client.fail, client.executes = [ccxt.BadResponse("-1007 status unknown")], True
    bot = sell_bot(tmp_path, client)
    bot.tick()
    bot.tick()
    assert client.orders == [("sell", 1.0)] and sold(journal) == [(1.0, "strategy_signal")]
