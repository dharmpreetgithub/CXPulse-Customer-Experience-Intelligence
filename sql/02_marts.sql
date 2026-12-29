-- 02_marts.sql : analytical model.
--   mart_order_items   grain = order item
--   mart_order_sellers grain = order x seller  (used for seller performance)
--   mart_orders        grain = order           (used for every KPI)
-- All child tables are aggregated to the target grain BEFORE joining, so no join fans out.

CREATE OR REPLACE TABLE mart_order_items AS
SELECT
    i.*,
    p.category,
    p.weight_g,
    p.volume_cm3,
    s.state AS seller_state,
    s.zip_prefix AS seller_zip
FROM stg_order_items i
LEFT JOIN stg_products p USING (product_id)
LEFT JOIN stg_sellers  s USING (seller_id);

CREATE OR REPLACE TABLE mart_orders AS
WITH item_agg AS (
    SELECT
        order_id,
        COUNT(*)                          AS n_items,
        COUNT(DISTINCT seller_id)         AS n_sellers,
        SUM(price)                        AS item_value,
        SUM(freight_value)                AS freight_value,
        SUM(weight_g)                     AS weight_g,
        SUM(volume_cm3)                   AS volume_cm3,
        MAX(shipping_limit_at)            AS shipping_limit_at,
        -- The most expensive line decides the order's "main" category and seller.
        ARG_MAX(category,     price * 1000 - order_item_id) AS category,
        ARG_MAX(seller_id,    price * 1000 - order_item_id) AS main_seller_id,
        ARG_MAX(seller_state, price * 1000 - order_item_id) AS seller_state,
        ARG_MAX(seller_zip,   price * 1000 - order_item_id) AS seller_zip
    FROM mart_order_items
    GROUP BY order_id
),
payment_agg AS (
    SELECT
        order_id,
        SUM(payment_value)                   AS payment_value,
        MAX(installments)                    AS installments,
        ARG_MAX(payment_type, payment_value) AS payment_type
    FROM stg_payments
    GROUP BY order_id
),
joined AS (
    SELECT
        o.*,
        c.customer_unique_id,
        c.state AS customer_state,
        c.city  AS customer_city,
        i.* EXCLUDE (order_id),
        p.payment_value, p.installments, p.payment_type,
        r.review_score, r.review_created_at, r.has_comment,
        -- Great-circle distance between seller and customer zip centroids.
        2 * 6371 * ASIN(SQRT(
            POWER(SIN(RADIANS(gc.lat - gs.lat) / 2), 2)
            + COS(RADIANS(gs.lat)) * COS(RADIANS(gc.lat))
            * POWER(SIN(RADIANS(gc.lng - gs.lng) / 2), 2)
        )) AS distance_km
    FROM stg_orders o
    LEFT JOIN stg_customers c USING (customer_id)
    LEFT JOIN item_agg      i USING (order_id)
    LEFT JOIN payment_agg   p USING (order_id)
    LEFT JOIN stg_reviews   r USING (order_id)
    LEFT JOIN stg_geo gc ON gc.zip_prefix = c.zip_prefix
    LEFT JOIN stg_geo gs ON gs.zip_prefix = i.seller_zip
)
SELECT
    *,
    DATE_TRUNC('month', purchased_at)::DATE AS purchase_month,
    -- Delivered: status says so AND a delivery timestamp exists.
    (order_status = 'delivered' AND delivered_at IS NOT NULL) AS is_delivered,
    -- Late: arrived on a calendar day after the promised day. NULL when not delivered.
    CASE WHEN order_status = 'delivered' AND delivered_at IS NOT NULL
         THEN CAST(delivered_at AS DATE) > promised_date END  AS is_late,
    CASE WHEN order_status = 'delivered' AND delivered_at IS NOT NULL
         THEN DATE_DIFF('day', promised_date, CAST(delivered_at AS DATE)) END AS days_vs_promise,
    CASE WHEN order_status = 'delivered' AND delivered_at IS NOT NULL
         THEN DATE_DIFF('day', CAST(purchased_at AS DATE), CAST(delivered_at AS DATE)) END AS delivery_days,
    DATE_DIFF('day', CAST(purchased_at AS DATE), promised_date) AS promised_days,
    order_status IN ('canceled', 'unavailable')   AS is_cancelled,
    -- Journey stage durations. NULL when a stage was never reached.
    DATE_DIFF('minute', purchased_at, approved_at) / 60.0        AS approval_hours,
    DATE_DIFF('minute', approved_at, shipped_at) / 1440.0        AS handling_days,
    DATE_DIFF('minute', shipped_at, delivered_at) / 1440.0       AS transit_days,
    -- Seller handed the parcel to the carrier after the agreed shipping limit.
    CASE WHEN shipped_at IS NOT NULL AND shipping_limit_at IS NOT NULL
         THEN shipped_at > shipping_limit_at END  AS is_late_handoff,
    CASE WHEN review_score IS NOT NULL THEN review_score <= 2 END AS is_negative,
    customer_state = seller_state                 AS is_same_state,
    CASE WHEN item_value > 0 THEN freight_value / item_value END AS freight_ratio,
    ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY purchased_at, order_id) AS customer_order_no
FROM joined;

CREATE OR REPLACE TABLE mart_order_sellers AS
SELECT
    i.order_id,
    i.seller_id,
    ANY_VALUE(i.seller_state)  AS seller_state,
    SUM(i.price)               AS item_value,
    SUM(i.freight_value)       AS freight_value,
    COUNT(*)                   AS n_items,
    ANY_VALUE(o.purchased_at)  AS purchased_at,
    ANY_VALUE(o.is_delivered)  AS is_delivered,
    ANY_VALUE(o.is_late)       AS is_late,
    ANY_VALUE(o.is_cancelled)  AS is_cancelled,
    ANY_VALUE(o.review_score)  AS review_score,
    ANY_VALUE(o.is_negative)   AS is_negative,
    ANY_VALUE(o.shipped_at) > MAX(i.shipping_limit_at) AS is_late_handoff
FROM mart_order_items i
JOIN mart_orders o USING (order_id)
GROUP BY i.order_id, i.seller_id;
