-- One row per GDELT event, cleaned and typed. Duplicates removed.
with source as (
    select * from {{ source('raw', 'gdelt_events') }}
)

select
    global_event_id,
    to_date(to_varchar(event_date), 'YYYYMMDD')                       as event_date,
    to_timestamp_ntz(to_varchar(date_added), 'YYYYMMDDHH24MISS')      as published_at,
    to_date(to_timestamp_ntz(to_varchar(date_added), 'YYYYMMDDHH24MISS')) as published_date,
    action_geo_country_fips                                           as country_fips,
    num_articles,
    num_mentions,
    num_sources,
    event_root_code,
    quad_class,
    goldstein_scale,
    avg_tone,
    source_url,
    source_file,
    loaded_at
from source
where action_geo_country_fips is not null
qualify row_number() over (partition by global_event_id order by loaded_at desc) = 1
