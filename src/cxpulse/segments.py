"""Rule-based seller, region and category tiers.

A group is only called weak or strong when its whole 95% interval sits on one side of the
network average, so ordinary small-sample noise does not put anyone on a watchlist.
"""
import numpy as np
import pandas as pd

from .config import MIN_SELLER_ORDERS
from .kpis import wilson

SELLER_ACTIONS = {
    "Watchlist": "Seller success review: dispatch SLA, listing accuracy, packaging. Re-check in 30 days.",
    "Dispatch risk": "Reviews are acceptable but shipping limits are missed. Fix handling time first.",
    "Core": "Monitor monthly. No action.",
    "Star": "Protect and grow: preferred placement, use as the benchmark.",
    "Low volume": "Too few orders to judge. Do not rank or penalise.",
}


def tier_sellers(sellers, network_negative, network_handoff):
    s = sellers.copy()
    neg_lo, neg_hi = wilson(s.negative_reviews, s.reviewed_orders)
    hand_lo, hand_hi = wilson(s.late_handoffs, s.handoffs)
    s["negative_rate_low"], s["negative_rate_high"] = neg_lo, neg_hi
    enough = (s.reviewed_orders >= MIN_SELLER_ORDERS) & (s.handoffs >= MIN_SELLER_ORDERS)
    s["tier"] = np.select(
        [~enough, neg_lo > network_negative, hand_lo > network_handoff,
         (neg_hi < network_negative) & (s.late_handoff_rate <= network_handoff)],
        ["Low volume", "Watchlist", "Dispatch risk", "Star"], default="Core")
    return s


def tier_states(states, network_late):
    s = states.copy()
    s["late_rate_low"], s["late_rate_high"] = wilson(s.late_orders, s.delivered_orders)
    s["tier"] = np.select([s.late_rate_low > network_late, s.late_rate_high < network_late],
                          ["Weak", "Strong"], default="Average")
    return s


def tier_categories(cats, clean_rate):
    """High dissatisfaction even when the order was on time and came from one seller."""
    c = cats.copy()
    c["clean_rate_low"], c["clean_rate_high"] = wilson(c.clean_negatives, c.clean_reviewed)
    c["tier"] = np.select([c.clean_rate_low > clean_rate, c.clean_rate_high < clean_rate],
                          ["High dissatisfaction", "Low dissatisfaction"], default="Average")
    return c


def persistence(order_sellers, orders, cut="2018-02-01"):
    """Do weak groups stay weak? Tier on orders before the cut, then measure on orders after it.

    Tiers are chosen on the outcome, so in-sample gaps are flattering. This is the fair test.
    """
    rows = []

    def add(name, flagged, others):
        a, b = (x.is_negative.dropna().astype(float) for x in (flagged, others))
        rows.append(dict(group=name, flagged_reviews=len(a), flagged_rate=a.mean(), other_rate=b.mean()))

    old, new = (order_sellers[m] for m in (order_sellers.purchased_at < cut, order_sellers.purchased_at >= cut))
    t = old.groupby("seller_id").agg(negative_reviews=("is_negative", "sum"), reviewed_orders=("is_negative", "count"),
                                     late_handoffs=("is_late_handoff", "sum"), handoffs=("is_late_handoff", "count")).astype(float)
    t["late_handoff_rate"] = t.late_handoffs / t.handoffs
    t = tier_sellers(t, old.is_negative.dropna().astype(float).mean(), old.is_late_handoff.dropna().astype(float).mean())
    watch, rated = t.index[t.tier == "Watchlist"], t.index[t.tier != "Low volume"]
    add("Watchlist sellers", new[new.seller_id.isin(watch)], new[new.seller_id.isin(rated.difference(watch))])

    clean = orders[orders.is_late.eq(False).fillna(False).astype(bool) & (orders.n_sellers == 1)]
    old, new = clean[clean.purchased_at < cut], clean[clean.purchased_at >= cut]
    c = old.groupby("category").agg(clean_negatives=("is_negative", "sum"), clean_reviewed=("is_negative", "count")).astype(float)
    c = tier_categories(c[c.clean_reviewed >= 150], old.is_negative.dropna().astype(float).mean())
    bad = c.index[c.tier == "High dissatisfaction"]
    add("High-dissatisfaction categories", new[new.category.isin(bad)], new[~new.category.isin(bad)])
    return pd.DataFrame(rows)


CUSTOMER_ACTIONS = {
    "Returning, high value": "Protect: priority support and proactive delay alerts.",
    "Returning, standard": "Encourage a third order with relevant category offers.",
    "New, high value": "Win the second order: flawless delivery, then a follow-up within 30 days.",
    "Lapsed, high value": "Reactivate; start with those whose last review was not negative.",
    "New, standard": "Low-cost onboarding and cross-sell.",
    "Lapsed, standard": "Low-cost channels only.",
}


def summarise_customers(rfm):
    g = rfm.groupby("segment").agg(
        customers=("customer_unique_id", "size"), total_spend=("monetary", "sum"),
        avg_spend=("monetary", "mean"), median_recency_days=("recency_days", "median"),
        last_review_negative=("last_review_negative", lambda x: x.dropna().astype(float).mean()),
        last_order_late=("last_order_late", "mean")).reset_index()
    g["share_of_customers"] = g.customers / g.customers.sum()
    g["share_of_spend"] = g.total_spend / g.total_spend.sum()
    g["action"] = g.segment.map(CUSTOMER_ACTIONS)
    return g.sort_values("total_spend", ascending=False)
