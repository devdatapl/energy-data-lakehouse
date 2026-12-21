"""Render README figures from the gold layer (two-colour, print friendly)."""

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from energy_lakehouse.config import ROOT, WAREHOUSE  # noqa: E402

DARK, LIGHT = "#1f3b57", "#8fb3d1"
out = ROOT / "docs"
out.mkdir(exist_ok=True)
with duckdb.connect(str(WAREHOUSE), read_only=True) as con:
    hourly = con.execute("select * from gold.fct_hourly_energy order by hour_utc").df()
    bt = con.execute("select * from gold.price_forecast_backtest order by hour_utc").df()
    m = con.execute("select model, mae from gold.forecast_metrics").df().set_index("model")["mae"]

fig, ax = plt.subplots(1, 2, figsize=(12, 4))
ax[0].scatter(hourly.residual_load_mwh / 1000, hourly.price_eur_mwh, s=6, color=LIGHT)
ax[0].set(
    xlabel="Residual load (GWh per hour)",
    ylabel="Day-ahead price (€/MWh)",
    title="Price follows residual load (merit order)",
)
week = bt.tail(24 * 7)
ax[1].plot(week.hour_utc, week.price_eur_mwh, color=DARK, label="actual")
ax[1].plot(week.hour_utc, week.model, color=LIGHT, label=f"model (MAE {m['model']:.1f})")
ax[1].plot(
    week.hour_utc,
    week.naive_24h,
    color=DARK,
    ls=":",
    lw=1,
    label=f"same hour yesterday (MAE {m['naive_24h']:.1f})",
)
ax[1].set(ylabel="€/MWh", title="Backtest, last 7 days")
ax[1].legend(frameon=False, fontsize=8)
ax[1].tick_params(axis="x", labelrotation=30, labelsize=8)
for a in ax:
    a.spines[["top", "right"]].set_visible(False)
fig.text(0.01, 0.01, "Synthetic sample data in SMARD format", fontsize=8, color="grey")
fig.tight_layout()
fig.savefig(out / "price_model.png", dpi=120)
print("written docs/price_model.png")
