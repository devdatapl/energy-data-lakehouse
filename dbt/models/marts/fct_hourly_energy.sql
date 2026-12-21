-- Gold: hourly facts with derived market indicators. Only complete hours (load and price published).
with w as (
    select * from {{ ref('int_hourly_wide') }}
    where load_mwh is not null and price_eur_mwh is not null
)

select
    hour_utc,
    hour_local,
    cast(hour_local as date)                          as date_local,
    extract(hour from hour_local)                     as hour_of_day,
    extract(isodow from hour_local)                   as iso_weekday,
    load_mwh,
    price_eur_mwh,
    solar_mwh,
    wind_onshore_mwh + wind_offshore_mwh              as wind_mwh,
    solar_mwh + wind_onshore_mwh + wind_offshore_mwh + biomass_mwh + hydro_mwh as renewable_mwh,
    lignite_mwh + hard_coal_mwh + natural_gas_mwh     as fossil_mwh,
    -- residual load: demand that weather-dependent renewables do not cover; main price driver
    load_mwh - solar_mwh - wind_onshore_mwh - wind_offshore_mwh as residual_load_mwh,
    (solar_mwh + wind_onshore_mwh + wind_offshore_mwh + biomass_mwh + hydro_mwh) / nullif(load_mwh, 0)
                                                      as renewable_share
from w
