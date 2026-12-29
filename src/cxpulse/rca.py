"""Root cause analysis: adjusted associations and the problem prioritisation framework.

Everything here is observational. The adjusted model removes the influence of the factors it
includes; it does not prove cause.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

REGION = {**dict.fromkeys(["SP", "RJ", "MG", "ES"], "Southeast"), **dict.fromkeys(["PR", "SC", "RS"], "South"),
          **dict.fromkeys(["DF", "GO", "MT", "MS"], "Central-West"),
          **dict.fromkeys(["BA", "SE", "AL", "PE", "PB", "RN", "CE", "PI", "MA"], "Northeast"),
          **dict.fromkeys(["AM", "PA", "AC", "RO", "RR", "AP", "TO"], "North")}

FACTORS = {
    "is_late": "Delivered late",
    "multi_seller": "Order split across sellers",
    "multi_item": "2+ items, one seller",
    "slow_on_time": "On time but took over 21 days",
    "late_handoff": "Seller missed shipping limit",
    "high_freight": "Freight in top fifth of item value",
    "log_value": "Order value (per doubling)",
}


def add_flags(o):
    o = o.copy()
    o["region"] = o.customer_state.map(REGION)
    o["multi_seller"] = o.n_sellers.fillna(0) > 1
    o["multi_item"] = (o.n_items.fillna(0) > 1) & ~o.multi_seller
    o["slow_on_time"] = o.is_late.eq(False).fillna(False).astype(bool) & (o.delivery_days > 21)
    o["late_handoff"] = o.is_late_handoff.eq(True).fillna(False).astype(bool)
    o["high_freight"] = o.freight_ratio >= o.loc[o.is_delivered, "freight_ratio"].quantile(0.8)
    return o


def adjusted_effects(orders):
    """Logistic regression of a negative review on all factors at once, plus category, region and month.

    Returns odds ratios with 95% CIs and the adjusted risk difference: the average change in
    predicted probability among affected orders when that one factor is switched off.
    """
    d = add_flags(orders)
    d = d[d.is_delivered & d.is_negative.notna() & d.item_value.notna() & d.is_late.notna()]
    X = d[["is_late", "multi_seller", "multi_item", "slow_on_time", "late_handoff", "high_freight"]].astype(float)
    X["log_value"] = np.log2(d.item_value)
    top = d.category.value_counts().index[:20]
    controls = pd.get_dummies(pd.DataFrame({
        "cat": d.category.where(d.category.isin(top), "other").astype(str),
        "reg": d.region.astype(str), "month": d.purchase_month.astype(str)}), drop_first=True, dtype=float)
    # Months with a handful of orders cannot be estimated on their own.
    controls = controls.loc[:, controls.sum() >= 50]
    X = sm.add_constant(pd.concat([X, controls], axis=1))
    y = d.is_negative.astype(float)
    fit = sm.Logit(y, X).fit(disp=0, maxiter=100)
    ci = np.exp(fit.conf_int())
    base = fit.predict(X)
    rows = []
    for f, label in FACTORS.items():
        row = dict(factor=f, label=label, odds_ratio=np.exp(fit.params[f]), ci_low=ci.loc[f, 0],
                   ci_high=ci.loc[f, 1], p_value=fit.pvalues[f])
        if f != "log_value":
            on = X[f] == 1
            off = X[on].copy()
            off[f] = 0.0
            row |= dict(orders=int(on.sum()), raw_rate=y[on].mean(), raw_rate_without=y[~on].mean(),
                        raw_gap=y[on].mean() - y[~on].mean(),
                        adjusted_gap=(base[on] - fit.predict(off)).mean())
        rows.append(row)
    return pd.DataFrame(rows), dict(n=int(len(d)), converged=bool(fit.mle_retvals["converged"]),
                                    pseudo_r2=float(fit.prsquared))


WEIGHTS = {"excess_negatives": 0.40, "severity": 0.25, "frequency": 0.20, "value": 0.15}


def _score(r, w):
    """Weighted 0-100 score; each measure is scaled to the largest value in its group."""
    scaled = pd.DataFrame({c: r[c].clip(lower=0) / r[c].max() for c in w})
    r["priority_score"] = 100 * sum(scaled[c] * k for c, k in w.items())
    # How much does the winner depend on the chosen weights? Try 2,000 random weightings.
    draws = np.random.default_rng(7).dirichlet(np.ones(len(w)), 2000)
    r["first_place_share"] = np.bincount((scaled[list(w)].to_numpy() @ draws.T).argmax(axis=0), minlength=len(r)) / 2000
    r = r.sort_values("priority_score", ascending=False).reset_index(drop=True)
    r.insert(0, "rank", r.index + 1)
    return r


def rank_problems(orders, watch_sellers, weak_states, bad_categories, weights=None):
    """Score each problem on frequency, severity, excess negative reviews and order value touched.

    Two separate rankings: "Problem" is what went wrong on an order, "Hotspot" is where problems
    concentrate. Rows overlap (one order can have several), so counts must not be added together.
    """
    w = weights or WEIGHTS
    o = add_flags(orders)
    delivered = o.is_delivered.astype(bool)
    problems = [
        ("Late delivery", o.is_late.eq(True).fillna(False), delivered, "Logistics", "Problem"),
        ("Order never delivered", ~delivered, pd.Series(True, o.index), "Order operations", "Problem"),
        ("Order split across sellers", o.multi_seller & delivered, delivered, "Fulfilment", "Problem"),
        ("Multi-item order, one seller", o.multi_item & delivered, delivered, "Fulfilment", "Problem"),
        ("Seller missed shipping limit", o.late_handoff & delivered, delivered, "Seller management", "Problem"),
        ("Slow but on-time (over 21 days)", o.slow_on_time, delivered, "Logistics", "Problem"),
        ("Watchlist sellers", o.main_seller_id.isin(watch_sellers) & delivered, delivered, "Seller management", "Hotspot"),
        ("Regions with weak delivery", o.customer_state.isin(weak_states) & delivered, delivered, "Logistics", "Hotspot"),
        ("High-dissatisfaction categories", o.category.isin(bad_categories) & delivered, delivered, "Category", "Hotspot"),
        ("High freight burden", o.high_freight & delivered, delivered, "Pricing", "Problem"),
    ]
    neg = o.is_negative
    total_neg = neg.eq(True).sum()
    rows = []
    for name, hit, universe, owner, kind in problems:
        hit = hit.astype(bool)
        inside, outside = neg[hit].dropna().astype(float), neg[universe & ~hit].dropna().astype(float)
        gap = inside.mean() - outside.mean()
        rows.append(dict(kind=kind, problem=name, owner=owner, affected_orders=int(hit.sum()), frequency=hit.mean(),
                         negative_rate=inside.mean(), comparison_rate=outside.mean(), severity=gap,
                         negative_reviews=int(inside.sum()), share_of_negatives=inside.sum() / total_neg,
                         excess_negatives=max(gap, 0) * len(inside), value=float(o.item_value[hit].sum())))
    r = pd.DataFrame(rows)
    return pd.concat([_score(g.copy(), w) for _, g in r.groupby("kind", sort=False)], ignore_index=True)
