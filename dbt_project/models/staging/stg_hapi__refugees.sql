-- Refugees, asylum-seekers and others in need of international protection,
-- by COUNTRY OF ORIGIN (UNHCR). Totals only (gender = all, age = all).
-- Latest period per origin/asylum pair, then summed over asylum countries.
with latest_load as (
    select max(split_part(source_file, '/', 1)) as load_day
    from {{ source('raw', 'hapi_records') }}
    where theme = 'refugees'
),

base as (
    select
        r.record:origin_location_code::string                            as iso3,
        r.record:asylum_location_code::string                            as asylum_iso3,
        r.record:population_group::string                                as population_group,
        try_to_date(left(r.record:reference_period_start::string, 10))   as period_start,
        r.record:population::number                                      as population
    from {{ source('raw', 'hapi_records') }} r
    join latest_load l on split_part(r.source_file, '/', 1) = l.load_day
    where r.theme = 'refugees'
      and r.record:population_group::string in ('REF', 'ASY', 'OIP')
      and r.record:gender::string = 'all'
      and r.record:age_range::string = 'all'
),

latest_period as (
    select * from base
    qualify period_start = max(period_start) over (partition by iso3, asylum_iso3)
)

select
    iso3,
    max(period_start) as period_start,
    sum(population)   as refugees_from_country
from latest_period
where iso3 is not null
group by iso3
