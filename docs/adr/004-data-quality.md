# ADR-004: Data quality gates

**Status:** accepted

Checks run on every build and fail the run:

| Check | Where |
|-------|-------|
| Unique (series, hour) after deduplication; not-null keys; known series only | dbt, silver |
| One row per hour and **no gaps** between first and last hour | dbt, gold (singular test) |
| Load 25–90 GW, price within EPEX limits (−500 … 4,000 €/MWh), renewable share ≤ 1.5 | dbt, gold |
| Generation within ±35 % of load (imports/exports explain the rest) | dbt, gold |
| 23–25 hours per day (DST) | dbt, gold |
| Unpublished (null) rows < 5 % in bronze | Dagster asset check |
| Forecast model beats the naive baseline | Dagster asset check |

Ranges are deliberately wide: they catch unit errors and broken parsing, not market anomalies.
A dedicated tool (Great Expectations, Soda) was not added; dbt tests cover the needs without a
second configuration language.
