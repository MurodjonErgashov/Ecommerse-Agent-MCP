select
    order_id,
    order_item_id,
    product_id,
    seller_id,
    shipping_limit_date as shipping_limit_at,
    price::decimal(12, 2)         as price,
    freight_value::decimal(12, 2) as freight_value
from {{ source('raw', 'order_items') }}
