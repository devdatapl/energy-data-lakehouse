"""Day-ahead price model with an honest backtest against naive baselines.

Model: ridge regression on residual load, hour-of-day and weekend dummies (closed form, NumPy).
Baselines: same hour yesterday, same hour last week. A model is only worth running if it beats them.

Caveat: the backtest uses *actual* residual load as a feature. In production this would be the
TSO's day-ahead forecast, so real errors are higher. The comparison between models stays fair
because the baselines get no future information either way.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from .config import WAREHOUSE


@dataclass
class Metrics:
    model: str
    mae: float
    rmse: float
    n_hours: int


def features(df: pd.DataFrame) -> np.ndarray:
    hod = pd.get_dummies(df["hour_of_day"].astype(int)).reindex(columns=range(24), fill_value=0)
    weekend = (df["iso_weekday"] >= 6).astype(float)
    resid = df["residual_load_mwh"] / 10_000
    return np.column_stack([np.ones(len(df)), resid, resid**2, weekend, hod.to_numpy(float)[:, 1:]])


def fit_ridge(x: np.ndarray, y: np.ndarray, alpha: float = 1.0) -> np.ndarray:
    penalty = alpha * np.eye(x.shape[1])
    penalty[0, 0] = 0  # do not shrink the intercept
    return np.linalg.solve(x.T @ x + penalty, x.T @ y)


def backtest(df: pd.DataFrame, test_days: int = 14) -> pd.DataFrame:
    """Rolling origin: for each of the last `test_days` days, train on everything before it."""
    df = df.sort_values("hour_utc").reset_index(drop=True)
    df["naive_24h"] = df["price_eur_mwh"].shift(24)
    df["naive_168h"] = df["price_eur_mwh"].shift(168)
    days = sorted(df["date_local"].unique())[-test_days:]
    out = []
    for day in days:
        train = df[(df["date_local"] < day) & df["naive_168h"].notna()]
        test = df[df["date_local"] == day].copy()
        coef = fit_ridge(features(train), train["price_eur_mwh"].to_numpy())
        test["model"] = features(test) @ coef
        out.append(test)
    return pd.concat(out)[["hour_utc", "date_local", "price_eur_mwh", "model", "naive_24h", "naive_168h"]]


def metrics(bt: pd.DataFrame) -> list[Metrics]:
    result = []
    for col in ("model", "naive_24h", "naive_168h"):
        err = bt[col] - bt["price_eur_mwh"]
        result.append(
            Metrics(col, float(err.abs().mean()), float(np.sqrt((err**2).mean())), int(err.notna().sum()))
        )
    return sorted(result, key=lambda m: m.mae)


def run(warehouse: Path = WAREHOUSE, test_days: int = 14) -> list[Metrics]:
    with duckdb.connect(str(warehouse)) as con:
        df = con.sql("select * from gold.fct_hourly_energy").df()
        bt = backtest(df, test_days)
        m = pd.DataFrame([vars(x) for x in metrics(bt)])
        con.register("bt", bt)
        con.register("m", m)
        con.execute("create or replace table gold.price_forecast_backtest as select * from bt")
        con.execute("create or replace table gold.forecast_metrics as select *, now() as computed_at from m")
    return metrics(bt)


if __name__ == "__main__":
    for row in run():
        print(f"{row.model:<11} MAE {row.mae:6.2f}  RMSE {row.rmse:6.2f}  n={row.n_hours}")
