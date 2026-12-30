# Data dictionary

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), downloaded from [Olist's GitHub repository](https://github.com/olist/work-at-olist-data). It is anonymised. Money is in Brazilian reais (R$).

## Relationships

```mermaid
erDiagram
    CUSTOMERS ||--|| ORDERS : "customer_id"
    ORDERS ||--o{ ORDER_ITEMS : "order_id"
    ORDERS ||--o{ PAYMENTS : "order_id"
    ORDERS ||--o{ REVIEWS : "order_id"
    PRODUCTS ||--o{ ORDER_ITEMS : "product_id"
    SELLERS ||--o{ ORDER_ITEMS : "seller_id"
    CATEGORY_TRANSLATION ||--o{ PRODUCTS : "product_category_name"
    GEOLOCATION }o--o{ CUSTOMERS : "zip prefix"
    GEOLOCATION }o--o{ SELLERS : "zip prefix"
```

One person can have many `customer_id` values, because Olist creates a new one for every order. `customer_unique_id` identifies the person.

## Raw tables

| Table | Rows | One row per | Key |
|---|---|---|---|
| `raw_orders` | 99,441 | order | `order_id` |
| `raw_customers` | 99,441 | order's customer record | `customer_id` |
| `raw_order_items` | 112,650 | item in an order | `order_id`, `order_item_id` |
| `raw_products` | 32,951 | product | `product_id` |
| `raw_sellers` | 3,095 | seller | `seller_id` |
| `raw_payments` | 103,886 | payment within an order | `order_id`, `payment_sequential` |
| `raw_reviews` | 99,224 | review | `review_id`, `order_id` |
| `raw_geolocation` | 1,000,163 | location point | none |
| `raw_category_translation` | 71 | category | `product_category_name` |

DuckDB does not enforce these keys. `src/cxpulse/validate.py` checks that keys are unique and references resolve, and stops the build if not.

### Raw fields used

| Field | Meaning |
|---|---|
| `order_status` | delivered, shipped, canceled, unavailable, invoiced, processing, created or approved |
| `order_purchase_timestamp` | When the customer placed the order |
| `order_approved_at` | When payment was approved |
| `order_delivered_carrier_date` | When the seller handed the parcel to the carrier |
| `order_delivered_customer_date` | When the customer received it |
| `order_estimated_delivery_date` | The date promised to the customer |
| `shipping_limit_date` | Deadline for the seller to hand over the item |
| `price`, `freight_value` | Item price and freight, per item |
| `payment_type`, `payment_installments`, `payment_value` | How the customer paid. *Boleto* is a Brazilian bank slip |
| `review_score` | 1 to 5 stars |
| `review_creation_date`, `review_answer_timestamp` | When the review was requested, and when it was answered |
| `customer_zip_code_prefix`, `seller_zip_code_prefix` | First five digits of the postcode |
| `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm` | Used for weight and volume |

## `mart_orders`: one row per order

99,441 rows. Every KPI uses this table.

| Field | Meaning | Empty when |
|---|---|---|
| `order_id`, `customer_id`, `customer_unique_id` | Order, order-level customer, and person | |
| `order_status` | Status from the source | |
| `purchased_at`, `approved_at`, `shipped_at`, `delivered_at` | Journey timestamps | The step never happened |
| `promised_date` | Promised delivery day | |
| `purchase_month` | First day of the purchase month | |
| `customer_state`, `customer_city` | Where the customer is | |
| `n_items`, `n_sellers` | Items and distinct sellers in the order | The order has no items (775) |
| `item_value`, `freight_value` | Sums over the order's items | No items |
| `weight_g`, `volume_cm3` | Sums over the order's items | No items, or no product size |
| `category`, `main_seller_id`, `seller_state`, `seller_zip` | Taken from the most expensive item | No items |
| `shipping_limit_at` | Latest seller deadline in the order | No items |
| `payment_value`, `installments`, `payment_type` | Total paid, most instalments, and the type with the largest amount | No payment record |
| `review_score`, `review_created_at`, `has_comment` | Latest answered review | No review (768) |
| `distance_km` | Great-circle distance from seller to customer | Location unknown (1,267) |
| `is_delivered` | Status is delivered **and** a delivery time exists | |
| `is_late` | Delivery day is after the promised day | Not delivered |
| `days_vs_promise` | Delivery day minus promised day. Negative means early | Not delivered |
| `delivery_days`, `promised_days` | Days from purchase to delivery, and to the promise | Not delivered (first only) |
| `is_cancelled` | Status is canceled or unavailable | |
| `approval_hours`, `handling_days`, `transit_days` | Length of each stage | The stage never ended |
| `is_late_handoff` | Handed to the carrier after the shipping limit | Never shipped, or no items |
| `is_negative` | Review of 1 or 2 stars | No review |
| `is_same_state` | Seller and customer are in the same state | No items |
| `freight_ratio` | Freight / item value | No items |
| `customer_order_no` | 1 for the person's first order, 2 for the next, and so on | |

Empty flags matter. An undelivered order is neither late nor on time, so `is_late` is empty and the order is left out of the late rate.

## Other modelled tables

| Table | Rows | One row per | Purpose |
|---|---|---|---|
| `mart_order_items` | 112,650 | item | Items with category, size and seller location |
| `mart_order_sellers` | 100,010 | order and seller | Seller scorecard. Delivery and review data repeat for each seller on a split order |
| `model_features` | 96,470 | delivered order | Late-delivery model |
| `recovery_features` | 94,129 | order at its service checkpoint | Service-recovery model |

### `model_features`

| Field | Meaning |
|---|---|
| `is_late` | The outcome to predict (1 or 0) |
| `promised_days`, `distance_km`, `is_same_state`, `item_value`, `freight_value`, `freight_ratio`, `weight_g`, `volume_cm3`, `n_items`, `n_sellers` | As in `mart_orders` |
| `is_boleto`, `purchase_dow`, `purchase_hour` | Paid by bank slip; day of week (1 = Monday); hour |
| `seller_orders_7d` | The seller's orders in the previous 7 days |
| `seller_hist_orders` | The seller's past orders with a known outcome |
| `seller_hist_late_rate`, `seller_hist_late_handoff_rate` | Past rates, pulled towards the average for sellers with few orders |
| `state_late_rate_30d`, `network_late_rate_30d` | Late rate over the last 30 days, known outcomes only |

### `recovery_features`

| Field | Meaning |
|---|---|
| `is_negative` | The outcome to predict |
| `checkpoint_date` | Delivery day, or the day after the promised date if that came first |
| `overdue`, `not_shipped`, `late_handoff` | Status at the checkpoint |
| `days_elapsed`, `days_early` | Days since purchase, and days ahead of the promise |
| `log_item_value`, `log_freight`, `log_weight` | Natural log of 1 + the value, which tames extreme amounts |
| `n_items`, `n_sellers`, `freight_ratio`, `distance_km`, `is_boleto`, `installments` | As above |

## Files the dashboard reads

`data/processed/` holds one Parquet file per result table. The main ones:

| File | Content |
|---|---|
| `orders` | 29 columns of `mart_orders` |
| `sellers`, `states`, `categories`, `lanes` | Performance by group, with tiers |
| `effects`, `problems` | Adjusted gaps and the problem ranking |
| `seller_benchmark`, `worst_combinations`, `state_persistence` | Investigation results |
| `customer_segments`, `cohorts`, `return_effects` | Customer analytics |
| `risk_scores`, `backtest`, `recovery_scores` | Model results |
| `priority_matrix`, `experiment_baselines` | Decision inputs |

`reports/` holds most of the same results as CSV and JSON for people to read.

## Known data problems

| Problem | Count | Handling |
|---|---|---|
| Extra review rows beyond one per order | 551 | Latest answered review kept |
| Orders without a review | 768 | Left out of review KPIs only |
| Orders without items | 775 | No category or seller. Mostly cancelled or unavailable |
| Status "delivered" without a delivery date | 8 | Treated as not delivered |
| Carrier date after delivery date | 23 | Kept. Medians are used for stage times |
| Products without a category | 610 | Labelled "unknown" |
| Duplicate location rows | 261,831 | Reduced to one median point per zip prefix |
| Orders outside January 2017 to August 2018 | 349 | In totals, left out of trends and models |

## Not in the data

Carrier names, returns, refunds, support contacts, stock, browsing, abandoned carts, promotions, customer age or gender, costs and profit.
