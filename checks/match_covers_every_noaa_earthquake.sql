-- Every earthquake in the newest NOAA copy must have a row, matched or not
with newest as (
    select noaa_id from {{ ref('stg_noaa') }}
    where saved_on = (select max(saved_on) from {{ ref('stg_noaa') }})
)

select noaa_id
from newest
full join {{ ref('int_noaa_usgs_match') }} as m using (noaa_id)
where newest.noaa_id is null or m.noaa_id is null
