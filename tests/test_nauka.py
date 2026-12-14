import json
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nauka"))
from rozlicz import score  # noqa: E402

T0 = 1796256000  # 2026-12-03 00:00 UTC


def bars(rows):
    t = [T0 + i * 14400 for i in range(len(rows))]
    o, h, l, c = zip(*rows)
    return {"t": t, "o": list(o), "h": list(h), "l": list(l), "c": list(c)}


def plan(**kw):
    p = {"id": "x", "aktywo": "X", "kierunek": "short", "opublikowano": "2026-12-03T00:00:00Z",
         "wazne_do": "2026-12-10T00:00:00Z", "cena_przy_publikacji": 100,
         "strefa": [110, 115], "wyzwalacz": 108, "wejscie": 112, "stop": 120, "tp": [96, 80]}
    p.update(kw)
    return p


def test_no_retest_no_trade():
    b = bars([(100, 105, 95, 100)] * 5)
    assert score(plan(), b)["status"] == "plan się nie uruchomił"


def test_stop_wins_when_same_bar_hits_stop_and_tp():
    # retest+wyzwalacz, wypełnienie limitu, potem świeca z TP i stopem naraz -> stop (konserwatywnie)
    b = bars([(100, 111, 100, 107), (107, 113, 105, 110), (110, 125, 90, 100)])
    r = score(plan(), b)
    assert r["plan"]["R"] == -1.0


def test_limit_only_after_trigger_bar():
    # limit 112 osiągnięty tylko w świecy wyzwalacza -> nie liczy się jako wypełnienie
    b = bars([(100, 113, 100, 107), (107, 108, 95, 96)])
    assert score(plan(), b)["plan"] == "limit się nie wypełnił"


def test_real_eth_case_matches_journal():
    base = Path(__file__).resolve().parents[1] / "nauka"
    p = [x for x in json.loads((base / "prognozy.json").read_text()) if x["aktywo"] == "ETH"][0]
    r = score(p, json.loads((base / p["dane"]).read_text()))
    assert r["plan"] == "limit się nie wypełnił"
    assert r["rynek"]["spelnia_min_2R"] is False


def test_kierunek_brier_and_pending():
    from rozlicz import score_kierunek, podsumuj
    p = {"id": "k", "aktywo": "X", "cena_odniesienia": 100, "rozstrzygniecie": "2026-12-03T04:00:00Z",
         "p_wzrost": 0.7, "p_baza": 0.5}
    assert score_kierunek(p, None)["status"] == "czeka na dane"
    b = bars([(100, 101, 99, 100), (100, 106, 99, 105)])
    w = score_kierunek(p, b)
    assert w["wzrost"] is True and w["brier_model"] == 0.09 and w["brier_moneta"] == 0.25
    s = podsumuj([w])
    assert s["rozliczone_kierunkowe"] == 1 and s["brier_model"] < s["brier_baza"]
