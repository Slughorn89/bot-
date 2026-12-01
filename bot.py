import time
from datetime import datetime, timezone
from typing import Optional

from config import Config
from exchange import ExchangeClient
from logger import get_logger
from risk_manager import RiskManager
from strategy import Signal, get_strategy
from trade_log import trade_log
from whales import WhaleWatcher

log = get_logger("TradingBot")

TF_SECONDS = {"1m": 60, "3m": 180, "5m": 300, "15m": 900,
              "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}


class TradingBot:
    def __init__(self, config: Config = None):
        cfg = config or Config()
        self.cfg = cfg

        self.pair = cfg.TRADING_PAIR
        self.timeframe = cfg.TIMEFRAME
        self.dry_run = cfg.DRY_RUN

        self.exchange = ExchangeClient(
            exchange_id=cfg.EXCHANGE,
            api_key=cfg.API_KEY,
            api_secret=cfg.API_SECRET,
            dry_run=cfg.DRY_RUN,
            paper_balance=cfg.PAPER_BALANCE,
        )

        self.strategy = get_strategy(cfg.STRATEGY, cfg.BEST_PARAMS_FILE)

        self.risk = RiskManager(
            max_position_size=cfg.MAX_POSITION_SIZE,
            stop_loss_pct=cfg.STOP_LOSS_PCT,
            take_profit_pct=cfg.TAKE_PROFIT_PCT,
            max_open_trades=cfg.MAX_OPEN_TRADES,
        )

        self.whales: Optional[WhaleWatcher] = None
        if cfg.WHALE_MODE != "off":
            self.whales = WhaleWatcher(
                self.exchange.client, self.pair,
                min_usd=cfg.WHALE_MIN_USD, flow_min_usd=cfg.WHALE_FLOW_MIN_USD,
                poll_s=cfg.WHALE_POLL_SECONDS, addresses=cfg.WHALE_ADDRESSES,
                on_event=trade_log.add_whale_event,
            )

        self.running = False
        self._last_candle = None  # timestamp of the last closed candle already evaluated
        self._restore_state(trade_log.get_state()["status"])
        trade_log.update_status(
            started_at=datetime.now(timezone.utc).isoformat(),
            strategy=cfg.STRATEGY,
            pair=self.pair,
            timeframe=self.timeframe,
            dry_run=self.dry_run,
            whale_mode=cfg.WHALE_MODE,
        )

        log.info(
            f"Bot initialized | Pair: {self.pair} | TF: {self.timeframe} | "
            f"Strategy: {cfg.STRATEGY} | DryRun: {self.dry_run} | Whales: {cfg.WHALE_MODE}"
        )

    def _restore_state(self, prev: dict):
        """After a restart, keep managing a position the previous run opened.

        Without this the bot would forget its stop loss while still holding the
        coins, and could even buy a second time on the next BUY signal."""
        if prev.get("pair") != self.pair or prev.get("dry_run") != self.dry_run:
            return
        base = self.pair.split("/")[0]
        pos = prev.get("current_position") or None
        if self.dry_run and prev.get("paper_balance"):
            self.exchange.restore_paper_balances(prev["paper_balance"])
        if not pos or pos.get("side") != "long":
            return
        saved = float(pos.get("amount") or 0.0)
        if self.dry_run and self.exchange.get_free_balance(base) <= 0:
            self.exchange.restore_paper_balances({**self.exchange.paper_balances(), base: saved})
        try:
            held = self.exchange.get_free_balance(base)
        except Exception as e:
            log.error(f"Cannot read {base} balance; saved position NOT restored: {e}")
            return
        if saved <= 0 or held < 0.5 * saved:
            log.warning(f"Saved {base} position not restored: account holds {held:.8f} of {saved:.8f} "
                        f"(closed outside the bot?)")
            return
        amount = min(saved, held)
        cost = pos.get("cost")
        self.risk.open_position(self.pair, "long", float(pos["entry_price"]), amount,
                                stop_loss=float(pos["stop_loss"]), take_profit=pos.get("take_profit"),
                                custom_exits=True,
                                cost=float(cost) * amount / saved if cost else None)
        log.warning(f"Restored open position from the previous run: {amount:.8f} {base} "
                    f"@ {float(pos['entry_price']):.4f}, SL {float(pos['stop_loss']):.4f}")

    # ------------------------------------------------------------------ tick
    def tick(self):
        try:
            current_price = self.exchange.fetch_ticker(self.pair)["last"]

            # Stops/targets are checked on every poll (every few seconds-minutes)...
            exit_reason = self.risk.check_exits(self.pair, current_price)
            if exit_reason:
                self._close_trade(current_price, exit_reason)
                self._sync_status(current_price)
                return

            # ...but the strategy only evaluates each CLOSED candle once, exactly
            # as it was backtested (signal at close, execution right after).
            df = self.exchange.fetch_ohlcv(self.pair, self.timeframe, limit=300, closed_only=True)
            candle_ts = df.index[-1]
            if candle_ts != self._last_candle:
                self._last_candle = candle_ts
                self._evaluate(df, current_price)

            self._sync_status(current_price)

        except Exception as e:
            log.error(f"Tick error: {e}", exc_info=True)

    def _evaluate(self, df, price: float):
        result = self.strategy.analyze(df)
        log.info(f"Candle {df.index[-1]} | Signal: {result.signal.value} | {result.reason}")
        trade_log.add_signal(result.signal.value, price, result.reason)

        if result.signal == Signal.BUY and self.pair not in self.risk.positions:
            if self._whales_block_entry(price):
                return
            self._open_long(price, result)
        elif result.signal == Signal.SELL and self.pair in self.risk.positions:
            self._close_trade(price, "strategy_signal")

    def _whales_block_entry(self, price: float) -> bool:
        if not self.whales or self.cfg.WHALE_MODE != "filter":
            return False
        snap = self.whales.snapshot()
        if snap.updated_at and snap.score <= -self.cfg.WHALE_BLOCK_SCORE:
            log.warning(f"BUY blocked by whale filter (score {snap.score:+.2f}, "
                        f"net flow ${snap.flow_usd:,.0f})")
            trade_log.add_signal("BLOCKED", price, f"BUY blocked: whale score {snap.score:+.2f}")
            return True
        return False

    # ----------------------------------------------------------------- status
    def _sync_status(self, current_price: float):
        pos = self.risk.positions.get(self.pair)
        pos_dict = None
        if pos:
            pos_dict = {
                "side": pos.side,
                "entry_price": pos.entry_price,
                "amount": pos.amount,
                "stop_loss": pos.stop_loss,
                "take_profit": pos.take_profit,
                "cost": pos.cost,
                "current_pnl_pct": pos.current_pnl(current_price) * 100,
            }
        whale = None
        if self.whales:
            s = self.whales.snapshot()
            whale = {"score": s.score, "flow_usd": s.flow_usd, "book_imbalance": s.book_imbalance,
                     "top_trader_shift": s.top_trader_shift, "hl_net_usd_1h": s.hl_net_usd_1h,
                     "hl_tracked": s.hl_tracked, "sources_ok": s.sources_ok,
                     "updated_at": s.updated_at}
        extra = {"paper_balance": self.exchange.paper_balances()} if self.dry_run else {}
        trade_log.update_status(
            current_position=pos_dict,
            equity=self.exchange.get_free_balance("USDT"),
            last_price=current_price,
            whale=whale,
            **extra,
        )

    # ----------------------------------------------------------------- orders
    def _open_long(self, price: float, result):
        balance = self.exchange.get_free_balance("USDT")
        custom = result.stop_distance is not None
        if custom:
            amount = self.risk.size_by_risk(balance, price, result.stop_distance,
                                            self.cfg.RISK_PER_TRADE, self.cfg.MAX_ALLOC)
        else:
            amount = self.risk.calculate_order_size(balance, price)
        if amount <= 0:
            log.warning("Insufficient balance to open trade")
            return

        order = self.exchange.place_market_order(self.pair, "buy", amount)
        if not order:
            return
        # Track what was really bought: the average fill and the coins we received
        # (a fee charged in the base coin makes them less than requested).
        fill, got = order["price"], order["amount"]
        if custom:
            tp = fill + result.target_distance if result.target_distance else None
            self.risk.open_position(self.pair, "long", fill, got,
                                    stop_loss=fill - result.stop_distance,
                                    take_profit=tp, custom_exits=True, cost=order["quote"])
        else:
            self.risk.open_position(self.pair, "long", fill, got, cost=order["quote"])

    def _close_trade(self, price: float, reason: str):
        pos = self.risk.positions.get(self.pair)
        if not pos:
            return

        base = self.pair.split("/")[0]
        amount = pos.amount
        if not self.dry_run:
            try:
                held = self.exchange.get_free_balance(base)
            except Exception as e:
                log.error(f"Cannot read {base} balance before closing, trying the full amount: {e}")
                held = amount
            if held < 0.5 * amount:
                log.error(f"Close [{reason}]: only {held:.8f} {base} free of {amount:.8f}; "
                          f"position dropped from the bot (closed outside it?)")
                trade_log.add_signal("NO_BALANCE", price,
                                     f"{reason}: {base} not on the account, position dropped (closed outside the bot?)")
                self.risk.close_position(self.pair)
                return
            amount = min(amount, held)

        order = self.exchange.place_market_order(self.pair, "sell", amount)
        if not order:
            log.error(f"Close [{reason}] failed; the position stays open and will be retried next poll")
            return
        exit_px, sold = order["price"], order["amount"]
        basis = pos.cost * sold / pos.amount if pos.amount else pos.cost
        pnl_usdt = order["quote"] - basis          # fees on both sides included
        pnl_pct = pnl_usdt / basis * 100 if basis else 0.0
        log.info(
            f"Trade closed [{reason}] | Entry: {pos.entry_price:.4f} | "
            f"Exit: {exit_px:.4f} | PnL: {pnl_pct:+.2f}% ({pnl_usdt:+.4f} USDT, fees included)"
        )
        trade_log.add_trade(
            side=pos.side,
            entry_price=pos.entry_price,
            exit_price=exit_px,
            amount=sold,
            pnl_usdt=pnl_usdt,
            pnl_pct=pnl_pct,
            reason=reason,
        )
        self.risk.close_position(self.pair)

    # -------------------------------------------------------------------- run
    def run(self, interval_seconds: Optional[int] = None):
        tf = TF_SECONDS.get(self.timeframe, 3600)
        interval = interval_seconds or min(self.cfg.POLL_SECONDS, tf)

        self.running = True
        trade_log.update_status(poll_seconds=interval)  # panel uses it to detect a silent bot
        if self.whales:
            self.whales.start()
        log.info(f"Bot started. Polling every {interval}s (strategy acts once per closed {self.timeframe} candle).")

        try:
            while self.running:
                self.tick()
                time.sleep(interval)
        except KeyboardInterrupt:
            log.info("Bot stopped by user.")
        finally:
            self.running = False
            if self.whales:
                self.whales.stop()

    def stop(self):
        self.running = False
        log.info("Stop signal sent.")
