"""Data quality checks on the raw tables, keys, and join cardinality."""
import pandas as pd


def _one(con, sql):
    return con.execute(sql).fetchone()[0]


def run_checks(con):
    """Return a DataFrame of checks. status is PASS, FAIL (blocks the build) or NOTE (known, handled)."""
    rows = []

    def add(area, check, value, ok, handling="", note_only=False):
        status = "PASS" if ok else ("NOTE" if note_only else "FAIL")
        rows.append(dict(area=area, check=check, value=value, status=status, handling=handling))

    # 1. Primary keys must be unique.
    for table, key in [("stg_orders", "order_id"), ("stg_customers", "customer_id"),
                       ("stg_sellers", "seller_id"), ("stg_products", "product_id"),
                       ("stg_reviews", "order_id"), ("stg_geo", "zip_prefix"),
                       ("stg_order_items", "order_id || '-' || order_item_id"),
                       ("stg_payments", "order_id || '-' || payment_sequential")]:
        d = _one(con, f"SELECT COUNT(*) - COUNT(DISTINCT {key}) FROM {table}")
        add("Uniqueness", f"{table}: duplicate keys", d, d == 0)

    # 2. Foreign keys must resolve.
    for child, col, parent in [("stg_order_items", "order_id", "stg_orders"),
                               ("stg_order_items", "product_id", "stg_products"),
                               ("stg_order_items", "seller_id", "stg_sellers"),
                               ("stg_payments", "order_id", "stg_orders"),
                               ("stg_reviews", "order_id", "stg_orders"),
                               ("stg_orders", "customer_id", "stg_customers")]:
        d = _one(con, f"SELECT COUNT(*) FROM {child} c ANTI JOIN {parent} p USING ({col})")
        add("Referential integrity", f"{child}.{col} not found in {parent}", d, d == 0)

    # 3. Joins must not fan out, and money must reconcile.
    n = _one(con, "SELECT COUNT(*) FROM stg_orders")
    m = _one(con, "SELECT COUNT(*) FROM mart_orders")
    add("Join cardinality", "mart_orders rows minus stg_orders rows", m - n, m == n)
    gap = _one(con, "SELECT ROUND((SELECT SUM(price) FROM stg_order_items) - (SELECT SUM(item_value) FROM mart_orders), 2)")
    add("Reconciliation", "Item value lost or gained in the order mart (R$)", gap, abs(gap) < 0.01)
    gap = _one(con, "SELECT COUNT(*) - (SELECT COUNT(*) FROM mart_order_sellers) FROM (SELECT DISTINCT order_id, seller_id FROM stg_order_items)")
    add("Join cardinality", "mart_order_sellers rows vs distinct order-seller pairs", gap, gap == 0)

    # 4. Known issues in the source, with how each is handled.
    for check, sql, handling in [
        ("Raw review rows beyond one per order",
         "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_reviews", "Latest answered review kept"),
        ("Orders without a review", "SELECT COUNT(*) FROM mart_orders WHERE review_score IS NULL",
         "Excluded from review KPIs, kept elsewhere"),
        ("Orders without items", "SELECT COUNT(*) FROM mart_orders WHERE n_items IS NULL",
         "Mostly cancelled or unavailable; no category or seller"),
        ("Status 'delivered' but no delivery date",
         "SELECT COUNT(*) FROM stg_orders WHERE order_status = 'delivered' AND delivered_at IS NULL",
         "Treated as not delivered"),
        ("Carrier date later than delivery date",
         "SELECT COUNT(*) FROM stg_orders WHERE shipped_at > delivered_at",
         "Kept; affects stage timings only, medians used"),
        ("Orders without a usable distance", "SELECT COUNT(*) FROM mart_orders WHERE distance_km IS NULL",
         "Median-imputed in the model only"),
        ("Products without a category", "SELECT COUNT(*) FROM raw_products WHERE product_category_name IS NULL",
         "Labelled 'unknown'"),
        ("Exact duplicate geolocation rows",
         "SELECT COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM raw_geolocation)) FROM raw_geolocation",
         "Collapsed to one median point per zip prefix"),
        ("Orders outside Jan 2017 - Aug 2018",
         "SELECT COUNT(*) FROM stg_orders WHERE purchased_at < '2017-01-01' OR purchased_at >= '2018-09-01'",
         "In totals, excluded from monthly trends and the model"),
    ]:
        v = _one(con, sql)
        add("Known source issue", check, v, v == 0, handling, note_only=True)
    return pd.DataFrame(rows)
