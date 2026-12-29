"""KPI definitions, checked on a hand-worked example and against the SQL version."""
import numpy as np
import pandas as pd
import pytest

from cxpulse import kpis, warehouse


@pytest.fixture
def tiny():
    return pd.DataFrame(dict(
        customer_unique_id=["a", "a", "b", "c"], review_score=[5, 1, 2, np.nan],
        is_negative=pd.array([False, True, True, None], "boolean"), is_delivered=[True, True, True, False],
        is_late=pd.array([False, True, False, None], "boolean"), is_cancelled=[False, False, False, True],
        days_vs_promise=[-3, 4, 0, np.nan], delivery_days=[5, 20, 8, np.nan],
        item_value=[100.0, 50.0, 50.0, np.nan], freight_value=[10.0, 20.0, 10.0, np.nan]))


def test_hand_worked_example(tiny):
    k = kpis.compute(tiny)
    assert k["avg_review_score"] == pytest.approx(8 / 3)
    assert k["negative_review_rate"] == pytest.approx(2 / 3)     # unreviewed order is excluded
    assert k["late_rate"] == pytest.approx(1 / 3)                # undelivered order is excluded
    assert k["on_time_rate"] == pytest.approx(2 / 3)
    assert k["avg_delay_days"] == 4
    assert k["cancellation_rate"] == k["non_delivery_rate"] == 0.25
    assert k["repeat_purchase_rate"] == pytest.approx(1 / 3)
    assert k["freight_share"] == pytest.approx(0.2)


def test_python_matches_sql(con, orders):
    sql, py = warehouse.query(con, "01_kpi_summary").iloc[0], kpis.compute(orders)
    for name in ("orders", "delivered_orders", "reviewed_orders", "avg_review_score", "negative_review_rate", "on_time_rate",
                 "late_rate", "late_orders", "avg_delay_days", "avg_delivery_days", "cancellation_rate", "non_delivery_rate",
                 "item_value", "freight_share", "repeat_purchase_rate", "customers"):
        assert py[name] == pytest.approx(sql[name], rel=1e-9), name


def test_empty_selection_does_not_crash(orders):
    k = kpis.compute(orders.head(0))
    assert k["orders"] == 0 and np.isnan(k["late_rate"])


def test_wilson_matches_known_value():
    lo, hi = kpis.wilson(10, 100)
    assert lo == pytest.approx(0.0552, abs=1e-3) and hi == pytest.approx(0.1744, abs=1e-3)
