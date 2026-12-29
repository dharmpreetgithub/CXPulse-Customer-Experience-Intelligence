-- How many orders reach each step of the journey, and where the rest stop.
-- negative_rate_stopped_here = reviews from orders that never got past this step.
WITH flags AS (
    SELECT is_negative,
           TRUE                              AS placed,
           approved_at IS NOT NULL           AS approved,
           shipped_at IS NOT NULL            AS shipped,
           is_delivered                      AS delivered,
           is_delivered AND NOT is_late      AS on_time
    FROM mart_orders
),
steps AS (
    SELECT 1 AS step, 'Order placed' AS stage, COUNT(*) AS orders,
           AVG(is_negative::INT) FILTER (WHERE NOT approved) AS negative_rate_stopped_here FROM flags
    UNION ALL
    SELECT 2, 'Payment approved', COUNT(*) FILTER (WHERE approved),
           AVG(is_negative::INT) FILTER (WHERE approved AND NOT shipped) FROM flags
    UNION ALL
    SELECT 3, 'Handed to carrier', COUNT(*) FILTER (WHERE shipped),
           AVG(is_negative::INT) FILTER (WHERE shipped AND NOT delivered) FROM flags
    UNION ALL
    SELECT 4, 'Delivered', COUNT(*) FILTER (WHERE delivered),
           AVG(is_negative::INT) FILTER (WHERE delivered AND NOT on_time) FROM flags
    UNION ALL
    SELECT 5, 'Delivered on time', COUNT(*) FILTER (WHERE on_time),
           AVG(is_negative::INT) FILTER (WHERE on_time) FROM flags
)
SELECT *, orders * 1.0 / FIRST_VALUE(orders) OVER (ORDER BY step) AS share_of_placed,
       LAG(orders) OVER (ORDER BY step) - orders                  AS lost_since_previous
FROM steps
ORDER BY step;
