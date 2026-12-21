"""Streamlit dashboard on the gold layer. Run: streamlit run dashboard/app.py"""

import duckdb
import plotly.express as px
import streamlit as st

from energy_lakehouse.config import WAREHOUSE

st.set_page_config(page_title="German power market", layout="wide")


@st.cache_data(ttl=600)
def load(query: str):
    with duckdb.connect(str(WAREHOUSE), read_only=True) as con:
        return con.execute(query).df()


hourly = load("select * from gold.fct_hourly_energy order by hour_utc")
daily = load("select * from gold.agg_daily_energy order by date_local")
metrics = load("select model, round(mae, 2) as mae, round(rmse, 2) as rmse from gold.forecast_metrics")
backtest = load("select * from gold.price_forecast_backtest order by hour_utc")

st.title("German electricity market: load, renewables and day-ahead price")
last = daily.iloc[-1]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Days in lakehouse", len(daily))
c2.metric("Avg price, last day", f"{last.avg_price_eur_mwh:.0f} €/MWh")
c3.metric("Renewable share, last day", f"{last.renewable_share:.0%}")
c4.metric("Negative-price hours", int(daily.negative_price_hours.sum()))

st.subheader("Generation mix vs. load")
mix = hourly.melt(
    id_vars="hour_local",
    value_vars=["solar_mwh", "wind_mwh", "fossil_mwh"],
    var_name="source",
    value_name="mwh",
)
fig = px.area(mix, x="hour_local", y="mwh", color="source")
fig.add_scatter(x=hourly.hour_local, y=hourly.load_mwh, name="load", line={"color": "black"})
st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Price vs. residual load")
    st.plotly_chart(
        px.scatter(hourly, x="residual_load_mwh", y="price_eur_mwh", opacity=0.4), use_container_width=True
    )
with right:
    st.subheader("Day-ahead price backtest (last 14 days)")
    bt = backtest.melt(id_vars="hour_utc", value_vars=["price_eur_mwh", "model", "naive_24h"])
    st.plotly_chart(px.line(bt, x="hour_utc", y="value", color="variable"), use_container_width=True)
    st.dataframe(metrics, hide_index=True)
