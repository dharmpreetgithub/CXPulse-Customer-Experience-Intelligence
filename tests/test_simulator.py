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


# --- regional and category levers, sensitivity and comparison ---------------------------------------
from dataclasses import replace  # noqa: E402

from cxpulse.simulator import compare_options, sensitivity  # noqa: E402

C = replace(B, region_excess_late=40.0, region_delivered=300, category_reviewed_on_time=200, category_gap=0.05)


def test_region_lever_by_hand_and_without_double_counting():
    r = simulate(C, region_gap_closed=0.5, causal_share=0.5)
    assert r["late_orders_prevented"] == pytest.approx(20) and r["negatives_avoided"] == pytest.approx(20 * 0.5 * 0.5)
    both = simulate(C, late_reduction=0.5, region_gap_closed=1)
    assert both["late_orders"] == pytest.approx((100 - 40) * 0.5)
    everything = simulate(C, 1, 1, 1, 1, 1, 1, 1, 1, 1)
    assert everything["late_orders"] == pytest.approx(0) and everything["negatives"] >= 0


def test_category_lever_by_hand():
    assert simulate(C, category_gap_closed=0.5, causal_share=1)["negatives_avoided"] == pytest.approx(200 * 0.5 * 0.05)


def test_new_levers_default_to_no_effect():
    assert simulate(C, 0.3, 0.2, 0.5, 0.4, 0.3, 0.1) == {**simulate(B, 0.3, 0.2, 0.5, 0.4, 0.3, 0.1)}


def test_sensitivity_brackets_the_base_case():
    rows = sensitivity(C, dict(late_reduction=0.4, seller_gap_closed=0.5, causal_share=0.8))
    assert {r["assumption"] for r in rows} == {"Fewer late deliveries", "Watchlist sellers improve", "Causal share of each gap"}
    assert all(r["low_result"] <= r["base_result"] <= r["high_result"] and r["high_value"] <= 1 for r in rows)
    assert sensitivity(C, dict(causal_share=0.5))[0]["spread"] == 0


def test_equal_effort_comparison():
    rows = {r["option"]: r for r in compare_options(C, 0.25, 0.5, 0.3, 100)}
    late, risky = rows["Reduce late deliveries everywhere"], rows["Act on the riskiest orders at checkout"]
    assert late["per_100_fixed"] == pytest.approx(100 * 0.5 * 0.5) == pytest.approx(risky["per_100_fixed"])
    assert risky["orders_touched"] == 100 and risky["orders_fixed"] == pytest.approx(7.5)
