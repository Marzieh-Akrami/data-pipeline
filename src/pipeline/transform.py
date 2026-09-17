"""Transformation: raw validated rows -> a tidy, analytics-ready table.

Uses pandas for the type coercion and derived fields (rolling averages, day of
week, a simple anomaly flag) — the shapes a dashboard actually wants.
"""
from __future__ import annotations

import pandas as pd

from .config import SourceConfig


def to_frame(rows: list[dict], source: SourceConfig) -> pd.DataFrame:
    """Build a typed DataFrame from validated rows."""
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=[source.date_column, *source.value_columns])

    df = df[[source.date_column, *source.value_columns]].copy()
    df[source.date_column] = pd.to_datetime(df[source.date_column])
    for col in source.value_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df.sort_values(source.date_column).reset_index(drop=True)


def enrich(df: pd.DataFrame, source: SourceConfig) -> pd.DataFrame:
    """Add derived columns used by the reports and the dashboard."""
    if df.empty:
        return df

    out = df.copy()
    primary = source.value_columns[0]  # e.g. temp_c

    out["year"] = out[source.date_column].dt.year
    out["month"] = out[source.date_column].dt.month
    out["dow"] = out[source.date_column].dt.dayofweek
    out["week"] = out[source.date_column].dt.isocalendar().week.astype(int)

    out[f"{primary}_ma7"] = out[primary].rolling(7, min_periods=1).mean().round(2)
    out[f"{primary}_delta"] = out[primary].diff().round(2)

    # Anomaly: more than 2 standard deviations from the series mean.
    mean, std = out[primary].mean(), out[primary].std(ddof=0)
    out[f"{primary}_anomaly"] = (abs(out[primary] - mean) > 2 * std) if std else False

    return out
