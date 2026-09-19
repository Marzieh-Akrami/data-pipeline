import pandas as pd
import pytest

from pipeline.load import connect
from pipeline.report import anomaly_days, monthly_summary, run_history
from pipeline.run import run_pipeline


def test_run_pipeline_loads_clean_rows_and_audits(source, warehouse):
    summary = run_pipeline(source, warehouse=warehouse)
    assert summary["extracted"] == 6
    assert summary["valid"] == 4
    assert summary["rejected"] == 2
    assert summary["loaded"] == 4

    conn = connect(warehouse)
    history = run_history(conn)
    assert len(history) == 1
    assert history.iloc[0]["status"] == "ok"
    assert history.iloc[0]["loaded"] == 4
    conn.close()


def test_rerun_upserts_without_duplicating(source, warehouse):
    run_pipeline(source, warehouse=warehouse)
    run_pipeline(source, warehouse=warehouse)  # same data again
    conn = connect(warehouse)
    count = pd.read_sql_query("SELECT COUNT(*) AS n FROM daily_weather", conn).iloc[0]["n"]
    assert count == 4  # not 8 — the primary key upserts
    assert len(run_history(conn)) == 2  # but two runs are audited
    conn.close()


def test_monthly_summary_aggregates(source, warehouse):
    run_pipeline(source, warehouse=warehouse)
    conn = connect(warehouse)
    months = monthly_summary(conn)
    assert list(months.columns) == ["year", "month", "avg_temp", "min_temp", "max_temp", "total_precip", "days"]
    assert months.iloc[0]["days"] == 4
    conn.close()


def test_pipeline_is_idempotent_in_values(source, warehouse):
    run_pipeline(source, warehouse=warehouse)
    first = pd.read_sql_query("SELECT date, temp_c FROM daily_weather ORDER BY date", connect(warehouse))
    run_pipeline(source, warehouse=warehouse)
    second = pd.read_sql_query("SELECT date, temp_c FROM daily_weather ORDER BY date", connect(warehouse))
    pd.testing.assert_frame_equal(first, second)
