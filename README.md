# Data Pipeline & Analytics Dashboard

A complete ETL pipeline — **extract → validate → transform → load → report** —
that lands data in a SQLite warehouse, audits every run, and renders a
self-contained analytics dashboard. **12 tests** cover each stage and the
end-to-end path.

## Highlights

- **Validation as a real stage** (`pipeline/validate.py`): bad rows are
  *quarantined and reported*, never silently imputed. The run summary lists every
  problem with its row number and field.
- **Idempotent loads**: `daily_weather.date` is a primary key and loads use
  `INSERT OR REPLACE`, so re-running the pipeline updates rather than duplicates.
  A test proves two runs leave the row count unchanged.
- **Auditable runs**: every execution is recorded in `pipeline_runs` (counts +
  status), which the dashboard surfaces.
- **Self-contained dashboard**: `scripts/build_dashboard.py` writes a single
  `dashboard/index.html` with the data embedded and charts drawn on inline
  canvas — no server, no CDN.
- **Schedulable**: run once, on an interval (`scripts/schedule.py`), or via cron
  (`crontab.example`).

## Quick start

```bash
pip install -r requirements.txt

python scripts/generate_sample_data.py   # 365 rows incl. 4 deliberately dirty
PYTHONPATH=src python -m pipeline.run    # prints the run summary as JSON
PYTHONPATH=src python scripts/build_dashboard.py
# open dashboard/index.html
PYTHONPATH=src python -m pytest           # 12 tests
```

Point it at a live feed instead of the bundled CSV:

```bash
PIPELINE_SOURCE_URL=https://example.org/weather.csv PYTHONPATH=src python -m pipeline.run
```

## Layout

```
src/pipeline/
  config.py      paths + SourceConfig
  extract.py     fetch from URL or file, parse CSV
  validate.py    per-row rules -> clean rows + structured report
  transform.py   pandas typing + derived columns (ma7, delta, anomaly)
  load.py        SQLite schema, upsert, run audit
  report.py      the SQL views the dashboard reads
  run.py         orchestration + summary
scripts/
  generate_sample_data.py   synthetic source with dirty rows
  build_dashboard.py        renders dashboard/index.html
  schedule.py               interval runner
dashboard/index.html        generated, self-contained
tests/                      extract, validate, transform, e2e
docs/architecture.md
```

## The data

The bundled sample is a synthetic year of daily weather with a seasonal
temperature curve. Four rows are deliberately corrupted (an empty value, a
non-numeric value, an impossible date, another empty) so the validation stage has
something to catch — the pipeline reports exactly those four and loads the other
361.

## License

MIT © Marzieh-Akrami
