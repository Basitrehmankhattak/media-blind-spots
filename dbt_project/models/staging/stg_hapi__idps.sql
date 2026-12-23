-- Internally displaced people per country (IOM), latest period/round, lowest admin level.
with latest_load as (
    select max(split_part(source_file, '/', 1)) as load_day
    from {{ source('raw', 'hapi_records') }}
    where theme = 'idps'
),

base as (
    select
        r.record:location_code::string                                   as iso3,
        r.record:admin_level::int                                        as admin_level,
        try_to_date(left(r.record:reference_period_start::string, 10))   as period_start,
        r.record:reporting_round::number                                 as reporting_round,
        r.record:population::number                                      as population
    from {{ source('raw', 'hapi_records') }} r
    join latest_load l on split_part(r.source_file, '/', 1) = l.load_day
    where r.theme = 'idps'
),

latest_period as (
    select * from base
    qualify period_start = max(period_start) over (partition by iso3)
),

latest_round as (
    select * from latest_period
    qualify coalesce(reporting_round, -1) = max(coalesce(reporting_round, -1)) over (partition by iso3)
),

lowest_level as (
    select * from latest_round
    qualify admin_level = min(admin_level) over (partition by iso3)
)

select
    iso3,
    max(period_start) as period_start,
    min(admin_level)  as admin_level_used,
    sum(population)   as idps
from lowest_level
group by iso3
