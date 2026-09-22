# Pipeline architecture

```
        extract            validate            transform            load            report
  ┌───────────────┐  ┌────────────────┐  ┌────────────────┐  ┌────────────┐  ┌──────────┐
  │ fetch URL or  │─▶│ date parses?   │─▶│ pandas typing  │─▶│ upsert to  │─▶│ monthly  │
  │ local CSV     │  │ values numeric?│  │ derive: ma7,   │  │ SQLite     │  │ summary, │
  │               │  │ (quarantine    │  │ delta, dow,    │  │ warehouse  │  │ anomalies│
  │               │  │  bad rows)     │  │ anomaly flag   │  │ + run audit│  │          │
  └───────────────┘  └────────────────┘  └────────────────┘  └────────────┘  └──────────┘
```

Each stage is a module with a single responsibility, and every stage is unit
tested in isolation (`tests/`).

## Design decisions

**Validation is a first-class stage, not an afterthought.** `validate.py` returns
both the clean rows *and* a structured `ValidationReport` of every problem it
found. A pipeline that silently loads corrupt data is worse than one that fails
loudly, so bad rows are quarantined and reported, never imputed away.

**The load is idempotent.** `daily_weather.date` is the primary key and loads use
`INSERT OR REPLACE`, so re-running the pipeline over the same window updates rows
instead of duplicating them. The `tests/test_pipeline_e2e.py` suite asserts that
a second run leaves the row count unchanged.

**Every run is audited.** The `pipeline_runs` table records source, timestamps,
counts and status for each execution, which makes the pipeline observable and is
what the dashboard's "Pipeline runs" panel reads.

**Empty frames are handled explicitly.** A day with no valid rows must not crash
the downstream aggregation, so `transform` and `load` both short-circuit on empty
input.

## Warehouse schema

```sql
daily_weather(date PK, temp_c, humidity, wind_kph, precip_mm,
              year, month, dow, week,
              temp_c_ma7, temp_c_delta, temp_c_anomaly)
pipeline_runs(id PK, source, started_at, finished_at,
              extracted, valid, rejected, loaded, status)
```

## Extending it

- **New source:** change `SourceConfig` (URL + column mapping); the rest of the
  pipeline is source-agnostic.
- **New metric:** add a column to the value-columns tuple and a `CREATE TABLE`
  column; `transform.enrich` is where derived fields belong.
- **New sink:** `load.py` is the only module that knows about SQLite — swap it
  for a warehouse client (BigQuery, Postgres) without touching the other stages.
