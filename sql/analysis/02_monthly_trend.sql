-- Monthly trend with month-over-month change and a 3-month moving average (window functions).
WITH m AS (
    SELECT purchase_month,
           COUNT(*)                AS orders,
           AVG(is_late::INT)       AS late_rate,
           AVG(is_negative::INT)   AS negative_review_rate,
           AVG(review_score)       AS avg_review_score,
           AVG(is_cancelled::INT)  AS cancellation_rate,
           AVG(delivery_days)      AS avg_delivery_days,
           AVG(promised_days)      AS avg_promised_days
    FROM mart_orders
    WHERE purchased_at >= '2017-01-01' AND purchased_at < '2018-09-01'
    GROUP BY 1
)
SELECT *,
       late_rate - LAG(late_rate) OVER (ORDER BY purchase_month) AS late_rate_mom_change,
       AVG(late_rate) OVER (ORDER BY purchase_month ROWS 2 PRECEDING) AS late_rate_3m_avg,
       orders * 1.0 / LAG(orders) OVER (ORDER BY purchase_month) - 1 AS order_growth_mom
FROM m
ORDER BY purchase_month;
