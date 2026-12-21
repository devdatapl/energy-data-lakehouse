# ADR-003: Dagster orchestrating dbt

**Status:** accepted

## Options
Airflow (task-centric DAGs), Prefect, Dagster (asset-centric), cron + `dbt build`.

## Decision
Dagster with `dagster-dbt`. Every dbt model becomes an asset, and the bronze Python asset is linked
to the dbt source, so one lineage graph covers ingestion, SQL models and the forecast. dbt tests
appear as asset checks. A daily schedule at 07:00 Europe/Berlin refreshes everything.

## Trade-offs
Dagster is less common in German enterprises than Airflow. The ingestion and forecast functions are
plain Python with no Dagster imports, so moving to Airflow means rewriting only `definitions.py`.
