# ADR-001: DuckDB and Parquet

**Status:** accepted

## Context
Volume is small (10 series × ~8,800 hourly values a year), but the project should show patterns that
scale: columnar storage, SQL transformations, reproducible builds.

## Options
Snowflake/BigQuery, PostgreSQL, DuckDB on Parquet.

## Decision
DuckDB reading Parquet files. Zero infrastructure, runs in CI and on a laptop, and dbt-duckdb gives
the same dbt workflow as a cloud warehouse. Parquet in `data/lake/bronze` can move to S3 or ADLS
by changing one path; `dbt-snowflake` or `dbt-bigquery` would reuse the models with minor SQL changes.

## Trade-offs
Single writer: DuckDB locks the warehouse file during a run, so the dashboard reads in read-only mode
and concurrent pipelines are not supported. Fine for one daily batch; not for many users writing.
