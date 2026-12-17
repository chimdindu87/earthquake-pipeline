-- The 8.2 off Hokkaido in August 1969 must match the main shock, not the 6.2 a minute before it
select n.noaa_id, u.usgs_id, u.magnitude
from {{ ref('int_noaa_usgs_match') }} as m
inner join {{ ref('stg_noaa') }} as n using (noaa_id)
left join {{ ref('stg_usgs') }} as u using (usgs_id)
where
    n.saved_on = (select max(saved_on) from {{ ref('stg_noaa') }})
    and n.year = 1969 and n.month = 8 and n.day = 11 and n.magnitude > 8
    and u.usgs_id is distinct from 'iscgem805430'
