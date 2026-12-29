-- Dose-response: how the negative rate moves with days early or late.
-- pct_reviewed_before_delivery shows how often the review was requested before the parcel arrived.
SELECT
    CASE
        WHEN days_vs_promise <= -15 THEN '15+ early'
        WHEN days_vs_promise <= -8  THEN '8-14 early'
        WHEN days_vs_promise <= -1  THEN '1-7 early'
        WHEN days_vs_promise = 0    THEN 'on the day'
        WHEN days_vs_promise <= 2   THEN '1-2 late'
        WHEN days_vs_promise <= 6   THEN '3-6 late'
        WHEN days_vs_promise <= 14  THEN '7-14 late'
        ELSE '15+ late'
    END                                             AS delay_bucket,
    MIN(days_vs_promise)                            AS sort_key,
    COUNT(*)                                        AS orders,
    AVG(review_score)                               AS avg_review_score,
    AVG(is_negative::INT)                           AS negative_review_rate,
    AVG((review_created_at < delivered_at)::INT)    AS pct_reviewed_before_delivery
FROM mart_orders
WHERE is_delivered AND review_score IS NOT NULL
GROUP BY 1
ORDER BY sort_key;
