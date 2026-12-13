-- One row per order. Child tables are aggregated first so joins cannot fan out.
with items as (
    select order_id,
           count(*)           as item_count,
           sum(price)         as items_value,
           sum(freight_value) as freight_value
    from {{ ref('stg_order_items') }}
    group by order_id
),
payments as (
    select order_id, sum(payment_value) as payment_value
    from {{ ref('stg_payments') }}
    group by order_id
),
reviews as (
    -- some orders have several reviews: keep the latest one
    select order_id, score as review_score
    from {{ ref('stg_reviews') }}
    qualify row_number() over (partition by order_id order by answered_at desc, review_id) = 1
)
select
    o.order_id,
    o.customer_id,
    o.order_status,
    o.purchased_at,
    o.purchased_at::date as purchase_date,
    o.approved_at,
    o.delivered_carrier_at,
    o.delivered_customer_at,
    o.estimated_delivery_date,
    date_diff('day', o.purchased_at, o.delivered_customer_at) as delivery_days,
    case
        when o.order_status = 'delivered' and o.delivered_customer_at is not null
            then o.delivered_customer_at::date > o.estimated_delivery_date
    end as is_late,
    coalesce(i.item_count, 0) as item_count,
    coalesce(i.items_value, 0)::decimal(12, 2)   as items_value,
    coalesce(i.freight_value, 0)::decimal(12, 2) as freight_value,
    p.payment_value::decimal(12, 2)              as payment_value,
    r.review_score
from {{ ref('stg_orders') }} o
left join items i using (order_id)
left join payments p using (order_id)
left join reviews r using (order_id)
