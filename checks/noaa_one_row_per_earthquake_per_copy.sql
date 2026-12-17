select saved_on, noaa_id, count(*) as copies
from {{ ref('stg_noaa') }}
group by saved_on, noaa_id
having count(*) > 1
