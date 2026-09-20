"""Generate a realistic weather CSV, including a few deliberately dirty rows so
the validation stage has something to reject.

    python scripts/generate_sample_data.py
"""
from __future__ import annotations

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "sample" / "weather_daily.csv"
RNG = random.Random(42)


def main() -> None:
    start = date(2024, 1, 1)
    rows = []
    for i in range(365):
        d = start + timedelta(days=i)
        # Seasonal temperature curve + noise.
        seasonal = 16 + 12 * math.sin((d.timetuple().tm_yday - 100) / 365 * 2 * math.pi)
        temp = round(seasonal + RNG.uniform(-4, 4), 1)
        humidity = round(min(100, max(20, 55 + RNG.uniform(-20, 25))), 0)
        wind = round(abs(RNG.gauss(12, 6)), 1)
        precip = round(max(0.0, RNG.gauss(1.5, 3.0)), 1)
        rows.append({
            "date": d.isoformat(), "temp_c": temp, "humidity": int(humidity),
            "wind_kph": wind, "precip_mm": precip,
        })

    # Inject dirty rows to exercise validation.
    rows[10]["temp_c"] = ""            # empty value
    rows[50]["humidity"] = "n/a"       # non-numeric
    rows[100]["date"] = "2024-13-45"   # impossible date
    rows[150]["wind_kph"] = ""         # empty value

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "temp_c", "humidity", "wind_kph", "precip_mm"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT} (4 intentionally invalid)")


if __name__ == "__main__":
    main()
