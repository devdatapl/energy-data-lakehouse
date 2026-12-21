"""Dagster: bronze ingestion → dbt silver/gold → forecast, with asset checks and a daily schedule.

Source selection: SMARD_SOURCE=sample (default, offline) or SMARD_SOURCE=smard (live API).
"""

import os

import duckdb
from dagster import (
    AssetCheckResult,
    AssetExecutionContext,
    AssetKey,
    AssetSelection,
    Definitions,
    MaterializeResult,
    MetadataValue,
    ScheduleDefinition,
    asset,
    asset_check,
    define_asset_job,
)
from dagster_dbt import DbtCliResource, DbtProject, dbt_assets, get_asset_key_for_model

from . import forecast
from .config import BRONZE, DBT_DIR, ROOT, SAMPLE, WAREHOUSE
from .ingest import ingest
from .smard import SampleSource, SmardApi, Source

os.environ.setdefault("LAKEHOUSE_ROOT", str(ROOT))
dbt_project = DbtProject(project_dir=DBT_DIR, profiles_dir=DBT_DIR)
dbt_project.prepare_if_dev()

BRONZE_KEY = AssetKey(["bronze", "smard_observations"])


def _source() -> Source:
    return SmardApi() if os.getenv("SMARD_SOURCE", "sample") == "smard" else SampleSource(SAMPLE)


@asset(key=BRONZE_KEY, group_name="bronze", compute_kind="python")
def smard_observations(context: AssetExecutionContext) -> MaterializeResult:
    """Latest 8 weekly chunks per series from SMARD as Parquet (idempotent overwrite)."""
    result = ingest(_source(), BRONZE)
    context.log.info(f"ingested {result}")
    return MaterializeResult(
        metadata={
            "files": result.files,
            "rows": result.rows,
            "unpublished_rows": result.null_rows,
            "null_ratio": MetadataValue.float(result.null_rows / max(result.rows, 1)),
        }
    )


@asset_check(asset=BRONZE_KEY, description="Fewer than 5 % of rows may be unpublished (null).")
def bronze_null_ratio() -> AssetCheckResult:
    glob = f"{BRONZE}/*/*.parquet"
    with duckdb.connect() as con:
        ratio = con.execute(f"select avg((value is null)::int) from read_parquet('{glob}')").fetchall()[0][0]
    return AssetCheckResult(passed=ratio < 0.05, metadata={"null_ratio": float(ratio)})


@dbt_assets(manifest=dbt_project.manifest_path)
def dbt_models(context: AssetExecutionContext, dbt: DbtCliResource):
    yield from dbt.cli(["build"], context=context).stream()


@asset(
    deps=[get_asset_key_for_model([dbt_models], "fct_hourly_energy")], group_name="ml", compute_kind="numpy"
)
def price_forecast() -> MaterializeResult:
    """Backtest of the day-ahead price model vs. naive baselines; writes gold.forecast_metrics."""
    results = forecast.run(WAREHOUSE)
    best = results[0]
    return MaterializeResult(
        metadata={
            "best_model": best.model,
            **{f"mae_{m.model}": MetadataValue.float(round(m.mae, 2)) for m in results},
        }
    )


@asset_check(asset=price_forecast, description="The model must beat the same-hour-yesterday baseline.")
def model_beats_naive() -> AssetCheckResult:
    with duckdb.connect(str(WAREHOUSE), read_only=True) as con:
        rows = dict(con.execute("select model, mae from gold.forecast_metrics").fetchall())
    return AssetCheckResult(passed=rows["model"] < rows["naive_24h"], metadata=rows)


daily_job = define_asset_job("daily_refresh", selection=AssetSelection.all())

defs = Definitions(
    assets=[smard_observations, dbt_models, price_forecast],
    asset_checks=[bronze_null_ratio, model_beats_naive],
    jobs=[daily_job],
    schedules=[
        # SMARD publishes the previous day in the morning; 07:00 Berlin leaves a buffer.
        ScheduleDefinition(job=daily_job, cron_schedule="0 7 * * *", execution_timezone="Europe/Berlin")
    ],
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)
