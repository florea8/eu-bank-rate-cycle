-- One row per quarter of the panel, with the ECB deposit facility rate (in %).
with rates as (
    select
        (date_trunc('quarter', observation_date) + interval '3 months - 1 day')::date
            as period_end,
        avg(value) as dfr_avg,
        (array_agg(value order by observation_date desc))[1] as dfr_end
    from {{ ref('stg_ecb__observations') }}
    where series_id = 'dfr'
    group by 1
),

-- the ECB series runs past the last quarter the EBA published
quarters as (
    select distinct period_end
    from {{ ref('int_eba__bank_values') }}
    where period_end >= '{{ var("panel_start") }}'
)

select
    q.period_end,
    to_char(q.period_end, 'YYYY "Q"Q') as quarter_label,
    r.dfr_avg,
    r.dfr_end
from quarters as q
left join rates as r on r.period_end = q.period_end
