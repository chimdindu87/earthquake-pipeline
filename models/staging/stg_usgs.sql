-- The one-time history and the nightly copies overlap, so the same earthquake can appear many times
with raw as (
    select saved_on, id, record from {{ source('raw', 'raw_usgs_history') }}
    union all
    select saved_on, id, record from {{ source('raw', 'raw_usgs') }}
),

-- Keep the newest version of each one. USGS improves its numbers for weeks
newest as (
    select *
    from raw
    qualify row_number() over (
        partition by id
        order by saved_on desc, lax_int64(record.properties.updated) desc
    ) = 1
),

-- USGS sometimes gives an earthquake a new id. The new record lists the old ones
replaced as (
    select distinct old_id
    from {{ source('raw', 'raw_usgs') }}
    cross join unnest(split(trim(lax_string(record.properties.ids), ','), ',')) as old_id
    where old_id != id
)

select
    id as usgs_id,
    timestamp_millis(lax_int64(record.properties.time)) as happened_at,
    lax_string(record.properties.place) as place,
    lax_float64(record.geometry.coordinates[1]) as latitude,
    lax_float64(record.geometry.coordinates[0]) as longitude,
    lax_float64(record.geometry.coordinates[2]) as depth_km,
    lax_float64(record.properties.mag) as magnitude,
    lower(lax_string(record.properties.magType)) as magnitude_type,
    lax_string(record.properties.type) as event_type,
    lax_float64(record.properties.mmi) as shaking_intensity,
    lax_int64(record.properties.felt) as felt_reports,
    lax_string(record.properties.alert) as alert_level,
    lower(lax_string(record.properties.status)) as status,
    timestamp_millis(lax_int64(record.properties.updated)) as updated_at,
    saved_on,
    lax_string(record.properties.url) as usgs_url
from newest
where id not in (select old_id from replaced)
