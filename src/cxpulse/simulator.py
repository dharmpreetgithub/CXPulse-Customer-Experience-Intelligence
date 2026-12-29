"""What-if simulator. Pure arithmetic on observed counts and stated assumptions.

Outputs are scenario projections, not measured or forecast improvements, and carry no money values.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Baseline:
    orders: int
    delivered: int
    late: int
    reviewed: int
    negatives: int
    avg_score: float
    late_reviewed: int
    late_gap: float              # adjusted gap in negative rate, late vs on time
    undelivered_reviewed: int
    undelivered: int
    undelivered_gap: float       # raw gap, not delivered vs delivered on time
    watch_reviewed_on_time: int  # reviewed on-time orders from watchlist sellers
    watch_gap: float             # their negative rate minus other sellers', on-time orders only
    score_spread: float          # mean score of non-negative minus negative reviews
    region_excess_late: float = 0.0          # late orders in weak states above the other states' late rate
    region_delivered: int = 0                # delivered orders in weak states
    category_reviewed_on_time: int = 0       # reviewed on-time orders in weak categories, watchlist sellers excluded
    category_gap: float = 0.0                # their negative rate minus other categories', same exclusions


def baseline_from_orders(o, watch_sellers, late_gap, weak_states=(), weak_categories=()):
    rate = lambda s: float(s.astype(float).mean()) if len(s) else 0.0
    on_time = o.is_late.eq(False).fillna(False).astype(bool)
    late = o.is_late.eq(True).fillna(False).astype(bool)
    rev = o.review_score.notna()
    und = ~o.is_delivered.astype(bool)
    watch = o.main_seller_id.isin(watch_sellers)
    neg = o.is_negative
    isneg = neg.eq(True).fillna(False).astype(bool)
    region, category = o.customer_state.isin(weak_states), o.category.isin(weak_categories) & ~watch
    done = late | on_time
    other_late = rate(late[done & ~region])
    region_excess = max(0.0, float((late & region).sum()) - other_late * float((done & region).sum())) if (done & ~region).any() else 0.0
    good, bad = o.review_score[rev & ~isneg], o.review_score[isneg]
    return Baseline(
        orders=len(o), delivered=int((~und).sum()), late=int(late.sum()), reviewed=int(rev.sum()),
        negatives=int(isneg.sum()), avg_score=rate(o.review_score[rev]),
        late_reviewed=int((late & rev).sum()), late_gap=late_gap,
        undelivered_reviewed=int((und & rev).sum()), undelivered=int(und.sum()),
        undelivered_gap=max(0.0, rate(neg[und & rev]) - rate(neg[on_time & rev])),
        watch_reviewed_on_time=int((watch & on_time & rev).sum()),
        watch_gap=max(0.0, rate(neg[watch & on_time & rev]) - rate(neg[~watch & on_time & rev])),
        score_spread=float(good.mean() - bad.mean()) if len(good) and len(bad) else 0.0,
        region_excess_late=region_excess, region_delivered=int((done & region).sum()),
        category_reviewed_on_time=int((category & on_time & rev).sum()),
        category_gap=max(0.0, rate(neg[category & on_time & rev]) - rate(neg[~category & ~watch & on_time & rev])))


def simulate(b, late_reduction=0.0, risk_capture=0.0, risk_success=0.0, seller_gap_closed=0.0,
             non_delivery_reduction=0.0, review_recovery=0.0, causal_share=0.5, region_gap_closed=0.0, category_gap_closed=0.0):
    """All levers are fractions from 0 to 1.

    Late-order levers combine multiplicatively, so an order is never prevented twice. The seller lever
    and category levers count on-time orders only and exclude each other's orders, so they never overlap. Service recovery applies to the
    negatives that remain. causal_share is the assumed part of each observed gap that would really
    disappear if the problem were fixed; review_recovery is a direct assumption and is not scaled by it.
    """
    for v in (late_reduction, risk_capture, risk_success, seller_gap_closed, non_delivery_reduction,
              review_recovery, causal_share, region_gap_closed, category_gap_closed):
        if not 0 <= v <= 1:
            raise ValueError("levers must be between 0 and 1")
    region_share = region_gap_closed * b.region_excess_late / b.late if b.late else 0.0     # part of all late orders
    after_region = 1 - region_share
    after_general = after_region * (1 - late_reduction)
    late_cut = 1 - after_general * (1 - risk_capture * risk_success)
    steps = {
        "Fewer late deliveries": b.late_reviewed * after_region * late_reduction * b.late_gap * causal_share,
        "Weak regions catch up": b.late_reviewed * region_share * b.late_gap * causal_share,
        "High-risk order intervention": b.late_reviewed * after_general * risk_capture * risk_success * b.late_gap * causal_share,
        "Watchlist sellers improve": b.watch_reviewed_on_time * seller_gap_closed * b.watch_gap * causal_share,
        "Weak categories improve": b.category_reviewed_on_time * category_gap_closed * b.category_gap * causal_share,
        "Fewer undelivered orders": b.undelivered_reviewed * non_delivery_reduction * b.undelivered_gap * causal_share,
    }
    remaining = max(0.0, b.negatives - sum(steps.values()))
    steps["Service recovery"] = remaining * review_recovery
    avoided = min(sum(steps.values()), b.negatives)
    late_prevented = b.late * late_cut
    recovered = b.undelivered * non_delivery_reduction      # assumed to arrive on time
    delivered = b.delivered + recovered
    late_after = b.late - late_prevented
    return dict(
        late_orders_prevented=late_prevented, late_orders=late_after,
        late_rate=late_after / delivered if delivered else 0.0,
        on_time_rate=1 - late_after / delivered if delivered else 0.0,
        undelivered_prevented=recovered,
        non_delivery_rate=(b.undelivered - recovered) / b.orders if b.orders else 0.0,
        negatives_avoided=avoided, negatives=b.negatives - avoided,
        negative_rate=(b.negatives - avoided) / b.reviewed if b.reviewed else 0.0,
        avg_score=b.avg_score + (avoided * b.score_spread / b.reviewed if b.reviewed else 0.0),
        by_lever=steps)


LEVERS = {   # simulate() argument: label
    "late_reduction": "Fewer late deliveries", "region_gap_closed": "Weak regions catch up", "risk_success": "Success on covered late orders",
    "seller_gap_closed": "Watchlist sellers improve", "category_gap_closed": "Weak categories improve",
    "non_delivery_reduction": "Fewer undelivered orders", "review_recovery": "Service recovery", "causal_share": "Causal share of each gap",
}


def sensitivity(b, levers, swing=0.5):
    """Move one assumption at a time down and up by a relative swing. Shows which assumption the result leans on most."""
    base = simulate(b, **levers)["negatives_avoided"]
    rows = []
    for key, name in LEVERS.items():
        v = levers.get(key, 0.0)
        if not v:
            continue
        low, high = v * (1 - swing), min(1.0, v * (1 + swing))
        a, c = (simulate(b, **{**levers, key: x})["negatives_avoided"] for x in (low, high))
        rows.append(dict(assumption=name, low_value=low, value=v, high_value=high, low_result=a, base_result=base, high_result=c, spread=c - a))
    return sorted(rows, key=lambda r: -r["spread"])


def grid(b, levers, key, values, causal_values):
    """Negatives avoided for every pair of one lever and the causal share."""
    return [[simulate(b, **{**levers, key: v, "causal_share": c})["negatives_avoided"] for v in values] for c in causal_values]


def compare_options(b, share=0.25, causal_share=0.5, risk_capture=0.0, orders_covered=0):
    """The same effort on each option: fix the given share of its orders, one option at a time."""
    n_region = b.region_excess_late
    specs = [
        ("Reduce late deliveries everywhere", b.late, "late orders", dict(late_reduction=share)),
        ("Bring weak regions to the normal late rate", n_region, "excess late orders in weak states", dict(region_gap_closed=share)),
        ("Act on the riskiest orders at checkout", b.late * risk_capture, "late orders the model reaches", dict(risk_capture=risk_capture, risk_success=share)),
        ("Improve watchlist sellers", b.watch_reviewed_on_time, "on-time orders from watchlist sellers", dict(seller_gap_closed=share)),
        ("Improve weak categories", b.category_reviewed_on_time, "on-time orders in weak categories", dict(category_gap_closed=share)),
        ("Rescue undelivered orders", b.undelivered, "undelivered orders", dict(non_delivery_reduction=share)),
    ]
    now, rows = simulate(b), []
    for name, volume, unit, levers in specs:
        r = simulate(b, **levers, causal_share=causal_share)
        fixed = volume * share
        rows.append(dict(option=name, volume=volume, unit=unit, orders_fixed=fixed, negatives_avoided=r["negatives_avoided"],
                         per_100_fixed=100 * r["negatives_avoided"] / fixed if fixed else 0.0,
                         negative_rate_change=r["negative_rate"] - now["negative_rate"], late_rate_change=r["late_rate"] - now["late_rate"],
                         orders_touched=orders_covered if risk_capture and "riskiest" in name else fixed))
    return sorted(rows, key=lambda r: -r["negatives_avoided"])
