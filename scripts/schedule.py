"""Run the pipeline on a fixed interval.

A deliberately small scheduler so the "scheduled" part of the pipeline is real
rather than assumed. For production you would use cron/systemd/Airflow; the
included `crontab.example` shows the cron equivalent.

    python scripts/schedule.py --every 3600     # hourly
"""
from __future__ import annotations

import argparse
import time
import traceback

from pipeline.run import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the ETL pipeline on an interval.")
    parser.add_argument("--every", type=int, default=3600, help="seconds between runs")
    parser.add_argument("--once", action="store_true", help="run once and exit")
    args = parser.parse_args()

    while True:
        started = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            summary = run_pipeline()
            print(f"[{started}] ok  loaded={summary['loaded']} rejected={summary['rejected']}")
        except Exception as e:  # noqa: BLE001 - a scheduler must not die on one bad run
            print(f"[{started}] FAILED: {e}")
            traceback.print_exc()

        if args.once:
            return
        time.sleep(args.every)


if __name__ == "__main__":
    main()
