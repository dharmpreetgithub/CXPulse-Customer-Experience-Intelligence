-- Category satisfaction. The on-time, single-seller negative rate isolates dissatisfaction
-- that late delivery and split orders cannot explain (product, listing or packaging issues).
SELECT
    category,
    COUNT(*)                                                             AS orders,
    COUNT(review_score)                                                  AS reviewed_orders,
    SUM(item_value)                                                      AS item_value,
    AVG(review_score)                                                    AS avg_review_score,
    AVG(is_negative::INT)                                                AS negative_review_rate,
    SUM(is_negative::INT)                                                AS negative_reviews,
    AVG(is_late::INT)                                                    AS late_rate,
    COUNT(is_negative) FILTER (WHERE NOT is_late AND n_sellers = 1)      AS clean_reviewed,
    SUM(is_negative::INT) FILTER (WHERE NOT is_late AND n_sellers = 1)   AS clean_negatives,
    AVG(is_negative::INT) FILTER (WHERE NOT is_late AND n_sellers = 1)   AS clean_negative_rate,
    RANK() OVER (ORDER BY AVG(is_negative::INT) DESC)                    AS dissatisfaction_rank
FROM mart_orders
WHERE is_delivered AND category IS NOT NULL
GROUP BY category
HAVING COUNT(*) >= 300
ORDER BY negative_review_rate DESC;
