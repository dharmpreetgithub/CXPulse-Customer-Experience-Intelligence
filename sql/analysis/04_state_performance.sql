-- Delivery performance by customer state, with each state's share of all late orders.
SELECT
    customer_state,
    COUNT(*)                                          AS delivered_orders,
    SUM(is_late::INT)                                 AS late_orders,
    AVG(is_late::INT)                                 AS late_rate,
    SUM(is_late::INT) * 1.0 / SUM(SUM(is_late::INT)) OVER () AS share_of_late_orders,
    AVG(delivery_days)                                AS avg_delivery_days,
    AVG(promised_days)                                AS avg_promised_days,
    AVG(freight_value)                                AS avg_freight,
    SUM(freight_value) / SUM(item_value)              AS freight_share,
    AVG(review_score)                                 AS avg_review_score,
    AVG(is_negative::INT)                             AS negative_review_rate
FROM mart_orders
WHERE is_delivered
GROUP BY customer_state
ORDER BY late_orders DESC;
