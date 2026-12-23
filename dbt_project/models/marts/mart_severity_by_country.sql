-- Crisis severity per country (ISO3), one row per country, from 4 UN/ACLED sources.
with pin as (select * from {{ ref('stg_hapi__people_in_need') }}),
idps as (select * from {{ ref('stg_hapi__idps') }}),
refugees as (select * from {{ ref('stg_hapi__refugees') }}),
conflict as (select * from {{ ref('stg_hapi__conflict') }}),

countries as (
    select iso3 from pin
    union select iso3 from idps
    union select iso3 from refugees
    union select iso3 from conflict
)

select
    c.iso3,
    pin.people_in_need,
    pin.period_start                      as people_in_need_period,
    idps.idps,
    idps.period_start                     as idps_period,
    refugees.refugees_from_country,
    refugees.period_start                 as refugees_period,
    case when idps.idps is null and refugees.refugees_from_country is null then null
         else coalesce(idps.idps, 0) + coalesce(refugees.refugees_from_country, 0)
    end                                   as displaced,
    conflict.conflict_events_12m,
    conflict.conflict_deaths_12m,
    conflict.period_to                    as conflict_period_to
from countries c
left join pin      on pin.iso3 = c.iso3
left join idps     on idps.iso3 = c.iso3
left join refugees on refugees.iso3 = c.iso3
left join conflict on conflict.iso3 = c.iso3
where c.iso3 is not null
