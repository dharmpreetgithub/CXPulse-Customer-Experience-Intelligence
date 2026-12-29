-- Pareto: how concentrated are negative reviews among sellers?
WITH s AS (
    SELECT seller_id, COUNT(*) AS orders, SUM(is_negative::INT) AS negatives
    FROM mart_order_sellers GROUP BY seller_id
),
r AS (
    SELECT *,
           ROW_NUMBER() OVER (ORDER BY negatives DESC, orders, seller_id) AS seller_rank,
           COUNT(*) OVER ()                                               AS sellers,
           SUM(negatives) OVER (ORDER BY negatives DESC, orders, seller_id ROWS UNBOUNDED PRECEDING)
               * 1.0 / SUM(negatives) OVER ()                             AS cum_negative_share,
           SUM(orders) OVER (ORDER BY negatives DESC, orders, seller_id ROWS UNBOUNDED PRECEDING)
               * 1.0 / SUM(orders) OVER ()                                AS cum_order_share
    FROM s
)
SELECT seller_rank, seller_rank * 1.0 / sellers AS seller_share, seller_id, orders, negatives,
       cum_negative_share, cum_order_share
FROM r ORDER BY seller_rank;
