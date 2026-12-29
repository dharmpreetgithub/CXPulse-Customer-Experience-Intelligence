"""Automated insights: period comparison, driver analysis, weekly anomalies and emerging risks.

Every sentence is assembled from the numbers passed in. Nothing here is fixed text about Olist.
"""
import numpy as np
import pandas as pd

from .config import TREND_END, TREND_START
from .stats import benjamini_hochberg, decompose_change, two_proportions

METRICS = {   # column: (name, True when a higher value is worse)
    "is_negative": ("Negative review rate", True),
    "is_late": ("Late delivery rate", True),
    "undelivered": ("Non-delivery rate", True),
    "is_late_handoff": ("Seller late-handoff rate", True),
}
DRIVERS = {"customer_state": "customer state", "category": "category", "seller_state": "seller state"}
COMPARISONS = {
    "Last 3 months vs previous 3": (3, 3),
    "Latest month vs previous month": (1, 1),
    "Last 3 months vs same months last year": (3, 12),
}


def label(value):
    return str(value).replace("_", " ").replace("confort", "comfort")


def add_undelivered(orders):
    return orders.assign(undelivered=~orders.is_delivered.astype(bool))


def periods(orders, comparison):
    """(before, after, description). Uses full months only, up to the last full month in the selection."""
    length, back = COMPARISONS[comparison]
    last = min(pd.Timestamp(TREND_END), orders.purchased_at.max())
    end = (last + pd.Timedelta(days=1)).normalize().replace(day=1)      # first day after the last full month
    start = end - pd.DateOffset(months=length)
    b_start, b_end = start - pd.DateOffset(months=back), end - pd.DateOffset(months=back)
    pick = lambda a, b: orders[(orders.purchased_at >= a) & (orders.purchased_at < b)]
    text = lambda a, b: (f"{a:%b %Y}" if length == 1 else f"{a:%b} to {b - pd.Timedelta(days=1):%b %Y}")
    return pick(b_start, b_end), pick(start, end), f"{text(start, end)} compared with {text(b_start, b_end)}"


def compare(before, after):
    rows = []
    for col, (name, worse_up) in METRICS.items():
        a, b = before[col].dropna().astype(float), after[col].dropna().astype(float)
        if not len(a) or not len(b):
            continue
        t = two_proportions(b.sum(), len(b), a.sum(), len(a))
        rows.append(dict(metric=col, name=name, before=a.mean(), after=b.mean(), change=float(t["diff"]), low=float(t["low"]),
                         high=float(t["high"]), p_value=float(t["p_value"]), worse=(b.mean() > a.mean()) == worse_up))
    r = pd.DataFrame(rows)
    if len(r):
        r["significant"] = benjamini_hochberg(r.p_value) < 0.05
    return r


def _pp(x):
    return f"{abs(100 * x):.1f} points"


def _pct(x):
    return f"{100 * x:.1f}%"


def headline_insights(before, after):
    """One insight per significant KPI change, naming the segments that moved it most."""
    out = []
    changes = compare(before, after)
    for r in changes.itertuples():
        if not r.significant:
            continue
        parts, evidence = [], []
        for dim, dim_name in DRIVERS.items():
            d = decompose_change(before, after, dim, r.metric)
            if d.empty:
                continue
            same = d[np.sign(d.contribution) == np.sign(r.change)]
            if same.empty:
                continue
            top = same.iloc[0]
            share = top.contribution / d.contribution.sum()
            # A segment holding most orders moves the total most by size alone, so rank by contribution beyond its order share.
            parts.append((share - top.n_after / d.n_after.sum(), share, dim_name, top, top.n_after / d.n_after.sum()))
            evidence.append(f"{dim_name.capitalize()}: {label(top.segment)} contributed {100 * top.contribution:+.2f} points "
                            f"({_pct(top.rate_before)} to {_pct(top.rate_after)}, {top.n_after:,} orders).")
        if not parts:
            continue
        _, share, dim_name, top, weight = max(parts, key=lambda x: x[0])
        portion = "more than the whole net change; other segments moved the other way" if share > 1 else f"{100 * share:.0f}% of the net change"
        d = decompose_change(before, after, "customer_state", r.metric)
        mix = abs(d.mix_effect.sum()) > abs(d.rate_effect.sum())
        out.append(dict(
            kind="Worse" if r.worse else "Better", metric=r.metric, size=abs(r.change),
            title=f"{r.name} {'rose' if r.change > 0 else 'fell'} {_pp(r.change)} to {_pct(r.after)}",
            detail=f"{dim_name.capitalize()} {label(top.segment)} stands out: {100 * weight:.0f}% of orders, {portion}.",
            evidence=evidence + [f"95% interval for the change: {100 * r.low:+.1f} to {100 * r.high:+.1f} points."],
            context=("Mostly a shift in where orders come from, not a change within regions." if mix else
                     "Mostly a real change within regions, not a shift in where orders come from.")))
    return sorted(out, key=lambda i: (i["kind"] != "Worse", -i["size"])), changes


def emerging_risks(before, after, min_orders=100):
    """Segments whose late or negative rate rose by more than chance, after allowing for the number of segments tested."""
    rows = []
    for dim, dim_name in {**DRIVERS, "main_seller_id": "seller"}.items():
        for col in ("is_late", "is_negative"):
            g = [x[col].astype("float").groupby(x[dim]).agg(n="count", k="sum") for x in (before, after)]     # both skip missing values
            t = g[0].join(g[1], how="inner", lsuffix="0", rsuffix="1")
            t = t[(t.n0 >= min_orders) & (t.n1 >= min_orders)]
            if t.empty:
                continue
            s = two_proportions(t.k1, t.n1, t.k0, t.n0)
            rows.append(pd.DataFrame(dict(dimension=dim_name, segment=t.index.astype(str), metric=METRICS[col][0],
                                          orders=t.n1.astype(int).to_numpy(), before=(t.k0 / t.n0).to_numpy(), after=(t.k1 / t.n1).to_numpy(),
                                          change=s["diff"], low=s["low"], p_value=s["p_value"])))
    if not rows:
        return pd.DataFrame(columns=["dimension", "segment", "metric", "orders", "before", "after", "change", "low", "p_value", "q_value", "extra_orders"])
    r = pd.concat(rows, ignore_index=True)
    r["q_value"] = benjamini_hochberg(r.p_value)
    r["extra_orders"] = r.change * r.orders
    return r[(r.q_value < 0.05) & (r.change > 0)].sort_values("extra_orders", ascending=False).reset_index(drop=True)


def weekly_control(orders, flag="is_late", weeks=8, limit=3.0):
    """Weekly rate against its trailing weeks. Same rule as sql/analysis/15_weekly_control.sql."""
    d = orders[(orders.purchased_at >= pd.Timestamp(TREND_START) + pd.Timedelta(days=1)) & (orders.purchased_at < "2018-08-27") & orders[flag].notna()]
    if d.empty:
        return pd.DataFrame(columns=["week", "n", "rate", "baseline", "z", "is_anomaly"])
    week = d.purchased_at.dt.to_period("W-SUN").dt.start_time
    w = d[flag].astype(float).groupby(week).agg(n="size", rate="mean").rename_axis("week").reset_index()
    prior = w.rate.shift(1).rolling(weeks, min_periods=weeks)
    w["baseline"], var = prior.mean(), prior.var()
    se = np.sqrt(var + w.baseline * (1 - w.baseline) / w.n)
    w["z"] = (w.rate - w.baseline) / se.where(se > 0)
    w["is_anomaly"] = (w.z.abs() >= limit).fillna(False)
    return w[w.baseline.notna()].reset_index(drop=True)
