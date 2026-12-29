"""Dataset loading, SQL execution, data quality and join cardinality."""
import pytest

from cxpulse import validate, warehouse
from cxpulse.config import SQL


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def test_published_row_counts(con):
    assert one(con, "SELECT COUNT(*) FROM raw_orders") == 99441
    assert one(con, "SELECT COUNT(*) FROM raw_order_items") == 112650
    assert one(con, "SELECT COUNT(*) FROM raw_sellers") == 3095


def test_no_quality_check_fails(con):
    checks = validate.run_checks(con)
    assert len(checks) >= 20
    assert not (checks.status == "FAIL").any(), checks[checks.status == "FAIL"].to_string()


@pytest.mark.parametrize("name", sorted(p.stem for p in (SQL / "analysis").glob("*.sql")))
def test_every_analysis_query_returns_rows(con, name):
    assert len(warehouse.query(con, name)) > 0


def test_late_flag_by_hand(con):
    """Recount late orders straight from the raw text columns."""
    raw = one(con, """SELECT COUNT(*) FROM raw_orders WHERE order_status = 'delivered'
        AND order_delivered_customer_date IS NOT NULL
        AND SUBSTR(order_delivered_customer_date, 1, 10) > SUBSTR(order_estimated_delivery_date, 1, 10)""")
    assert raw == one(con, "SELECT COUNT(*) FROM mart_orders WHERE is_late")


def test_latest_review_is_kept(con):
    assert one(con, """SELECT COUNT(*) FROM stg_reviews s JOIN raw_reviews r USING (order_id)
        WHERE CAST(r.review_answer_timestamp AS TIMESTAMP) > s.review_answered_at""") == 0
