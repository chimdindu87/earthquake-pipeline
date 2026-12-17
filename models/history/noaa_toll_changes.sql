-- NOAA edits its death tolls but shows only the latest number. This compares each of our saved copies
-- with the one before it, and keeps every change
with noaa as (
    select * from {{ ref('stg_noaa') }}
),

copies as (
    select saved_on, lag(saved_on) over (order by saved_on) as previous_copy
    from (select distinct saved_on from noaa)
),

-- Each earthquake as it was in the copy before
before as (
    select copies.saved_on as changed_on, noaa.*
    from noaa
    inner join copies on noaa.saved_on = copies.previous_copy
),

-- The same earthquake in the new copy. The first copy has nothing to compare with, so it is left out
now as (
    select copies.saved_on as changed_on, noaa.*
    from noaa
    inner join copies on noaa.saved_on = copies.saved_on
    where copies.previous_copy is not null
)

-- A full join keeps earthquakes that are in only one of the two copies
select
    changed_on,
    noaa_id,
    case
        when before.noaa_id is null then 'Earthquake added'
        when now.noaa_id is null then 'Earthquake removed'
        when before.deaths is null then 'First death count'
        when now.deaths is null then 'Death count removed'
        when now.deaths > before.deaths then 'Toll went up'
        else 'Toll went down'
    end as what_changed,
    coalesce(now.country, before.country) as country,
    coalesce(now.place, before.place) as place,
    coalesce(now.year, before.year) as year,
    before.deaths as deaths_before,
    now.deaths as deaths_now,
    ifnull(now.deaths, 0) - ifnull(before.deaths, 0) as difference
from before
full join now using (changed_on, noaa_id)
where
    before.noaa_id is null
    or now.noaa_id is null
    or before.deaths is distinct from now.deaths
