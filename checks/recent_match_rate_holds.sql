-- Since 2022, 195 of 199 matched when we first tested. If it falls under 95%, something broke
with recent as (
    select m.match_strength
    from {{ ref('int_noaa_usgs_match') }} as m
    inner join {{ ref('stg_noaa') }} as n using (noaa_id)
    where n.year >= 2022 and n.saved_on = (select max(saved_on) from {{ ref('stg_noaa') }})
)

select countif(match_strength != 'none') / count(*) as match_rate
from recent
having match_rate < 0.95
