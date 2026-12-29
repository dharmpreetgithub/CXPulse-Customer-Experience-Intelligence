-- Does the first experience relate to coming back? Everyone gets the same 180-day window,
-- so only first orders before 1 Mar 2018 qualify. Orders within 24h are treated as one basket.
WITH first_orders AS (
    SELECT customer_unique_id, purchased_at, is_late, is_negative
    FROM mart_orders
    WHERE customer_order_no = 1 AND purchased_at < '2018-03-01'
),
flagged AS (
    SELECT f.*,
        EXISTS (
            SELECT 1 FROM mart_orders o
            WHERE o.customer_unique_id = f.customer_unique_id
              AND o.purchased_at >  f.purchased_at + INTERVAL 1 DAY
              AND o.purchased_at <= f.purchased_at + INTERVAL 180 DAY
        ) AS came_back
    FROM first_orders f
)
SELECT 'First delivery' AS factor, CASE WHEN is_late THEN 'Late' ELSE 'On time' END AS experience,
       COUNT(*) AS customers, SUM(came_back::INT) AS returned, AVG(came_back::INT) AS repeat_rate_180d
FROM flagged WHERE is_late IS NOT NULL GROUP BY ALL
UNION ALL
SELECT 'First review', CASE WHEN is_negative THEN 'Negative (1-2)' ELSE 'Neutral or positive (3-5)' END,
       COUNT(*), SUM(came_back::INT), AVG(came_back::INT)
FROM flagged WHERE is_negative IS NOT NULL GROUP BY ALL
ORDER BY 1, 2;
