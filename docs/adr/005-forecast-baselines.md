# ADR-005: Forecasts are judged against baselines

**Status:** accepted

The price model (ridge regression on residual load, hour of day, weekend) is evaluated with a
rolling-origin backtest over the last 14 days and compared to "same hour yesterday" and
"same hour last week". The Dagster check fails if the model loses to the daily baseline.

## Honest caveats
- The backtest uses actual residual load. In production this is a forecast itself, so real errors
  are higher.
- On the synthetic sample the model looks unrealistically good, because the generator builds prices
  from residual load. On real SMARD data expect a much higher MAE; the baseline comparison is what matters.
- No gradient boosting or neural model on purpose: the project is about the data platform, and a
  simple, explainable model with a correct evaluation is the better signal.
