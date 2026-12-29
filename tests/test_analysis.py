"""Root cause ranking, segmentation rules and recommendations."""
import json

import pandas as pd
import pytest

from cxpulse import rca, segments
from cxpulse.config import PROCESSED, REPORTS


def test_weights_sum_to_one():
    assert sum(rca.WEIGHTS.values()) == pytest.approx(1)


def test_problem_counts_match_the_orders(orders):
    p = pd.read_parquet(PROCESSED / "problems.parquet").set_index("problem")
    late = orders[orders.is_late.eq(True).fillna(False).astype(bool)]
    assert p.loc["Late delivery", "affected_orders"] == len(late)
    assert p.loc["Late delivery", "negative_rate"] == pytest.approx(late.is_negative.dropna().astype(float).mean())
    assert p.loc["Order never delivered", "affected_orders"] == (~orders.is_delivered.astype(bool)).sum()
    assert p.priority_score.between(0, 100).all()


def test_small_sellers_are_never_judged():
    s = pd.DataFrame(dict(negative_reviews=[10, 60, 1], reviewed_orders=[10, 100, 200], late_handoffs=[5, 5, 2],
                          handoffs=[10, 100, 200], late_handoff_rate=[0.5, 0.05, 0.01]))
    assert list(segments.tier_sellers(s, 0.15, 0.09).tier) == ["Low volume", "Watchlist", "Star"]


def test_every_customer_has_one_segment(con):
    from cxpulse import warehouse
    rfm = warehouse.query(con, "08_customer_rfm")
    assert rfm.customer_unique_id.is_unique and rfm.segment.notna().all()
    assert set(rfm.segment) == set(segments.CUSTOMER_ACTIONS)


def test_recommendations_are_complete():
    recs = json.loads((REPORTS / "recommendations.json").read_text(encoding="utf-8"))
    assert len(recs) >= 5
    for r in recs:
        for field in ("problem", "evidence", "segment", "significance", "action", "priority", "kpi", "caveat"):
            assert r[field], (r["title"], field)
        assert "nan" not in " ".join(r["evidence"]).lower().split()
