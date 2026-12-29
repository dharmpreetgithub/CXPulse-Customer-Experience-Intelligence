-- Monthly cohorts: of the customers whose first order was in month M, how many ordered again k months later?
-- Orders within 24 hours of the first are one shopping trip, not a return.
-- observable = the whole k-th month is inside the data, so a zero means "nobody", not "unknown".
WITH firsts AS (
    SELECT customer_unique_id, purchased_at AS first_at, purchase_month AS cohort
    FROM mart_orders
    WHERE customer_order_no = 1 AND purchased_at >= '2017-01-01' AND purchased_at < '2018-09-01'
),
sizes AS (SELECT cohort, COUNT(*) AS customers FROM firsts GROUP BY cohort),
returns AS (
    SELECT f.cohort, DATE_DIFF('month', f.cohort, o.purchase_month) AS month_no,
           COUNT(DISTINCT f.customer_unique_id) AS returned
    FROM firsts f
    JOIN mart_orders o ON o.customer_unique_id = f.customer_unique_id
                      AND o.purchased_at > f.first_at + INTERVAL 1 DAY
                      AND o.purchased_at < '2018-09-01'
    GROUP BY ALL
),
grid AS (SELECT cohort, customers, UNNEST(RANGE(0, 13)) AS month_no FROM sizes)
SELECT g.cohort, g.customers, g.month_no,
       COALESCE(r.returned, 0)                     AS returned,
       COALESCE(r.returned, 0) * 1.0 / g.customers AS retention_rate
FROM grid g
LEFT JOIN returns r USING (cohort, month_no)
WHERE g.cohort + TO_MONTHS(CAST(g.month_no AS INTEGER)) < DATE '2018-09-01'
ORDER BY g.cohort, g.month_no;
