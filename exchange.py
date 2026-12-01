from typing import Dict, Optional

import ccxt
import pandas as pd

from logger import get_logger

log = get_logger("Exchange")

PAPER_FEE = 0.001  # paper fills pay the same taker fee as the backtest cost model


class ExchangeClient:
    """Thin ccxt wrapper.

    `place_market_order` always returns a *normalized* fill (or None):
        {"id", "side", "price", "amount", "quote", "status"}
    where `price` is the average fill price, `amount` is the base quantity that
    actually changed hands (for a buy: net of any fee charged in the base coin,
    i.e. what we can sell later) and `quote` is the quote currency that left the
    account (buy, fees included) or arrived in it (sell, fees deducted).
    """

    def __init__(self, exchange_id: str, api_key: str, api_secret: str, dry_run: bool = True,
                 paper_balance: float = 1000.0, paper_fee: float = PAPER_FEE):
        self.dry_run = dry_run
        exchange_class = getattr(ccxt, exchange_id, None)
        if exchange_class is None:
            raise ValueError(f"Exchange '{exchange_id}' not supported by ccxt")

        self.client = exchange_class({
            "apiKey": api_key,
            "secret": api_secret,
            "enableRateLimit": True,
            "options": {"defaultType": "spot"},
        })
        self.paper_fee = paper_fee
        self._paper: Dict[str, float] = {"USDT": float(paper_balance)}

        mode = "DRY RUN (paper trading)" if dry_run else "LIVE trading"
        log.info(f"Connected to {exchange_id} [{mode}]")

    # ------------------------------------------------------------- market data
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

    # ---------------------------------------------------------------- balances
    def fetch_balance(self) -> dict:
        if self.dry_run:
            return {cur: {"free": v, "used": 0.0, "total": v} for cur, v in self._paper.items()}
        return self.client.fetch_balance()

    def get_free_balance(self, currency: str = "USDT") -> float:
        balance = self.fetch_balance()
        return float((balance.get(currency) or {}).get("free") or 0.0)

    def paper_balances(self) -> Dict[str, float]:
        return dict(self._paper)

    def restore_paper_balances(self, balances: Dict[str, float]):
        """Continue a paper account after a restart instead of resetting it."""
        clean = {k: float(v) for k, v in (balances or {}).items() if isinstance(v, (int, float))}
        if clean:
            self._paper = clean

    # ------------------------------------------------------------------ orders
    def place_market_order(self, pair: str, side: str, amount: float) -> Optional[dict]:
        if self.dry_run:
            return self._paper_fill(pair, side, amount)

        try:
            order = self.client.create_market_order(pair, side, amount)
        except ccxt.BaseError as e:
            log.error(f"Order failed: {side.upper()} {amount:.8f} {pair}: {e}")
            return None
        fill = self._normalize_fill(pair, side, amount, order)
        if fill:
            log.info(f"Order filled: {side.upper()} {fill['amount']:.8f} {pair} @ {fill['price']:.4f} "
                     f"({fill['quote']:.2f} quote) | ID: {fill['id']}")
        return fill

    def _paper_fill(self, pair: str, side: str, amount: float) -> Optional[dict]:
        base, quote = pair.split("/")[0], pair.split("/")[1].split(":")[0]
        price = float(self.fetch_ticker(pair)["last"])
        if side == "buy":
            spend = price * amount * (1 + self.paper_fee)
            have = self._paper.get(quote, 0.0)
            if spend > have:  # never let the paper account go negative
                amount = have / (price * (1 + self.paper_fee))
                spend = have
            if amount <= 0:
                log.warning(f"[DRY RUN] BUY skipped: no {quote} in the paper account")
                return None
            self._paper[quote] = have - spend
            self._paper[base] = self._paper.get(base, 0.0) + amount
            moved = spend
        else:
            amount = min(amount, self._paper.get(base, 0.0))
            if amount <= 0:
                log.warning(f"[DRY RUN] SELL skipped: no {base} in the paper account")
                return None
            moved = price * amount * (1 - self.paper_fee)
            self._paper[base] = self._paper.get(base, 0.0) - amount
            self._paper[quote] = self._paper.get(quote, 0.0) + moved
        log.info(f"[DRY RUN] {side.upper()} {amount:.8f} {pair} @ {price:.4f}")
        return {"id": "dry-run", "side": side, "price": price, "amount": amount,
                "quote": moved, "status": "closed"}

    def _normalize_fill(self, pair: str, side: str, requested: float, order: dict) -> Optional[dict]:
        """ccxt market-order responses differ per exchange: `price` is often None and
        `average`/`filled` may be missing until the order is fetched again."""
        order = order or {}
        if order.get("id") and (order.get("filled") is None or not (order.get("average") or order.get("price"))):
            try:
                order = {**order, **{k: v for k, v in self.client.fetch_order(order["id"], pair).items()
                                     if v is not None}}
            except Exception as e:  # keep what we have; the fallbacks below still apply
                log.warning(f"Could not re-fetch order {order.get('id')}: {e}")

        filled = order.get("filled")
        filled = float(filled) if filled else float(requested)
        cost = order.get("cost")
        price = order.get("average") or order.get("price") or (cost / filled if cost and filled else None)
        if not price:
            price = float(self.fetch_ticker(pair)["last"])
            log.warning(f"Order {order.get('id')} reported no fill price; using last price {price:.4f}")
        price = float(price)
        cost = float(cost) if cost else price * filled

        base, quote = pair.split("/")[0], pair.split("/")[1].split(":")[0]
        fees = order.get("fees") or ([order["fee"]] if order.get("fee") else [])
        fee_in = {base: 0.0, quote: 0.0}
        for f in fees:
            if f and f.get("cost") and f.get("currency") in fee_in:
                fee_in[f["currency"]] += float(f["cost"])

        if side == "buy":
            amount, moved = filled - fee_in[base], cost + fee_in[quote]
        else:
            amount, moved = filled, cost - fee_in[quote]
        if amount <= 0:
            log.error(f"Order {order.get('id')} filled nothing ({order.get('status')})")
            return None
        return {"id": order.get("id"), "side": side, "price": price, "amount": amount,
                "quote": moved, "status": order.get("status")}
