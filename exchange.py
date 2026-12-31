from typing import Optional

import ccxt
import pandas as pd

from logger import get_logger

log = get_logger("Exchange")


class ExchangeClient:
    def __init__(self, exchange_id: str, api_key: str, api_secret: str, dry_run: bool = True,
                 paper_balance: float = 1000.0, paper_fee: float = 0.001):
        self.dry_run = dry_run
        self._init_paper(paper_balance, paper_fee)
        exchange_class = getattr(ccxt, exchange_id, None)
        if exchange_class is None:
            raise ValueError(f"Exchange '{exchange_id}' not supported by ccxt")

        self.client = exchange_class({
            "apiKey": api_key,
            "secret": api_secret,
            "enableRateLimit": True,
            "options": {"defaultType": "spot"},
        })

        mode = "DRY RUN (paper trading)" if dry_run else "LIVE trading"
        log.info(f"Connected to {exchange_id} [{mode}]")

    def fetch_ohlcv(self, pair: str, timeframe: str = "1h", limit: int = 200,
                    closed_only: bool = False) -> pd.DataFrame:
        raw = self.client.fetch_ohlcv(pair, timeframe=timeframe, limit=limit)
        df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        # The last row is the still-forming candle; strategies must only see closed ones
        # (acting on a forming candle = repainting signals that backtests never saw).
        return df.iloc[:-1] if closed_only else df

    def fetch_ticker(self, pair: str) -> dict:
        return self.client.fetch_ticker(pair)

    # ------------------------------------------------------------ paper trading
    def _init_paper(self, balance: float, fee: float = 0.001) -> None:
        """Papierowe saldo, które zmienia się po transakcjach. Wcześniej DRY_RUN zawsze
        zwracał 1000 USDT, więc wynik papierowy nie dał się porównać z backtestem."""
        self.paper = {"USDT": float(balance)}
        self.paper_fee = fee

    def restore_paper(self, saved: Optional[dict], positions: dict) -> None:
        """Po restarcie wróć do zapisanego salda papierowego. Stary plik stanu go nie ma: wtedy
        odtwórz zakup wczytanych pozycji z salda początkowego, żeby było co sprzedać."""
        if saved is not None:
            self.paper = {c: float(v) for c, v in saved.items()}
            return
        for pair, pos in positions.items():
            base, quote = pair.split("/")
            cost = pos.entry_price * pos.amount * (1 + self.paper_fee)
            self.paper[base] = self.paper.get(base, 0.0) + pos.amount
            self.paper[quote] = max(0.0, self.paper.get(quote, 0.0) - cost)
            log.warning(f"Plik stanu bez salda papierowego; odtworzono je z pozycji {pair}: {self.paper}")

    def fetch_balance(self) -> dict:
        if self.dry_run:
            return {c: {"free": v, "used": 0.0, "total": v} for c, v in self.paper.items()}
        return self.client.fetch_balance()

    def get_free_balance(self, currency: str = "USDT") -> float:
        balance = self.fetch_balance()
        return float(balance.get(currency, {}).get("free", 0.0) or 0.0)

    def get_locked_balance(self, currency: str) -> float:
        """Środki, które są na koncie, ale nie są wolne (np. w zleceniach oczekujących)."""
        entry = self.fetch_balance().get(currency) or {}
        used = float(entry.get("used") or 0.0)
        return used or max(0.0, float(entry.get("total") or 0.0) - float(entry.get("free") or 0.0))

    def sellable_amount(self, pair: str, amount: float, price: float) -> float:
        """Ile z `amount` giełda przyjmie w zleceniu; 0, gdy to pył poniżej kroku lub minimum.
        Błąd sieci przy pobieraniu rynków jest zgłaszany, a nie udaje zera."""
        if amount <= 0:
            return 0.0
        if self.dry_run or self.client is None:
            return amount
        if not getattr(self.client, "markets", None):
            self.client.load_markets()
        try:
            amount = float(self.client.amount_to_precision(pair, amount))
        except ccxt.InvalidOrder:  # ccxt tak zgłasza ilość mniejszą niż krok
            return 0.0
        limits = self.client.market(pair).get("limits") or {}
        min_amount = (limits.get("amount") or {}).get("min") or 0.0
        min_cost = (limits.get("cost") or {}).get("min") or 0.0
        return 0.0 if amount < min_amount or amount * price < min_cost else amount

    def amount_to_precision(self, pair: str, amount: float) -> float:
        """Obetnij ilość do kroku giełdy (bez tego zlecenie bywa odrzucane)."""
        if self.dry_run or self.client is None:
            return amount
        try:
            if not getattr(self.client, "markets", None):
                self.client.load_markets()
            return float(self.client.amount_to_precision(pair, amount))
        except ccxt.BaseError as e:
            log.warning(f"amount_to_precision failed ({e}); using raw amount")
            return amount

    def _paper_order(self, pair: str, side: str, amount: float) -> dict:
        base, quote = pair.split("/")
        price = float(self.fetch_ticker(pair)["last"])
        fee = self.paper_fee
        if side == "buy":
            cash = self.paper.get(quote, 0.0)
            amount = min(amount, cash / (price * (1 + fee)))
            self.paper[quote] = cash - amount * price * (1 + fee)
            self.paper[base] = self.paper.get(base, 0.0) + amount
        else:
            amount = min(amount, self.paper.get(base, 0.0))
            self.paper[base] = self.paper.get(base, 0.0) - amount
            self.paper[quote] = self.paper.get(quote, 0.0) + amount * price * (1 - fee)
        log.info(f"[DRY RUN] {side.upper()} {amount:.6f} {pair} @ {price:.4f} | saldo {self.paper}")
        return {"id": "dry-run", "price": price, "average": price, "amount": amount,
                "filled": amount, "side": side, "status": "closed",
                "fee": {"currency": quote, "cost": amount * price * fee}}

    def refresh_order(self, pair: str, order: dict) -> dict:
        """Uzupełnij odpowiedź na zlecenie danymi z giełdy (część giełd zwraca samo ID).
        Zlecenie już wysłano, więc żaden błąd nie leci wyżej: zostaje to, co było wiadomo."""
        if self.dry_run or not order.get("id"):
            return order
        # Bybit bez tej zgody odmawia: fetchOrder widzi tam tylko 500 ostatnich zleceń
        params = {"acknowledged": True} if getattr(self.client, "id", "") == "bybit" else {}
        try:
            fresh = self.client.fetch_order(order["id"], pair, params)
        except Exception as e:
            log.warning(f"Nie udalo sie odczytac zlecenia {order['id']}: {e}")
            return order
        return {**order, **{k: v for k, v in fresh.items() if v not in (None, [], {})}}

    def place_market_order(self, pair: str, side: str, amount: float) -> Optional[dict]:
        if self.dry_run:
            return self._paper_order(pair, side, amount)
        amount = self.amount_to_precision(pair, amount)
        if amount <= 0:
            log.error("Order amount rounds to 0 - skipped")
            return None
        try:
            order = self.client.create_market_order(pair, side, amount)
            log.info(f"Order placed: {side.upper()} {amount:.6f} {pair} | ID: {order['id']}")
            return order
        except ccxt.BaseError as e:
            log.error(f"Order failed: {e}")
            if isinstance(e, ccxt.OperationFailed):
                raise  # sieć, timeout, Binance -1006/-1007: to nie odmowa, zlecenie mogło się wykonać
            return None
