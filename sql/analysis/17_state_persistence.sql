-- Is a state's delivery problem persistent or a one-off? Counts months above the network rate and finds the
-- longest unbroken run ("gaps and islands"). Months with fewer than 30 delivered orders are skipped.
WITH m AS (
    SELECT customer_state, purchase_month, COUNT(*) AS n, AVG(is_late::INT) AS rate
    FROM mart_orders
    WHERE is_delivered AND purchased_at >= '2017-01-01' AND purchased_at < '2018-09-01'
    GROUP BY 1, 2 HAVING COUNT(*) >= 30
),
net AS (
    SELECT purchase_month, AVG(is_late::INT) AS network_rate
    FROM mart_orders WHERE is_delivered GROUP BY 1
),
flagged AS (
    SELECT m.*, rate > network_rate AS above,
           ROW_NUMBER() OVER (PARTITION BY customer_state ORDER BY purchase_month)
         - ROW_NUMBER() OVER (PARTITION BY customer_state, rate > network_rate ORDER BY purchase_month) AS island
    FROM m JOIN net USING (purchase_month)
),
runs AS (
    SELECT customer_state, COUNT(*) AS run_length FROM flagged WHERE above GROUP BY customer_state, island
)
SELECT f.customer_state, COUNT(*) AS months_measured, SUM(above::INT) AS months_above,
       AVG(above::INT) AS share_above,
       COALESCE((SELECT MAX(run_length) FROM runs r WHERE r.customer_state = f.customer_state), 0) AS longest_run
FROM flagged f
GROUP BY f.customer_state
HAVING COUNT(*) >= 6
ORDER BY share_above DESC, months_measured DESC, customer_state;
