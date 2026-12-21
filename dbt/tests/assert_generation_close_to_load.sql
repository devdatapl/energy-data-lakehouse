-- Plausibility: total generation should be within 35 % of load (imports/exports explain the rest).
select hour_utc, load_mwh, renewable_mwh + fossil_mwh as generation_mwh
from {{ ref('fct_hourly_energy') }}
where abs(renewable_mwh + fossil_mwh - load_mwh) > 0.35 * load_mwh
