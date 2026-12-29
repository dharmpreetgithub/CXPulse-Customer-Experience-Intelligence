-- RFM per person (customer_unique_id). Snapshot = 1 Sep 2018, the day after the last full month.
-- Frequency is a yes/no flag, not a quintile: only ~3% of customers ever ordered twice.
WITH c AS (
    SELECT
        customer_unique_id,
        COUNT(*)                                        AS frequency,
        DATE_DIFF('day', MAX(purchased_at), TIMESTAMP '2018-09-01') AS recency_days,
        SUM(item_value)                                 AS monetary,
        ARG_MAX(is_negative, purchased_at)              AS last_review_negative,
        ARG_MAX(COALESCE(is_late, FALSE), purchased_at) AS last_order_late,
        ARG_MAX(customer_state, purchased_at)           AS customer_state
    FROM mart_orders
    WHERE purchased_at < '2018-09-01' AND item_value IS NOT NULL
    GROUP BY 1
),
scored AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days DESC, customer_unique_id) AS r_score,   -- 5 = most recent
        NTILE(5) OVER (ORDER BY monetary, customer_unique_id)          AS m_score    -- 5 = highest spend
    FROM c
)
SELECT *,
    CASE
        WHEN frequency >= 2 AND m_score >= 4 THEN 'Returning, high value'
        WHEN frequency >= 2                  THEN 'Returning, standard'
        WHEN m_score = 5 AND r_score >= 3    THEN 'New, high value'
        WHEN m_score = 5                     THEN 'Lapsed, high value'
        WHEN r_score >= 3                    THEN 'New, standard'
        ELSE                                      'Lapsed, standard'
    END AS segment
FROM scored;
