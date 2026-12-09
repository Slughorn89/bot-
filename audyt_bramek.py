#!/usr/bin/env python3
"""Audyt bramek jakości: jak często CZYSTY SZUM przechodzi walk-forward + bramki?

Na losowym spacerze nie ma żadnej przewagi, więc każde "PASS" to fałszywy alarm.
Jeśli fałszywe alarmy zdarzają się częściej niż w kilku procentach prób, bramki są za
luźne i bot mógłby handlować na przypadkowym wyniku.

    python audyt_bramek.py --seeds 30 --timeframe 4h --days 1095
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor

from data import synthetic
from optimize import GATES, Evaluator, passes, walk_forward
from signals import STRATEGIES
from backtest import TF_SECONDS


def one_seed(args):
    seed, tf, days, train_d, test_d, min_trades, gates, drift, ar = args
    df = synthetic(days, tf, seed=seed, drift=drift, ar=ar)
    df.attrs["tf"] = tf
    per_day = 86_400 / TF_SECONDS[tf]
    out = {}
    for name in STRATEGIES:
        ev = Evaluator(df, name, 0.02, 0.5, 0.001, 0.0002)
        o = walk_forward(ev, int(train_d * per_day), int(test_d * per_day), min_trades)
        out[name] = None if not o else {k: o[k] for k in ("return", "max_dd", "profit_factor",
                                                           "trades", "fold_hit_rate", "t_stat")}
        out[name + "_pass"] = bool(o) and passes(o, gates)
    return seed, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--timeframe", default="4h")
    ap.add_argument("--days", type=int, default=1095)
    ap.add_argument("--train-days", type=int, default=365)
    ap.add_argument("--test-days", type=int, default=90)
    ap.add_argument("--min-trades", type=int, default=15)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--drift", type=float, default=0.0, help="0 = czysty szum")
    ap.add_argument("--ar", type=float, default=0.0, help=">0 rynek trendowy (prawdziwa przewaga)")
    ap.add_argument("--out", default="audyt_bramek.json")
    a = ap.parse_args()
    jobs = [(s, a.timeframe, a.days, a.train_days, a.test_days, a.min_trades, GATES, a.drift, a.ar)
            for s in range(1, a.seeds + 1)]
    with ProcessPoolExecutor(a.workers) as pool:
        res = dict(pool.map(one_seed, jobs))
    any_pass = sum(any(v[n + "_pass"] for n in STRATEGIES) for v in res.values())
    per = {n: sum(v[n + "_pass"] for v in res.values()) for n in STRATEGIES}
    print(f"Rynki syntetyczne: {a.seeds} (drift={a.drift}, ar={a.ar}). Bramki GATES={GATES}")
    print(f"PASS (choć jedna strategia): {any_pass}/{a.seeds} = {any_pass / a.seeds:.0%}")
    for n, k in per.items():
        print(f"  {n:<12} {k}/{a.seeds}")
    json.dump({"gates": GATES, "drift": a.drift, "ar": a.ar, "seeds": a.seeds, "any_pass": any_pass, "per_strategy": per,
               "detail": res}, open(a.out, "w"), indent=2, default=str)


if __name__ == "__main__":
    main()
