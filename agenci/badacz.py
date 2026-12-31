"""Badacz strategii: testuje pomysły i pamięta KAŻDĄ próbę.

Zasada: im więcej prób, tym wyższa poprzeczka. Bez tego samo szukanie znajduje fałszywych zwycięzców.

  python -m agenci.badacz runda agenci/rundy/001.json   wybór na danych uczących
  python -m agenci.badacz sprawdzian ID                 jednorazowy sprawdzian na danych odłożonych
  python -m agenci.badacz nazywo                        wynik obserwowanych od 2027-01-01 (dane, których nikt nie widział)
  python -m agenci.badacz stan
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist

import numpy as np

from . import dane, silnik

KAT = Path(__file__).parent
REJESTR = KAT / "rejestr_prob.json"
PODZIAL = "2025-07-01"      # ustalony PRZED pierwszym testem; nie przesuwać
NAZYWO = "2027-01-01"       # od tej daty liczy się prawdziwy test w przód
ROZGRZEWKA = 200            # świec przed początkiem okresu, tylko do rozruchu wskaźników
MIN_TRANSAKCJI = 100


def _ts(d):
    return int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp())


def id_proby(p):
    klucz = json.dumps({k: p[k] for k in ("metoda", "parametry", "kierunek", "interwal")}, sort_keys=True)
    return hashlib.sha1(klucz.encode()).hexdigest()[:8]


def wczytaj_rejestr():
    if REJESTR.exists():
        return json.loads(REJESTR.read_text())
    return {"podzial": PODZIAL, "proby": {}, "sprawdziany": {}}


def zapisz_rejestr(r):
    REJESTR.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")


def prog_t(liczba_prob, alfa=0.05):
    """Bonferroni, test jednostronny: próg rośnie z liczbą WSZYSTKICH prób w historii."""
    return NormalDist().inv_cdf(1 - alfa / max(liczba_prob, 1))


def policz(p, okres, zrodlo=None):
    """okres: 'uczacy' (< PODZIAL), 'odlozony' (PODZIAL do NAZYWO) albo 'nazywo' (>= NAZYWO)."""
    granica = _ts(NAZYWO if okres == "nazywo" else PODZIAL)
    portfel, nadwyzki, trans, aktywa = {}, {}, [], {}
    for a in dane.AKTYWA:
        s = (zrodlo or dane.wczytaj)(a)
        s = dane.dzienne(s) if p["interwal"] == "1d" else s
        sw = np.array(s, float)
        if okres == "uczacy":
            sw = sw[sw[:, 0] < granica]     # przyszłość nie trafia nawet do wskaźników
            od = 0
        else:
            if okres == "odlozony":
                sw = sw[sw[:, 0] < _ts(NAZYWO)]
            od = int(np.searchsorted(sw[:, 0], granica))
        c = silnik.cel(p["metoda"], sw, p["parametry"])
        start = max(od, ROZGRZEWKA)
        c = c.copy()
        c[:start] = 0
        zw, ek, tr = silnik.symuluj(sw, c, a, p["kierunek"])
        zw, ek, sw = zw[start:], ek[start:], sw[start:]
        zm = np.concatenate([[0], sw[1:, 4] / sw[:-1, 4] - 1])
        # Nadwyżka ponad stałe trzymanie tej samej średniej ekspozycji: odsiewa zwykłą hossę.
        nad = zw - ek.mean() * zm
        for t, r, n in zip(sw[:, 0], zw, nad):
            d = int(t // 86400)
            portfel.setdefault(d, {}).setdefault(a, []).append(r)
            nadwyzki.setdefault(d, {}).setdefault(a, []).append(n)
        zysk, strata = sum(x for x in tr if x > 0), -sum(x for x in tr if x < 0)
        aktywa[a] = {"zwrot": round(float(np.prod(1 + zw) - 1), 4), "transakcje": len(tr),
                     "pf": round(zysk / strata, 2) if strata else None}
        trans += tr
    dni = sorted(portfel)
    dz = np.array([np.mean([sum(v) for v in portfel[d].values()]) for d in dni])
    nd = np.array([np.mean([sum(v) for v in nadwyzki[d].values()]) for d in dni])
    kap = np.cumprod(1 + dz)
    szczyt = np.maximum.accumulate(np.concatenate([[1], kap]))[1:]
    zysk, strata = sum(x for x in trans if x > 0), -sum(x for x in trans if x < 0)
    return {"dni": len(dni), "zwrot": round(float(kap[-1] - 1), 4),
            "obsuniecie": round(float((1 - kap / szczyt).max()), 4),
            "sharpe": round(float(dz.mean() / dz.std() * 365 ** 0.5), 2) if dz.std() else 0.0,
            "t": round(silnik.t_stat(dz), 2), "t_nadwyzki": round(silnik.t_stat(nd), 2),
            "transakcje": len(trans), "pf": round(zysk / strata, 2) if strata else None,
            "trafnosc": round(sum(x > 0 for x in trans) / len(trans), 3) if trans else None,
            "aktywa_na_plus": sum(v["zwrot"] > 0 for v in aktywa.values()), "aktywa": aktywa}


def rozwin(runda):
    for m in runda["metody"]:
        for par in m["parametry"]:
            for k in runda["kierunki"]:
                for i in runda["interwaly"]:
                    yield {"metoda": m["metoda"], "parametry": par, "kierunek": k, "interwal": i}


def runda(plik):
    r = wczytaj_rejestr()
    assert r["podzial"] == PODZIAL, "Podział danych zmieniony po fakcie. To unieważnia wszystkie próby."
    opis = json.loads(Path(plik).read_text())
    for p in rozwin(opis):
        i = id_proby(p)
        if i not in r["proby"]:
            r["proby"][i] = {**p, "runda": opis["nr"], "wynik": policz(p, "uczacy")}
    zapisz_rejestr(r)
    prog = prog_t(len(r["proby"]))
    lista = sorted(((i, p) for i, p in r["proby"].items() if p["runda"] == opis["nr"]),
                   key=lambda x: -x[1]["wynik"]["t_nadwyzki"])
    print(f"Prób łącznie: {len(r['proby'])}, próg t: {prog:.2f}")
    for i, p in lista:
        w = p["wynik"]
        print(f"{i} {p['metoda']:14}{json.dumps(p['parametry']):28}{p['kierunek']:5}{p['interwal']:3} "
              f"t_nadw {w['t_nadwyzki']:5.2f} t {w['t']:5.2f} PF {w['pf']} zwrot {w['zwrot']:7.1%} "
              f"obs {w['obsuniecie']:5.1%} tr {w['transakcje']:4} na plus {w['aktywa_na_plus']}/7"
              f"{'  PRZECHODZI' if przechodzi(w, prog) else ''}")


def przechodzi(w, prog):
    return (w["t_nadwyzki"] >= prog and w["transakcje"] >= MIN_TRANSAKCJI
            and (w["pf"] or 0) >= 1.2 and w["obsuniecie"] <= 0.30 and w["aktywa_na_plus"] >= 5)


def sprawdzian(i):
    r = wczytaj_rejestr()
    if i in r["sprawdziany"]:
        print("Sprawdzian już był, drugiego nie ma:", json.dumps(r["sprawdziany"][i], ensure_ascii=False))
        return
    p = r["proby"][i]
    if not przechodzi(p["wynik"], prog_t(len(r["proby"]))):
        print("Odmowa: ta próba nie przeszła uczenia. Sprawdzian zużywa dane, więc jest tylko dla tych, które przeszły.")
        return
    w = policz(p, "odlozony")
    r["sprawdziany"][i] = {"data": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                           "przeszla_uczenie": przechodzi(p["wynik"], prog_t(len(r["proby"]))), "wynik": w}
    zapisz_rejestr(r)
    print(json.dumps(r["sprawdziany"][i], ensure_ascii=False, indent=1))


def nazywo():
    r = wczytaj_rejestr()
    for a in dane.AKTYWA:
        s = dane.odswiez(a)
    dni = (s[-1][0] - _ts(NAZYWO)) / 86400
    if dni < 7:
        print(f"Za wcześnie: od {NAZYWO} minęło {max(dni, 0):.0f} dni, potrzeba co najmniej 7.")
        return
    for i in r["sprawdziany"]:
        w = policz(r["proby"][i], "nazywo")
        w.pop("aktywa")
        print(i, r["proby"][i]["metoda"], r["proby"][i]["parametry"], json.dumps(w))


def stan():
    r = wczytaj_rejestr()
    prog = prog_t(len(r["proby"]))
    ok = [i for i, p in r["proby"].items() if przechodzi(p["wynik"], prog)]
    print(f"Prób: {len(r['proby'])}, próg t: {prog:.2f}, przechodzi uczenie: {ok or 'żadna'}, "
          f"sprawdzianów: {len(r['sprawdziany'])}")


if __name__ == "__main__":
    {"runda": runda, "sprawdzian": sprawdzian, "nazywo": nazywo, "stan": stan}[sys.argv[1]](*sys.argv[2:])
