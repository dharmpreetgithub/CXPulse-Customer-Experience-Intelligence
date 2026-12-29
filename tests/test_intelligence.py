"""Journey, investigation, customer analytics, automated insights and priorities."""
import json

import numpy as np
import pandas as pd
import pytest

from cxpulse import insights, investigate, journey, prioritise, warehouse
from cxpulse.config import PROCESSED, REPORTS


def read(name):
    return pd.read_parquet(PROCESSED / f"{name}.parquet")


@pytest.fixture(scope="module")
def prepared(orders):
    return journey.add_frictions(investigate.prepare(orders, read("sellers").set_index("seller_id").tier))


# --- journey ---------------------------------------------------------------------------------------

def test_journey_stages_add_up_to_the_whole_trip(orders):
    d = orders[orders.is_delivered.astype(bool) & orders.transit_days.notna() & orders.approval_hours.notna() & orders.handling_days.notna()]
    total = d.approval_hours / 24 + d.handling_days + d.transit_days
    assert ((total - d.delivery_days).abs() <= 1.01).mean() > 0.999      # delivery_days counts calendar days


def test_funnel_only_shrinks_and_matches_kpis():
    f = read("journey_funnel")
    k = json.loads((REPORTS / "kpis.json").read_text())
    assert f.orders.is_monotonic_decreasing
    assert f.orders.iloc[0] == k["orders"] and f.orders.iloc[3] == k["delivered_orders"]
    assert f.orders.iloc[3] - f.orders.iloc[4] == k["late_orders"]


def test_flows_conserve_orders(prepared):
    f = journey.flows(prepared)
    first = f[f.source.isin(["Never shipped", "Shipped late", "Shipped on time"])]
    assert first.orders.sum() == len(prepared) and f.orders.sum() == 2 * len(prepared)


def test_friction_table_by_hand(prepared):
    t = journey.friction_table(prepared).set_index("stage")
    d = prepared[prepared.is_delivered.astype(bool) & prepared.is_negative.notna()]
    late = d[d.is_late.eq(True).fillna(False)]
    assert t.loc["Delivery", "orders"] == len(late)
    assert t.loc["Delivery", "negative_rate"] == pytest.approx(late.is_negative.astype(float).mean())


# --- investigation -----------------------------------------------------------------------------------

def test_breakdown_partitions_the_total(prepared):
    for dim in ("outcome", "region", "basket", "customer_type"):
        t = investigate.breakdown(prepared, "is_negative", dim, min_orders=1)
        x = prepared[prepared.is_negative.notna() & prepared[dim].notna()]
        assert t.orders.sum() == len(x) and t.events.sum() == x.is_negative.astype(float).sum()
        assert t.excess.sum() == pytest.approx(0, abs=1e-6) and t.share_of_events.sum() == pytest.approx(1)


def test_breakdown_does_not_flag_random_segments():
    rng = np.random.default_rng(0)
    flagged = 0
    for _ in range(20):
        d = pd.DataFrame(dict(y=rng.random(20000) < 0.15, seg=rng.integers(0, 50, 20000).astype(str)))
        flagged += (investigate.breakdown(d, "y", "seg").verdict != "No clear difference").any()
    assert flagged <= 4         # about 1 in 20 expected


def test_breakdown_edge_cases(prepared):
    assert investigate.breakdown(prepared.iloc[:0], "is_late", "region").empty
    one = investigate.breakdown(prepared[prepared.region == "South"], "is_late", "region")
    assert len(one) == 1 and one.verdict.iloc[0] == "No clear difference"


def test_worst_combinations_were_checked_on_later_orders(prepared):
    c = read("worst_combinations")
    held = c[c.held_up]
    assert len(held) and (held.rate_after > held.others_after).all() and not c.held_up.all()
    r = held[held.metric == "is_negative"].iloc[0]
    x = prepared[(prepared[r.dim_1].astype(str) == r.value_1) & (prepared[r.dim_2].astype(str) == r.value_2) & (prepared.purchased_at >= "2018-02-01")]
    assert x.is_negative.dropna().astype(float).mean() == pytest.approx(r.rate_after)


def test_seller_benchmark_is_calibrated_and_consistent():
    s = read("seller_benchmark")
    assert s.actual.sum() / s.expected.sum() == pytest.approx(1, abs=0.05)
    assert ((s.ratio_low <= s.ratio) & (s.ratio <= s.ratio_high)).all()
    assert (s[s.verdict == "Worse than expected"].ratio_low > 1).all() and (s[s.verdict == "Better than expected"].ratio_high < 1).all()


# --- customers -----------------------------------------------------------------------------------------

def test_cohort_sizes_and_one_cell_by_hand(con):
    c = read("cohorts")
    first = c[c.month_no == 0]
    assert first.customers.sum() == con.execute("SELECT COUNT(*) FROM mart_orders WHERE customer_order_no = 1 AND purchased_at >= '2017-01-01' AND purchased_at < '2018-09-01'").fetchone()[0]
    cell = c[(c.cohort == "2017-05-01") & (c.month_no == 2)].iloc[0]
    n = con.execute("""SELECT COUNT(DISTINCT a.customer_unique_id) FROM mart_orders a JOIN mart_orders b USING (customer_unique_id)
        WHERE a.customer_order_no = 1 AND strftime(a.purchased_at, '%Y-%m') = '2017-05' AND strftime(b.purchased_at, '%Y-%m') = '2017-07'
          AND b.purchased_at > a.purchased_at + INTERVAL 1 DAY""").fetchone()[0]
    assert cell.returned == n
    assert (pd.to_datetime(c.cohort).dt.to_period("M").astype("int64") + c.month_no).max() == pd.Period("2018-08").ordinal


def test_value_concentration_and_return_effects():
    v = read("value_concentration")
    assert v.share_of_spend.sum() == pytest.approx(1) and v.share_of_spend.is_monotonic_decreasing
    r = read("return_effects")
    assert ((r.or_low < r.odds_ratio) & (r.odds_ratio < r.or_high)).all()


# --- insights -------------------------------------------------------------------------------------------

def test_python_and_sql_control_charts_agree(con, orders):
    a, b = insights.weekly_control(orders), warehouse.query(con, "15_weekly_control")
    assert len(a) == len(b)
    np.testing.assert_allclose(a.z, b.z, atol=1e-8)
    assert (a.is_anomaly.to_numpy() == b.is_anomaly.to_numpy()).all()


def test_periods_are_full_months_and_do_not_overlap(orders):
    for name in insights.COMPARISONS:
        before, after, text = insights.periods(orders, name)
        assert before.purchased_at.max() < after.purchased_at.min() and "compared with" in text
        assert after.purchased_at.max() < pd.Timestamp("2018-09-01")


def test_insights_follow_the_data_not_fixed_text(orders):
    before, after, _ = insights.periods(insights.add_undelivered(orders), "Last 3 months vs previous 3")
    forward, _ = insights.headline_insights(before, after)
    backward, _ = insights.headline_insights(after, before)
    kinds = lambda x: {i["metric"]: i["kind"] for i in x}
    assert forward and kinds(forward).keys() == kinds(backward).keys()
    assert all(kinds(forward)[m] != kinds(backward)[m] for m in kinds(forward))
    same, _ = insights.headline_insights(before, before)
    assert same == []


def test_emerging_risks_only_reports_increases(orders):
    before, after, _ = insights.periods(orders, "Latest month vs previous month")
    r = insights.emerging_risks(before, after)
    assert len(r) and (r.after > r.before).all() and (r.q_value < 0.05).all()
    assert insights.emerging_risks(before, before).empty


# --- priorities -------------------------------------------------------------------------------------------

def test_priority_scores_follow_the_published_rules():
    m = read("priority_matrix")
    for r in m.itertuples():
        assert r.impact_score == prioritise.score("impact", r.excess_negatives)
        assert r.scale_score == prioritise.score("scale", r.share_of_orders)
        assert r.total == pytest.approx(sum(w * getattr(r, f"{k}_score") for k, w in prioritise.WEIGHTS.items()))
    assert sum(prioritise.WEIGHTS.values()) == pytest.approx(1)
    assert (m[m.priority == "P1"].impact_score >= 4).all()


def test_score_boundaries():
    assert [prioritise.score("impact", v) for v in (2000, 1999, 500, 199, -5)] == [5, 4, 3, 1, 1]
    assert [prioritise.severity(v) for v in (0.5, 0.2, 0.08, 0.01, -0.1)] == ["Critical", "High", "Medium", "Low", "Low"]


def test_every_recommendation_is_complete_and_matches_the_matrix():
    recs, m = json.loads((REPORTS / "recommendations.json").read_text()), read("priority_matrix")
    assert [r["key"] for r in recs] == list(m.key) and len(recs) == 7
    needed = ("problem", "evidence", "segment", "severity", "priority", "action", "kpi", "direction", "measurement", "monitoring", "investigate", "caveat")
    assert all(r[k] for r in recs for k in needed)


def test_executive_report_contains_every_action_and_escapes_text():
    from cxpulse import reporting
    page = (REPORTS / "executive_report.html").read_text(encoding="utf-8")
    recs = json.loads((REPORTS / "recommendations.json").read_text())
    assert all(r["title"] in page for r in recs) and "not CSAT or NPS" in page
    k = json.loads((REPORTS / "kpis.json").read_text())
    bad = [{**recs[0], "title": "<script>x</script>"}]
    assert "<script>" not in reporting.executive_report(k, "p", pd.DataFrame(), [], bad, None)
