import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import investigate as inv

data = ui.scoped_prepared()
ui.header("Investigation", "Start from a KPI, find the segment behind it, then drill in.")
st.session_state.setdefault("inv_path", [])
path = st.session_state["inv_path"]


def name(dim, value):
    return ui.pretty(value) if dim == "category" else str(value)[:12] if dim == "main_seller_id" else str(value)


def drill(dim, key):
    if st.session_state.get(key) is not None:
        st.session_state["inv_path"] = [*st.session_state["inv_path"], (dim, st.session_state[key])]


def step_back(everything=False):
    st.session_state["inv_path"] = [] if everything else st.session_state["inv_path"][:-1]


with ui.panel("Drill down", help="Each segment is compared with all other orders in the current selection. Segments under the minimum size are hidden."):
    a, b, c = st.columns([2, 2, 1])
    metric = a.selectbox("KPI", list(inv.METRICS), format_func=inv.METRICS.get, key="inv_metric")
    free = [d for d in inv.DIMENSIONS if d not in {p[0] for p in path} and not (d == "outcome" and metric != "is_negative")]
    dim = b.selectbox("Break down by", free, format_func=inv.DIMENSIONS.get, key="inv_dim")
    floor = c.number_input("Minimum orders", 20, 2000, 100, 10, key="inv_floor")
    d = data
    for col, value in path:
        d = d[d[col].astype(str) == value]
    trail = "All orders" + "".join(f" / {inv.DIMENSIONS[c]}: {name(c, v)}" for c, v in path)
    overall = ui.rate(d[metric])
    st.markdown(f"**{trail}**: {len(d):,} orders, {inv.METRICS[metric].lower()} {ui.pct(overall)}")
    t = inv.breakdown(d, metric, dim, floor)
    if t.empty:
        st.info("No segment is large enough here. Lower the minimum, go back a step, or widen the filters.")
    else:
        l, r = st.columns([1, 2])
        with l:
            top = t.sort_values("rate", ascending=False).head(10)
            fig = ui.hbar([name(dim, s) for s in top.segment], top.rate, [f"{name(dim, x.segment)}: {ui.pct(x.rate)}<br>{x.orders:,} orders<br>{x.verdict}" for x in top.itertuples()],
                          highlight={name(dim, x.segment) for x in top.itertuples() if x.verdict == "Worse"}, height=max(240, 32 * len(top) + 50))
            ui.show(fig, "drill")
            st.caption("Highest rates. Orange: reliably worse than the rest.")
        with r:
            st.dataframe(t.assign(segment=[name(dim, s) for s in t.segment], gap=100 * t.gap)[["segment", "orders", "rate", "gap", "excess", "share_of_events", "verdict"]],
                         hide_index=True, width="stretch", height=min(330, 38 + 35 * len(t)), column_config={
                "segment": inv.DIMENSIONS[dim], "orders": ui.number_column("Orders"), "rate": ui.percent_column("Rate"), "gap": ui.number_column("Gap (pts)", "Rate minus the rate of all other orders.", "%+.1f"),
                "excess": ui.number_column("Excess", "Events above what the segment would have at the average rate. All segments sum to zero.", "%+.0f"), "share_of_events": ui.percent_column("% of problem"),
                "verdict": st.column_config.TextColumn("Verdict", help="Adjusted for the number of segments tested (Benjamini-Hochberg, 5%).")})
        a, b, c, e = st.columns([3, 1, 1, 1], vertical_alignment="bottom")
        key = f"inv_pick_{len(path)}_{dim}"
        a.selectbox("Segment to open", list(t.segment), format_func=lambda s: name(dim, s), key=key)
        b.button("Drill in", on_click=drill, args=(dim, key), type="primary", width="stretch", disabled=len(path) >= 4)
        c.button("Back", on_click=step_back, disabled=not path, width="stretch")
        e.button("Start over", on_click=step_back, args=(True,), disabled=not path, width="stretch")
        ui.download(t, "Download this breakdown", "cxpulse_breakdown.csv")
    if t.empty and path:
        st.button("Back a step", on_click=step_back)

with ui.panel("Combinations that are worse together", help="Pairs of factors searched on orders before Feb 2018 and re-measured on later orders. Full dataset."):
    which = st.segmented_control("Problem", ["Negative reviews", "Late deliveries"], default="Negative reviews", key="combo_kind") or "Negative reviews"
    w = ui.table("worst_combinations")
    w = w[w.metric == ("is_negative" if which.startswith("Neg") else "is_late")]
    held = w[w.held_up]
    show = held.head(12)
    tidy = lambda f, v: [ui.pretty(b) if a == "Category" else b for a, b in zip(f, v)]
    st.dataframe(pd.DataFrame(dict(first=show.factor_1 + ": " + pd.Series(tidy(show.factor_1, show.value_1), show.index), second=show.factor_2 + ": " + pd.Series(tidy(show.factor_2, show.value_2), show.index),
                                   before=show.rate_before, after=show.rate_after, others=show.others_after, orders=show.orders_after)), hide_index=True, width="stretch", column_config={
        "first": "Factor 1", "second": "Factor 2", "before": ui.percent_column("Rate before Feb 2018"), "after": ui.percent_column("Rate afterwards"), "others": ui.percent_column("All orders afterwards"), "orders": ui.number_column("Later orders")})
    st.markdown(f"**{len(held)} of {len(w)}** pairs found in the earlier period were still worse later, from {int(w.pairs_tested.iloc[0]):,} pairs tested. The others are left out because they did not repeat.")

c1, c2 = st.columns(2)
s = ui.table("seller_benchmark")
with c1, ui.panel("Fair seller benchmark", help="Actual negative reviews against what an average seller would get for the same categories, regions, months and basket types. Delivered orders, sellers with 30+ reviews. Full dataset."):
    fig = go.Figure()
    for v, color, size in (("As expected", ui.GREY, 6), ("Better than expected", ui.BLUE, 9), ("Worse than expected", ui.ORANGE, 9)):
        g = s[s.verdict == v]
        fig.add_scatter(x=g.orders, y=g.ratio, mode="markers", name=v, marker=dict(color=color, size=size, line=dict(color="#fff", width=1)), customdata=g[["seller_id", "actual", "expected"]],
                        hovertemplate="Seller %{customdata[0]:.12}<br>%{customdata[1]:.0f} negative, %{customdata[2]:.0f} expected<br>%{y:.1f}x expected on %{x:,} orders<extra></extra>")
    fig.add_hline(y=1, line=dict(color=ui.INK, width=1, dash="dot"))
    ui.style(fig, 360, x="Reviewed orders (log scale)", y="Actual / expected", legend=True)
    fig.update_xaxes(type="log", tickvals=[30, 100, 300, 1000])
    ui.show(fig, "bench")
    n = s.verdict.value_counts()
    watch = s[s.tier == "Watchlist"]
    st.markdown(f"**{n.get('Worse than expected', 0)}** sellers do worse than their order mix explains and {n.get('Better than expected', 0)} do better. "
                f"Of the {len(watch)} rated watchlist sellers, {(watch.verdict != 'Worse than expected').sum()} are within the expected range once mix is considered, so review those before penalising them.")
    ui.download(s, "Download benchmark", "cxpulse_seller_benchmark.csv")
with c2, ui.panel("How concentrated the problem is", help="Pareto curve. Sellers ordered by number of negative reviews. Full dataset."):
    p = ui.table("seller_pareto")
    fig = go.Figure()
    fig.add_scatter(x=p.seller_share, y=p.cum_negative_share, name="Negative reviews", mode="lines", line=dict(color=ui.ORANGE, width=2), hovertemplate="Top %{x:.0%} of sellers: %{y:.0%} of negative reviews<extra></extra>")
    fig.add_scatter(x=p.seller_share, y=p.cum_order_share, name="Their orders", mode="lines", line=dict(color=ui.BLUE, width=2), hovertemplate="Top %{x:.0%} of sellers: %{y:.0%} of orders<extra></extra>")
    ui.style(fig, 360, x="Share of sellers, most negative reviews first", y="Cumulative share", legend=True)
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    ui.show(fig, "pareto")
    k = p.iloc[int(round(0.10 * len(p))) - 1]
    st.markdown(f"The top 10% of sellers hold **{k.cum_negative_share:.0%}** of negative reviews, but also {k.cum_order_share:.0%} of orders. The concentration is mostly size, which is why the fair benchmark matters.")

with ui.panel("Persistent regional problems", help="Months in which a state's late rate was above the network's. Months with under 30 deliveries are skipped. Full dataset."):
    g = ui.table("state_persistence").merge(ui.table("states")[["customer_state", "late_rate", "late_orders", "tier"]], on="customer_state").head(10)
    st.dataframe(g[["customer_state", "months_measured", "months_above", "share_above", "longest_run", "late_rate", "late_orders"]], hide_index=True, width="stretch", column_config={
        "customer_state": "State", "months_measured": "Months measured", "months_above": ui.number_column("Months above network"),
        "share_above": st.column_config.ProgressColumn("Share of months above", min_value=0, max_value=1, format="percent"), "longest_run": "Longest run (months)", "late_rate": ui.percent_column("Late rate"), "late_orders": ui.number_column("Late orders")})
    top = g.iloc[:4]
    st.markdown(f"{', '.join(top.customer_state)} are above the network rate in at least {top.share_above.min():.0%} of months, which points to a structural problem and not a bad month.")
