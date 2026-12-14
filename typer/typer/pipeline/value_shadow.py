"""Pomiar na zywo, w cieniu, strategii z wpisu 36: kurs Betclic sprzed meczu przebija uczciwy kurs Pinnacle
z TEGO SAMEGO zapytania The Odds API. Nic nie stawiamy: zapisujemy kandydatow, a po meczu liczymy CLV wzgledem
ostrego zamkniecia (settle.closing_odds) oraz wynik z polskim podatkiem 12%. To jedyny prawdziwy holdout tej
strategii (football-data od 2025/26 nie podaje Pinnacle sprzed meczu).
Ustalone z gory (wpis 36): prog przewagi 2%, rynki 1X2 i O/U 2.5, jeden kandydat na mecz i rynek."""
from __future__ import annotations

import numpy as np
import pandas as pd
import sqlalchemy as sa

from typer import config
from typer.betting.devig import devig_rows
from typer.store import db

SOFT, SHARP = "betclic_fr", "pinnacle"
THRESHOLD = 0.02
TAX = 0.12
NEED = {"1X2": ("1", "X", "2"), "OU2.5": ("over2.5", "under2.5")}
PATH = config.ROOT / "live" / "value_shadow.csv"


def _method(mkt: str) -> str:
    return (config.model_params().get("devig", {}).get("wziety", {}) or {}).get(mkt, "shin")


def candidates(engine: sa.Engine) -> pd.DataFrame:
    """Kandydaci z wszystkich snapshotow 'taken' The Odds API, w ktorych sa oba kursy (Betclic i Pinnacle)
    z tej samej chwili. Snapshot jest sprzed meczu z definicji planera (now < start)."""
    sn = db.read_df(engine, "SELECT event_id, bookmaker, market, selection, price, snapshot_utc FROM odds_snapshots "
                            "WHERE source = 'the_odds_api' AND kind = 'taken' AND bookmaker IN (:a, :b)",
                    a=SOFT, b=SHARP)
    rows = []
    for (eid, mkt, ts), g in sn.groupby(["event_id", "market", "snapshot_utc"]):
        sels = NEED.get(mkt)
        if not sels:
            continue
        piv = g.pivot_table(index="bookmaker", columns="selection", values="price", aggfunc="last")
        if not {SOFT, SHARP} <= set(piv.index) or not set(sels) <= set(piv.columns):
            continue
        soft = piv.loc[SOFT, list(sels)].to_numpy(float)
        fair = devig_rows(piv.loc[SHARP, list(sels)].to_numpy(float)[None, :], _method(mkt))[0]
        edge = soft * fair - 1
        k = int(np.nanargmax(edge))
        if edge[k] > THRESHOLD:
            rows.append(dict(event_id=eid, market=mkt, selection=sels[k], snapshot_utc=str(ts), odds=soft[k],
                             p_sharp=float(fair[k]), edge=float(edge[k]),
                             edge_tax=float(soft[k] * (1 - TAX) * fair[k] - 1)))
    df = pd.DataFrame(rows)
    if len(df):   # jeden kandydat na mecz i rynek: najwczesniejszy snapshot (tak jak typ, bez poprawiania)
        df = df.sort_values("snapshot_utc").drop_duplicates(["event_id", "market"], keep="first")
    return df


def record(engine: sa.Engine) -> int:
    """Dopisuje nowych kandydatow do live/value_shadow.csv (bez nadpisywania wczesniejszych)."""
    new = candidates(engine)
    old = pd.read_csv(PATH, dtype={"selection": str, "event_id": str}) if PATH.exists() else pd.DataFrame(columns=["event_id", "market"])
    if new.empty:
        return 0
    have = set(zip(old["event_id"], old["market"]))
    add = new[[(e, m) not in have for e, m in zip(new["event_id"], new["market"])]]
    if len(add):
        PATH.parent.mkdir(exist_ok=True)
        pd.concat([old, add], ignore_index=True).to_csv(PATH, index=False)
    return len(add)


def evaluate(engine: sa.Engine) -> dict:
    """CLV wzgledem ostrego zamkniecia i ROI (z podatkiem i bez) z CI, tylko kandydaci z wynikiem."""
    from typer.learn.settle import closing_odds, outcome
    from typer.metrics.scores import paired_diff_ci
    if not PATH.exists():
        return dict(n=0)
    c = pd.read_csv(PATH, dtype={"selection": str, "event_id": str})
    res = db.read_df(engine, "SELECT event_id, fthg, ftag FROM results")
    c = c.merge(res, on="event_id", how="inner")
    if c.empty:
        return dict(n=0, czeka=int(len(pd.read_csv(PATH, dtype=str))))
    c["win"] = [outcome(m, s, int(h), int(a)) for m, s, h, a in zip(c["market"], c["selection"], c["fthg"], c["ftag"])]
    c = c.dropna(subset=["win"])
    c["profit"] = np.where(c["win"] == 1, c["odds"] - 1, -1.0)
    c["profit_tax"] = np.where(c["win"] == 1, c["odds"] * (1 - TAX) - 1, -1.0)
    co = closing_odds(engine)
    cc = c.merge(co, on=["event_id", "market", "selection"], how="inner")
    out = dict(n=int(len(c)), roi=paired_diff_ci(c["profit"].to_numpy()) if len(c) > 1 else None,
               roi_z_podatkiem=paired_diff_ci(c["profit_tax"].to_numpy()) if len(c) > 1 else None,
               n_clv=int(len(cc)))
    if len(cc) > 1:
        out["clv"] = paired_diff_ci((cc["odds"] / cc["odds_close_fair"] - 1).to_numpy())
    return out
