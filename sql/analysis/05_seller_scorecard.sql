-- Seller scorecard at order x seller grain, with percentile ranks and cumulative revenue share.
WITH s AS (
    SELECT
        seller_id,
        ANY_VALUE(seller_state)       AS seller_state,
        COUNT(*)                      AS orders,
        SUM(item_value)               AS item_value,
        COUNT(is_late)                AS delivered_orders,
        SUM(is_late::INT)             AS late_orders,
        AVG(is_late::INT)             AS late_rate,
        COUNT(is_late_handoff)        AS handoffs,
        SUM(is_late_handoff::INT)     AS late_handoffs,
        AVG(is_late_handoff::INT)     AS late_handoff_rate,
        COUNT(review_score)           AS reviewed_orders,
        SUM(is_negative::INT)         AS negative_reviews,
        AVG(is_negative::INT)         AS negative_review_rate,
        AVG(review_score)             AS avg_review_score,
        AVG(is_cancelled::INT)        AS cancellation_rate
    FROM mart_order_sellers
    GROUP BY seller_id
)
SELECT *,
       SUM(item_value) OVER (ORDER BY item_value DESC, seller_id ROWS UNBOUNDED PRECEDING)
           / SUM(item_value) OVER ()                               AS cum_value_share,
       PERCENT_RANK() OVER (ORDER BY negative_review_rate)         AS negative_rate_pctile,
       NTILE(10) OVER (ORDER BY item_value DESC, seller_id)        AS value_decile
FROM s
ORDER BY item_value DESC;
