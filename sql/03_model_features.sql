-- 03_model_features.sql : one row per delivered order, using ONLY facts known at checkout.
--
-- Leakage rule. A past order's outcome counts as history only from the moment it was KNOWN:
--   on-time order -> the day after it was delivered
--   late order    -> the day after its promised date passed
-- Every history feature below is an ASOF join on that "known" date, never on the purchase date.
-- Actual ship, delivery and review timestamps of the order being scored are never used.

CREATE OR REPLACE TEMP TABLE outcome_events AS
SELECT
    main_seller_id AS seller_id,
    customer_state,
    CAST(LEAST(CAST(delivered_at AS DATE), promised_date) + 1 AS TIMESTAMP) AS known_at,
    is_late::INT AS late
FROM mart_orders
WHERE is_delivered;

-- Running totals per seller, per state and network-wide: one row per (key, known_at).
CREATE OR REPLACE TEMP TABLE hist_seller AS
SELECT seller_id, known_at,
       SUM(SUM(late)) OVER w AS cum_late, SUM(COUNT(*)) OVER w AS cum_orders
FROM outcome_events GROUP BY seller_id, known_at
WINDOW w AS (PARTITION BY seller_id ORDER BY known_at ROWS UNBOUNDED PRECEDING);

CREATE OR REPLACE TEMP TABLE hist_state AS
SELECT customer_state, known_at,
       SUM(SUM(late)) OVER w AS cum_late, SUM(COUNT(*)) OVER w AS cum_orders
FROM outcome_events GROUP BY customer_state, known_at
WINDOW w AS (PARTITION BY customer_state ORDER BY known_at ROWS UNBOUNDED PRECEDING);

CREATE OR REPLACE TEMP TABLE hist_network AS
SELECT known_at,
       SUM(SUM(late)) OVER w AS cum_late, SUM(COUNT(*)) OVER w AS cum_orders
FROM outcome_events GROUP BY known_at
WINDOW w AS (ORDER BY known_at ROWS UNBOUNDED PRECEDING);

-- Late handoffs are known at the shipping limit, or at handoff if that came first.
CREATE OR REPLACE TEMP TABLE hist_handoff AS
WITH e AS (
    SELECT seller_id,
           CAST(CAST(LEAST(o.shipped_at, i.limit_at) AS DATE) + 1 AS TIMESTAMP) AS known_at,
           (o.shipped_at > i.limit_at)::INT AS late_handoff
    FROM (SELECT order_id, seller_id, MAX(shipping_limit_at) AS limit_at
          FROM mart_order_items GROUP BY 1, 2) i
    JOIN stg_orders o USING (order_id)
    WHERE o.shipped_at IS NOT NULL
)
SELECT seller_id, known_at,
       SUM(SUM(late_handoff)) OVER w AS cum_late, SUM(COUNT(*)) OVER w AS cum_orders
FROM e GROUP BY seller_id, known_at
WINDOW w AS (PARTITION BY seller_id ORDER BY known_at ROWS UNBOUNDED PRECEDING);

CREATE OR REPLACE TABLE model_features AS
WITH base AS (
    SELECT
        order_id, purchased_at, promised_date, customer_state, category,
        main_seller_id AS seller_id,
        is_late::INT AS is_late,
        promised_days, distance_km, is_same_state::INT AS is_same_state,
        item_value, freight_value, freight_ratio, weight_g, volume_cm3,
        n_items, n_sellers,
        (payment_type = 'boleto')::INT  AS is_boleto,
        EXTRACT(ISODOW FROM purchased_at) AS purchase_dow,
        EXTRACT(HOUR   FROM purchased_at) AS purchase_hour,
        -- Seller workload: orders placed with this seller in the previous 7 days.
        COUNT(*) OVER (
            PARTITION BY main_seller_id ORDER BY purchased_at
            RANGE BETWEEN INTERVAL 7 DAY PRECEDING AND INTERVAL 1 SECOND PRECEDING
        ) AS seller_orders_7d,
        purchased_at - INTERVAL 30 DAY AS t30
    FROM mart_orders
    WHERE is_delivered AND main_seller_id IS NOT NULL
)
SELECT
    b.* EXCLUDE (t30),
    COALESCE(s.cum_orders, 0) AS seller_hist_orders,
    -- Smoothed towards the network rate with 20 pseudo-orders, so new sellers are not extreme.
    (COALESCE(s.cum_late, 0) + 20 * COALESCE(n.cum_late / n.cum_orders, 0.07))
        / (COALESCE(s.cum_orders, 0) + 20)  AS seller_hist_late_rate,
    (COALESCE(h.cum_late, 0) + 20 * 0.09)
        / (COALESCE(h.cum_orders, 0) + 20)  AS seller_hist_late_handoff_rate,
    -- Trailing 30 days = running total now minus running total 30 days ago.
    (COALESCE(st.cum_late, 0) - COALESCE(st0.cum_late, 0) + 20 * 0.07)
        / (COALESCE(st.cum_orders, 0) - COALESCE(st0.cum_orders, 0) + 20) AS state_late_rate_30d,
    (COALESCE(n.cum_late, 0) - COALESCE(n0.cum_late, 0) + 20 * 0.07)
        / (COALESCE(n.cum_orders, 0) - COALESCE(n0.cum_orders, 0) + 20)   AS network_late_rate_30d
FROM base b
ASOF LEFT JOIN hist_seller  s   ON b.seller_id = s.seller_id AND b.purchased_at >= s.known_at
ASOF LEFT JOIN hist_handoff h   ON b.seller_id = h.seller_id AND b.purchased_at >= h.known_at
ASOF LEFT JOIN hist_state   st  ON b.customer_state = st.customer_state AND b.purchased_at >= st.known_at
ASOF LEFT JOIN hist_state   st0 ON b.customer_state = st0.customer_state AND b.t30 >= st0.known_at
ASOF LEFT JOIN hist_network n   ON b.purchased_at >= n.known_at
ASOF LEFT JOIN hist_network n0  ON b.t30 >= n0.known_at;
