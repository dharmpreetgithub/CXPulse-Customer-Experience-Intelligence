-- The same order KPIs for a customer's first order and for later ones.
SELECT
    CASE WHEN customer_order_no = 1 THEN 'First order' ELSE 'Later order' END AS customer_type,
    COUNT(*)                               AS orders,
    AVG(item_value)                        AS avg_order_value,
    MEDIAN(item_value)                     AS median_order_value,
    SUM(freight_value) / SUM(item_value)   AS freight_share,
    COUNT(is_late)                         AS delivered,
    SUM(is_late::INT)                      AS late_orders,
    AVG(is_late::INT)                      AS late_rate,
    COUNT(is_negative)                     AS reviewed,
    SUM(is_negative::INT)                  AS negative_reviews,
    AVG(is_negative::INT)                  AS negative_review_rate,
    AVG(has_comment::INT)                  AS comment_rate
FROM mart_orders
GROUP BY 1 ORDER BY 1;
