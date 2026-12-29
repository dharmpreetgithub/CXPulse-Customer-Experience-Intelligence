import pytest

from cxpulse.simulator import Baseline, simulate

B = Baseline(orders=1000, delivered=900, late=100, reviewed=1000, negatives=200, avg_score=4.0, late_reviewed=100, late_gap=0.5,
             undelivered_reviewed=100, undelivered=100, undelivered_gap=0.6, watch_reviewed_on_time=100, watch_gap=0.1, score_spread=3.0)


def test_no_change_returns_today():
    r = simulate(B)
    assert (r["late_orders"], r["negatives"], r["avg_score"]) == (100, 200, 4.0)
    assert r["late_rate"] == pytest.approx(100 / 900)


def test_hand_worked_late_lever():
    r = simulate(B, late_reduction=0.5, causal_share=0.5)
    assert r["late_orders"] == 50
    assert r["negatives_avoided"] == pytest.approx(100 * 0.5 * 0.5 * 0.5)     # 12.5


def test_late_levers_never_double_count():
    r = simulate(B, late_reduction=0.5, risk_capture=1, risk_success=0.5)
    assert r["late_orders"] == pytest.approx(25)
    assert simulate(B, late_reduction=1, risk_capture=1, risk_success=1)["late_orders"] == 0


def test_everything_at_maximum_stays_valid():
    r = simulate(B, 1, 1, 1, 1, 1, 1, 1)
    assert r["negatives"] == pytest.approx(0) and 0 <= r["late_rate"] <= 1 and r["non_delivery_rate"] == 0
    assert r["avg_score"] <= 5


def test_more_effort_never_makes_things_worse():
    vals = [simulate(B, late_reduction=x / 10)["negatives"] for x in range(11)]
    assert vals == sorted(vals, reverse=True)


def test_rejects_impossible_input():
    with pytest.raises(ValueError):
        simulate(B, late_reduction=1.5)
