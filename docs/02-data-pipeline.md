# Data pipeline

```mermaid
flowchart LR
    K[Kaggle zip<br/>9 CSVs] --> R[raw.*<br/>warehouse.duckdb]
    R --> ST[staging views]
    R --> M[marts tables]
    ST --> M
    M -->|publish| AG[(agent.duckdb)]
```

`make data` runs four steps: `download_data.py`, `load_raw.py`, `dbt build` (models and
tests), `publish_agent_db.py`.

## Star schema

```mermaid
erDiagram
    dim_customers ||--o{ fct_orders : places
    fct_orders ||--o{ fct_order_items : contains
    fct_orders ||--o{ fct_payments : paid_by
    fct_orders ||--o{ fct_reviews : reviewed_in
    dim_products ||--o{ fct_order_items : is
    dim_sellers ||--o{ fct_order_items : sold_by
```

| Table | Grain | Rows |
|---|---|---|
| fct_orders | one order | 99,441 |
| fct_order_items | one item in an order | 112,650 |
| fct_payments | one payment | 103,886 |
| fct_reviews | one (review, order) | 99,224 |
| dim_customers | one customer_id | 99,441 |
| dim_products | one product | 32,951 |
| dim_sellers | one seller | 3,095 |

## Traps in this dataset (interviewers like these)

1. `customer_id` is new for every order. Counting people needs `customer_unique_id`
   (here `customer_key`).
2. Joining orders to items **and** payments multiplies rows and inflates revenue.
   `fct_orders` pre-aggregates each child first to prevent it.
3. `review_id` is not unique, and some orders have several reviews.
4. Some product categories have no English translation.
5. 2016 and late 2018 have very little data.

## Masking

| Raw column | In agent.duckdb |
|---|---|
| customer_unique_id | salted hash `customer_key` |
| zip code prefixes | removed |
| review title and message | removed; only `has_comment` |
| geolocation table | not published |

The hash still lets you count repeat buyers. It is pseudonymisation, not anonymisation:
whoever has the salt and a list of ids can match them. Change `MASK_SALT` in `.env`.

## Semantic layer

`semantic/semantic_layer.yml` holds what the schema cannot say: that revenue excludes
freight and canceled orders, that `is_late` is NULL for undelivered orders, which joins
fan out. The agent receives it through `list_tables` and `describe_table`.

When the agent gets a business question wrong, look here before editing the prompt.
