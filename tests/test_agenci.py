import json
import re
from pathlib import Path

import numpy as np
import pytest

from agenci import badacz, dane, silnik, sygnaly

KAT = Path(__file__).parent.parent / "agenci"
METODY = [("st", {"mnoznik": 3.0}), ("st_ocena", {"prog": 65}), ("donchian", {"we": 20, "wy": 10}),
          ("ema", {"s": 20, "w": 100}), ("glos", {}), ("rsi_cofniecie", {}), ("momentum", {"okna": [7, 14, 28]})]


def swiece(n=1500, ziarno=1, dryf=0.0):
    g = np.random.default_rng(ziarno)
    c = 100 * np.exp(np.cumsum(g.normal(dryf, 0.01, n)))
    o = np.concatenate([[100], c[:-1]])
    h = np.maximum(o, c) * (1 + g.uniform(0, 0.005, n))
    l = np.minimum(o, c) * (1 - g.uniform(0, 0.005, n))
    t = badacz._ts("2024-01-01") + np.arange(n) * dane.H4
    return np.column_stack([t, o, h, l, c, np.ones(n)])


@pytest.mark.parametrize("metoda,p", METODY)
def test_metody_nie_widza_przyszlosci(metoda, p):
    s = swiece()
    pelne = silnik.cel(metoda, s, p)
    assert len(set(pelne)) > 1
    for k in (600, 901, 1200):
        assert (silnik.cel(metoda, s[:k], p) == pelne[:k]).all()


def test_symulacja_nie_widzi_przyszlosci():
    s = swiece()
    c = silnik.cel("st", s, {})
    a, _, _ = silnik.symuluj(s, c, "BTC")
    b, _, _ = silnik.symuluj(s[:900], c[:900], "BTC")
    assert np.allclose(a[:900], b)


def test_stop_i_koszty():
    # Wejście po 100, stop 3 ATR niżej; krach przebija stop z luką, więc wychodzimy po otwarciu.
    s = np.array([[i, 100, 101, 99, 100, 1] for i in range(40)], float)
    s[30:] = [[i, 80, 81, 79, 80, 1] for i in range(30, 40)]
    c = np.zeros(40, int)
    c[20:] = 1
    zw, ek, tr = silnik.symuluj(s, c, "BTC")
    assert len(tr) == 1
    ile = 0.01 / 6            # ATR 2, stop 6, ryzyko 1%
    k = silnik.PROWIZJA + silnik.POSLIZG["BTC"]
    assert tr[0] == pytest.approx(ile * (-20 - 100 * k - 80 * k), rel=1e-6)
    assert ek[-1] == 0


def test_prog_rosnie_z_liczba_prob():
    assert badacz.prog_t(1) < badacz.prog_t(52) < badacz.prog_t(1000)
    assert badacz.prog_t(52) == pytest.approx(3.10, abs=0.01)


def test_wynik_ma_rozbicie_na_monety_i_nie_siega_poza_podzial():
    widziane = []

    def zrodlo(a):
        s = swiece(4000, ziarno=len(a) + ord(a[0]))
        widziane.append(a)
        return s.tolist()
    p = {"metoda": "ema", "parametry": {"s": 20, "w": 100}, "kierunek": "oba", "interwal": "4h"}
    w = badacz.policz(p, "uczacy", zrodlo)
    assert set(w["aktywa"]) == set(dane.AKTYWA) == set(widziane)

    def skazone(a):
        s = np.array(zrodlo(a))
        s[s[:, 0] >= badacz._ts(badacz.PODZIAL), 1:5] *= 7
        return s.tolist()
    assert badacz.policz(p, "uczacy", skazone) == w


test_wynik_ma_rozbicie_na_monety = test_wynik_ma_rozbicie_na_monety_i_nie_siega_poza_podzial


def test_sprawdzian_tylko_dla_tych_co_przeszly(tmp_path, monkeypatch, capsys):
    slaby = {"t_nadwyzki": 1.0, "transakcje": 500, "pf": 2, "obsuniecie": 0.1, "aktywa_na_plus": 7}
    plik = tmp_path / "r.json"
    plik.write_text(json.dumps({"podzial": badacz.PODZIAL, "proby": {"x": {"wynik": slaby}}, "sprawdziany": {}}))
    monkeypatch.setattr(badacz, "REJESTR", plik)
    badacz.sprawdzian("x")
    assert "Odmowa" in capsys.readouterr().out
    assert json.loads(plik.read_text())["sprawdziany"] == {}


def _odp(syg, t0=1_798_675_200, **inne):
    n = len(syg)
    plots, dane_ = [], {}

    def dodaj(tytul, w):
        i = f"plot_{len(plots)}"
        plots.append({"id": i, "title": tytul})
        dane_[i] = w
    dodaj("czas_swiecy", [(t0 - (n - 1 - k) * sygnaly.H4) * 1000 for k in range(n)])
    for m in sygnaly.MONETY:
        dodaj(f"{m}_syg", syg if m == "BTC" else [0] * n)
        dodaj(f"{m}_emasyg", [0] * n)
        dodaj(f"{m}_cena", [100.0] * n)
    return {"metainfo": {"plots": plots}, "values": {"plots": dane_}}


def test_czytnik_sygnalow():
    t = 1_798_675_200
    w = sygnaly.odczytaj(_odp([-1, 0, 1]), 1, teraz=t + sygnaly.H4 + 600)
    assert [(x["moneta"], x["sygnal"]) for x in w] == [("BTC", "BUY")]
    assert w[0]["zamkniecie"] == "2026-12-31 04:00 UTC"
    assert len(sygnaly.odczytaj(_odp([-1, 0, 1]), 3, teraz=t + sygnaly.H4 + 600)) == 2


def test_czytnik_odrzuca_swiece_w_trakcie():
    t = 1_798_675_200
    with pytest.raises(ValueError, match="nie jest zamknięta"):
        sygnaly.odczytaj(_odp([1]), 1, teraz=t + 600)
    with pytest.raises(ValueError, match="nieświeże"):
        sygnaly.odczytaj(_odp([1]), 1, teraz=t + 5 * sygnaly.H4)


def test_slabe_odwrocenie_konczy_pozycje():
    s = swiece(3000, ziarno=5)
    st, flip = silnik.supertrend(s[:, 2], s[:, 3], s[:, 4])
    w = silnik.cel("st_ocena", s, {"prog": 65})
    assert (w[flip] != -st[flip]).all()      # po odwróceniu nigdy nie zostaje stara pozycja
    assert (w[flip] == 0).any()
    kod = (KAT / "pine" / "straznik7.pine").read_text()
    assert "flip and popPoz != 0 ? 2 * popPoz" in kod


def test_pine_bez_wcietych_plotow():
    wzor = r"^[ \t]+(plot|plotshape|alertcondition|bgcolor)\("
    assert re.search(wzor, "if x\n    plot(close)", re.M) and not re.search(wzor, "x = 1\n\nplot(close)", re.M)
    for f in (KAT / "pine").glob("*.pine"):
        kod = f.read_text()
        assert kod.startswith("//@version=6"), f.name
        assert not re.search(wzor, kod, re.M), f.name


def test_cooldown_liczy_od_zdarzenia():
    kod = (KAT / "pine" / "confluence_v3.pine").read_text()
    assert "if strategy.closedtrades > strategy.closedtrades[1]" in kod


def test_kazdy_blad_ma_przyczyne_i_dzialajacy_test():
    bledy = json.loads((KAT / "bledy.json").read_text())
    assert len({b["id"] for b in bledy}) == len(bledy)
    testy = "\n".join(p.read_text() for p in Path(__file__).parent.glob("test_*.py"))
    for b in bledy:
        assert b["przyczyna_pierwsza"] and b["zasada"], b["id"]
        assert re.search(rf"^(def )?{b['test']}\b", testy, re.M), f"{b['id']}: brak testu {b['test']}"
