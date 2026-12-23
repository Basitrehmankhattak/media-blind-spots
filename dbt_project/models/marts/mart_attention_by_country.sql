-- Media attention per country (ISO3): GDELT articles over the last 30 days of data.
with events as (
    select * from {{ ref('stg_gdelt__events') }}
),

mapping as (
    select * from {{ ref('country_mapping') }}
),

last_day as (
    select max(published_date) as max_day from events
)

select
    m.iso3,
    max(m.country_name)      as country_name,
    sum(e.num_articles)      as articles,
    count(*)                 as events,
    min(e.published_date)    as attention_from,
    max(e.published_date)    as attention_to
from events e
join mapping m on e.country_fips = m.fips_code
where e.published_date > (select dateadd(day, -30, max_day) from last_day)
group by m.iso3
