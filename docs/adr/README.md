# Architecture Decision Records

| ADR | Decision |
|-----|----------|
| [001](001-duckdb-and-parquet.md) | DuckDB + Parquet instead of a cloud warehouse |
| [002](002-medallion-layers.md) | Bronze / silver / gold; bronze keeps nulls and revisions |
| [003](003-dagster-with-dbt.md) | Dagster software-defined assets orchestrating dbt |
| [004](004-data-quality.md) | Data quality as dbt tests + Dagster asset checks, failing the run |
| [005](005-forecast-baselines.md) | Every model is judged against naive baselines |
