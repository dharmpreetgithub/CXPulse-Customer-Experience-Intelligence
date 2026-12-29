-- 04_recovery_features.sql : one row per order at its SERVICE CHECKPOINT, the day it was delivered
-- or the day after its promised date, whichever came first. Olist's review request usually goes out one
-- day after delivery, or two days after a missed promise, so this is the last useful moment to step in.
--
-- Uses only facts visible at the checkpoint. Orders already reviewed by then are left out.
-- Cancelled and unavailable orders are left out because the data does not say WHEN they were cancelled.

CREATE OR REPLACE TABLE recovery_features AS
WITH checkpoint AS (
    SELECT o.*, r.review_answered_at,
           LEAST(COALESCE(CAST(delivered_at AS DATE), DATE '2099-01-01'), promised_date + 1) AS checkpoint_date
    FROM mart_orders o
    JOIN stg_reviews r USING (order_id)
    WHERE NOT is_cancelled AND n_items IS NOT NULL
)
SELECT
    order_id, purchased_at, checkpoint_date, review_answered_at, customer_state, category,
    main_seller_id AS seller_id,
    is_negative::INT AS is_negative,
    (delivered_at IS NULL OR CAST(delivered_at AS DATE) > promised_date)::INT       AS overdue,
    (shipped_at IS NULL OR CAST(shipped_at AS DATE) > checkpoint_date)::INT         AS not_shipped,
    CASE WHEN CAST(shipped_at AS DATE) <= checkpoint_date
         THEN (shipped_at > shipping_limit_at)::INT
         ELSE (CAST(shipping_limit_at AS DATE) < checkpoint_date)::INT END          AS late_handoff,
    DATE_DIFF('day', CAST(purchased_at AS DATE), checkpoint_date)                   AS days_elapsed,
    DATE_DIFF('day', checkpoint_date, promised_date)                                AS days_early,
    n_items, n_sellers,
    LN(1 + item_value) AS log_item_value, LN(1 + freight_value) AS log_freight, freight_ratio,
    LN(1 + weight_g) AS log_weight, distance_km,
    (payment_type = 'boleto')::INT AS is_boleto, installments
FROM checkpoint
WHERE CAST(review_created_at AS DATE) > checkpoint_date;
