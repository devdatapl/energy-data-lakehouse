select
    date_local,
    count(*)                                   as hours,
    sum(load_mwh) / 1000                       as load_gwh,
    sum(renewable_mwh) / nullif(sum(load_mwh), 0) as renewable_share,
    avg(price_eur_mwh)                         as avg_price_eur_mwh,
    min(price_eur_mwh)                         as min_price_eur_mwh,
    max(price_eur_mwh)                         as max_price_eur_mwh,
    count(*) filter (where price_eur_mwh < 0)  as negative_price_hours
from {{ ref('fct_hourly_energy') }}
group by date_local
