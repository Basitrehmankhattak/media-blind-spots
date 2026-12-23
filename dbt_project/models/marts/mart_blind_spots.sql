-- THE PRODUCT: attention share vs severity share for every major crisis country.
-- Methodology v1 (see METHODOLOGY.md):
--   severity_share  = average of the country's shares of people in need, displaced and conflict deaths
--   attention_share = the country's share of news articles among the same crisis countries
--   gap_score       = log2(attention_share / severity_share)   -> below -2 = blind spot
with severity as (
    select * from {{ ref('mart_severity_by_country') }}
    -- only real crises: at least 100,000 people in need or displaced
    where greatest(coalesce(people_in_need, 0), coalesce(displaced, 0)) >= 100000
),

attention as (
    select * from {{ ref('mart_attention_by_country') }}
),

mapping as (
    select iso3, max(country_name) as country_name
    from {{ ref('country_mapping') }}
    group by iso3
),

shares as (
    select
        s.*,
        s.people_in_need      / nullif(sum(s.people_in_need)      over (), 0) as pin_share,
        s.displaced           / nullif(sum(s.displaced)           over (), 0) as displaced_share,
        s.conflict_deaths_12m / nullif(sum(s.conflict_deaths_12m) over (), 0) as deaths_share,
        coalesce(a.articles, 0)                                                as articles,
        a.attention_to
    from severity s
    left join attention a on a.iso3 = s.iso3
),

combined as (
    select
        *,
        iff(pin_share is not null, 1, 0)
          + iff(displaced_share is not null, 1, 0)
          + iff(deaths_share is not null, 1, 0)                          as severity_sources,
        (coalesce(pin_share, 0) + coalesce(displaced_share, 0) + coalesce(deaths_share, 0))
          / nullif(severity_sources, 0)                                   as severity_raw,
        articles / nullif(sum(articles) over (), 0)                       as attention_share
    from shares
),

scored as (
    select
        *,
        severity_raw / sum(severity_raw) over ()                          as severity_share
    from combined
)

select
    s.iso3,
    coalesce(m.country_name, s.iso3)                                      as country_name,
    s.people_in_need,
    s.displaced,
    s.conflict_deaths_12m,
    s.articles,
    round(s.severity_share * 100, 2)                                      as severity_share_pct,
    round(s.attention_share * 100, 2)                                     as attention_share_pct,
    round(log(2, (s.attention_share + 0.00001) / s.severity_share), 2)    as gap_score,
    case
        when log(2, (s.attention_share + 0.00001) / s.severity_share) < -2 then 'blind spot'
        when log(2, (s.attention_share + 0.00001) / s.severity_share) >  2 then 'high attention'
        else 'proportional'
    end                                                                   as label,
    case s.severity_sources when 3 then 'high' when 2 then 'medium' else 'low' end as confidence,
    s.people_in_need_period,
    s.idps_period,
    s.refugees_period,
    s.conflict_period_to,
    s.attention_to,
    current_timestamp()                                                   as calculated_at
from scored s
left join mapping m on m.iso3 = s.iso3
order by gap_score
