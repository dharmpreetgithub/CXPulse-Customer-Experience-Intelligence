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


def baseline_from_orders(o, watch_sellers, late_gap):
    rate = lambda s: float(s.astype(float).mean()) if len(s) else 0.0
    on_time = o.is_late.eq(False).fillna(False).astype(bool)
    late = o.is_late.eq(True).fillna(False).astype(bool)
    rev = o.review_score.notna()
    und = ~o.is_delivered.astype(bool)
    watch = o.main_seller_id.isin(watch_sellers)
    neg = o.is_negative
    isneg = neg.eq(True).fillna(False).astype(bool)
    good, bad = o.review_score[rev & ~isneg], o.review_score[isneg]
    return Baseline(
        orders=len(o), delivered=int((~und).sum()), late=int(late.sum()), reviewed=int(rev.sum()),
        negatives=int(isneg.sum()), avg_score=rate(o.review_score[rev]),
        late_reviewed=int((late & rev).sum()), late_gap=late_gap,
        undelivered_reviewed=int((und & rev).sum()), undelivered=int(und.sum()),
        undelivered_gap=max(0.0, rate(neg[und & rev]) - rate(neg[on_time & rev])),
        watch_reviewed_on_time=int((watch & on_time & rev).sum()),
        watch_gap=max(0.0, rate(neg[watch & on_time & rev]) - rate(neg[~watch & on_time & rev])),
        score_spread=float(good.mean() - bad.mean()) if len(good) and len(bad) else 0.0)


def simulate(b, late_reduction=0.0, risk_capture=0.0, risk_success=0.0, seller_gap_closed=0.0,
             non_delivery_reduction=0.0, review_recovery=0.0, causal_share=0.5):
    """All levers are fractions from 0 to 1.

    Late-order levers combine multiplicatively, so an order is never prevented twice. The seller lever
    counts on-time orders only, so it never overlaps the late levers. Service recovery applies to the
    negatives that remain. causal_share is the assumed part of each observed gap that would really
    disappear if the problem were fixed; review_recovery is a direct assumption and is not scaled by it.
    """
    for v in (late_reduction, risk_capture, risk_success, seller_gap_closed, non_delivery_reduction,
              review_recovery, causal_share):
        if not 0 <= v <= 1:
            raise ValueError("levers must be between 0 and 1")
    after_general = 1 - late_reduction
    late_cut = 1 - after_general * (1 - risk_capture * risk_success)
    steps = {
        "Fewer late deliveries": b.late_reviewed * late_reduction * b.late_gap * causal_share,
        "High-risk order intervention": b.late_reviewed * after_general * risk_capture * risk_success * b.late_gap * causal_share,
        "Watchlist sellers improve": b.watch_reviewed_on_time * seller_gap_closed * b.watch_gap * causal_share,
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
