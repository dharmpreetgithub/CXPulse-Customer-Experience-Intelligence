"""Customer analytics beyond RFM: does experience relate to coming back, and how concentrated is value?"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from .rca import REGION
from .stats import two_proportions


def return_effects(base):
    """Raw and adjusted link between the first experience and ordering again within 180 days."""
    d = base[base.is_negative.notna() & base.is_late.notna()].copy()
    y = d.came_back.astype(float)
    top = d.category.value_counts().index[:15]
    X = pd.get_dummies(pd.DataFrame(dict(cat=d.category.where(d.category.isin(top), "other").astype(str), region=d.customer_state.map(REGION).astype(str),
                                         month=d.purchase_month.astype(str))), drop_first=True, dtype=float)
    X["log_value"] = np.log(d.item_value)
    rows = []
    for col, name in (("is_late", "First order arrived late"), ("is_negative", "First review was negative")):
        hit = d[col].astype(bool)
        t = two_proportions(y[hit].sum(), hit.sum(), y[~hit].sum(), (~hit).sum())
        # One model per factor: a bad review is partly a result of lateness, so holding it fixed would hide lateness's effect.
        fit = sm.Logit(y, sm.add_constant(X.assign(hit=hit.astype(float)))).fit(disp=0, maxiter=200)
        lo, hi = np.exp(fit.conf_int().loc["hit"])
        rows.append(dict(factor=name, customers=int(hit.sum()), returned=int(y[hit].sum()), rate=y[hit].mean(), rate_without=y[~hit].mean(),
                         gap=float(t["diff"]), gap_low=float(t["low"]), gap_high=float(t["high"]), p_value=float(t["p_value"]),
                         odds_ratio=float(np.exp(fit.params["hit"])), or_low=float(lo), or_high=float(hi), adjusted_p=float(fit.pvalues["hit"])))
    return pd.DataFrame(rows)


def value_concentration(rfm):
    """Share of spend held by each tenth of customers, highest spenders first."""
    s = np.sort(rfm.monetary.to_numpy())[::-1]
    parts = np.array_split(s, 10)
    share = np.array([p.sum() for p in parts]) / s.sum()
    return pd.DataFrame(dict(decile=range(1, 11), share_of_spend=share, cumulative=share.cumsum(), average_spend=[p.mean() for p in parts]))


def segment_experience(rfm, orders):
    """Order-level experience for each RFM segment, across all of its orders."""
    d = orders.merge(rfm[["customer_unique_id", "segment"]], on="customer_unique_id")
    n = lambda s: s.dropna().astype(float)
    g = d.groupby("segment").agg(orders=("order_id", "size"), late_rate=("is_late", lambda s: n(s).mean()), negative_rate=("is_negative", lambda s: n(s).mean()),
                                 undelivered=("is_delivered", lambda s: 1 - s.astype(float).mean()), avg_order_value=("item_value", "mean"),
                                 freight_ratio=("freight_ratio", "median"), avg_distance_km=("distance_km", "mean"))
    return g.reset_index()


def cohort_experience(base):
    """First-order experience and 180-day return rate for each monthly cohort."""
    n = lambda s: float(s.dropna().astype(float).mean())
    return base.groupby("purchase_month").agg(customers=("customer_unique_id", "size"), late_rate=("is_late", n), negative_rate=("is_negative", n),
                                              returned=("came_back", "sum"), return_rate=("came_back", "mean")).reset_index()
