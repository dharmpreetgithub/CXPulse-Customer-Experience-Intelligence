-- Customer behaviour by state: value, repeat rate and experience.
WITH c AS (
    SELECT customer_unique_id, ARG_MIN(customer_state, purchased_at) AS customer_state,
           COUNT(*) AS orders, SUM(item_value) AS spend, SUM(freight_value) AS freight,
           BOOL_OR(is_negative) AS any_negative
    FROM mart_orders GROUP BY 1
)
SELECT customer_state, COUNT(*) AS customers, AVG(spend) AS avg_spend, MEDIAN(spend) AS median_spend,
       SUM(freight) / SUM(spend) AS freight_share,
       AVG((orders >= 2)::INT) AS repeat_rate, SUM((orders >= 2)::INT) AS repeat_customers,
       AVG(any_negative::INT) AS customers_with_negative_review,
       COUNT(*) * 1.0 / SUM(COUNT(*)) OVER () AS share_of_customers
FROM c GROUP BY customer_state ORDER BY customers DESC;
