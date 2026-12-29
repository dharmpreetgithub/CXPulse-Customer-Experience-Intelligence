-- 01_staging.sql : typed, cleaned, de-duplicated copies of the nine raw tables.
-- Raw tables (raw_*) are loaded from CSV as text by src/cxpulse/warehouse.py.
-- Zip prefixes are left-padded to 5 characters because some files dropped leading zeros.

CREATE OR REPLACE TABLE stg_orders AS
SELECT
    order_id,
    customer_id,
    order_status,
    CAST(order_purchase_timestamp      AS TIMESTAMP) AS purchased_at,
    CAST(order_approved_at             AS TIMESTAMP) AS approved_at,
    CAST(order_delivered_carrier_date  AS TIMESTAMP) AS shipped_at,
    CAST(order_delivered_customer_date AS TIMESTAMP) AS delivered_at,
    CAST(order_estimated_delivery_date AS DATE)      AS promised_date
FROM raw_orders;

CREATE OR REPLACE TABLE stg_customers AS
SELECT
    customer_id,                                  -- one per order
    customer_unique_id,                           -- the actual person
    LPAD(customer_zip_code_prefix, 5, '0') AS zip_prefix,
    customer_city  AS city,
    customer_state AS state
FROM raw_customers;

CREATE OR REPLACE TABLE stg_sellers AS
SELECT
    seller_id,
    LPAD(seller_zip_code_prefix, 5, '0') AS zip_prefix,
    seller_city  AS city,
    seller_state AS state
FROM raw_sellers;

CREATE OR REPLACE TABLE stg_order_items AS
SELECT
    order_id,
    CAST(order_item_id AS INTEGER)         AS order_item_id,
    product_id,
    seller_id,
    CAST(shipping_limit_date AS TIMESTAMP) AS shipping_limit_at,
    CAST(price AS DOUBLE)                  AS price,
    CAST(freight_value AS DOUBLE)          AS freight_value
FROM raw_order_items;

CREATE OR REPLACE TABLE stg_products AS
SELECT
    p.product_id,
    COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
    TRY_CAST(p.product_weight_g AS DOUBLE)   AS weight_g,
    TRY_CAST(p.product_length_cm AS DOUBLE)
      * TRY_CAST(p.product_height_cm AS DOUBLE)
      * TRY_CAST(p.product_width_cm AS DOUBLE) AS volume_cm3,
    TRY_CAST(p.product_photos_qty AS INTEGER) AS photos_qty
FROM raw_products p
LEFT JOIN raw_category_translation t USING (product_category_name);

CREATE OR REPLACE TABLE stg_payments AS
SELECT
    order_id,
    CAST(payment_sequential AS INTEGER)   AS payment_sequential,
    payment_type,
    CAST(payment_installments AS INTEGER) AS installments,
    CAST(payment_value AS DOUBLE)         AS payment_value
FROM raw_payments;

-- About 550 orders carry more than one review. Keep the most recently answered one,
-- so that the reviews table joins 1:1 to orders and never fans out a count.
CREATE OR REPLACE TABLE stg_reviews AS
SELECT
    order_id,
    review_id,
    CAST(review_score AS INTEGER)              AS review_score,
    CAST(review_creation_date AS TIMESTAMP)    AS review_created_at,
    CAST(review_answer_timestamp AS TIMESTAMP) AS review_answered_at,
    review_comment_message IS NOT NULL         AS has_comment
FROM raw_reviews
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY CAST(review_answer_timestamp AS TIMESTAMP) DESC, review_id
) = 1;

-- Geolocation has ~1M rows and many per zip prefix. Collapse to one median point per
-- prefix; points outside Brazil's bounding box are data errors and are dropped.
CREATE OR REPLACE TABLE stg_geo AS
SELECT
    LPAD(geolocation_zip_code_prefix, 5, '0') AS zip_prefix,
    MEDIAN(CAST(geolocation_lat AS DOUBLE))   AS lat,
    MEDIAN(CAST(geolocation_lng AS DOUBLE))   AS lng
FROM raw_geolocation
WHERE CAST(geolocation_lat AS DOUBLE) BETWEEN -34 AND 6
  AND CAST(geolocation_lng AS DOUBLE) BETWEEN -74 AND -34
GROUP BY 1;
