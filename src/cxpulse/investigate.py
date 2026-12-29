"""Drill-down investigation: any KPI, broken down by any dimension, with contribution and significance."""
from itertools import combinations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import chi2

from .rca import REGION
from .stats import benjamini_hochberg, two_proportions

METRICS = {"is_negative": "Negative reviews", "is_late": "Late deliveries", "undelivered": "Undelivered orders",
           "is_late_handoff": "Seller late handoffs"}

DIMENSIONS = {
    "outcome": "Delivery outcome", "region": "Region", "customer_state": "Customer state", "lane": "Lane (seller to customer)",
    "category": "Category", "seller_tier": "Seller tier", "main_seller_id": "Seller", "basket": "Basket type",
    "value_band": "Order value", "freight_band": "Freight burden", "distance_band": "Distance", "promise_band": "Days promised",
    "payment_type": "Payment type", "customer_type": "Customer type", "quarter": "Quarter",
}


def prepare(orders, seller_tiers=None):
    """Add the analysis dimensions. seller_tiers: Series of tier by seller_id."""
    o = orders.copy()
    late, done = o.is_late.eq(True).fillna(False).astype(bool), o.is_delivered.astype(bool)
    o["undelivered"] = ~done
    o["outcome"] = np.select([~done, late & (o.days_vs_promise > 2), late], ["Never delivered", "3+ days late", "1-2 days late"], "On time")
    o["region"] = o.customer_state.map(REGION)
    o["lane"] = (o.seller_state + " to " + o.customer_state).where(o.seller_state.notna())
    o["seller_tier"] = o.main_seller_id.map(seller_tiers) if seller_tiers is not None else None
    n, s = o.n_items.fillna(0), o.n_sellers.fillna(0)
    o["basket"] = pd.Series(np.select([s > 1, n > 1, n == 1], ["Several sellers", "2+ items, one seller", "Single item"], ""), o.index).replace("", None)

    def band(col, edges, names):
        return pd.cut(o[col].astype(float), edges, labels=names).astype(object)

    inf = float("inf")
    o["value_band"] = band("item_value", [-1, 50, 100, 200, 500, inf], ["Under R$50", "R$50-100", "R$100-200", "R$200-500", "Over R$500"])
    o["freight_band"] = band("freight_ratio", [-1, 0.1, 0.25, 0.5, inf], ["Under 10% of value", "10-25%", "25-50%", "Over 50%"])
    o["distance_band"] = band("distance_km", [-1, 100, 500, 1000, 2000, inf], ["Under 100 km", "100-500 km", "500-1,000 km", "1,000-2,000 km", "Over 2,000 km"])
    o["promise_band"] = band("promised_days", [-inf, 14, 21, 28, 35, inf], ["Up to 14 days", "15-21 days", "22-28 days", "29-35 days", "Over 35 days"])
    o["customer_type"] = np.where(o.customer_order_no == 1, "First order", "Later order")
    o["quarter"] = o.purchased_at.dt.year.astype(str) + " Q" + o.purchased_at.dt.quarter.astype(str)
    return o


def breakdown(d, metric, dimension, min_orders=100):
    """Each segment against everything else in the current selection.

    excess = events above what the segment would have at the selection's average rate, so all segments sum to zero. q_value allows for the number of segments tested.
    """
    cols = ["segment", "orders", "events", "rate", "rest_rate", "gap", "low", "high", "excess", "share_of_events",
            "share_of_orders", "q_value", "verdict"]
    x = d[d[metric].notna() & d[dimension].notna()]
    if x.empty:
        return pd.DataFrame(columns=cols)
    g = x[metric].astype(float).groupby(x[dimension].astype(str)).agg(orders="size", events="sum")
    N, K = g.orders.sum(), g.events.sum()
    g = g[g.orders >= min_orders].copy()
    if g.empty:
        return pd.DataFrame(columns=cols)
    rest_n, rest_k = N - g.orders, K - g.events
    t = two_proportions(g.events, g.orders, rest_k, rest_n)
    g["rate"], g["rest_rate"] = g.events / g.orders, rest_k / rest_n.where(rest_n > 0)
    g["gap"], g["low"], g["high"] = t["diff"], t["low"], t["high"]
    g["excess"] = g.events - g.orders * K / N
    g["share_of_events"], g["share_of_orders"] = g.events / K if K else 0.0, g.orders / N
    g["q_value"] = benjamini_hochberg(np.where(rest_n > 0, t["p_value"], 1.0))
    g["verdict"] = np.select([(g.q_value < 0.05) & (g.gap > 0), (g.q_value < 0.05) & (g.gap < 0)], ["Worse", "Better"], "No clear difference")
    return g.rename_axis("segment").reset_index()[cols].sort_values("excess", ascending=False).reset_index(drop=True)


COMBO_DIMENSIONS = ["region", "category", "basket", "value_band", "freight_band", "distance_band", "promise_band", "payment_type"]


def worst_combinations(d, metric="is_negative", cut="2018-02-01", min_orders=150, lift=0.02):
    """Pairs of factors that do worse together than either does alone.

    Pairs are found on orders before the cut and re-measured on later orders, because searching hundreds of
    pairs always turns up some that look bad by luck. Seller tier is excluded because it is itself defined by past reviews.
    """
    x = d[d[metric].notna()]
    old, new = x[x.purchased_at < cut], x[x.purchased_at >= cut]
    base_old, base_new = old[metric].astype(float).mean(), new[metric].astype(float).mean()
    rows = []
    for a, b in combinations([c for c in COMBO_DIMENSIONS if d[c].notna().any()], 2):
        y = old[old[a].notna() & old[b].notna()]
        v = y[metric].astype(float)
        single_a, single_b = v.groupby(y[a].astype(str)).mean(), v.groupby(y[b].astype(str)).mean()
        g = v.groupby([y[a].astype(str), y[b].astype(str)]).agg(orders="size", events="sum")
        for (va, vb), r in g[g.orders >= min_orders].iterrows():
            rate, parent = r.events / r.orders, max(single_a[va], single_b[vb])
            rows.append(dict(factor_1=DIMENSIONS[a], value_1=va, factor_2=DIMENSIONS[b], value_2=vb, dim_1=a, dim_2=b, orders_before=int(r.orders),
                             rate_before=rate, worst_single_before=parent,
                             p_value=float(two_proportions(r.events, r.orders, v.sum() - r.events, len(v) - r.orders)["p_value"])))
    r = pd.DataFrame(rows)
    tested = len(r)
    r["q_value"] = benjamini_hochberg(r.p_value)
    r = r[(r.q_value < 0.05) & (r.rate_before > base_old) & (r.rate_before >= r.worst_single_before + lift)].copy()
    later = []
    for c in r.itertuples():
        v = new[(new[c.dim_1].astype(str) == c.value_1) & (new[c.dim_2].astype(str) == c.value_2)][metric].astype(float)
        t = two_proportions(v.sum(), len(v), new[metric].astype(float).sum() - v.sum(), len(new) - len(v)) if len(v) else None
        later.append(dict(orders_after=len(v), rate_after=v.mean() if len(v) else np.nan, others_after=base_new,
                          held_up=bool(t is not None and len(v) >= 30 and t["low"] > 0)))
    r = pd.concat([r.reset_index(drop=True), pd.DataFrame(later)], axis=1)
    r["pairs_tested"] = tested
    return r.sort_values(["held_up", "rate_after"], ascending=False).reset_index(drop=True)


def benchmark_sellers(orders, min_orders=30):
    """Compare each seller with what an average seller would get on the same kind of orders.

    Expected negatives come from a logistic regression on category, customer region, month and basket type.
    ratio = actual / expected. The interval is the exact Poisson one; flags allow for the number of sellers tested.
    """
    d = orders[orders.is_delivered.astype(bool) & orders.is_negative.notna() & orders.main_seller_id.notna() & orders.item_value.notna()]
    top = d.category.value_counts().index[:25]
    X = pd.get_dummies(pd.DataFrame(dict(
        cat=d.category.where(d.category.isin(top), "other").astype(str), region=d.customer_state.map(REGION).astype(str),
        month=d.purchase_month.astype(str), basket=np.where(d.n_sellers > 1, "split", np.where(d.n_items > 1, "multi", "single")))),
        drop_first=True, dtype=float)
    X = sm.add_constant(X.loc[:, X.sum() >= 50])
    X["log_value"] = np.log(d.item_value)
    y = d.is_negative.astype(float)
    expected = sm.Logit(y, X).fit(disp=0, maxiter=100).predict(X)
    g = pd.DataFrame(dict(seller_id=d.main_seller_id, y=y, e=expected)).groupby("seller_id").agg(orders=("y", "size"), actual=("y", "sum"), expected=("e", "sum"))
    g = g[g.orders >= min_orders].copy()
    k = g.actual
    g["ratio"] = k / g.expected
    g["ratio_low"] = np.where(k > 0, chi2.ppf(0.025, 2 * k.where(k > 0, 1)) / 2, 0) / g.expected
    g["ratio_high"] = chi2.ppf(0.975, 2 * (k + 1)) / 2 / g.expected
    upper, lower = chi2.cdf(2 * g.expected, 2 * k.where(k > 0, 1)), chi2.sf(2 * g.expected, 2 * (k + 1))
    p = np.minimum(1, 2 * np.minimum(np.where(k > 0, upper, 1), lower))
    g["q_value"] = benjamini_hochberg(p)
    g["excess"] = k - g.expected
    g["verdict"] = np.select([(g.q_value < 0.05) & (g.ratio > 1), (g.q_value < 0.05) & (g.ratio < 1)], ["Worse than expected", "Better than expected"], "As expected")
    return g.reset_index().sort_values("excess", ascending=False).reset_index(drop=True)
