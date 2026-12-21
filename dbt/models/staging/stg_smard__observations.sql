-- Silver: typed, deduplicated observations. One row per series and hour.
with bronze as (
    select
        regexp_extract(filename, 'series=([^/]+)', 1) as series,
        ts_ms,
        value,
        unit,
        chunk_start_ms,
        ingested_at
    from {{ source('bronze', 'smard_observations') }}
),

ranked as (
    select
        *,
        -- SMARD revises recent weeks: keep the most recently ingested value per hour.
        row_number() over (partition by series, ts_ms order by ingested_at desc, chunk_start_ms desc) as rn
    from bronze
)

select
    series,
    make_timestamptz(ts_ms * 1000) as hour_utc,
    timezone('Europe/Berlin', make_timestamptz(ts_ms * 1000)) as hour_local,
    value,
    unit,
    ingested_at
from ranked
where rn = 1
  and value is not null   -- null = not yet published
