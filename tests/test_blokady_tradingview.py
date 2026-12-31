"""Agenci tradingowi nie mogą składać zleceń, także demo, niezależnie od prefiksu serwera MCP."""
import pathlib

import pytest

AGENCI = sorted((pathlib.Path(__file__).parent.parent / ".claude" / "agents").glob("trading-*.md"))
# Ten sam serwer TradingView ma w sesjach chmurowych identyfikator zamiast nazwy.
PREFIKSY = ("mcp__TradingView__", "mcp__38acf5ec-6fdf-47e9-b989-b93051620785__")
ZAKAZANE = (
    "mcp-tv-place-paper-order",
    "mcp-tv-modify-paper-order",
    "mcp-tv-cancel-paper-orders",
    "mcp-tv-close-paper-positions",
    "mcp-tv-update-paper-position-brackets",
    "mcp-tv-create-paper-account",
    "mcp-tv-initiate-paper-account",
)


def _lista(plik, pole):
    naglowek = plik.read_text(encoding="utf-8").split("---\n")[1]
    linie = [l for l in naglowek.splitlines() if l.startswith(pole + ":")]
    assert len(linie) <= 1, f"{plik.name}: pole {pole} powtórzone"
    return {n.strip() for l in linie for n in l.split(":", 1)[1].split(",")}


def test_sa_pliki_agentow():
    assert len(AGENCI) >= 4


@pytest.mark.parametrize("plik", AGENCI, ids=lambda p: p.stem)
def test_zlecenia_demo_zablokowane_pod_oboma_prefiksami(plik):
    wymagane = {p + n for p in PREFIKSY for n in ZAKAZANE}
    assert not wymagane - _lista(plik, "disallowedTools"), "brak blokad"
    assert not wymagane & _lista(plik, "tools"), "zakazane narzędzie na liście dozwolonych"
