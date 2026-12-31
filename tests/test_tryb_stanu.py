"""Regresje: DRY_RUN i LIVE nie mogą wczytać nawzajem swoich pozycji."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from test_saldo_pozycji import PAIR, FakeCcxt, buy_on_paper, entry, journal, live_bot, make_bot  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
POS = {"pair": PAIR, "side": "long", "entry_price": 100.0, "amount": 2.0,
       "stop_loss": 98.0, "take_profit": 104.0, "cost": 200.0}


def files(tmp_path):
    return {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.name.startswith("state")}


def test_paper_position_is_not_loaded_in_live(tmp_path, journal):
    buy_on_paper(make_bot(tmp_path, True, FakeCcxt({}, price=100.0)))
    before = files(tmp_path)
    client = FakeCcxt({"BTC": entry(5.0)})                    # prawdziwe monety użytkownika
    bot = make_bot(tmp_path, False, client)
    assert bot.risk.positions == {}
    assert files(tmp_path) == before
    assert PAIR in make_bot(tmp_path, True, FakeCcxt({})).risk.positions   # papier nadal jest


def test_live_position_is_not_loaded_in_dry_run(tmp_path, journal):
    live_bot(tmp_path, FakeCcxt({"BTC": entry(1.0)}))
    paper = make_bot(tmp_path, True, FakeCcxt({}, price=100.0))
    assert paper.risk.positions == {} and paper.exchange.paper == {"USDT": 1000.0}
    buy_on_paper(paper)
    assert make_bot(tmp_path, False, FakeCcxt({})).risk.positions[PAIR].amount == 1.0


def test_live_refuses_old_file_of_unknown_mode(tmp_path, journal):
    (tmp_path / "state.json").write_text(json.dumps({PAIR: POS}))
    before = files(tmp_path)
    with pytest.raises(RuntimeError) as e:
        make_bot(tmp_path, False, FakeCcxt({}))
    assert PAIR in str(e.value) and "state.live.json" in str(e.value) and "state.paper.json" in str(e.value)
    assert files(tmp_path) == before
    # wykonanie instrukcji: prawdziwa pozycja -> zmiana nazwy
    (tmp_path / "state.json").rename(tmp_path / "state.live.json")
    assert PAIR in make_bot(tmp_path, False, FakeCcxt({})).risk.positions


def test_live_ignores_old_file_marked_as_paper(tmp_path, journal):
    (tmp_path / "state.json").write_text(json.dumps({PAIR: POS, "_paper": {"USDT": 800.0, "BTC": 2.0}}))
    before = files(tmp_path)
    assert make_bot(tmp_path, False, FakeCcxt({})).risk.positions == {}
    assert files(tmp_path) == before


def test_live_refuses_paper_state_under_live_name(tmp_path, journal):
    (tmp_path / "state.live.json").write_text(json.dumps({"_paper": {"USDT": 800.0}}))
    with pytest.raises(RuntimeError, match="papierowy"):
        make_bot(tmp_path, False, FakeCcxt({}))


def test_dry_run_reads_old_file_but_never_writes_it(tmp_path, journal):
    (tmp_path / "state.json").write_text(json.dumps({PAIR: POS}))
    before = (tmp_path / "state.json").read_bytes()
    make_bot(tmp_path, True, FakeCcxt({}, price=90.0)).tick()          # stop: zamknięcie i zapis
    assert (tmp_path / "state.json").read_bytes() == before
    assert make_bot(tmp_path, True, FakeCcxt({})).risk.positions == {}  # nie wraca ze starego pliku


@pytest.mark.parametrize("script", ["main.py", "dashboard.py"])
def test_entry_points_stop_with_clear_message(tmp_path, script):
    state = tmp_path / "state.json"
    state.write_text(json.dumps({PAIR: POS}))
    env = {"PATH": "", "DRY_RUN": "false", "API_KEY": "x", "API_SECRET": "x", "WHALE_MODE": "off",
           "EXCHANGE": "binance", "STRATEGY": "MA_CROSSOVER", "STATE_FILE": str(state),
           "HTTPS_PROXY": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9"}
    try:
        r = subprocess.run([sys.executable, "-B", str(ROOT / script)] + (["--port", "0"] if "dash" in script else []),
                           cwd=tmp_path, env=env, capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        pytest.fail("bot LIVE wystartował mimo pozycji nieznanego pochodzenia")
    assert r.returncode == 1
    assert "nie wystartowal" in r.stderr and "Traceback" not in r.stderr
