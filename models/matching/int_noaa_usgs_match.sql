-- Finds the same earthquake in both sources. There is no shared id, so we compare time and place.
--
-- Where the limits come from: we also ran this against USGS records from 40 and 400 days earlier,
-- where any match is luck. Within 2 minutes and 300 km, luck gave at most 2 matches in 3,498.
{% set strong_seconds, strong_km = 16, 100 %}
{% set max_seconds, max_km = 120, 300 %}

with noaa as (
    select * from {{ ref('stg_noaa') }}
    where saved_on = (select max(saved_on) from {{ ref('stg_noaa') }})
),

usgs as (
    select * from {{ ref('stg_usgs') }}
),

-- Comparing every pair would be 2 billion checks, so first keep only pairs in the same or next hour
pairs as (
    select
        noaa.noaa_id,
        usgs.usgs_id,
        abs(timestamp_diff(usgs.happened_at, noaa.happened_at, second)) as seconds_apart,
        st_distance(
            st_geogpoint(usgs.longitude, usgs.latitude), st_geogpoint(noaa.longitude, noaa.latitude)
        ) / 1000 as km_apart,
        abs(usgs.magnitude - noaa.magnitude) as magnitude_apart
    from noaa
    cross join unnest([-1, 0, 1]) as next_hour
    inner join usgs
        on timestamp_trunc(usgs.happened_at, hour)
            = timestamp_add(timestamp_trunc(noaa.happened_at, hour), interval next_hour hour)
),

-- A lower score is a closer match. Magnitude counts triple, because a smaller shock can come seconds before
-- the main one. In 1969 NOAA gave the time of a 6.2 and the size of the 8.2 that followed a minute later
scored as (
    select
        *,
        seconds_apart / {{ strong_seconds }} + km_apart / {{ strong_km }} + 3 * ifnull(magnitude_apart, 0.5) as score
    from pairs
    where seconds_apart <= {{ max_seconds }} and km_apart <= {{ max_km }}
),

ranked as (
    select
        *,
        row_number() over (partition by noaa_id order by score, usgs_id) as noaa_choice,
        row_number() over (partition by usgs_id order by score, noaa_id) as usgs_choice,
        count(*) over (partition by noaa_id) as possible_matches
    from scored
),

-- Keep a pair only when each is the other's closest, so no USGS earthquake is used twice
best as (
    select * from ranked where noaa_choice = 1 and usgs_choice = 1
)

select
    noaa.noaa_id,
    best.usgs_id,
    case
        when best.usgs_id is null then 'none'
        when
            best.seconds_apart <= {{ strong_seconds }} and best.km_apart <= {{ strong_km }}
            and ifnull(best.magnitude_apart, 0) < 1
            then 'strong'
        else 'likely'
    end as match_strength,
    case
        when best.usgs_id is not null then null
        when noaa.happened_at is null then 'NOAA has no exact time'
        when noaa.noaa_id in (select noaa_id from scored) then 'Its closest match fits another earthquake better'
        else 'Nothing close enough in USGS'
    end as why_no_match,
    best.seconds_apart,
    round(best.km_apart, 1) as km_apart,
    round(best.magnitude_apart, 1) as magnitude_apart,
    ifnull(best.possible_matches, 0) as possible_matches
from noaa
left join best using (noaa_id)
