-- Freight burden and order value against experience, in equal-sized quintiles.
WITH b AS (
    SELECT is_negative, is_late, freight_ratio, item_value,
           NTILE(5) OVER (ORDER BY freight_ratio, order_id) AS freight_q,
           NTILE(5) OVER (ORDER BY item_value, order_id)    AS value_q
    FROM mart_orders WHERE is_delivered AND freight_ratio IS NOT NULL
)
SELECT 'Freight as share of item value' AS measure, freight_q AS quintile, COUNT(*) AS orders,
       MIN(freight_ratio) AS band_min, MAX(freight_ratio) AS band_max,
       AVG(is_negative::INT) AS negative_review_rate, AVG(is_late::INT) AS late_rate
FROM b GROUP BY freight_q
UNION ALL
SELECT 'Order value (R$)', value_q, COUNT(*), MIN(item_value), MAX(item_value),
       AVG(is_negative::INT), AVG(is_late::INT)
FROM b GROUP BY value_q
ORDER BY 1, 2;
