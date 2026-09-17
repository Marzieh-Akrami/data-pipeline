"""Loading: write the processed frame into a SQLite warehouse.

The warehouse keeps a `runs` audit table and a `daily_weather` fact table. Each
load records the run so the pipeline is observable (what ran, when, how many rows).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS daily_weather (
            date TEXT PRIMARY KEY,
            temp_c REAL, humidity REAL, wind_kph REAL, precip_mm REAL,
            year INTEGER, month INTEGER, dow INTEGER, week INTEGER,
            temp_c_ma7 REAL, temp_c_delta REAL, temp_c_anomaly INTEGER
        );
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL,
            extracted INTEGER, valid INTEGER, rejected INTEGER,
            loaded INTEGER, status TEXT
        );
        """
    )
    conn.commit()


def load_frame(conn: sqlite3.Connection, df: pd.DataFrame) -> int:
    """Upsert the frame into daily_weather. Returns rows written."""
    if df.empty:
        return 0
    rows = df.copy()
    rows["date"] = rows["date"].dt.strftime("%Y-%m-%d")
    rows["temp_c_anomaly"] = rows["temp_c_anomaly"].astype(int)
    cols = ["date", "temp_c", "humidity", "wind_kph", "precip_mm",
            "year", "month", "dow", "week", "temp_c_ma7", "temp_c_delta", "temp_c_anomaly"]
    placeholders = ", ".join("?" for _ in cols)
    sql = f"INSERT OR REPLACE INTO daily_weather ({', '.join(cols)}) VALUES ({placeholders})"
    conn.executemany(sql, rows[cols].itertuples(index=False, name=None))
    conn.commit()
    return len(rows)


def record_run(conn: sqlite3.Connection, *, source: str, started: datetime, report, loaded: int, status: str) -> None:
    conn.execute(
        """INSERT INTO pipeline_runs
           (source, started_at, finished_at, extracted, valid, rejected, loaded, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (source, started.isoformat(), datetime.now(timezone.utc).isoformat(),
         report.total, report.valid, report.rejected, loaded, status),
    )
    conn.commit()
