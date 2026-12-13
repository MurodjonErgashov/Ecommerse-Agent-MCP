-- Free-text comments are dropped here: they can contain personal data and
-- are an easy place to hide prompt-injection text.
select
    review_id,
    order_id,
    review_score                  as score,
    (review_comment_message is not null) as has_comment,
    review_creation_date::date    as created_date,
    review_answer_timestamp       as answered_at
from {{ source('raw', 'order_reviews') }}
