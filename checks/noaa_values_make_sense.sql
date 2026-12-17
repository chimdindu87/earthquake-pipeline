-- Catches a mix-up at the source, such as latitude and longitude swapped or a toll below zero.
select *
from {{ ref('stg_noaa') }}
where
    latitude is null or longitude is null
    or abs(latitude) > 90 or abs(longitude) > 180
    or magnitude not between 0 and 10
    or depth_km not between 0 and 800
    or shaking_intensity not between 1 and 12
    or deaths < 0 or injuries < 0 or damage_usd_millions < 0 or homes_destroyed < 0
    or year < 1921 or date(happened_at) > date_add(saved_on, interval 1 day)
