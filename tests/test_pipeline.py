"""End-to-end: sample → bronze → dbt (silver/gold, 15 data tests) → forecast."""

import duckdb

from energy_lakehouse import forecast


def test_gold_tables_are_complete(built_lakehouse) -> None:
    con = duckdb.connect(str(built_lakehouse / "data" / "lake" / "warehouse.duckdb"), read_only=True)
    hours = con.execute("select count(*) from gold.fct_hourly_energy").fetchall()[0][0]
    dst_day = con.execute(
        "select hours from gold.agg_daily_energy where date_local = date '2026-10-25'"
    ).fetchall()[0][0]
    con.close()
    assert hours == 1345 - 30  # 8 weeks incl. one 169-hour DST week, minus unpublished tail
    assert dst_day == 25


def test_forecast_beats_naive_baselines(built_lakehouse) -> None:
    results = {m.model: m for m in forecast.run(built_lakehouse / "data" / "lake" / "warehouse.duckdb")}
    assert results["model"].mae < results["naive_24h"].mae < results["naive_168h"].mae
    assert results["model"].n_hours == 14 * 24 - 6  # last test day is partially unpublished
