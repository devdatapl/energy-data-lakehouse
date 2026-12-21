-- One row per hour, one column per series.
select
    hour_utc,
    any_value(hour_local) as hour_local,
    max(value) filter (where series = 'load_total')        as load_mwh,
    max(value) filter (where series = 'price_day_ahead')   as price_eur_mwh,
    max(value) filter (where series = 'gen_solar')         as solar_mwh,
    max(value) filter (where series = 'gen_wind_onshore')  as wind_onshore_mwh,
    max(value) filter (where series = 'gen_wind_offshore') as wind_offshore_mwh,
    max(value) filter (where series = 'gen_biomass')       as biomass_mwh,
    max(value) filter (where series = 'gen_hydro')         as hydro_mwh,
    max(value) filter (where series = 'gen_lignite')       as lignite_mwh,
    max(value) filter (where series = 'gen_hard_coal')     as hard_coal_mwh,
    max(value) filter (where series = 'gen_natural_gas')   as natural_gas_mwh
from {{ ref('stg_smard__observations') }}
group by hour_utc
