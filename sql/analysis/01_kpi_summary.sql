-- Headline KPIs. AVG over a boolean cast skips NULLs, so each rate uses only the orders
-- for which it is defined (late rate: delivered orders; review rates: reviewed orders).
WITH customers AS (
    SELECT customer_unique_id, COUNT(*) AS orders
    FROM mart_orders GROUP BY 1
)
SELECT
    COUNT(*)                                        AS orders,
    COUNT(*) FILTER (WHERE is_delivered)            AS delivered_orders,
    COUNT(review_score)                             AS reviewed_orders,
    AVG(review_score)                               AS avg_review_score,
    AVG(is_negative::INT)                           AS negative_review_rate,
    1 - AVG(is_late::INT)                           AS on_time_rate,
    AVG(is_late::INT)                               AS late_rate,
    COUNT(*) FILTER (WHERE is_late)                 AS late_orders,
    AVG(days_vs_promise) FILTER (WHERE is_late)     AS avg_delay_days,
    MEDIAN(days_vs_promise) FILTER (WHERE is_late)  AS median_delay_days,
    AVG(delivery_days)                              AS avg_delivery_days,
    AVG(is_cancelled::INT)                          AS cancellation_rate,
    1 - AVG(is_delivered::INT)                      AS non_delivery_rate,
    SUM(item_value)                                 AS item_value,
    SUM(freight_value) / SUM(item_value)            AS freight_share,
    AVG(freight_value)                              AS avg_freight,
    (SELECT AVG((orders >= 2)::INT) FROM customers) AS repeat_purchase_rate,
    (SELECT COUNT(*) FROM customers)                AS customers
FROM mart_orders;
