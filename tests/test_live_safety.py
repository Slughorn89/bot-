"""Order handling that decides whether a LIVE position keeps its stop loss."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot import TradingBot  # noqa: E402
from config import Config  # noqa: E402
from exchange import ExchangeClient  # noqa: E402
from risk_manager import RiskManager  # noqa: E402
from strategy import Signal, StrategyResult  # noqa: E402
from trade_log import TradeLog, trade_log  # noqa: E402


class FakeCcxt:
    """Mimics a ccxt client: market orders come back with price=None (as on Binance)."""

    def __init__(self, last=100.0, balances=None, fee_in_base=True):
        self.last, self.fee_in_base = last, fee_in_base
        self.balances = balances or {"USDT": {"free": 10_000.0}, "BTC": {"free": 0.0}}
        self.orders, self.fetched = [], []

    def fetch_ticker(self, pair):
        return {"last": self.last}

    def fetch_balance(self):
        return self.balances

    def create_market_order(self, pair, side, amount):
        self.orders.append((side, amount))
        px = self.last
        if side == "buy":
            fee = {"cost": amount * 0.001, "currency": "BTC"} if self.fee_in_base else \
                  {"cost": amount * px * 0.001, "currency": "USDT"}
            got = amount - (fee["cost"] if self.fee_in_base else 0)
            self.balances["BTC"]["free"] += got
            self.balances["USDT"]["free"] -= amount * px
        else:
            fee = {"cost": amount * px * 0.001, "currency": "USDT"}
            if amount > self.balances["BTC"]["free"] + 1e-12:
                import ccxt
                raise ccxt.InsufficientFunds("Account has insufficient balance")
            self.balances["BTC"]["free"] -= amount
        return {"id": f"o{len(self.orders)}", "price": None, "average": px, "filled": amount,
                "cost": amount * px, "status": "closed", "fee": fee}

    def fetch_order(self, oid, pair):
        self.fetched.append(oid)
        return {"id": oid, "average": self.last, "filled": 0.5, "cost": 0.5 * self.last, "status": "closed"}


def _live_exchange(fake):
    ex = ExchangeClient("binance", "k", "s", dry_run=False)
    ex.client = fake
    return ex


def _bot(exchange, dry_run, tmp_path):
    trade_log.path = str(tmp_path / "log.json")
    bot = TradingBot.__new__(TradingBot)
    bot.cfg, bot.pair, bot.dry_run = Config(), "BTC/USDT", dry_run
    bot.exchange, bot.whales = exchange, None
    bot.risk = RiskManager(0.1, 0.02, 0.04, 3)
    return bot


# --------------------------------------------------------------- fills
def test_live_fill_uses_average_when_price_is_none():
    ex = _live_exchange(FakeCcxt(last=100.0))
    fill = ex.place_market_order("BTC/USDT", "buy", 1.0)
    assert fill["price"] == 100.0
    assert fill["amount"] == pytest.approx(0.999)      # BTC fee leaves less to sell later
    assert fill["quote"] == pytest.approx(100.0)


def test_live_fill_fee_in_quote_counts_as_cost():
    ex = _live_exchange(FakeCcxt(last=100.0, fee_in_base=False))
    fill = ex.place_market_order("BTC/USDT", "buy", 1.0)
    assert fill["amount"] == pytest.approx(1.0)
    assert fill["quote"] == pytest.approx(100.1)


def test_minimal_order_response_is_refetched():
    fake = FakeCcxt(last=200.0)
    ex = _live_exchange(fake)
    fill = ex._normalize_fill("BTC/USDT", "buy", 1.0, {"id": "x1"})
    assert fake.fetched == ["x1"]
    assert fill["price"] == 200.0 and fill["amount"] == 0.5


def test_failed_order_returns_none():
    import ccxt

    class Boom(FakeCcxt):
        def create_market_order(self, *a):
            raise ccxt.InsufficientFunds("nope")
    assert _live_exchange(Boom()).place_market_order("BTC/USDT", "buy", 1.0) is None


# --------------------------------------------------------------- paper account
def test_paper_account_moves_money_and_charges_fees():
    ex = ExchangeClient("binance", "", "", dry_run=True, paper_balance=1000.0)
    ex.client = FakeCcxt(last=100.0)
    buy = ex.place_market_order("BTC/USDT", "buy", 2.0)
    assert buy["quote"] == pytest.approx(200.2)
    assert ex.get_free_balance("USDT") == pytest.approx(799.8)
    assert ex.get_free_balance("BTC") == pytest.approx(2.0)
    sell = ex.place_market_order("BTC/USDT", "sell", 5.0)   # cannot sell more than held
    assert sell["amount"] == pytest.approx(2.0)
    assert ex.get_free_balance("USDT") == pytest.approx(799.8 + 199.8)
    assert ex.place_market_order("BTC/USDT", "sell", 1.0) is None


def test_paper_buy_never_overdraws():
    ex = ExchangeClient("binance", "", "", dry_run=True, paper_balance=100.0)
    ex.client = FakeCcxt(last=100.0)
    fill = ex.place_market_order("BTC/USDT", "buy", 5.0)
    assert ex.get_free_balance("USDT") == pytest.approx(0.0)
    assert fill["amount"] == pytest.approx(100.0 / 100.1)


# --------------------------------------------------------------- bot round trip
def test_live_round_trip_sells_what_was_received(tmp_path):
    fake = FakeCcxt(last=100.0)
    bot = _bot(_live_exchange(fake), dry_run=False, tmp_path=tmp_path)
    bot._open_long(100.0, StrategyResult(Signal.BUY, "x", stop_distance=5.0))
    pos = bot.risk.positions["BTC/USDT"]
    assert pos.entry_price == 100.0 and pos.stop_loss == 95.0
    assert pos.amount == pytest.approx(fake.balances["BTC"]["free"])  # not the requested amount

    fake.last = 110.0
    bot._close_trade(110.0, "take_profit")
    assert "BTC/USDT" not in bot.risk.positions                       # the sell went through
    t = trade_log.get_state()["trades"][-1]
    expected = pos.amount * 110.0 * 0.999 - pos.cost
    assert t["pnl_usdt"] == pytest.approx(expected)
    assert t["exit_price"] == 110.0


def test_close_drops_position_when_coins_are_gone(tmp_path):
    fake = FakeCcxt(last=100.0)
    bot = _bot(_live_exchange(fake), dry_run=False, tmp_path=tmp_path)
    bot.risk.open_position("BTC/USDT", "long", 100.0, 1.0, stop_loss=95.0, custom_exits=True)
    bot._close_trade(90.0, "stop_loss")                                # account holds 0 BTC
    assert fake.orders == []
    assert "BTC/USDT" not in bot.risk.positions
    assert trade_log.get_state()["signals"][-1]["signal"] == "NO_BALANCE"


def test_failed_close_keeps_position_for_retry(tmp_path):
    import ccxt

    class SellFails(FakeCcxt):
        def create_market_order(self, pair, side, amount):
            if side == "sell":
                raise ccxt.NetworkError("timeout")
            return super().create_market_order(pair, side, amount)
    fake = SellFails(last=100.0, balances={"USDT": {"free": 0.0}, "BTC": {"free": 1.0}})
    bot = _bot(_live_exchange(fake), dry_run=False, tmp_path=tmp_path)
    bot.risk.open_position("BTC/USDT", "long", 100.0, 1.0, stop_loss=95.0, custom_exits=True)
    bot._close_trade(90.0, "stop_loss")
    assert "BTC/USDT" in bot.risk.positions


# --------------------------------------------------------------- restart
def _status(**kw):
    base = {"pair": "BTC/USDT", "dry_run": False,
            "current_position": {"side": "long", "entry_price": 100.0, "amount": 1.0,
                                 "stop_loss": 95.0, "take_profit": None, "cost": 100.1}}
    base.update(kw)
    return base


def test_restart_restores_live_position_with_its_stop(tmp_path):
    fake = FakeCcxt(balances={"USDT": {"free": 0.0}, "BTC": {"free": 0.999}})
    bot = _bot(_live_exchange(fake), dry_run=False, tmp_path=tmp_path)
    bot._restore_state(_status())
    pos = bot.risk.positions["BTC/USDT"]
    assert pos.stop_loss == 95.0 and pos.amount == pytest.approx(0.999)
    assert pos.cost == pytest.approx(100.1 * 0.999)


@pytest.mark.parametrize("status, btc", [
    (_status(pair="ETH/USDT"), 1.0),       # another pair
    (_status(dry_run=True), 1.0),          # another mode
    (_status(), 0.1),                      # coins sold outside the bot
    (_status(current_position=None), 1.0),
])
def test_restart_does_not_restore_mismatched_position(tmp_path, status, btc):
    fake = FakeCcxt(balances={"USDT": {"free": 0.0}, "BTC": {"free": btc}})
    bot = _bot(_live_exchange(fake), dry_run=False, tmp_path=tmp_path)
    bot._restore_state(status)
    assert bot.risk.positions == {}


def test_restart_continues_paper_account(tmp_path):
    ex = ExchangeClient("binance", "", "", dry_run=True, paper_balance=1000.0)
    ex.client = FakeCcxt()
    bot = _bot(ex, dry_run=True, tmp_path=tmp_path)
    bot._restore_state(_status(dry_run=True, paper_balance={"USDT": 899.9, "BTC": 1.0}))
    assert ex.get_free_balance("USDT") == pytest.approx(899.9)
    assert bot.risk.positions["BTC/USDT"].amount == pytest.approx(1.0)


# --------------------------------------------------------------- trade log
def test_trade_log_writes_atomically(tmp_path):
    p = tmp_path / "log.json"
    log = TradeLog(path=str(p))
    log.add_signal("BUY", 1.0, "x")
    assert json.loads(p.read_text())["signals"][0]["signal"] == "BUY"
    assert not (tmp_path / "log.json.tmp").exists()
