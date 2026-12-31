import json
import os
import threading
from collections import deque
from datetime import datetime, timezone
from typing import Optional

from logger import get_logger

log = get_logger("TradeLog")


class TradeLog:
    """Thread-safe in-memory log of signals and trades, persisted to JSON."""

    def __init__(self, path: str = "trade_log.json", max_signals: int = 500,
                 max_trades: int = 200):
        self.path = path
        self._lock = threading.Lock()
        self._writable = True
        self._signals: deque = deque(maxlen=max_signals)
        self._trades: deque = deque(maxlen=max_trades)
        self._whale_events: deque = deque(maxlen=200)
        self._status: dict = {
            "started_at": None,
            "last_tick": None,
            "current_position": None,
            "equity": 0.0,
            "strategy": None,
            "pair": None,
            "timeframe": None,
            "dry_run": True,
        }
        self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path) as f:
                data = json.load(f)
            lists = [data.get(k, []) for k in ("signals", "trades", "whale_events")]
            status = data.get("status", {})
            if not all(isinstance(x, list) for x in lists) or not isinstance(status, dict):
                raise ValueError("nieznany uklad danych")
        except (ValueError, AttributeError) as e:  # ucięty JSON, złe kodowanie, inny układ
            self._set_aside(e)
            return
        except OSError as e:
            self._writable = False
            log.error(f"Nie moge odczytac dziennika {self.path} ({e}); nie bede go nadpisywac, "
                      f"nowe wpisy zostana tylko w pamieci do restartu")
            return
        for target, items in zip((self._signals, self._trades, self._whale_events), lists):
            target.extend(items)
        self._status.update(status)

    def _set_aside(self, reason):
        """Uszkodzony dziennik przenosimy pod wolną nazwę: da się z niego jeszcze odzyskać wpisy."""
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        aside, n = f"{self.path}.uszkodzony-{stamp}", 1
        while os.path.exists(aside):
            aside, n = f"{self.path}.uszkodzony-{stamp}-{n}", n + 1
        try:
            os.rename(self.path, aside)
        except OSError as e:
            self._writable = False
            log.error(f"Dziennik {self.path} jest uszkodzony ({reason}) i nie da sie go odlozyc ({e}); "
                      f"nie bede go nadpisywac, nowe wpisy zostana tylko w pamieci do restartu")
            return
        log.error(f"Dziennik {self.path} jest uszkodzony ({reason}). Odlozylem go jako {aside} i zaczynam "
                  f"nowy, pusty: wczesniejszych transakcji nie ma w panelu ani w sumie PnL")

    def _save(self):
        """Zapis atomowy. Błąd dysku nie leci wyżej: przerwałby rozliczanie wykonanego zlecenia.
        Wpisy są w pamięci i trafią do pliku przy następnym udanym zapisie."""
        if not self._writable:
            return
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w") as f:
                json.dump({
                    "signals": list(self._signals),
                    "trades": list(self._trades),
                    "whale_events": list(self._whale_events),
                    "status": self._status,
                }, f, indent=2)
            os.replace(tmp, self.path)
        except OSError as e:
            log.error(f"Nie udalo sie zapisac dziennika {self.path}: {e}")

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def add_signal(self, signal: str, price: float, reason: str):
        with self._lock:
            self._signals.append({
                "timestamp": self._now(),
                "signal": signal,
                "price": float(price),
                "reason": reason,
            })
            self._save()

    def add_trade(self, side: str, entry_price: float, exit_price: Optional[float],
                  amount: float, pnl_usdt: float, pnl_pct: float, reason: str,
                  fee_usdt: Optional[float] = None):
        """PnL jest po prowizji. Wpisy bez `fee_usdt` pochodzą ze starszej wersji i są przed prowizją."""
        with self._lock:
            self._trades.append({
                "timestamp": self._now(),
                "side": side,
                "entry_price": float(entry_price),
                "exit_price": float(exit_price) if exit_price is not None else None,
                "amount": float(amount),
                "pnl_usdt": float(pnl_usdt),
                "pnl_pct": float(pnl_pct),
                "reason": reason,
                "fee_usdt": None if fee_usdt is None else float(fee_usdt),
            })
            self._save()

    def add_whale_event(self, event: dict):
        with self._lock:
            self._whale_events.append(event)
            self._save()

    def update_status(self, **kwargs):
        with self._lock:
            self._status.update(kwargs)
            self._status["last_tick"] = self._now()
            self._save()

    def get_state(self) -> dict:
        with self._lock:
            return {
                "signals": list(self._signals),
                "trades": list(self._trades),
                "whale_events": list(self._whale_events),
                "status": dict(self._status),
            }


trade_log = TradeLog()
