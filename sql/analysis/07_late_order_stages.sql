-- Where do late orders lose time? Split the journey into approval, seller handling and transit,
-- and classify each late order by whether the seller met its shipping limit.
SELECT
    CASE WHEN NOT is_late      THEN 'On time'
         WHEN is_late_handoff  THEN 'Late: seller missed shipping limit'
         ELSE                       'Late: seller shipped on time'
    END                                                              AS outcome,
    COUNT(*)                                                         AS orders,
    MEDIAN(DATE_DIFF('hour', purchased_at, approved_at) / 24.0)      AS median_approval_days,
    MEDIAN(DATE_DIFF('hour', approved_at, shipped_at) / 24.0)        AS median_seller_days,
    MEDIAN(DATE_DIFF('hour', shipped_at, delivered_at) / 24.0)       AS median_transit_days,
    MEDIAN(promised_days)                                            AS median_promised_days,
    AVG(is_negative::INT)                                            AS negative_review_rate
FROM mart_orders
WHERE is_delivered AND shipped_at IS NOT NULL AND approved_at IS NOT NULL
GROUP BY 1
ORDER BY orders DESC;
