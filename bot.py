import json
import os
import time
from datetime import datetime, timezone
from typing import Optional

from config import Config
from exchange import ExchangeClient
from logger import get_logger
from risk_manager import PAPER_KEY, RiskManager
from strategy import Signal, get_strategy
from trade_log import trade_log
from whales import WhaleWatcher

log = get_logger("TradingBot")

TF_SECONDS = {"1m": 60, "3m": 180, "5m": 300, "15m": 900,
              "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}
BUY_CHECKS, BUY_CHECK_PAUSE = 3, 0.5  # ile razy i co ile sekund pytać o wypełnienie zakupu
BUY_GIVE_UP = 300  # zakup bez ID: tyle sekund udanych odczytów salda bez przyrostu = nie doszedł
NOT_OPEN = ("closed", "canceled", "rejected", "expired")  # statusy ccxt: nic więcej się nie wypełni
BALANCE_TOLERANCE = 0.01  # tyle może brakować przez prowizję w walucie bazowej


class StateModeError(RuntimeError):
    """Plik stanu nie pasuje do trybu (LIVE / DRY_RUN) albo nie wiadomo, z którego pochodzi."""


def state_path_for(base: str, dry_run: bool) -> str:
    """bot_state.json -> bot_state.paper.json / bot_state.live.json: tryby nie dzielą pliku."""
    root, ext = os.path.splitext(base)
    return f"{root}.{'paper' if dry_run else 'live'}{ext}"


class TradingBot:
    _no_balance_alert: Optional[str] = None  # ostatnio zgłoszony brak monet: "locked" / "missing"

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
            paper_fee=cfg.FEE_RATE,
        )

        self.strategy = get_strategy(cfg.STRATEGY, cfg.BEST_PARAMS_FILE)

        self.risk = RiskManager(
            max_position_size=cfg.MAX_POSITION_SIZE,
            stop_loss_pct=cfg.STOP_LOSS_PCT,
            take_profit_pct=cfg.TAKE_PROFIT_PCT,
            max_open_trades=cfg.MAX_OPEN_TRADES,
        )
        self.state_path = state_path_for(cfg.STATE_FILE, self.dry_run)
        self._load_state(cfg.STATE_FILE)  # po restarcie bot pamięta otwartą pozycję

        self.whales: Optional[WhaleWatcher] = None
        if cfg.WHALE_MODE != "off":
            self.whales = WhaleWatcher(
                self.exchange.client, self.pair,
                min_usd=cfg.WHALE_MIN_USD, flow_min_usd=cfg.WHALE_FLOW_MIN_USD,
                poll_s=cfg.WHALE_POLL_SECONDS, addresses=cfg.WHALE_ADDRESSES,
                on_event=trade_log.add_whale_event,
            )

        self.running = False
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

    # ------------------------------------------------------------------ tick
    def tick(self):
        try:
            if self.risk.pending_buy:
                self._settle_buy(self.risk.pending_buy, {"id": self.risk.pending_buy["id"]})

            current_price = self.exchange.fetch_ticker(self.pair)["last"]

            # Stops/targets are checked on every poll (every few seconds-minutes)...
            pos = self.risk.positions.get(self.pair)
            exit_reason = self.risk.check_exits(self.pair, current_price) or (pos and pos.exit_reason)
            if exit_reason:
                self._close_trade(current_price, exit_reason)
                self._sync_status(current_price)
                return

            # ...but the strategy only evaluates each CLOSED candle once, exactly
            # as it was backtested (signal at close, execution right after).
            df = self.exchange.fetch_ohlcv(self.pair, self.timeframe, limit=300, closed_only=True)
            if self._candle_mark(df) != self.risk.last_candle:
                self._evaluate(df, current_price)

            self._sync_status(current_price)

        except Exception as e:
            log.error(f"Tick error: {e}", exc_info=True)

    def _candle_mark(self, df) -> dict:
        return {"pair": self.pair, "timeframe": self.cfg.TIMEFRAME, "strategy": self.cfg.STRATEGY,
                "candle": df.index[-1].isoformat()}

    def _evaluate(self, df, price: float):
        result = self.strategy.analyze(df)
        # Ocenę świecy i zamiar zamknięcia zapisujemy razem, zanim cokolwiek zrobimy. Ubicie procesu
        # po zapisie może zgubić BUY, ale nie powtórzy go po restarcie i nie zgubi SELL.
        if result.signal == Signal.SELL:
            if self.pair in self.risk.positions:
                self.risk.positions[self.pair].exit_reason = "strategy_signal"
            elif self.risk.pending_buy:    # zakup jeszcze niepotwierdzony: zamkniemy, gdy się znajdzie
                self.risk.pending_buy["exit_reason"] = "strategy_signal"
        self.risk.last_candle = self._candle_mark(df)
        saved = self._save_state()
        log.info(f"Candle {df.index[-1]} | Signal: {result.signal.value} | {result.reason}")
        trade_log.add_signal(result.signal.value, price, result.reason)

        if result.signal == Signal.BUY and self.risk.pending_buy:
            log.warning("BUY pominiety: poprzedni zakup nadal nie jest potwierdzony")
        elif result.signal == Signal.BUY and not saved:
            log.error("BUY pominiety: bez zapisu stanu restart moglby kupic drugi raz")
        elif result.signal == Signal.BUY and self.pair not in self.risk.positions:
            if self._whales_block_entry():
                return
            self._open_long(price, result)
        elif result.signal == Signal.SELL and self.pair in self.risk.positions:
            self._close_trade(price, "strategy_signal")

    def _whales_block_entry(self) -> bool:
        if not self.whales or self.cfg.WHALE_MODE != "filter":
            return False
        snap = self.whales.snapshot()
        if snap.updated_at and snap.score <= -self.cfg.WHALE_BLOCK_SCORE:
            log.warning(f"BUY blocked by whale filter (score {snap.score:+.2f}, "
                        f"net flow ${snap.flow_usd:,.0f})")
            trade_log.add_signal("BLOCKED", 0.0, f"whale score {snap.score:+.2f}")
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
                "current_pnl_pct": pos.current_pnl(current_price) * 100,
            }
        whale = None
        if self.whales:
            s = self.whales.snapshot()
            whale = {"score": s.score, "flow_usd": s.flow_usd, "book_imbalance": s.book_imbalance,
                     "top_trader_shift": s.top_trader_shift, "hl_net_usd_1h": s.hl_net_usd_1h,
                     "hl_tracked": s.hl_tracked, "sources_ok": s.sources_ok,
                     "updated_at": s.updated_at}
        trade_log.update_status(
            current_position=pos_dict,
            equity=self.exchange.get_free_balance("USDT"),
            last_price=current_price,
            whale=whale,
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

        held = self.exchange.get_free_balance(self.pair.split("/")[0])
        buy = {"pair": self.pair, "id": None, "amount": amount, "price": price, "held": held,
               "stop_distance": result.stop_distance, "target_distance": result.target_distance}
        if getattr(self.exchange, "dry_run", False):  # na papierze wynik jest zawsze znany
            order = self.exchange.place_market_order(self.pair, "buy", amount)
        else:
            self.risk.pending_buy = buy
            self._save_state()             # przed wysłaniem: ubicie procesu nie może zgubić zakupu
            try:
                order = self.exchange.place_market_order(self.pair, "buy", amount)
            except Exception as e:
                log.error(f"Zakup {self.pair}: wynik zlecenia nieznany ({e}); sprawdzam saldo")
                order = {"id": None}
        if order:
            buy["id"] = order.get("id")
            self._settle_buy(buy, order)
        else:
            self.risk.pending_buy = None   # giełda odmówiła: nic nie kupiono
            self._save_state()

    def _settle_buy(self, buy: dict, order: dict):
        """Otwórz pozycję na faktycznie kupioną ilość. Gdy giełda jej nie podała, pytamy o zlecenie,
        a potem patrzymy, ile monet przybyło. Jeśli i to nic nie mówi, zakup czeka w pliku stanu
        i jest sprawdzany w każdym ticku; do tego czasu bot nie kupuje."""
        for i in range(BUY_CHECKS):
            filled, status = order.get("filled"), order.get("status")
            if status in NOT_OPEN and filled is not None or filled and status != "open":
                break
            if not order.get("id"):
                break                      # nie ma o co pytać; zostaje saldo
            if i:
                time.sleep(BUY_CHECK_PAUSE)
            order = self.exchange.refresh_order(buy["pair"], order)

        filled, status = order.get("filled"), order.get("status")
        if not filled and not (filled == 0 and status in NOT_OPEN):
            unknown = filled is None or status == "open"
            filled = self._bought_by_balance(buy)
            if unknown and not filled:
                if buy["id"] or not self._never_arrived(buy, balance_read=filled is not None):
                    self._report_unconfirmed_buy(buy)
                    return
                msg = (f"od {BUY_GIVE_UP // 60} min saldo {buy['pair'].split('/')[0]} nie rosnie, uznaje, ze "
                       f"zakup nie doszedl do gieldy; bot znow moze kupowac")
                log.warning(f"BUY_DROPPED | {msg}")
                trade_log.add_signal("BUY_DROPPED", buy["price"], msg)

        self.risk.pending_buy = None
        if filled:
            if status == "open":
                log.error(f"Zakup {buy['pair']} nadal otwarty na gieldzie; pozycja obejmuje tylko {filled:.8f}")
            # ccxt zwraca dla zleceń market price=None; faktyczna cena jest w "average"
            fill = order.get("average") or order.get("price") or buy["price"]
            fee = self._order_fee(order, buy["pair"], filled, fill)
            if buy["stop_distance"] is not None:
                tp = fill + buy["target_distance"] if buy["target_distance"] else None
                self.risk.open_position(buy["pair"], "long", fill, filled,
                                        stop_loss=fill - buy["stop_distance"],
                                        take_profit=tp, custom_exits=True, buy_fee=fee)
            else:
                self.risk.open_position(buy["pair"], "long", fill, filled, buy_fee=fee)
            if buy.get("exit_reason") and buy["pair"] in self.risk.positions:
                self.risk.positions[buy["pair"]].exit_reason = buy["exit_reason"]
        else:
            log.warning(f"Zakup {buy['pair']} wypelniony w 0; nie otwieram pozycji")
        self._save_state()

    def _order_fee(self, order: dict, pair: str, amount: float, price: float) -> float:
        """Prowizja zlecenia w walucie kwotowanej: faktyczna, jeśli giełda podała całą w walucie
        kwotowanej lub bazowej; inaczej (brak danych, BNB itp.) według FEE_RATE."""
        base, quote = pair.split("/")
        worth = {quote: 1.0, base: price}
        fees = order.get("fees") or [order.get("fee") or {}]  # ccxt podaje to samo w obu polach
        if all(f.get("cost") is not None and f.get("currency") in worth for f in fees):
            return sum(float(f["cost"]) * worth[f["currency"]] for f in fees)
        return amount * price * self.cfg.FEE_RATE

    def _never_arrived(self, buy: dict, balance_read: bool) -> bool:
        """Zakup bez ID: rezygnujemy po BUY_GIVE_UP sekundach udanych odczytów salda bez przyrostu.
        Nieudany odczyt zaczyna liczenie od nowa: awaria giełdy nie jest dowodem, że zakupu nie było."""
        since = buy.get("empty_since")
        if balance_read and since:
            return time.time() - since >= BUY_GIVE_UP
        buy["empty_since"] = time.time() if balance_read else None
        return False

    def _bought_by_balance(self, buy: dict) -> Optional[float]:
        """Ile monet przybyło od wysłania zakupu; None, gdy salda nie da się odczytać."""
        base = buy["pair"].split("/")[0]
        try:
            gained = self.exchange.get_free_balance(base) - buy["held"]
        except Exception as e:             # zakup już wysłany: błąd odczytu nie może go zgubić
            log.warning(f"Nie udalo sie odczytac salda {base}: {e}")
            return None
        if gained <= buy["amount"] * BALANCE_TOLERANCE:
            return 0.0
        log.warning(f"Gielda nie podala wypelnienia zakupu; z salda wynika {gained:.8f} {base}")
        return min(gained, buy["amount"])

    def _report_unconfirmed_buy(self, buy: dict):
        first = not buy.get("reported")
        buy["reported"] = True
        self.risk.pending_buy = buy
        self._save_state()
        if not first:
            return                         # zgłoszone; bez powtarzania w każdym ticku
        what = f"{buy['amount']:.8f} {buy['pair']}"
        if buy["id"]:
            msg = (f"gielda przyjela zakup {what} (ID {buy['id']}), ale nie podaje wypelnienia; sprawdzam "
                   f"w kazdym ticku i do tego czasu nie kupuje. Jesli zakupu nie bylo, zatrzymaj bota "
                   f"i usun _pending_buy z pliku {self.state_path}")
        else:
            msg = (f"wyslano zakup {what}, ale gielda nie odpowiedziala (brak ID zlecenia), wiec nie wiadomo, "
                   f"czy doszedl. Nie kupuje ponownie. Gdy monety pojawia sie na koncie, otworze pozycje ze "
                   f"stopem; jesli saldo nie wzrosnie przez {BUY_GIVE_UP // 60} min, uznam, ze zakupu nie bylo")
        log.error(f"UNCONFIRMED_BUY | {msg}")
        trade_log.add_signal("UNCONFIRMED_BUY", buy["price"], msg)

    def _load_state(self, old_path: str):
        """Wczytaj stan swojego trybu. `old_path` to wspólny plik starszych wersji: tylko go
        czytamy, nigdy nie zapisujemy ani nie kasujemy."""
        use_old = not os.path.exists(self.state_path) and os.path.exists(old_path)
        if self.dry_run:
            if use_old:
                log.warning(f"Pierwszy start z osobnym plikiem DRY_RUN: czytam {old_path}, "
                            f"zapisywac bede do {self.state_path}")
            paper = self.risk.load(old_path if use_old else self.state_path)
            self.exchange.restore_paper(paper, self.risk.positions)
            return

        path = old_path if use_old else self.state_path
        if not os.path.exists(path):
            return
        with open(path) as f:
            data = json.load(f)
        if use_old:
            if data and PAPER_KEY not in data:
                paper_path = state_path_for(old_path, True)
                aside = f"{old_path}.stary" if os.path.exists(paper_path) else paper_path
                raise StateModeError(
                    f"Bot LIVE nie wystartowal: {old_path} ma otwarta pozycje ({', '.join(data)}), ale nie "
                    f"wiadomo, czy prawdziwa, czy papierowa. Nikt teraz nie pilnuje jej stopa. Sprawdz na "
                    f"gieldzie. Prawdziwa: zmien nazwe pliku na {self.state_path}. "
                    f"Papierowa: zmien nazwe pliku na {aside}. Potem uruchom bota ponownie.")
            if data:
                log.warning(f"{old_path} pochodzi z DRY_RUN; w LIVE go pomijam")
            return
        if PAPER_KEY in data:
            raise StateModeError(
                f"Bot LIVE nie wystartowal: {path} zawiera stan papierowy (DRY_RUN). Przenies ten plik "
                f"gdzie indziej, a jesli masz prawdziwa pozycje, przywroc jej wlasciwy plik stanu.")
        self.risk.load(path)

    def _save_state(self) -> bool:
        try:
            paper = self.exchange.paper if getattr(self.exchange, "dry_run", False) else None
            self.risk.save(self.state_path, paper)
            return True
        except OSError as e:
            log.error(f"Nie udalo sie zapisac stanu: {e}")
            return False

    def _close_trade(self, price: float, reason: str):
        pos = self.risk.positions.get(self.pair)
        if not pos:
            return

        # Prowizja pobrana w walucie bazowej zmniejsza saldo: sprzedajemy tyle, ile realnie jest.
        # Błąd odczytu salda leci wyżej do tick(): pozycja zostaje, próba wraca przy następnym ticku.
        base = self.pair.split("/")[0]
        held = self.exchange.get_free_balance(base)
        amount = min(pos.amount, held)
        order = self._find_unconfirmed_sale(pos, base, held)
        if order:
            held, amount = pos.sell_try["held"], pos.sell_try["amount"]  # stan sprzed tamtej próby
        short = held < pos.amount * (1 - BALANCE_TOLERANCE)
        if not order and short and self.exchange.sellable_amount(self.pair, amount, price) <= 0:
            self._report_no_balance(pos, base, held, price, reason)
            return

        if not order:
            pos.sell_try = {"amount": amount, "held": held}
            self._save_state()             # przed wysłaniem: przerwana próba nie może sprzedać dwa razy
            try:
                order = self.exchange.place_market_order(self.pair, "sell", amount)
            except Exception as e:
                log.error(f"Zamkniecie {self.pair} ({reason}): wynik zlecenia nieznany ({e}); "
                          f"przy nastepnym ticku sprawdze saldo i w razie potrzeby ponowie")
                return
        if not order:
            pos.sell_try = None            # giełda odmówiła: nic nie sprzedano
            self._save_state()
            log.error(f"Zamkniecie {self.pair} nieudane ({reason}); ponowie przy nastepnym ticku")
            return
        sold = order.get("filled")
        if sold is None:  # część giełd zwraca samo ID; zlecenie market przyjęte = zakładamy całość
            sold = order.get("amount") or amount
            log.warning(f"Gielda nie podala wypelnionej ilosci; przyjmuje {sold:.8f} {base}")
        if sold <= 0:
            log.error(f"Zamkniecie {self.pair} ({reason}): sprzedano 0 {base}; pozycja zostaje")
            return
        self._no_balance_alert = None

        price = order.get("average") or order.get("price") or price
        left = max(0.0, amount - sold)
        if short:
            left = pos.amount - sold       # brakujących monet nie sprzedaliśmy: nadal je śledzimy
        elif left > 0:
            left = self.exchange.sellable_amount(self.pair, left, price)  # pył po zaokrągleniu = koniec
        pos.sell_try = None                # dopiero tu: błąd sieci wyżej nie może zgubić tej sprzedaży

        # Prowizja kupna przypada na sprzedaną część; przy pełnym zamknięciu na to, co jej zostało.
        # Pobrana w monetach zmniejszyła `sold`, a jej koszt jest w buy_fee, więc liczy się raz.
        buy_fee = pos.buy_fee
        if buy_fee is None:                # pozycja ze starego pliku stanu
            buy_fee = pos.entry_price * pos.amount * self.cfg.FEE_RATE
        fee_part = buy_fee * min(1.0, sold / pos.amount) if left > 0 else buy_fee
        pos.buy_fee = buy_fee - fee_part
        fees = fee_part + self._order_fee(order, self.pair, sold, price)
        pnl_usdt = (price - pos.entry_price) * sold - fees
        pnl_pct = pnl_usdt / (pos.entry_price * sold + fee_part) * 100
        log.info(
            f"Trade closed [{reason}] | Entry: {pos.entry_price:.4f} | "
            f"Exit: {price:.4f} | Amount: {sold:.8f} | PnL netto: {pnl_pct:+.2f}% "
            f"({pnl_usdt:+.4f} USDT, prowizje {fees:.4f})"
        )
        trade_log.add_trade(
            side=pos.side,
            entry_price=pos.entry_price,
            exit_price=price,
            amount=sold,
            pnl_usdt=pnl_usdt,
            pnl_pct=pnl_pct,
            reason=reason,
            fee_usdt=fees,
        )

        if left > 0:
            pos.amount, pos.cost = left, pos.entry_price * left
            log.error(f"Zamkniecie {self.pair} czesciowe: sprzedano {sold:.8f}, zostaje {left:.8f} {base}")
        else:
            self.risk.close_position(self.pair)
        self._save_state()

    def _find_unconfirmed_sale(self, pos, base: str, held: float) -> Optional[dict]:
        """Czy poprzednia sprzedaż bez znanego wyniku (timeout, restart w trakcie) jednak przeszła?
        Poznajemy to po ubytku monet; ponowienie mogłoby sprzedać inne monety z tego konta."""
        last = pos.sell_try
        if not last or last["held"] - held <= last["amount"] * BALANCE_TOLERANCE:
            return None
        gone = last["held"] - held - self.exchange.get_locked_balance(base)
        if gone <= last["amount"] * BALANCE_TOLERANCE:
            return None                    # monety są, tylko zablokowane
        sold = min(gone, last["amount"])
        log.warning(f"Poprzednia sprzedaz {self.pair} jednak przeszla: ubylo {sold:.8f} {base}. "
                    f"Cena sprzedazy nieznana, wynik licze po biezacej")
        return {"filled": sold}

    def _report_no_balance(self, pos, base: str, held: float, price: float, reason: str):
        """Nie ma czego sprzedać. Nie wysyłamy zlecenia i nie zmyślamy PnL, ale pozycji też nie
        kasujemy: zero wolnych monet może znaczyć zlecenie oczekujące, inny portfel albo niepełną
        odpowiedź giełdy, a skasowanie zdjęłoby stop i pozwoliło kupić drugi raz.
        Gdy monety wrócą, następny tick sprzeda je normalnie."""
        locked = self.exchange.get_locked_balance(base)
        kind = "locked" if locked > 0 else "missing"
        if self._no_balance_alert == kind:
            return                         # zgłoszone; bez powtarzania w każdym ticku
        self._no_balance_alert = kind
        why = (f"{locked:.8f} {base} jest zablokowane (zlecenie oczekujace?), anuluj je na gieldzie"
               if locked > 0 else
               f"na koncie nie ma tylu {base}; jesli sprzedales je poza botem, zatrzymaj bota "
               f"i usun {self.pair} z pliku {self.state_path}")
        msg = f"{reason}: wolne {held:.8f} z {pos.amount:.8f} {base}, sprzedaz wstrzymana; {why}"
        log.error(f"NO_BALANCE {self.pair} | {msg}")
        trade_log.add_signal("NO_BALANCE", price, msg)

    # -------------------------------------------------------------------- run
    def run(self, interval_seconds: Optional[int] = None):
        tf = TF_SECONDS.get(self.timeframe, 3600)
        interval = interval_seconds or min(self.cfg.POLL_SECONDS, tf)

        self.running = True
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
