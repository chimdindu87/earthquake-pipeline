-- The first copy's total, plus every change since, must equal the newest copy's total
with totals as (
    select saved_on, sum(deaths) as deaths from {{ ref('stg_noaa') }} group by saved_on
),

compared as (
    select
        (select deaths from totals order by saved_on limit 1) as first_total,
        (select deaths from totals order by saved_on desc limit 1) as newest_total,
        (select ifnull(sum(difference), 0) from {{ ref('noaa_toll_changes') }}) as changes
)

select * from compared
where first_total + changes != newest_total
