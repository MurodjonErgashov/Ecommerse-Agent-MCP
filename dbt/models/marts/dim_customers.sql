-- MASKING: customer_unique_id -> salted hash; zip prefix dropped.
select
    customer_id,
    md5('{{ env_var("MASK_SALT", "change-me") }}' || customer_unique_id) as customer_key,
    customer_city  as city,
    customer_state as state
from {{ source('raw', 'customers') }}
