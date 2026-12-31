#!/usr/bin/env bash
# Caly cykl dnia na zywo: rozliczenie wczoraj, dane, xG, kursy, typy, raport na Telegram.
# DRY=1 ./run_daily.sh: bez wysylki raportu (test).
# Blad dowolnego kroku = alert na Telegram z nazwa kroku (i dalsze kroki, ktore maja sens).
cd "$(dirname "$0")"
set -a; [ -f .env ] && . ./.env; set +a
PY=.venv/bin/python
LOG=live/daily_$(date -u +%F).log
mkdir -p live
fail() {
  echo "BLAD: $1" >> "$LOG"
  [ -n "$TELEGRAM_BOT_TOKEN" ] && curl -sS -o /dev/null "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage" \
    --data-urlencode "chat_id=$TELEGRAM_CHAT_ID" --data-urlencode "text=TYPER alarm: krok '$1' nie powiodl sie ($(date -u +%F\ %H:%M) UTC). Log: $LOG"
}
step() { echo "== $1 $(date -u +%T)" >> "$LOG"; shift; "$@" >> "$LOG" 2>&1; }
save_history() {   # tylko katalog history/, na biezaca galaz; [skip ci]: same dane
  $PY cli.py history export || return 1
  [ -n "$DRY" ] && return 0
  git add history && { git diff --cached --quiet -- history && return 0; }
  git commit -q -m "data(typer): historia typow $(date -u +%F) [skip ci]" -- history && git push -q origin HEAD
}
need_keys() { for k in ODDS_API_KEY TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID; do [ -n "${!k}" ] || { echo "BLAD: brak zmiennej $k (ustawienia srodowiska)" | tee -a "$LOG"; return 1; }; done; }
ensure_venv() {    # znacznik = kopia requirements.txt z ostatniej UDANEJ instalacji; brak lub roznica = instalujemy
  local ok=.venv/.requirements.ok
  [ -x $PY ] && cmp -s requirements.txt "$ok" && return 0
  rm -f "$ok"      # przed pip: przerwana instalacja nie moze zostawic starego znacznika
  # `show`, nie `--version`: pip urwany w polowie rozpakowania podaje wersje, ale niczego nie zainstaluje
  $PY -m pip show -q pip >/dev/null 2>&1 || step venv python3 -m venv .venv || return 1
  step pip $PY -m pip install -q -r requirements.txt && cp requirements.txt "$ok"
}
main() {           # cale cialo w funkcji: git pull moze podmienic ten plik w trakcie
need_keys || exit 2
[ -z "$DRY" ] && { step pull git pull -q --ff-only origin "$(git branch --show-current)" || fail pull; }
# nowy kontener: brak srodowiska Pythona -> budujemy; dane pobierze fetch, typy wroca z history/
ensure_venv || { fail venv; exit 1; }
step history_restore $PY cli.py history restore || { fail history_restore; exit 1; }
step settle   $PY cli.py settle   || fail settle
step fetch    $PY cli.py fetch    || { fail fetch; exit 1; }
step snapshot $PY cli.py snapshot || fail snapshot
step predict  $PY cli.py predict  || { fail predict; exit 1; }
if [ -n "$DRY" ]; then step report $PY cli.py report || fail report; else step report $PY cli.py report --send || fail report; fi
[ "$(date -u +%u)" = "1" ] && { step learn $PY cli.py learn $([ -z "$DRY" ] && echo --send) || fail learn; }   # poniedzialek: przeglad tygodniowy
step history_save save_history || fail history_save
echo "== koniec $(date -u +%T)" >> "$LOG"
exit 0
}
main
