"""run_daily.sh: budowa .venv. Wszystko na atrapach (python3, pip, cli.py, git, curl) w tmp_path: zero sieci, zero kluczy."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "run_daily.sh"

# Atrapa pip: sterowana plikiem pip_mode (ok / fail / kill = ubicie calego cyklu w polowie instalacji).
PIP = """#!/bin/bash
echo pip >> calls
case "$(cat pip_mode)" in
  fail) rm -f .venv/packages; exit 1;;
  kill) rm -f .venv/packages; kill -9 $PPID; exit 1;;
esac
cp requirements.txt .venv/packages
"""
# Atrapa .venv/bin/python: cli.py dziala tylko, gdy zainstalowane pakiety zgadzaja sie z requirements.txt.
VENV_PY = """#!/bin/bash
if [ "$1 $2" = "-m pip" ]; then
  [ -x .venv/bin/pip ] || exit 1
  [ "$3" = "--version" ] && exit 0
  [ -e .venv/pip_urwany ] && exit 1
  [ "$3" = "show" ] && exit 0
  exec .venv/bin/pip "${@:3}"
fi
cmp -s requirements.txt .venv/packages || { echo "ModuleNotFoundError"; exit 1; }
echo "$*" >> calls
"""
# Atrapa systemowego python3: tylko `-m venv .venv`; venv_mode=kill przerywa przed instalacja pip,
# venv_mode=half w jej polowie (pip --version dziala, ale pip install juz nie).
PYTHON3 = """#!/bin/bash
[ "$1 $2 $3" = "-m venv .venv" ] || exit 9
echo venv >> calls
mkdir -p .venv/bin; cp fake/venv_python .venv/bin/python
[ "$(cat venv_mode)" = "kill" ] && { kill -9 $PPID; exit 1; }
cp fake/pip .venv/bin/pip
[ "$(cat venv_mode)" = "half" ] && { touch .venv/pip_urwany; kill -9 $PPID; exit 1; }
rm -f .venv/pip_urwany
"""


def _exe(path, text):
    path.write_text(text)
    path.chmod(0o755)


class Box:
    def __init__(self, d):
        self.d = d
        (d / "fake").mkdir()
        (d / "bin").mkdir()
        shutil.copy(SCRIPT, d / "run_daily.sh")
        (d / "requirements.txt").write_text("a==1\n")
        _exe(d / "fake/venv_python", VENV_PY)
        _exe(d / "fake/pip", PIP)
        _exe(d / "bin/python3", PYTHON3)
        for name in ("git", "curl"):                       # nic nie wychodzi na zewnatrz
            _exe(d / "bin" / name, "#!/bin/bash\nexit 0\n")
        self.mode()

    def mode(self, pip="ok", venv="ok"):
        (self.d / "pip_mode").write_text(pip)
        (self.d / "venv_mode").write_text(venv)

    def run(self):
        """Jeden cykl (DRY=1); zwraca (kod wyjscia, ile razy venv, ile razy pip, czy cykl doszedl do predict)."""
        calls = self.d / "calls"
        calls.write_text("")
        env = dict(PATH=f"{self.d / 'bin'}:/usr/bin:/bin", DRY="1", HOME=str(self.d),
                   ODDS_API_KEY="x", TELEGRAM_BOT_TOKEN="x", TELEGRAM_CHAT_ID="x")
        code = subprocess.run(["bash", "run_daily.sh"], cwd=self.d, env=env, capture_output=True, timeout=60).returncode
        got = calls.read_text().splitlines()
        return code, got.count("venv"), got.count("pip"), "cli.py predict" in got


@pytest.fixture
def box(tmp_path):
    assert not os.path.exists(tmp_path / ".env")
    return Box(tmp_path)


def test_udana_instalacja_nie_jest_powtarzana(box):
    assert box.run() == (0, 1, 1, True)
    assert box.run() == (0, 0, 0, True)


@pytest.mark.parametrize("how", ["fail", "kill"])
def test_nieudany_lub_przerwany_pip_jest_powtarzany(box, how):
    box.mode(pip=how)
    code, _, pip, predict = box.run()
    assert code != 0 and pip == 1 and not predict
    box.mode()
    assert box.run() == (0, 0, 1, True)
    assert box.run() == (0, 0, 0, True)


@pytest.mark.parametrize("how", ["kill", "half"])
def test_przerwane_tworzenie_venv_jest_powtarzane(box, how):
    box.mode(venv=how)
    assert box.run()[0] != 0
    box.mode()
    assert box.run() == (0, 1, 1, True)


def test_zmiana_requirements_doinstalowuje(box):
    box.run()
    (box.d / "requirements.txt").write_text("a==2\n")
    assert box.run() == (0, 0, 1, True)
    assert box.run() == (0, 0, 0, True)


def test_cofniecie_requirements_po_nieudanej_aktualizacji_tez_doinstalowuje(box):
    box.run()
    (box.d / "requirements.txt").write_text("a==2\n")
    box.mode(pip="fail")
    assert box.run()[0] != 0
    (box.d / "requirements.txt").write_text("a==1\n")
    box.mode()
    assert box.run() == (0, 0, 1, True)


def test_istniejace_sprawne_venv_bez_znacznika_nie_jest_budowane_od_nowa(box):
    """Srodowisko sprzed tej zmiany: jedno sprawdzenie przez pip, bez ponownego `python3 -m venv`."""
    subprocess.run(["bash", "-c", "mkdir -p .venv/bin; cp fake/venv_python .venv/bin/python; cp fake/pip .venv/bin/pip;"
                                  "cp requirements.txt .venv/packages; touch .venv/moje"], cwd=box.d, check=True)
    assert box.run() == (0, 0, 1, True)
    assert (box.d / ".venv/moje").exists()
    assert box.run() == (0, 0, 0, True)
