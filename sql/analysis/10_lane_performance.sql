-- Seller state -> customer state lanes. Ranked by late orders above what the network rate implies.
WITH lanes AS (
    SELECT seller_state, customer_state,
           COUNT(*) AS delivered_orders, SUM(is_late::INT) AS late_orders,
           AVG(is_late::INT) AS late_rate, AVG(is_negative::INT) AS negative_review_rate,
           MEDIAN(distance_km) AS median_distance_km
    FROM mart_orders
    WHERE is_delivered AND seller_state IS NOT NULL
    GROUP BY 1, 2
    HAVING COUNT(*) >= 200
),
network AS (SELECT AVG(is_late::INT) AS rate FROM mart_orders WHERE is_delivered)
SELECT l.*, l.late_orders - l.delivered_orders * n.rate AS excess_late_orders,
       DENSE_RANK() OVER (ORDER BY l.late_orders - l.delivered_orders * n.rate DESC) AS lane_rank
FROM lanes l CROSS JOIN network n
ORDER BY lane_rank;
