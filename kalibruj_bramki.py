"""Offline: ile fałszywych alarmów (szum) i ile trafień (rynki z przewagą) daje każdy zestaw bramek.

Uruchom:  python kalibruj_bramki.py szum.json trend.json mr.json
Pliki to wyniki audyt_bramek.py (--drift 0 --ar 0 / --ar 0.06 / --ar -0.06).
Strategia "powinna" przejść na rynku z przewagą tylko, jeśli jej logika do niego pasuje:
trend (ar>0) -> ema_trend, donchian; powrót do średniej (ar<0) -> rsi_revert.
"""
import json
import sys

PASUJE = {"trend": ("ema_trend", "donchian"), "mr": ("rsi_revert",)}

KANDYDACI = {
    "obecne":          dict(ret=0.0, pf=1.2, tr=20, dd=0.30, hit=0.5, t=None),
    "t>=1.5":          dict(ret=0.0, pf=1.2, tr=20, dd=0.30, hit=0.5, t=1.5),
    "t>=2.0":          dict(ret=0.0, pf=1.2, tr=20, dd=0.30, hit=0.5, t=2.0),
    "t>=2.0,tr>=30":   dict(ret=0.0, pf=1.2, tr=30, dd=0.30, hit=0.5, t=2.0),
    "pf1.3,hit0.6":    dict(ret=0.0, pf=1.3, tr=30, dd=0.30, hit=0.6, t=None),
    "t>=2.5":          dict(ret=0.0, pf=1.2, tr=20, dd=0.30, hit=0.5, t=2.5),
    "t>=2.0,pf1.3":    dict(ret=0.0, pf=1.3, tr=30, dd=0.30, hit=0.6, t=2.0),
}


def ok(m, g):
    return bool(m and m["return"] > g["ret"] and m["profit_factor"] >= g["pf"]
                and m["trades"] >= g["tr"] and m["max_dd"] <= g["dd"]
                and m["fold_hit_rate"] >= g["hit"] and (g["t"] is None or m.get("t_stat", 0) >= g["t"]))


def rate(detail, g, names):
    hits = sum(any(ok(d.get(n), g) for n in names) for d in detail.values())
    return hits / len(detail)


def main(szum, trend, mr):
    S = json.load(open(szum))["detail"]
    T = json.load(open(trend))["detail"]
    M = json.load(open(mr))["detail"]
    allnames = ("ema_trend", "rsi_revert", "donchian")
    print(f"{'zestaw':16} {'fałsz. alarm (szum)':>20} {'moc trend':>10} {'moc MR':>8}")
    for name, g in KANDYDACI.items():
        print(f"{name:16} {rate(S, g, allnames):>19.0%} {rate(T, g, PASUJE['trend']):>10.0%}"
              f" {rate(M, g, PASUJE['mr']):>8.0%}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
