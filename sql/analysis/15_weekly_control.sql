-- Weekly late rate against its own trailing eight weeks. A week is flagged when it sits more than three
-- standard errors away, where the error combines week-to-week variation and sampling noise.
WITH w AS (
    SELECT DATE_TRUNC('week', purchased_at)::DATE AS week,
           COUNT(is_late) AS n, AVG(is_late::INT) AS rate
    FROM mart_orders
    WHERE purchased_at >= '2017-01-02' AND purchased_at < '2018-08-27'
    GROUP BY 1
),
t AS (
    SELECT *, AVG(rate)       OVER prior AS baseline,
              VAR_SAMP(rate)  OVER prior AS week_var,
              COUNT(*)        OVER prior AS weeks_before
    FROM w
    WINDOW prior AS (ORDER BY week ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING)
)
SELECT week, n, rate, baseline,
       (rate - baseline) / SQRT(week_var + baseline * (1 - baseline) / n) AS z,
       COALESCE(ABS((rate - baseline) / SQRT(week_var + baseline * (1 - baseline) / n)) >= 3, FALSE) AS is_anomaly
FROM t
WHERE weeks_before = 8
ORDER BY week;
