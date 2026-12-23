-- Political violence events and deaths per country (ACLED via HAPI), last 12 months.
-- Per country and month we keep the lowest admin level available (no double counting).
with latest_load as (
    select max(split_part(source_file, '/', 1)) as load_day
    from {{ source('raw', 'hapi_records') }}
    where theme = 'conflict_events'
),

base as (
    select
        r.record:location_code::string                                   as iso3,
        r.record:admin_level::int                                        as admin_level,
        try_to_date(left(r.record:reference_period_start::string, 10))   as period_start,
        r.record:events::number                                          as events,
        r.record:fatalities::number                                      as fatalities
    from {{ source('raw', 'hapi_records') }} r
    join latest_load l on split_part(r.source_file, '/', 1) = l.load_day
    where r.theme = 'conflict_events'
      and r.record:event_type::string = 'political_violence'
),

last_12_months as (
    select * from base
    where period_start > (select dateadd(month, -12, max(period_start)) from base)
),

lowest_level as (
    select * from last_12_months
    qualify admin_level = min(admin_level) over (partition by iso3, period_start)
)

select
    iso3,
    min(period_start)            as period_from,
    max(period_start)            as period_to,
    sum(events)                  as conflict_events_12m,
    sum(coalesce(fatalities, 0)) as conflict_deaths_12m
from lowest_level
group by iso3
