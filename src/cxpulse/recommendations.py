"""Recommendation engine: DATA -> INSIGHT -> INVESTIGATION -> RECOMMENDATION -> ACTION -> KPI MONITORING.

Every number comes from the data passed in. Priorities come from the scoring rules in prioritise.py.
"""
from .experiments import BY_KEY

LINKS = {   # recommendation: (experiment, expected direction, where to investigate it in the dashboard, how to measure)
    "late": ("delay_alert", "Negative rate among late orders falls. The late rate itself is not expected to change.",
             "Root cause analysis: negative rate by days late. Investigation: delivery outcome.", "Randomise eligible late orders 50/50 between alert and no alert."),
    "stalled": ("stalled", "Non-delivery rate falls, or negative rate among stalled orders falls.",
                "Customer journey: orders that never reach the carrier. Investigation: undelivered orders by seller.", "Randomise stalled orders 50/50 between the rescue queue and the current process."),
    "lane": ("lane", "Late rate on the lane falls towards the network average.",
             "Investigation: late deliveries by lane, then by quarter.", "Assign the second carrier at random by order. If that is impossible, alternate by week."),
    "sellers": ("seller_plan", "Late-handoff rate and negative rate of flagged sellers fall.",
                "Investigation: seller benchmarking against expected negatives.", "Compare enrolled sellers with similar flagged sellers who start 30 days later, analysed by seller."),
    "split": ("split", "Negative rate on split orders falls.", "Investigation: basket type, then order value.", "Randomise split orders 50/50 between per-parcel dates and the current single date."),
    "category": (None, "Negative rate on on-time orders in these categories falls.", "Customer experience: on-time, single-seller orders by category.",
                 "Fix half of the listings first, chosen at random by product, and compare with the other half."),
    "risk": ("risk_check", "Late rate among flagged orders falls against the control group.", "Delivery risk: attention queue by lane and state.", "Score all orders, act on a random half of the riskiest 10%."),
}


def finish(recs, matrix, baselines):
    """Add priority, severity, expected direction, measurement and monitoring to each recommendation, in priority order."""
    m, b = matrix.set_index("key"), baselines.set_index("key")
    out = []
    for key in matrix.key:
        r, s = next(x for x in recs if x["key"] == key), m.loc[key]
        test, direction, investigate, measurement = LINKS[key]
        monitor = "Track weekly against the trailing eight weeks and investigate any week more than three standard errors away."
        if test:
            monitor = f"{BY_KEY[test]['primary']}: {pct(b.loc[test, 'baseline'])} in Mar to Aug 2018. " + monitor
        out.append({**r, "priority": s.priority, "severity": s.severity, "quadrant": s.quadrant, "score": round(float(s.total), 2),
                    "scores": {k: int(s[f"{k}_score"]) for k in ("impact", "scale", "urgency", "actionability")}, "affected_orders": int(s.orders),
                    "direction": direction, "investigate": investigate, "measurement": measurement, "experiment": test, "monitoring": monitor})
    return out


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def build(k, problems, delay, stages, states, lanes, sellers, categories, effects, persistence, model_summary, network_handoff):
    P = problems.set_index("problem")
    E = effects.set_index("factor")
    D = delay.set_index("delay_bucket")
    S = stages.set_index("outcome")
    hold = persistence.set_index("group")
    late, undelivered, split = P.loc["Late delivery"], P.loc["Order never delivered"], P.loc["Order split across sellers"]
    weak = states[states.tier == "Weak"]
    lane = lanes.iloc[0]
    peer = lanes[(lanes.seller_state == lane.seller_state) & (lanes.customer_state == "MG")].iloc[0]
    watch, risk = sellers[sellers.tier == "Watchlist"], sellers[sellers.tier == "Dispatch risk"]
    bad = categories[(categories.tier == "High dissatisfaction") & (categories.category != "unknown")]
    worst = bad.sort_values("clean_negative_rate", ascending=False).iloc[0]
    biggest = bad.sort_values("clean_negatives", ascending=False).iloc[0]
    clean_all = categories.clean_negatives.sum() / categories.clean_reviewed.sum()
    seller_late = S.loc["Late: seller missed shipping limit"]
    carrier_late = S.loc["Late: seller shipped on time"]
    win = next(m for m in model_summary["test"] if m["model"] == model_summary["winner"])
    name = lambda c: c.replace("_", " ").replace("confort", "comfort")

    return [
        dict(
            key="late", title="Act on late orders before day 3", owner="Logistics and CX",
            problem=f"{pct(k['late_rate'])} of delivered orders arrive after the promised date, and those orders produce {pct(late.share_of_negatives, 0)} of all negative reviews.",
            evidence=[
                f"{late.affected_orders:,.0f} late orders. {pct(late.negative_rate, 0)} of their reviews are negative, against {pct(late.comparison_rate, 0)} for on-time orders.",
                f"The gap stays at {100 * E.loc['is_late', 'adjusted_gap']:.0f} points after adjusting for category, region, month, order value and seller dispatch.",
                f"Damage climbs fast: {pct(D.loc['1-2 late', 'negative_review_rate'], 0)} negative at 1-2 days late, {pct(D.loc['3-6 late', 'negative_review_rate'], 0)} at 3-6 days, {pct(D.loc['7-14 late', 'negative_review_rate'], 0)} at 7-14 days.",
                f"At 3-6 days late, {pct(D.loc['3-6 late', 'pct_reviewed_before_delivery'], 0)} of reviews were requested before the parcel arrived.",
            ],
            segment="Every order still in transit on its promised date",
            significance="The largest single source of negative reviews in the data.",
            action="Trigger an alert on the promised date: tell the customer, give a new date, and escalate with the carrier within 48 hours. Send the review request after delivery, and track delay complaints separately so the change does not simply hide the problem.",
            kpi="Share of late orders resolved within 2 days; negative rate among late orders; late rate",
            caveat="Observational. An A/B test of the alert is needed to measure its true effect."),
        dict(
            key="stalled", title="Rescue orders that stall before delivery", owner="Order operations",
            problem=f"{pct(k['non_delivery_rate'])} of orders have no completed delivery: cancelled, unavailable, or stuck in an earlier status.",
            evidence=[
                f"{undelivered.affected_orders:,.0f} orders, with {pct(undelivered.negative_rate, 0)} negative reviews: the most severe experience measured.",
                f"They are {pct(undelivered.frequency)} of orders but {pct(undelivered.share_of_negatives, 0)} of negative reviews.",
                f"Only {pct(k['cancellation_rate'])} of orders are formally cancelled or unavailable, so most of this group is not visible in the cancellation rate.",
            ],
            segment="Orders with no carrier scan or no delivery past the promised date",
            significance="Small in volume, highest severity, and hidden from the usual cancellation KPI.",
            action="Create a daily exception queue for orders with no status change past the shipping limit. Contact the seller, then offer the customer a replacement or refund without waiting for a complaint.",
            kpi="Non-delivery rate; orders stuck more than 5 days past shipping limit; time to refund",
            caveat="Some 'shipped' orders may have arrived without a recorded delivery date."),
        dict(
            key="lane", title=f"Fix the {lane.seller_state} to {lane.customer_state} lane", owner="Logistics",
            problem=f"{len(weak)} states have late rates reliably above the network average. Rio de Janeiro (RJ) matters most because of its volume.",
            evidence=[
                f"The {lane.seller_state} to {lane.customer_state} lane has {lane.late_orders:,.0f} late orders, {pct(lane.late_orders / k['late_orders'], 0)} of the national total, at a {pct(lane.late_rate)} late rate.",
                f"Distance does not explain it: {lane.seller_state} to MG has a median distance of {peer.median_distance_km:.0f} km against {lane.median_distance_km:.0f} km, and only {pct(peer.late_rate)} arrive late.",
                f"{pct(carrier_late.orders / (carrier_late.orders + seller_late.orders), 0)} of late orders were handed to the carrier on time. Their median transit was {carrier_late.median_transit_days:.0f} days, against {S.loc['On time', 'median_transit_days']:.0f} for on-time orders.",
            ],
            segment=", ".join(weak.sort_values("late_orders", ascending=False).customer_state),
            significance=f"One lane holds {lane.excess_late_orders:,.0f} more late orders than it would at the network rate.",
            action="Review carrier performance and last-mile capacity on this lane, trial a second carrier, and set promised dates from each lane's own delivery-time distribution instead of a broad national buffer.",
            kpi="Late rate by lane; 90th percentile transit days; actual minus promised days",
            caveat="The data has no carrier identity, so carrier and local causes cannot be separated."),
        dict(
            key="sellers", title="Put weak sellers on a dispatch and quality plan", owner="Seller management",
            problem=f"{len(watch)} sellers have negative-review rates reliably above the network average, and another {len(risk)} regularly miss shipping limits.",
            evidence=[
                f"Watchlist sellers: {pct(watch.negative_reviews.sum() / watch.reviewed_orders.sum())} negative reviews across {watch.reviewed_orders.sum():,.0f} reviewed orders, against {pct(k['negative_review_rate'])} overall.",
                f"The pattern persists: sellers flagged on orders before Feb 2018 had {pct(hold.loc['Watchlist sellers', 'flagged_rate'])} negative reviews afterwards, against {pct(hold.loc['Watchlist sellers', 'other_rate'])} for other rated sellers.",
                f"Dispatch-risk sellers miss {pct(risk.late_handoffs.sum() / risk.handoffs.sum(), 0)} of shipping limits; the network misses {pct(network_handoff, 0)}.",
            ],
            segment=f"{len(watch)} watchlist and {len(risk)} dispatch-risk sellers (30+ orders each)",
            significance=f"Watchlist sellers account for {pct(P.loc['Watchlist sellers', 'share_of_negatives'], 0)} of negative reviews on {pct(P.loc['Watchlist sellers', 'frequency'], 0)} of orders.",
            action="Share a monthly scorecard, agree a 30-day improvement plan, and limit promotion for sellers who do not recover. Judge sellers on dispatch, which they control, not on carrier delays.",
            kpi="Late-handoff rate; negative rate by seller tier; sellers leaving the watchlist",
            caveat="Sellers with under 30 orders are not judged."),
        dict(
            key="split", title="Set expectations on orders split across sellers", owner="Fulfilment and product",
            problem="Orders with items from several sellers get poor reviews even though they are rarely recorded as late.",
            evidence=[
                f"{split.affected_orders:,.0f} delivered orders, {pct(split.negative_rate, 0)} negative, against {pct(split.comparison_rate, 0)} for the rest.",
                f"The adjusted gap is {100 * E.loc['multi_seller', 'adjusted_gap']:.0f} points, second only to late delivery.",
                f"Buying 2+ items from one seller shows a smaller adjusted gap of {100 * E.loc['multi_item', 'adjusted_gap']:.0f} points, so basket size alone does not explain it.",
            ],
            segment="Orders with 2 or more sellers",
            significance="Low volume but severe, and invisible in the on-time KPI.",
            action="Show each parcel with its own date at checkout and in tracking, and request the review only after the last parcel arrives.",
            kpi="Negative rate on multi-seller orders; share of orders with per-parcel tracking",
            caveat="The data records one delivery date per order. Partial delivery is the likely explanation, not a proven one."),
        dict(
            key="category", title=f"Audit {name(worst.category)} and {name(biggest.category)} listings", owner="Category management",
            problem=f"{len(bad)} named categories disappoint customers even when the order is on time and comes from one seller.",
            evidence=[
                f"{name(worst.category).capitalize()}: {pct(worst.clean_negative_rate)} negative on on-time orders, against {pct(clean_all)} across categories.",
                f"{name(biggest.category).capitalize()}: a smaller gap ({pct(biggest.clean_negative_rate)}) but the largest volume, with {biggest.clean_negatives:,.0f} such negative reviews.",
                f"The pattern persists: categories flagged before Feb 2018 had {pct(hold.loc['High-dissatisfaction categories', 'flagged_rate'])} afterwards, against {pct(hold.loc['High-dissatisfaction categories', 'other_rate'])} elsewhere.",
            ],
            segment=", ".join(name(c) for c in bad.category),
            significance="Logistics fixes will not remove this part of the dissatisfaction.",
            action="Read the negative comments for these categories, then correct size, material and colour information, packaging and assembly guidance.",
            kpi="Negative rate on on-time orders by category; return and complaint reasons",
            caveat="The data shows where dissatisfaction sits, not the product-level reason."),
        dict(
            key="risk", title="Pilot risk-based delivery intervention", owner="Analytics and logistics",
            problem="Operations cannot expedite every order and needs a way to choose.",
            evidence=[
                f"On unseen May-Aug 2018 orders, the riskiest 10% contained {pct(win['top10_recall'], 0)} of all late orders ({win['top10_recall'] / 0.10:.1f} times better than random).",
                f"Precision is low: {pct(win['top10_precision'], 0)} of flagged orders were actually late, against a base rate of {pct(win['base_rate'])}.",
            ],
            segment="The riskiest 10% of orders at checkout",
            significance="Useful for ranking cheap actions. Not accurate enough for expensive ones.",
            action="Use the score only for low-cost steps, such as a longer promised date or an early carrier check. Hold out a random control group to measure the effect.",
            kpi="Late rate, treated against control; precision in the top 10%",
            caveat="Predicts delivery risk, not customer dissatisfaction."),
    ]
