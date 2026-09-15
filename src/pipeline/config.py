"""Pipeline configuration: paths, the source definition and the warehouse."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WAREHOUSE = Path(os.environ.get("WAREHOUSE_PATH", PROJECT_ROOT / "warehouse" / "analytics.db"))


@dataclass(frozen=True)
class SourceConfig:
    """Where the raw data comes from.

    `url` may be an HTTP endpoint (fetched with requests) or a local file path
    (read directly). The default points at a bundled CSV so the pipeline runs
    with no network; set `PIPELINE_SOURCE_URL` to pull a live feed instead.
    """

    name: str = "weather-daily"
    url: str = os.environ.get("PIPELINE_SOURCE_URL", "")
    local_file: str = str(PROJECT_ROOT / "data" / "sample" / "weather_daily.csv")
    date_column: str = "date"
    value_columns: tuple[str, ...] = ("temp_c", "humidity", "wind_kph", "precip_mm")

    @property
    def is_remote(self) -> bool:
        return bool(self.url)


DEFAULT_SOURCE = SourceConfig()
