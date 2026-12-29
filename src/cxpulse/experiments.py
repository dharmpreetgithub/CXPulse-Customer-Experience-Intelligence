"""Experiment design: turns each recommendation into a test that could measure its real effect.

Baselines and weekly volumes come from the last six full months of data (Mar-Aug 2018). The expected
improvement is an input chosen by the user, never a prediction.
"""
import numpy as np
import pandas as pd
from scipy.stats import binomtest

from .stats import detectable_drop, sample_size, two_proportions

WINDOW = ("2018-03-01", "2018-09-01")

DESIGNS = [
    dict(key="delay_alert", name="Proactive delay alert", owner="CX and logistics", unit="Order",
         eligible="Orders not delivered by the end of the promised date",
         control="Current process: the customer finds out alone",
         treatment="Same-day message with the reason and a new date, plus carrier escalation within 48 hours",
         primary="Negative review rate among eligible orders", guardrails=["Review response rate", "Contacts per order", "Cancellation after the alert"],
         success="Negative rate is lower with 95% confidence, and review response has not dropped by more than 2 points.",
         risk="The message may prompt complaints that would not have been made. Keep the review timing the same in both groups, or the test measures timing instead of the alert.", lag_weeks=3),
    dict(key="risk_check", name="Early carrier check on high-risk orders", owner="Analytics and logistics", unit="Order",
         eligible="The riskiest 10% of orders at checkout, by model score",
         control="Scored but not acted on",
         treatment="Priority dispatch request to the seller and a carrier check two days before the promised date",
         primary="Late delivery rate among eligible orders", guardrails=["Late rate of orders outside the test", "Cost per order handled", "Cancellation rate"],
         success="Late rate is lower with 95% confidence, and other orders are not slowed down.",
         risk="Moving some parcels ahead can push others back. Watch the untreated orders on the same lanes.", lag_weeks=5),
    dict(key="stalled", name="Stalled-order rescue queue", owner="Order operations", unit="Order",
         eligible="Orders past the shipping limit with no carrier handoff",
         control="Current process", treatment="Seller contacted within a day, then a replacement or refund is offered without waiting for a complaint",
         primary="Negative review rate among eligible orders", guardrails=["Refund rate", "Seller cancellations", "Time to refund"],
         success="Negative rate is lower with 95% confidence at an acceptable refund rate.",
         risk="Offering refunds early may cancel orders that would have arrived.", lag_weeks=4),
    dict(key="lane", name="Second carrier on the SP to RJ lane", owner="Logistics", unit="Order",
         eligible="Orders from Sao Paulo sellers to Rio de Janeiro customers",
         control="Current carrier", treatment="Second carrier, assigned at random by order",
         primary="Late delivery rate on the lane", guardrails=["Damage and loss rate", "Freight cost per order", "Transit days, 90th percentile"],
         success="Late rate is lower with 95% confidence, with no rise in damage or loss.",
         risk="If orders cannot be assigned one by one, alternate carriers by week and analyse by week, which needs far longer.", lag_weeks=5),
    dict(key="split", name="Per-parcel dates on split orders", owner="Fulfilment and product", unit="Order",
         eligible="Orders with items from two or more sellers",
         control="One delivery date for the whole order", treatment="A separate date and tracking status for each parcel, and a review request after the last one",
         primary="Negative review rate among eligible orders", guardrails=["Checkout conversion", "Review response rate", "Contacts per order"],
         success="Negative rate is lower with 95% confidence and checkout conversion is unchanged.",
         risk="Two changes are bundled. If it works, a follow-up test is needed to tell which part mattered.", lag_weeks=4),
    dict(key="seller_plan", name="Seller dispatch plan", owner="Seller management", unit="Seller",
         eligible="Watchlist and dispatch-risk sellers",
         control="Standard scorecard", treatment="Scorecard, weekly review and a 30-day improvement plan",
         primary="Seller late-handoff rate", guardrails=["Orders per seller", "Seller churn", "Negative review rate"],
         success="Late-handoff rate is lower with 95% confidence, analysed by seller and not by order.",
         risk="Orders from one seller are alike, so the test needs more orders than a simple calculation suggests. The design effect below allows for this.", lag_weeks=2),
]
BY_KEY = {d["key"]: d for d in DESIGNS}


def design_effect(groups, y):
    """1 + (average cluster size - 1) x intra-cluster correlation, from a one-way analysis of variance."""
    d = pd.DataFrame(dict(g=np.asarray(groups), y=np.asarray(y, float))).dropna()
    s = d.groupby("g").y.agg(["size", "mean", "var"]).query("size > 1")
    if len(s) < 2:
        return 1.0, 0.0
    n, k = s["size"].sum(), len(s)
    grand = (s["mean"] * s["size"]).sum() / n
    between = (s["size"] * (s["mean"] - grand) ** 2).sum() / (k - 1)
    within = ((s["size"] - 1) * s["var"]).sum() / (n - k)
    m0 = (n - (s["size"] ** 2).sum() / n) / (k - 1)
    icc = max(0.0, float((between - within) / (between + (m0 - 1) * within)))
    # Unequal seller sizes matter: a few large sellers carry most orders, so weight by size.
    m = float((s["size"] ** 2).sum() / n)
    return 1 + (m - 1) * icc, icc


def baselines(orders, order_sellers, risk_scores, sellers):
    """Observed baseline rate and weekly volume for each design."""
    in_window = lambda d: d[(d.purchased_at >= WINDOW[0]) & (d.purchased_at < WINDOW[1])]
    weeks = (pd.Timestamp(WINDOW[1]) - pd.Timestamp(WINDOW[0])).days / 7
    o = in_window(orders)
    late, done = o.is_late.eq(True).fillna(False).astype(bool), o.is_delivered.astype(bool)
    high = risk_scores[risk_scores.tier == "High"]
    risk_weeks = (pd.Timestamp("2018-09-01") - pd.Timestamp("2018-05-01")).days / 7
    os_ = in_window(order_sellers)
    os_ = os_[os_.seller_id.isin(sellers.seller_id[sellers.tier.isin(["Watchlist", "Dispatch risk"])])]
    deff, icc = design_effect(os_.seller_id, os_.is_late_handoff.astype("float"))
    groups = {
        "delay_alert": (o.is_negative[late | (~done & ~o.is_cancelled.astype(bool))], weeks, 1.0),
        "risk_check": (high.is_late, risk_weeks, 1.0),
        "stalled": (o.is_negative[o.handling_days.isna() & ~done], weeks, 1.0),
        "lane": (o.is_late[done & (o.seller_state == "SP") & (o.customer_state == "RJ")], weeks, 1.0),
        "split": (o.is_negative[done & (o.n_sellers > 1)], weeks, 1.0),
        "seller_plan": (os_.is_late_handoff, weeks, deff),
    }
    rows = []
    for key, (s, w, d) in groups.items():
        s = s.dropna().astype(float)
        rows.append(dict(key=key, orders=len(s), baseline=s.mean(), weekly_orders=len(s) / w, design_effect=d, icc=icc if key == "seller_plan" else 0.0))
    return pd.DataFrame(rows)


def plan(baseline, weekly_orders, relative_drop, allocation=1.0, design_effect=1.0, alpha=0.05, power=0.80, lag_weeks=0, max_weeks=26):
    """Sample size and calendar time for a two-group test, plus what could be detected within max_weeks."""
    n = int(np.ceil(sample_size(baseline, baseline * (1 - relative_drop), alpha, power) * design_effect))
    weekly = weekly_orders * allocation
    weeks = int(np.ceil(2 * n / weekly)) if weekly > 0 else None
    available = int(weekly * max_weeks / 2 / design_effect)
    drop = detectable_drop(baseline, available, alpha, power) if available >= 2 else None
    return dict(per_group=n, total=2 * n, weeks=weeks, total_weeks=None if weeks is None else weeks + lag_weeks, feasible=weeks is not None and weeks <= max_weeks,
                detectable_relative=None if drop is None else drop / baseline)


def read_result(control_events, control_orders, treatment_events, treatment_orders):
    """Analyse a finished 50/50 test. Checks the split before reading the effect."""
    if not (0 <= control_events <= control_orders and 0 <= treatment_events <= treatment_orders and control_orders and treatment_orders):
        raise ValueError("events must be between 0 and the number of orders, and both groups need orders")
    balance = binomtest(int(treatment_orders), int(control_orders + treatment_orders), 0.5).pvalue
    t = {k: float(v) for k, v in two_proportions(treatment_events, treatment_orders, control_events, control_orders).items()}
    if balance < 0.001:
        verdict = "Do not trust this result: the groups are not split 50/50, so something went wrong with the assignment."
    elif t["p_value"] >= 0.05:
        verdict = "No reliable difference. This does not prove the treatment has no effect."
    else:
        verdict = "The treatment lowered the rate." if t["diff"] < 0 else "The treatment raised the rate. Stop and review."
    return dict(control_rate=control_events / control_orders, treatment_rate=treatment_events / treatment_orders, balance_p=float(balance), verdict=verdict, **t)
