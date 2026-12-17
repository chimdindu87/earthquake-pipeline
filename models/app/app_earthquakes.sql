-- The table behind the app: one row per earthquake, from NOAA's newest copy.
-- dbt builds it only after every check on stg_noaa passes. If one fails, this keeps last night's version
select * except (saved_on), saved_on as noaa_copy_from
from {{ ref('stg_noaa') }}
where saved_on = (select max(saved_on) from {{ ref('stg_noaa') }})
