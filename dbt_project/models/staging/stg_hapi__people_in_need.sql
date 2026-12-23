-- Total people in need per country (UN OCHA), counted ONCE:
-- intersectoral + total + 'INN' only, latest plan period, lowest admin level available.
with latest_load as (
    select max(split_part(source_file, '/', 1)) as load_day
    from {{ source('raw', 'hapi_records') }}
    where theme = 'humanitarian_needs'
),

base as (
    select
        r.record:location_code::string                                   as iso3,
        r.record:admin_level::int                                        as admin_level,
        try_to_date(left(r.record:reference_period_start::string, 10))   as period_start,
        r.record:population::number                                      as population
    from {{ source('raw', 'hapi_records') }} r
    join latest_load l on split_part(r.source_file, '/', 1) = l.load_day
    where r.theme = 'humanitarian_needs'
      and r.record:sector_code::string = 'Intersectoral'
      and r.record:category::string = 'total'
      and r.record:population_status::string = 'INN'
),

latest_period as (
    select * from base
    qualify period_start = max(period_start) over (partition by iso3)
),

lowest_level as (
    select * from latest_period
    qualify admin_level = min(admin_level) over (partition by iso3)
)

select
    iso3,
    max(period_start) as period_start,
    min(admin_level)  as admin_level_used,
    sum(population)   as people_in_need
from lowest_level
group by iso3
