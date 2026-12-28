-- One row per bank, with its name and country as given in its latest exercise.
select distinct on (lei_code)
    lei_code,
    bank_name,
    country
from {{ ref('int_eba__bank_values') }}
order by lei_code, period_end desc
