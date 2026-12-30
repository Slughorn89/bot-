"""Historia na zywo w repo: przetrwa wymiane kontenera, nie zawiera kursow i nie da sie jej skasowac pusta baza."""
from datetime import datetime, timezone

import pytest

from typer.learn.champion import current, register
from typer.store import db, history

P = datetime(2026, 12, 30, 11, 0, 5, 123, tzinfo=timezone.utc)
KO = datetime(2026, 12, 30, 20, tzinfo=timezone.utc)


def _fill(eng):
    ids = db.append(eng, db.predictions, [
        dict(event_id="e1", market="1X2", selection=s, p_model=p, p_baseline=0.33, model_version="v1",
             role="champion", odds_taken=2.5, predicted_utc=P, kickoff_utc=KO)
        for s, p in (("1", 1 / 3), ("X", 0.3), ("2", 0.1 + 0.2))])
    db.append(eng, db.bets, [dict(prediction_id=ids[2], event_id="e1", market="1X2", selection="2", odds=2.5,
                                  edge=0.06, stake_frac=0.01, paper=True, placed_utc=P)])
    register(eng, "v1", "champion", {"w_xg": 0.4}, "opis", drift_reference_date="2026-12-30")


def test_export_restore_roundtrip(tmp_engine, tmp_path):
    _fill(tmp_engine)
    d = tmp_path / "h"
    assert history.export(tmp_engine, d)["predictions"] == 3
    assert "odds_taken" not in (d / "predictions_2026-12.csv").read_text()     # repo publiczne: bez kursow API
    new = db.get_engine(f"sqlite:///{tmp_path / 'new.db'}")
    db.init_db(new)
    assert history.restore(new, d) == dict(predictions=3, bets=1, bet_clv=0, model_registry=1)
    q = "SELECT id, event_id, selection, p_model, predicted_utc FROM predictions ORDER BY id"
    assert db.read_df(new, q).equals(db.read_df(tmp_engine, q))
    j = db.read_df(new, "SELECT p.selection FROM bets b JOIN predictions p ON p.id = b.prediction_id")
    assert list(j["selection"]) == ["2"]                                       # zaklad wskazuje ten sam typ
    assert current(new)["drift_reference_date"] == "2026-12-30"
    assert history.restore(new, d) == {}                                       # pelnej bazy nie rusza
    before = (d / "predictions_2026-12.csv").read_text()
    history.export(new, d)
    assert (d / "predictions_2026-12.csv").read_text() == before


def test_empty_db_cannot_wipe_history(tmp_engine, tmp_path):
    _fill(tmp_engine)
    d = tmp_path / "h"
    history.export(tmp_engine, d)
    empty = db.get_engine(f"sqlite:///{tmp_path / 'empty.db'}")
    db.init_db(empty)
    with pytest.raises(history.HistoryConflict):
        history.export(empty, d)
