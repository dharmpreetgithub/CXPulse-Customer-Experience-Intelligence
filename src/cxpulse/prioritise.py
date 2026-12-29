"""Priority matrix for the recommendations.

Impact, scale and urgency are measured from the data and turned into 1-5 scores with fixed cut-offs.
Actionability is a judgement, stated with its reason so that it can be challenged.
"""
import numpy as np
import pandas as pd

WEIGHTS = {"impact": 0.40, "scale": 0.20, "urgency": 0.20, "actionability": 0.20}     # impact counts double
CUTS = {   # lowest value that earns a score of 5, 4, 3 and 2
    "impact": (2000, 1000, 500, 200),       # negative reviews above what comparable orders would give
    "scale": (0.10, 0.05, 0.02, 0.01),      # share of all orders affected
    "urgency": (1.25, 1.05, 0.90, 0.60),    # frequency in the last 3 full months / frequency over the full period
}
RULES = {
    "impact": "Negative reviews above the rate of comparable orders. 5 = 2,000 or more, 4 = 1,000, 3 = 500, 2 = 200.",
    "scale": "Share of all orders affected. 5 = 10% or more, 4 = 5%, 3 = 2%, 2 = 1%.",
    "urgency": "Frequency in Jun to Aug 2018 divided by the full-period frequency. 5 = 1.25 or more, 4 = 1.05, 3 = 0.90, 2 = 0.60.",
    "actionability": "Judgement: how directly one team can act without new systems or partners. The reason is given for each item.",
}
SEVERITY = ((0.40, "Critical"), (0.20, "High"), (0.08, "Medium"), (0.0, "Low"))    # gap in negative rate


def score(kind, value):
    return next((s for s, cut in zip((5, 4, 3, 2), CUTS[kind]) if value >= cut), 1)


def severity(gap):
    return next(name for cut, name in SEVERITY if gap >= cut or cut == 0.0)


ACTIONABILITY = {   # recommendation key: (score, reason)
    "late": (4, "One message triggered by data already held. Needs agreement on refund or voucher rules."),
    "stalled": (4, "Works from existing order statuses with one operations team."),
    "lane": (2, "Needs a carrier contract or capacity change outside the CX team."),
    "sellers": (3, "The scorecard exists, but results depend on sellers cooperating."),
    "split": (3, "Needs a checkout and tracking change."),
    "category": (3, "Manual review of listings and comments, category by category."),
    "risk": (3, "The score must be wired into checkout or dispatch first."),
}


def _row(key, orders, rate, other, reviewed, share, recent_ratio):
    gap = rate - other
    values = dict(impact=gap * reviewed, scale=share, urgency=recent_ratio)
    s = {k: score(k, v) for k, v in values.items()}
    s["actionability"], why = ACTIONABILITY[key]
    return dict(key=key, orders=int(orders), negative_rate=rate, comparison_rate=other, gap=gap, severity=severity(gap), excess_negatives=values["impact"],
                share_of_orders=share, recent_ratio=recent_ratio, **{f"{k}_score": v for k, v in s.items()}, actionability_reason=why,
                total=sum(WEIGHTS[k] * s[k] for k in WEIGHTS))


def matrix(orders, watch, dispatch_risk, weak_categories, lane, risk_result, risk_scores):
    """Score every recommendation. Each group is compared with the orders that do not have its problem."""
    flag = lambda s: s.eq(True).fillna(False).astype(bool)
    late, undelivered, split = flag(orders.is_late), ~orders.is_delivered.astype(bool), orders.n_sellers.fillna(0) > 1
    on_time = ~late & ~undelivered
    on_lane = (orders.seller_state == lane[0]) & (orders.customer_state == lane[1])
    sellers = orders.main_seller_id.isin(set(watch) | set(dispatch_risk))
    category = orders.category.isin(set(weak_categories)) & on_time & ~split
    pairs = {"late": (late, on_time), "stalled": (undelivered, on_time), "lane": (on_lane, ~on_lane), "sellers": (sellers, ~sellers),
             "split": (split & ~undelivered, ~split & ~undelivered), "category": (category, on_time & ~split & ~category)}
    recent = (orders.purchased_at >= "2018-06-01") & (orders.purchased_at < "2018-09-01")
    neg = orders.is_negative.astype("float")
    rows = [_row(key, m.sum(), neg[m].mean(), neg[c].mean(), neg[m].count(), m.mean(), m[recent].mean() / m.mean()) for key, (m, c) in pairs.items()]
    # The pilot can only reach the late orders its score finds, so its impact is that share of the late-order impact.
    base = rows[0]
    pilot = _row("risk", len(orders) * 0.10, base["negative_rate"], base["comparison_rate"], neg[late].count() * risk_result["top10_recall"], 0.10, base["recent_ratio"])
    # Most flagged orders arrive on time, so severity uses the reviews of all flagged orders, not only the late ones.
    r_neg = risk_scores.assign(neg=risk_scores.order_id.map(neg.set_axis(orders.order_id)))
    flagged = r_neg.tier == "High"
    pilot["negative_rate"], pilot["comparison_rate"] = r_neg.neg[flagged].mean(), r_neg.neg[~flagged].mean()
    pilot["gap"] = pilot["negative_rate"] - pilot["comparison_rate"]
    pilot["severity"] = severity(pilot["gap"])
    r = pd.DataFrame([*rows, pilot])
    high, easy = r.impact_score >= 3, r.actionability_score >= 3
    r["quadrant"] = np.select([high & easy, high, easy], ["Do first", "Plan as a project", "Quick win"], "Watch")
    r["priority"] = np.select([r.key == "risk", (r.impact_score >= 4) & easy, high | (r.urgency_score >= 4)], ["Pilot", "P1", "P2"], "P3")
    r["_rank"] = r.priority.map({"P1": 1, "P2": 2, "P3": 3, "Pilot": 4})
    return r.sort_values(["_rank", "total"], ascending=[True, False]).drop(columns="_rank").reset_index(drop=True)
