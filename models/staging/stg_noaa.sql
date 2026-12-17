with raw as (
    select saved_on, id, record from {{ source('raw', 'raw_noaa') }}
),

-- Pull each field out of the original record
fields as (
    select
        saved_on,
        cast(id as int64) as noaa_id,
        lax_int64(record.YEAR) as year,
        lax_int64(record.MONTH) as month,
        lax_int64(record.DAY) as day,
        lax_int64(record.HOUR) as hour,
        lax_int64(record.MINUTE) as minute,
        coalesce(cast(floor(lax_float64(record.SECOND)) as int64), 0) as second,
        lax_string(record.COUNTRY) as country_raw,
        lax_string(record.LOCATION_NAME) as place_raw,
        lax_int64(record.REGION_CODE) as region_code,
        lax_float64(record.LATITUDE) as latitude,
        lax_float64(record.LONGITUDE) as longitude,
        lax_float64(record.EQ_DEPTH) as depth_km,
        lax_float64(record.EQ_MAGNITUDE) as magnitude,
        lax_int64(record.INTENSITY) as shaking_intensity,
        -- The total counts tsunamis, landslides and linked eruptions too. Use the earthquake's own count when there is no total
        coalesce(nullif(lax_int64(record.DEATHS_TOTAL), 0), nullif(lax_int64(record.DEATHS), 0)) as deaths,
        lax_int64(record.DEATHS) as deaths_earthquake_only,
        greatest(
            coalesce(lax_int64(record.DEATHS_AMOUNT_ORDER_TOTAL), 0),
            coalesce(lax_int64(record.DEATHS_AMOUNT_ORDER), 0)
        ) as deaths_size_code,
        greatest(
            coalesce(lax_int64(record.DAMAGE_AMOUNT_ORDER_TOTAL), 0),
            coalesce(lax_int64(record.DAMAGE_AMOUNT_ORDER), 0)
        ) as damage_size_code,
        coalesce(nullif(lax_int64(record.INJURIES_TOTAL), 0), nullif(lax_int64(record.INJURIES), 0)) as injuries,
        coalesce(
            nullif(lax_float64(record.DAMAGE_MILLIONS_DOLLARS_TOTAL), 0),
            nullif(lax_float64(record.DAMAGE_MILLIONS_DOLLARS), 0)
        ) as damage_usd_millions,
        coalesce(
            nullif(lax_int64(record.HOUSES_DESTROYED_TOTAL), 0), nullif(lax_int64(record.HOUSES_DESTROYED), 0)
        ) as homes_destroyed,
        coalesce(lax_string(record.FLAG_TSUNAMI) = '1', false) as caused_tsunami,
        coalesce(lax_string(record.FLAG_VOL_EVENT) = '1', false) as linked_to_eruption,
        lax_string(record.URL) as noaa_url
    from raw
)

select
    saved_on,
    noaa_id,
    if(minute is not null, timestamp(datetime(year, month, day, hour, minute, second)), null) as happened_at,
    case
        when minute is not null then 'minute'
        when hour is not null then 'hour'
        when day is not null then 'day'
        when month is not null then 'month'
        else 'year'
    end as time_known_to,
    year,
    month,
    day,
    hour,
    case country_raw
        when 'USA' then 'United States'
        when 'USA TERRITORY' then 'United States (territory)'
        when 'UK' then 'United Kingdom'
        when 'UK TERRITORY' then 'United Kingdom (territory)'
        when 'MYANMAR (BURMA)' then 'Myanmar'
        when 'MICRONESIA, FED. STATES OF' then 'Micronesia'
        else {{ tidy_name('country_raw') }}
    end as country,
    {{ tidy_name('place_raw') }} as place,
    region_code,
    latitude,
    longitude,
    depth_km,
    magnitude,
    shaking_intensity,
    deaths,
    deaths_earthquake_only,
    deaths is null and deaths_size_code > 0 as deaths_without_a_count,
    deaths_size_code,
    injuries,
    damage_usd_millions,
    damage_size_code,
    homes_destroyed,
    caused_tsunami,
    linked_to_eruption,
    noaa_url
from fields
