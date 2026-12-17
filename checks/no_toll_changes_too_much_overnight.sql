-- Our fire drill showed that a typo in a toll, or a renamed column at NOAA, passed every other check.
-- This stops the run when a toll moves by 1,000 people or more, and by more than half, between two copies.
--
-- A real change can be that big, so a person decides. If it is real, add the earthquake's id to this list.
{% set real_changes = [] %}

with copies as (
    select distinct saved_on from {{ ref('stg_noaa') }} order by saved_on desc limit 2
),

before as (
    select noaa_id, year, place, deaths from {{ ref('stg_noaa') }}
    where saved_on = (select min(saved_on) from copies)
),

now as (
    select noaa_id, deaths from {{ ref('stg_noaa') }}
    where saved_on = (select max(saved_on) from copies)
)

select noaa_id, before.year, before.place, before.deaths as deaths_before, now.deaths as deaths_now
from before
left join now using (noaa_id)
where
    abs(ifnull(now.deaths, 0) - ifnull(before.deaths, 0)) >= 1000
    and abs(ifnull(now.deaths, 0) - ifnull(before.deaths, 0)) > 0.5 * ifnull(before.deaths, 0)
    {% if real_changes %} and noaa_id not in ({{ real_changes | join(', ') }}) {% endif %}
