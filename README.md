# Energy Data Lakehouse

Batch data platform for the German electricity market using open data from
[SMARD](https://www.smard.de) (Bundesnetzagentur): load, generation by source and day-ahead prices.
Ingestion to Parquet, transformations and data tests in **dbt + DuckDB**, orchestration and lineage in
**Dagster**, a backtested **day-ahead price model**, and a **Streamlit** dashboard.

[![ci](https://github.com/devdatapl/energy-data-lakehouse/actions/workflows/ci.yml/badge.svg)](./.github/workflows/ci.yml)
![dbt](https://img.shields.io/badge/dbt-DuckDB-FF694B)
![Dagster](https://img.shields.io/badge/Dagster-assets%20%2B%20checks-4F43DD)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)

![Price model](docs/price_model.png)

![Streamlit dashboard](docs/images/dashboard.png)

*Dashboard on the gold layer, filled with the synthetic sample data.*

## What it shows

| Area | Implementation |
|------|----------------|
| **Ingestion** | SMARD API client (weekly chunks), idempotent Parquet writes with atomic rename, re-reads the last 8 weeks to pick up revisions |
| **Modelling** | Medallion layers: bronze (raw, nulls kept) → silver (typed, deduplicated) → gold (hourly facts, daily aggregates) |
| **Domain logic** | Residual load, renewable share, negative-price hours; DST-correct (23/25-hour days, 167/169-hour weeks) |
| **Data quality** | 15 dbt tests incl. gap detection and plausibility ranges + 2 Dagster asset checks; a failing check fails the run |
| **Orchestration** | Dagster software-defined assets: Python bronze asset → dbt models → forecast, one lineage graph, daily schedule (Europe/Berlin) |
| **ML** | Ridge regression for day-ahead prices, rolling-origin backtest vs. naive baselines |
| **Delivery** | GitHub Actions: lint, tests, `dbt build`, dbt docs artifact, Dagster definitions check; Docker Compose |

## Architecture

```mermaid
flowchart LR
    API[[SMARD API<br/>or offline sample]] --> B
    subgraph Dagster
        B[bronze/smard_observations<br/>Parquet per series + week]
        subgraph dbt[dbt + DuckDB]
            S1[silver.stg_smard__observations<br/>typed, latest revision wins]
            S2[silver.int_hourly_wide]
            G1[gold.fct_hourly_energy]
            G2[gold.agg_daily_energy]
        end
        F[price_forecast<br/>ridge + backtest]
        B --> S1 --> S2 --> G1 --> G2
        G1 --> F
    end
    F --> G3[gold.forecast_metrics<br/>gold.price_forecast_backtest]
    G1 & G2 & G3 --> D[Streamlit dashboard]
    C1{{asset check:<br/>nulls < 5 %}} -.-> B
    C2{{15 dbt tests}} -.-> G1
    C3{{asset check:<br/>model beats naive}} -.-> F
```

## Quick start

Works offline with a **synthetic** sample in the exact SMARD format (8 weeks, 10 series, including a
DST week and an unpublished tail).

```bash
pip install -e ".[dev,dashboard]"
make pipeline     # ingest → dbt build (19 nodes) → forecast
make dashboard    # http://localhost:8501
make dagster      # http://localhost:3000, lineage and asset checks
```

Real data: `make live` (sets `SMARD_SOURCE=smard`). Docker: `docker compose up --build`, then
materialise all assets in the Dagster UI.

Backtest on the sample (last 14 days, 330 hours):

| Model | MAE €/MWh | RMSE €/MWh |
|-------|-----------|------------|
| Ridge (residual load, hour, weekend) | 5.9 | 7.4 |
| Same hour yesterday | 35.1 | 42.5 |
| Same hour last week | 43.9 | 54.3 |

The model looks this good only because the synthetic generator derives prices from residual load;
see [ADR-005](docs/adr/005-forecast-baselines.md) for what to expect on real data.

## Data model (gold)

| Table | Grain | Key columns |
|-------|-------|-------------|
| `fct_hourly_energy` | hour (UTC) | load, price, solar, wind, renewable, fossil, `residual_load_mwh`, `renewable_share`, local hour/date |
| `agg_daily_energy` | local day | load GWh, renewable share, avg/min/max price, negative-price hours |
| `price_forecast_backtest` | hour | actual, model, naive 24 h, naive 168 h |
| `forecast_metrics` | model | MAE, RMSE, n |

## Tests

```bash
make lint test
```

| Test | Covers |
|------|--------|
| `test_smard_client` | URL scheme of index and chunk endpoints, null handling (mocked HTTP) |
| `test_ingest` | Idempotent re-runs, no temp files left, schema, chunk limit, nulls kept |
| `test_pipeline` | End-to-end in a temp dir: bronze → `dbt build` with all data tests → row counts, DST day = 25 h, model beats baselines |

## Design decisions

| Decision | Why | Accepted trade-off |
|----------|-----|--------------------|
| DuckDB + Parquet ([ADR-001](docs/adr/001-duckdb-and-parquet.md)) | No infrastructure, same dbt workflow as a cloud warehouse | Single writer |
| Medallion with idempotent bronze ([ADR-002](docs/adr/002-medallion-layers.md)) | Safe retries and backfills, revisions handled | Re-reads 8 weeks every day |
| Dagster + dbt ([ADR-003](docs/adr/003-dagster-with-dbt.md)) | One lineage graph from API to forecast | Less common than Airflow in enterprises |
| Quality gates fail the run ([ADR-004](docs/adr/004-data-quality.md)) | Bad data never reaches gold silently | Wide ranges catch errors, not anomalies |
| Baseline-first forecasting ([ADR-005](docs/adr/005-forecast-baselines.md)) | Shows whether the model adds value at all | Uses actual residual load in backtest |

## Limitations and next steps

- Batch only; no streaming or intraday prices.
- Residual load in the backtest is actual, not forecast (see ADR-005).
- Next: incremental dbt models, storage on S3/ADLS, weather features, Great Expectations-style
  anomaly detection on price spikes.

## Data and license

Code: MIT. SMARD data: Bundesnetzagentur | SMARD.de, licensed under CC BY 4.0 (check the current
terms on smard.de before publishing derived data). The bundled sample in `data/sample` is synthetic.
