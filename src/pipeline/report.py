"""Reporting: aggregate the warehouse into the views the dashboard renders."""
from __future__ import annotations

import sqlite3

import pandas as pd


def monthly_summary(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        """SELECT year, month,
                  ROUND(AVG(temp_c), 2)    AS avg_temp,
                  ROUND(MIN(temp_c), 2)    AS min_temp,
                  ROUND(MAX(temp_c), 2)    AS max_temp,
                  ROUND(SUM(precip_mm), 2) AS total_precip,
                  COUNT(*)                 AS days
           FROM daily_weather
           GROUP BY year, month
           ORDER BY year, month""",
        conn,
    )


def anomaly_days(conn: sqlite3.Connection, limit: int = 20) -> pd.DataFrame:
    return pd.read_sql_query(
        """SELECT date, temp_c, temp_c_ma7
           FROM daily_weather
           WHERE temp_c_anomaly = 1
           ORDER BY ABS(temp_c - (SELECT AVG(temp_c) FROM daily_weather)) DESC
           LIMIT ?""",
        conn,
        params=(limit,),
    )


def daily_series(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT date, temp_c, temp_c_ma7, precip_mm FROM daily_weather ORDER BY date", conn
    )


def run_history(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT source, started_at, extracted, valid, rejected, loaded, status FROM pipeline_runs ORDER BY id DESC",
        conn,
    )
