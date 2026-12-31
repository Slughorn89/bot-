import json
import os
from dataclasses import asdict, dataclass
from typing import Dict, Optional

from logger import get_logger

log = get_logger("RiskManager")

PAPER_KEY = "_paper"  # saldo papierowe w pliku stanu, obok pozycji (klucz nie jest parą)
CANDLE_KEY = "_last_candle"   # ostatnia oceniona świeca (z parą, interwałem i strategią)
PENDING_KEY = "_pending_buy"  # przyjęty zakup, którego wypełnienia jeszcze nie znamy


@dataclass
class Position:
    pair: str
    side: str          # "long" or "short"
    entry_price: float
    amount: float
    stop_loss: float
    take_profit: Optional[float]
    cost: float = 0.0
    buy_fee: Optional[float] = None    # prowizja kupna w walucie kwotowanej; None = stary plik stanu
    exit_reason: Optional[str] = None  # strategia kazała zamknąć; ponawiamy do skutku, także po restarcie
    sell_try: Optional[dict] = None    # wysłana sprzedaż bez znanego wyniku: {"amount", "held"}

    def current_pnl(self, current_price: float) -> float:
        if self.side == "long":
            return (current_price - self.entry_price) / self.entry_price
        return (self.entry_price - current_price) / self.entry_price


class RiskManager:
    def __init__(self, max_position_size: float, stop_loss_pct: float,
                 take_profit_pct: float, max_open_trades: int):
        self.max_position_size = max_position_size
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.max_open_trades = max_open_trades
        self.positions: Dict[str, Position] = {}
        self.pending_buy: Optional[dict] = None
        self.last_candle: Optional[dict] = None

    def can_open_trade(self, pair: str) -> bool:
        if pair in self.positions:
            log.warning(f"Position already open for {pair}")
            return False
        if len(self.positions) >= self.max_open_trades:
            log.warning(f"Max open trades reached ({self.max_open_trades})")
            return False
        return True

    def calculate_order_size(self, balance: float, price: float) -> float:
        max_cost = balance * self.max_position_size
        return max_cost / price

    def calculate_stop_loss(self, entry_price: float, side: str = "long") -> float:
        if side == "long":
            return entry_price * (1 - self.stop_loss_pct)
        return entry_price * (1 + self.stop_loss_pct)

    def calculate_take_profit(self, entry_price: float, side: str = "long") -> float:
        if side == "long":
            return entry_price * (1 + self.take_profit_pct)
        return entry_price * (1 - self.take_profit_pct)

    @staticmethod
    def size_by_risk(equity: float, price: float, stop_distance: float,
                     risk: float, max_alloc: float) -> float:
        """Units such that hitting the stop loses `risk` of equity, capped at max_alloc."""
        if stop_distance <= 0:
            return 0.0
        return min(equity * risk / stop_distance, equity * max_alloc / price)

    def open_position(self, pair: str, side: str, entry_price: float,
                      amount: float, stop_loss: Optional[float] = None,
                      take_profit: Optional[float] = None,
                      custom_exits: bool = False,
                      buy_fee: Optional[float] = None) -> Optional[Position]:
        if not self.can_open_trade(pair):
            return None

        if not custom_exits:
            stop_loss = self.calculate_stop_loss(entry_price, side)
            take_profit = self.calculate_take_profit(entry_price, side)

        position = Position(
            pair=pair,
            side=side,
            entry_price=entry_price,
            amount=amount,
            stop_loss=stop_loss,
            take_profit=take_profit,
            cost=entry_price * amount,
            buy_fee=buy_fee,
        )
        self.positions[pair] = position
        log.info(
            f"Opened {side.upper()} position: {pair} | Entry: {entry_price:.4f} | "
            f"Amount: {amount:.6f} | SL: {stop_loss:.4f} | "
            f"TP: {'none' if take_profit is None else format(take_profit, '.4f')}"
        )
        return position

    def save(self, path: str, paper: Optional[Dict[str, float]] = None) -> None:
        """Zapisz otwarte pozycje atomowo, żeby restart bota nie zostawił osieroconej pozycji.
        Saldo papierowe (DRY_RUN) trafia do tego samego pliku, żeby nie rozjechało się z pozycją."""
        data = {k: asdict(v) for k, v in self.positions.items()}
        if paper is not None:
            data[PAPER_KEY] = paper
        if self.pending_buy:
            data[PENDING_KEY] = self.pending_buy
        if self.last_candle:
            data[CANDLE_KEY] = self.last_candle
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, path)

    def load(self, path: str) -> Optional[Dict[str, float]]:
        """Wczytaj pozycje; zwróć zapisane saldo papierowe albo None (stary plik lub LIVE)."""
        if not os.path.exists(path):
            return None
        with open(path) as f:
            data = json.load(f)
        paper = data.pop(PAPER_KEY, None)
        self.pending_buy = data.pop(PENDING_KEY, None)
        self.last_candle = data.pop(CANDLE_KEY, None)
        self.positions = {k: Position(**v) for k, v in data.items()}
        for k, p in self.positions.items():
            log.warning(f"Wczytano otwarta pozycje z {path}: {k} {p.side} {p.amount} @ {p.entry_price}")
        return paper

    def close_position(self, pair: str) -> Optional[Position]:
        pos = self.positions.pop(pair, None)
        if pos:
            log.info(f"Closed position: {pair}")
        return pos

    def check_exits(self, pair: str, current_price: float) -> Optional[str]:
        pos = self.positions.get(pair)
        if not pos:
            return None

        if pos.side == "long":
            if current_price <= pos.stop_loss:
                pct = pos.current_pnl(current_price) * 100
                log.warning(f"Stop loss triggered for {pair}: {pct:.2f}%")
                return "stop_loss"
            if pos.take_profit is not None and current_price >= pos.take_profit:
                pct = pos.current_pnl(current_price) * 100
                log.info(f"Take profit triggered for {pair}: +{pct:.2f}%")
                return "take_profit"
        return None
