"""Orchestration: run the full ETL and return a summary."""
from __future__ import annotations

from datetime import datetime, timezone

from .config import DEFAULT_SOURCE, WAREHOUSE, SourceConfig
from .extract import fetch_raw, parse_csv
from .load import connect, ensure_schema, load_frame, record_run
from .report import anomaly_days, monthly_summary
from .transform import enrich, to_frame
from .validate import validate_rows


def run_pipeline(source: SourceConfig = DEFAULT_SOURCE, warehouse=WAREHOUSE) -> dict:
    started = datetime.now(timezone.utc)
    status = "ok"

    raw = fetch_raw(source)
    rows = parse_csv(raw)
    clean_rows, report = validate_rows(rows, source)

    df = enrich(to_frame(clean_rows, source), source)

    conn = connect(warehouse)
    try:
        ensure_schema(conn)
        loaded = load_frame(conn, df)
        record_run(conn, source=source.name, started=started, report=report, loaded=loaded, status=status)

        summary = {
            "source": source.name,
            "started_at": started.isoformat(),
            "extracted": report.total,
            "valid": report.valid,
            "rejected": report.rejected,
            "loaded": loaded,
            "issues": report.issues[:20],
            "months": monthly_summary(conn).to_dict(orient="records"),
            "top_anomalies": anomaly_days(conn, limit=5).to_dict(orient="records"),
            "warehouse": str(warehouse),
        }
    except Exception:
        load_frame(conn, df.iloc[0:0])
        record_run(conn, source=source.name, started=started, report=report, loaded=0, status="failed")
        raise
    finally:
        conn.close()

    return summary


if __name__ == "__main__":
    import json

    print(json.dumps(run_pipeline(), indent=2, default=str))
