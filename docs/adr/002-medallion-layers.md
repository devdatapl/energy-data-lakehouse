# ADR-002: Medallion layers

**Status:** accepted

| Layer | Content | Owner |
|-------|---------|-------|
| bronze | Raw SMARD chunks as Parquet, one file per series and week, including nulls | Python asset |
| silver | Typed, deduplicated observations (latest ingestion wins), hourly wide table | dbt views |
| gold | Hourly facts with residual load and renewable share, daily aggregates, forecast tables | dbt tables + Python |

## Decisions inside
- **Idempotent bronze:** a chunk always overwrites the same file (atomic rename). Re-runs and
  backfills cannot duplicate data.
- **Revisions:** SMARD revises recent weeks, so the last 8 chunks are re-read every day and silver
  keeps the latest ingested value per hour.
- **Nulls stay in bronze:** unpublished hours are visible (and monitored) instead of silently missing.
- **UTC everywhere, local time derived:** chunk boundaries follow Berlin time, so DST weeks have
  167 or 169 hours. Facts are keyed by UTC; `hour_local` is derived for reporting.
