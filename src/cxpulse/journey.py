"""Customer journey: where friction starts, how it builds up, and how it relates to reviews."""
import numpy as np
import pandas as pd

from .stats import two_proportions

SLOW_APPROVAL_HOURS, SLOW_TRANSIT_DAYS = 24, 14

FRICTIONS = {   # column: (stage, what it means)
    "f_payment": ("Payment", f"Payment took over {SLOW_APPROVAL_HOURS} hours to clear"),
    "f_seller": ("Seller processing", "Seller missed the shipping limit"),
    "f_transit": ("Shipping", f"More than {SLOW_TRANSIT_DAYS} days with the carrier"),
    "f_late": ("Delivery", "Arrived after the promised date"),
    "f_split": ("Order placement", "Items came from several sellers"),
}


def add_frictions(orders):
    o = orders.copy()
    yes = lambda s: s.eq(True).fillna(False).astype(bool)
    o["f_payment"] = o.approval_hours > SLOW_APPROVAL_HOURS
    o["f_seller"] = yes(o.is_late_handoff)
    o["f_transit"] = o.transit_days > SLOW_TRANSIT_DAYS
    o["f_late"] = yes(o.is_late)
    o["f_split"] = o.n_sellers.fillna(0) > 1
    o["frictions"] = o[list(FRICTIONS)].sum(axis=1)
    return o


def _rate(s):
    s = s.dropna()
    return float(s.astype(float).mean()) if len(s) else np.nan


def friction_table(o):
    """Delivered orders with and without each friction. The on-time columns show what is left when the promise was kept."""
    d = o[o.is_delivered.astype(bool) & o.is_negative.notna()]
    rows = []
    for col, (stage, meaning) in FRICTIONS.items():
        hit, neg = d[col], d.is_negative.astype(float)
        if not hit.any() or hit.all():
            continue
        t = two_proportions(neg[hit].sum(), hit.sum(), neg[~hit].sum(), (~hit).sum())
        ontime = d.is_late.eq(False).fillna(False).astype(bool)
        rows.append(dict(stage=stage, friction=meaning, orders=int(hit.sum()), share=hit.mean(), negative_rate=neg[hit].mean(),
                         without=neg[~hit].mean(), gap=float(t["diff"]), low=float(t["low"]), high=float(t["high"]),
                         became_late=_rate(d.is_late[hit]) if col != "f_late" else np.nan,
                         negative_rate_when_on_time=_rate(d.is_negative[hit & ontime]) if col != "f_late" else np.nan))
    return pd.DataFrame(rows)


def friction_ladder(o):
    """Negative rate by number of frictions on the same order."""
    d = o[o.is_delivered.astype(bool) & o.is_negative.notna()]
    g = d.assign(steps=d.frictions.clip(upper=3), y=d.is_negative.astype(float)).groupby("steps").agg(orders=("y", "size"), negative_rate=("y", "mean")).reset_index()
    g["label"] = g.steps.map({0: "None", 1: "One", 2: "Two", 3: "Three or more"})
    return g


def flows(o):
    """Links for the journey diagram: seller handoff -> delivery outcome -> review."""
    late_h = o.is_late_handoff
    handoff = np.select([late_h.isna(), late_h.eq(True).fillna(False)], ["Never shipped", "Shipped late"], "Shipped on time")
    done = o.is_delivered.astype(bool)
    outcome = np.select([~done, o.is_late.eq(True).fillna(False).astype(bool)], ["Not delivered", "Delivered late"], "Delivered on time")
    review = np.select([o.is_negative.isna(), o.is_negative.eq(True).fillna(False)], ["No review", "Negative review"], "Neutral or positive")
    f = pd.DataFrame(dict(handoff=handoff, outcome=outcome, review=review))
    a = f.groupby(["handoff", "outcome"]).size().reset_index(name="orders").set_axis(["source", "target", "orders"], axis=1)
    b = f.groupby(["outcome", "review"]).size().reset_index(name="orders").set_axis(["source", "target", "orders"], axis=1)
    return pd.concat([a, b], ignore_index=True)
