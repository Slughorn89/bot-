"""Cien strategii z wpisu 36: kandydat tylko gdy Betclic przebija uczciwy Pinnacle z tej samej chwili o > 2%."""
from datetime import datetime, timezone

import pandas as pd

from typer.pipeline import value_shadow as vs
from typer.store import db


def _snap(eng, book, prices, ts):
    db.upsert(eng, db.odds_snapshots, [dict(event_id="e1", source="the_odds_api", bookmaker=book, market="1X2",
                                            selection=s, price=p, kind="taken", snapshot_utc=ts)
                                       for s, p in zip(("1", "X", "2"), prices)],
              ["event_id", "source", "bookmaker", "market", "selection", "snapshot_utc"], update=False)


def test_candidate_only_when_soft_beats_sharp_fair(tmp_engine, tmp_path, monkeypatch):
    monkeypatch.setattr(vs, "PATH", tmp_path / "v.csv")
    t = datetime(2026, 12, 14, 11, tzinfo=timezone.utc)
    _snap(tmp_engine, "pinnacle", (2.00, 3.50, 4.20), t)       # uczciwe p ok. 0.49 / 0.28 / 0.23
    _snap(tmp_engine, "betclic_fr", (2.25, 3.30, 3.90), t)     # 2.25 * 0.49 - 1 > 2%: kandydat na "1"
    assert vs.record(tmp_engine) == 1
    c = pd.read_csv(tmp_path / "v.csv", dtype={"selection": str})
    assert c.loc[0, "selection"] == "1" and c.loc[0, "edge"] > 0.02 and c.loc[0, "edge_tax"] < c.loc[0, "edge"]
    assert vs.record(tmp_engine) == 0                          # bez duplikatow


def test_no_candidate_when_soft_below_fair(tmp_engine, tmp_path, monkeypatch):
    monkeypatch.setattr(vs, "PATH", tmp_path / "v.csv")
    t = datetime(2026, 12, 14, 11, tzinfo=timezone.utc)
    _snap(tmp_engine, "pinnacle", (2.00, 3.50, 4.20), t)
    _snap(tmp_engine, "betclic_fr", (1.95, 3.30, 3.90), t)
    assert vs.record(tmp_engine) == 0
