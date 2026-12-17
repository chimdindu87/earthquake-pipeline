-- Cleaning must not lose an earthquake, add one, or change the death toll.
-- The toll here is worked out a second way, straight from the raw records.
with raw as (
    select
        saved_on,
        count(*) as earthquakes,
        sum(if(
            ifnull(lax_int64(record.DEATHS_TOTAL), 0) > 0,
            lax_int64(record.DEATHS_TOTAL),
            ifnull(lax_int64(record.DEATHS), 0)
        )) as deaths
    from {{ source('raw', 'raw_noaa') }}
    group by saved_on
),

clean as (
    select saved_on, count(*) as earthquakes, sum(ifnull(deaths, 0)) as deaths
    from {{ ref('stg_noaa') }}
    group by saved_on
)

select *
from raw
full join clean using (saved_on)
where raw.earthquakes is distinct from clean.earthquakes or raw.deaths is distinct from clean.deaths
