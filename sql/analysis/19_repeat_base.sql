-- One row per customer whose first order leaves a full 180-day window to observe a return.
-- Feeds the adjusted comparison in src/cxpulse/customers.py.
WITH f AS (
    SELECT * FROM mart_orders
    WHERE customer_order_no = 1 AND purchased_at >= '2017-01-01' AND purchased_at < '2018-03-01'
      AND item_value IS NOT NULL
)
SELECT f.customer_unique_id, f.purchase_month, f.customer_state, f.category, f.item_value, f.is_late,
       f.is_negative, f.is_delivered,
       EXISTS (
           SELECT 1 FROM mart_orders o
           WHERE o.customer_unique_id = f.customer_unique_id
             AND o.purchased_at >  f.purchased_at + INTERVAL 1 DAY
             AND o.purchased_at <= f.purchased_at + INTERVAL 180 DAY
       ) AS came_back
FROM f;
