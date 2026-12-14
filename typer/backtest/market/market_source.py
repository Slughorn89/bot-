"""Wpis 37: ktore zrodlo "rynku" przewiduje najlepiej w chwili typu (wszystkie kursy SPRZED meczu, z jednej
chwili zbierania football-data.co.uk): Bet365 (dzis uzywany w blendzie), srednia rynku (konsensus, Avg*/BbAv*),
Pinnacle (PS*), oraz srednia z Bet365 i Pinnacle po usunieciu marzy. Metryka: log loss 1X2 (marza Shina) i O/U 2.5
(potegowa) na tych samych meczach, sparowany bootstrap roznicy wzgledem Bet365.
Ustalone przed uruchomieniem: walidacja 2018-07-01..2025-06-30, holdout od 2025-07-01 (gdzie sa kolumny).
Uzycie: python backtest/market/market_source.py"""
import io
import json
import sys
import warnings

sys.path.insert(0, ".")
warnings.filterwarnings("ignore")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from typer import config  # noqa: E402
from typer.betting.devig import devig_rows  # noqa: E402
from typer.ingest import footballdata_uk as fd  # noqa: E402
from typer.metrics.scores import paired_diff_ci  # noqa: E402

LEAGUES = ["E0", "D1", "F1", "I1", "SP1"]
SEASONS = [f"{y}-{str(y + 1)[2:]}" for y in range(2018, 2027)]
SRC = {  # zrodlo -> (kolumny 1X2 w kolejnosci preferencji, kolumny O/U)
    "b365": ([["B365H", "B365D", "B365A"]], [["B365>2.5", "B365<2.5"]]),
    "avg": ([["AvgH", "AvgD", "AvgA"], ["BbAvH", "BbAvD", "BbAvA"]], [["Avg>2.5", "Avg<2.5"], ["BbAv>2.5", "BbAv<2.5"]]),
    "pinnacle": ([["PSH", "PSD", "PSA"]], [["P>2.5", "P<2.5"]]),
}


def pick(df, cands):
    for cols in cands:
        if all(c in df.columns for c in cols):
            return df[cols].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    return np.full((len(df), len(cands[0][0]) if isinstance(cands[0], list) else 3), np.nan)


def load():
    parts = []
    for lg in LEAGUES:
        code = config.leagues()[lg]["fduk"]["code"]
        for s in SEASONS:
            try:
                raw = fd.download_season(code, s)
            except Exception:
                continue
            df = pd.read_csv(io.StringIO(raw.decode("utf-8-sig", errors="replace")), on_bad_lines="skip")
            if "FTHG" not in df:
                continue
            df = df.dropna(subset=["FTHG", "FTAG"]).copy()
            df["league"], df["season"] = lg, s
            df["date"] = pd.to_datetime(df["Date"], dayfirst=True, errors="coerce")
            parts.append(df)
    return pd.concat(parts, ignore_index=True)


def ll(P, y):
    return -np.log(np.clip(P[np.arange(len(y)), y], 1e-12, 1))


if __name__ == "__main__":
    dv = config.model_params().get("devig", {}).get("wziety", {"1X2": "shin", "OU2.5": "power"})
    df = load()
    y1 = np.select([df.FTHG > df.FTAG, df.FTHG == df.FTAG], [0, 1], 2)
    yo = np.where(df.FTHG + df.FTAG > 2.5, 0, 1)
    P = {k: (devig_rows(pick(df, v[0]), dv["1X2"]), devig_rows(pick(df, v[1]), dv["OU2.5"])) for k, v in SRC.items()}
    P["b365+pinnacle"] = tuple(np.exp((np.log(P["b365"][i]) + np.log(P["pinnacle"][i])) / 2) for i in (0, 1))
    P["b365+pinnacle"] = tuple(x / x.sum(1, keepdims=True) for x in P["b365+pinnacle"])
    out = {}
    for per, mask in (("walidacja", (df.date >= "2018-07-01") & (df.date <= "2025-06-30")),
                      ("holdout", df.date >= "2025-07-01")):
        out[per] = {}
        for mk, idx, y in (("1X2", 0, y1), ("OU2.5", 1, yo)):
            ok = mask.to_numpy() & np.all([np.isfinite(P["b365"][idx]).all(1)] +
                                          [np.isfinite(P[k][idx]).all(1) for k in ("avg",)], axis=0)
            base = ll(P["b365"][idx][ok], y[ok])
            res = {"n": int(ok.sum()), "b365": float(base.mean())}
            for k in ("avg", "pinnacle", "b365+pinnacle"):
                okk = ok & np.isfinite(P[k][idx]).all(1)
                if okk.sum() < 100:
                    res[k] = None
                    continue
                d = ll(P[k][idx][okk], y[okk]) - ll(P["b365"][idx][okk], y[okk])
                res[k] = paired_diff_ci(d)
            out[per][mk] = res
            print(per, mk, "n", res["n"], "b365", round(res["b365"], 5), {k: None if res[k] is None else
                  (round(res[k]["mean"], 5), tuple(round(x, 5) for x in res[k]["ci95"]), res[k]["n"])
                  for k in ("avg", "pinnacle", "b365+pinnacle")}, flush=True)
    json.dump(out, open("backtest/market/market_source.json", "w"), indent=1, default=float)
