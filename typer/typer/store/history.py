"""Trwala historia na zywo w repozytorium (history/*.csv), bo dysk kontenera znika przy jego wymianie.

Repozytorium jest PUBLICZNE: zapisujemy tylko wlasne prognozy, zaklady papierowe, ich CLV i rejestr modeli.
Bez kluczy i bez kursow z platnych API (predictions.odds_taken pomijamy). Wyniki meczow nie sa potrzebne:
`fetch` odtwarza je z football-data.co.uk pod tym samym event_id.
  restore  pusta baza + pliki history/ -> baza (z oryginalnymi id, bo bets wskazuje na predictions.id)
  export   baza -> pliki; odmawia, gdy w pliku sa wiersze, ktorych baza nie ma (nie gubimy historii)"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import sqlalchemy as sa

from typer import config
from typer.store import db

DIR = config.ROOT / "history"
SKIP = {"predictions": {"odds_taken"}}
TABLES = {"predictions": db.predictions, "bets": db.bets, "bet_clv": db.bet_clv}


class HistoryConflict(RuntimeError):
    """Plik historii ma wiersze spoza bazy: eksport skasowalby historie."""


def _read(name: str, d: Path) -> pd.DataFrame:
    parts = [pd.read_csv(f, dtype={"selection": str, "event_id": str}, float_precision="round_trip")
             for f in sorted(d.glob(f"{name}_*.csv"))]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def restore(engine: sa.Engine, d: Path | None = None) -> dict:
    """Tylko do pustej bazy (brak predykcji). Rejestr modeli razem z data wdrozenia championa."""
    d = d or DIR
    if len(db.read_df(engine, "SELECT id FROM predictions LIMIT 1")):
        return {}
    out = {}
    for name, table in TABLES.items():
        df = _read(name, d)
        for c in table.columns:
            if isinstance(c.type, sa.DateTime) and c.name in df:
                df[c.name] = pd.to_datetime(df[c.name], utc=True, format="ISO8601")
        rows = df.astype(object).where(df.notna(), None).to_dict("records") if len(df) else []
        db.append(engine, table, rows)
        out[name] = len(rows)
    f = d / "model_registry.json"
    if f.exists():
        rows = json.loads(f.read_text())
        for r in rows:
            r["created_utc"] = pd.Timestamp(r["created_utc"]).to_pydatetime()
        db.upsert(engine, db.model_registry, rows, ["version"])
        out["model_registry"] = len(rows)
    return out


def export(engine: sa.Engine, d: Path | None = None) -> dict:
    d = d or DIR
    d.mkdir(exist_ok=True)
    frames = {}
    for name, table in TABLES.items():
        cols = [c.name for c in table.columns if c.name not in SKIP.get(name, set())]
        df = db.read_df(engine, f"SELECT {', '.join(cols)} FROM {name} ORDER BY id")
        for c in table.columns:
            if isinstance(c.type, sa.DateTime) and c.name in df:
                df[c.name] = pd.to_datetime(df[c.name], utc=True, format="ISO8601").map(lambda t: t.isoformat())
        old = _read(name, d)
        key = ["id", "event_id", "market", "selection"]
        if len(old):
            lost = set(map(tuple, old[key].to_numpy())) - set(map(tuple, df[key].to_numpy()))
            if lost:
                raise HistoryConflict(f"{name}: {len(lost)} wierszy jest w history/, a nie ma ich w bazie")
        frames[name] = df
    for name, df in frames.items():
        ts = {"predictions": "predicted_utc", "bets": "placed_utc", "bet_clv": "computed_utc"}[name]
        for month, g in df.groupby(df[ts].str[:7]) if len(df) else []:
            g.to_csv(d / f"{name}_{month}.csv", index=False)
    with engine.connect() as c:
        reg = [dict(r._mapping) for r in c.execute(sa.select(db.model_registry).order_by("version"))]
    (d / "model_registry.json").write_text(json.dumps(reg, indent=1, default=str, ensure_ascii=False) + "\n")
    return {k: len(v) for k, v in frames.items()}
