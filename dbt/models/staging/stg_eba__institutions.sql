select
    exercise,
    lei_code,
    name
from {{ source('raw', 'eba_institutions') }}
