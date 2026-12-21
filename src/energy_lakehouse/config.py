from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(os.getenv("LAKEHOUSE_ROOT", Path(__file__).resolve().parents[2]))
LAKE = ROOT / "data" / "lake"
BRONZE = LAKE / "bronze"
WAREHOUSE = LAKE / "warehouse.duckdb"
SAMPLE = ROOT / "data" / "sample"
DBT_DIR = ROOT / "dbt"


@dataclass(frozen=True)
class Series:
    name: str
    filter_id: int
    region: str
    unit: str


# SMARD chart_data filter ids (hourly resolution).
SERIES: tuple[Series, ...] = (
    Series("load_total", 410, "DE", "MWh"),
    Series("price_day_ahead", 4169, "DE-LU", "EUR/MWh"),
    Series("gen_solar", 4068, "DE", "MWh"),
    Series("gen_wind_onshore", 4067, "DE", "MWh"),
    Series("gen_wind_offshore", 1225, "DE", "MWh"),
    Series("gen_biomass", 4066, "DE", "MWh"),
    Series("gen_hydro", 1226, "DE", "MWh"),
    Series("gen_lignite", 1223, "DE", "MWh"),
    Series("gen_hard_coal", 4069, "DE", "MWh"),
    Series("gen_natural_gas", 4071, "DE", "MWh"),
)
