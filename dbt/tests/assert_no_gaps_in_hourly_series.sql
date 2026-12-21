-- Fails if an hour is missing between the first and last complete hour.
with bounds as (
    select min(hour_utc) as first_h, max(hour_utc) as last_h from {{ ref('fct_hourly_energy') }}
),
expected as (
    select unnest(generate_series(first_h, last_h, interval 1 hour)) as hour_utc from bounds
)
select e.hour_utc
from expected e
left join {{ ref('fct_hourly_energy') }} f using (hour_utc)
where f.hour_utc is null
