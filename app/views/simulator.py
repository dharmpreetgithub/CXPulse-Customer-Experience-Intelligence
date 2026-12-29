import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import simulator as sim

df, _ = ui.scope()
ui.header("Decision simulator", "Test what could change if specific problems were reduced.")
st.warning("Scenario simulation. Results follow from your assumptions and past data. They are not measured improvements or forecasts.", icon=":material/science:")

effects = ui.table("effects").set_index("factor")
sellers = ui.table("sellers")
capture = ui.table("risk_capture").set_index("share").capture
states, cats = ui.table("states"), ui.table("categories")
b = sim.baseline_from_orders(df, set(sellers.seller_id[sellers.tier == "Watchlist"]), float(effects.loc["is_late", "adjusted_gap"]),
                             set(states.customer_state[states.tier == "Weak"]), set(cats.category[(cats.tier == "High dissatisfaction") & (cats.category != "unknown")]))

PRESETS = {"Conservative": (10, 10, 10, 10, 10, 0, 25, 0, 0), "Moderate": (25, 10, 25, 25, 25, 5, 50, 0, 0), "Ambitious": (50, 20, 40, 50, 50, 10, 75, 0, 0)}
KEYS = ("late", "target", "success", "seller", "undelivered", "recovery", "causal", "region", "category")


def apply(name):
    for key, v in zip(KEYS, PRESETS[name]):
        st.session_state[f"sim_{key}"] = v


if "sim_late" not in st.session_state:
    apply("Moderate")
# Streamlit drops widget state when the user leaves a page; re-assigning keeps the sliders where they were.
for key in KEYS:
    st.session_state[f"sim_{key}"] = st.session_state[f"sim_{key}"]

left, right = st.columns([2, 3])
with left, ui.panel("Assumptions"):
    for col, name in zip(st.columns(3), PRESETS):
        col.button(name, on_click=apply, args=(name,), width="stretch")
    late = st.slider("Fewer late deliveries", 0, 100, key="sim_late", format="%d%%", help="Share of late orders that would arrive on time through general delivery improvements.")
    region = st.slider("Weak regions catch up", 0, 100, key="sim_region", format="%d%%", help="States with a late rate reliably above average close this much of their gap to other states. Comes on top of the general improvement, without double counting. The presets leave it at zero.")
    target = st.slider("Orders covered by risk model", 0, 50, key="sim_target", format="%d%%", help="Riskiest orders at checkout. The share of late orders this reaches comes from the model's test results.")
    success = st.slider("Success on covered late orders", 0, 100, key="sim_success", format="%d%%", help="Share of the late orders reached that would then arrive on time.")
    seller = st.slider("Watchlist sellers close the gap", 0, 100, key="sim_seller", format="%d%%", help="How far watchlist sellers move towards other sellers' negative rate, on on-time orders.")
    category = st.slider("Weak categories close the gap", 0, 100, key="sim_category", format="%d%%", help="On-time orders in high-dissatisfaction categories move this far towards other categories. Watchlist sellers are excluded to avoid double counting. The presets leave it at zero.")
    und = st.slider("Fewer undelivered orders", 0, 100, key="sim_undelivered", format="%d%%", help="Share of undelivered orders that would arrive on time.")
    rec = st.slider("Negative reviews prevented by service recovery", 0, 50, key="sim_recovery", format="%d%%", help="Direct assumption, applied to the negative reviews that remain.")
    causal = st.slider("How much of each gap is causal", 0, 100, key="sim_causal", format="%d%%", help="Observed gaps are associations. 100% assumes fixing the problem removes the whole gap; 50% assumes half.")

levers = dict(late_reduction=late / 100, risk_capture=float(capture.loc[round(target / 100, 2)]), risk_success=success / 100, seller_gap_closed=seller / 100,
              non_delivery_reduction=und / 100, review_recovery=rec / 100, region_gap_closed=region / 100, category_gap_closed=category / 100)
r = sim.simulate(b, **levers, causal_share=causal / 100)
now = sim.simulate(b)

with right:
    ui.kpi_row([
        ("Late rate", ui.pct(r["late_rate"]), f"from {ui.pct(now['late_rate'])}", "Late orders / delivered orders in the scenario."),
        ("Negative review rate", ui.pct(r["negative_rate"]), f"from {ui.pct(now['negative_rate'])}", "Projected negative reviews / reviewed orders."),
        ("Average score", f"{r['avg_score']:.2f}", f"from {now['avg_score']:.2f}", "Assumes each avoided negative becomes an average non-negative review."),
    ])
    ui.kpi_row([
        ("Late orders prevented", f"{r['late_orders_prevented']:,.0f}", f"of {b.late:,}", "General improvement plus risk-model intervention, without double counting."),
        ("Extra orders delivered", f"{r['undelivered_prevented']:,.0f}", f"of {b.undelivered:,} undelivered", "Undelivered orders recovered."),
        ("Negative reviews avoided", f"{r['negatives_avoided']:,.0f}", f"of {b.negatives:,}", "Total across all levers."),
    ])
    with ui.panel("Where the avoided negative reviews come from"):
        s = pd.Series(r["by_lever"]).sort_values(ascending=False)
        ui.show(ui.hbar(s.index, s.values, [f"{k}: {v:,.0f}" for k, v in s.items()], fmt=lambda v: f"{v:,.0f}", percent=False, height=300), "levers")

st.session_state.setdefault("sim_saved", {})
rows = []
for name, v in PRESETS.items():
    x = sim.simulate(b, v[0] / 100, float(capture.loc[round(v[1] / 100, 2)]), v[2] / 100, v[3] / 100, v[4] / 100, v[5] / 100, v[6] / 100)
    rows.append((name, x))
table = pd.DataFrame([dict(scenario=n, late_rate=x["late_rate"], non_delivery_rate=x["non_delivery_rate"], negative_rate=x["negative_rate"], avg_score=x["avg_score"],
                           late_orders_prevented=round(x["late_orders_prevented"]), negatives_avoided=round(x["negatives_avoided"]))
                      for n, x in [("Today", now), *rows, *st.session_state["sim_saved"].items(), ("Your scenario", r)]])
with ui.panel("Scenario comparison"):
    P = lambda n: st.column_config.NumberColumn(n, format="percent")
    st.dataframe(table, hide_index=True, width="stretch", column_config={"scenario": "Scenario", "late_rate": P("Late rate"), "non_delivery_rate": P("Non-delivery rate"), "negative_rate": P("Negative rate"),
                 "avg_score": st.column_config.NumberColumn("Average score", format="%.2f"), "late_orders_prevented": st.column_config.NumberColumn("Late prevented", format="localized"),
                 "negatives_avoided": st.column_config.NumberColumn("Negatives avoided", format="localized")})
    a, c, e = st.columns([3, 1, 1], vertical_alignment="bottom")
    title = a.text_input("Name", placeholder="Name this scenario to keep it in the table", key="sim_name", max_chars=40)
    if c.button("Save scenario", width="stretch", disabled=not title.strip() or title.strip() in {"Today", "Your scenario", *PRESETS}):
        st.session_state["sim_saved"] = {**st.session_state["sim_saved"], title.strip(): r}
        st.rerun()
    if e.button("Clear saved", width="stretch", disabled=not st.session_state["sim_saved"]):
        st.session_state["sim_saved"] = {}
        st.rerun()
    lo, hi = (sim.simulate(b, **levers, causal_share=c)["negatives_avoided"] for c in (0.25, 1.0))
    st.markdown(f"With your levers fixed, avoided negative reviews range from **{lo:,.0f}** if a quarter of each gap is causal to **{hi:,.0f}** if all of it is.")
    ui.download(table, "Download scenarios", "cxpulse_scenarios.csv")

current = {**levers, "causal_share": causal / 100}
c1, c2 = st.columns(2)
with c1, ui.panel("Which assumption matters most", help="Each assumption is halved and then raised by half, one at a time, with the others fixed."):
    t = pd.DataFrame(sim.sensitivity(b, current))
    if t.empty or not t.base_result.iloc[0]:
        st.info("Move at least one lever above zero.")
    else:
        fig = go.Figure()
        for lo_, hi_, name, color in (("low_result", "base_result", "Assumption halved", ui.GREY), ("base_result", "high_result", "Raised by half", ui.BLUE)):
            fig.add_bar(y=t.assumption, x=t[hi_] - t[lo_], base=t[lo_], orientation="h", name=name, marker_color=color, customdata=t[["low_value", "high_value", "low_result", "high_result"]],
                        hovertemplate="%{y}<br>At %{customdata[0]:.0%}: %{customdata[2]:,.0f} avoided<br>At %{customdata[1]:.0%}: %{customdata[3]:,.0f} avoided<extra></extra>")
        fig.add_vline(x=t.base_result.iloc[0], line=dict(color=ui.INK, width=1, dash="dot"))
        ui.style(fig, 340, x="Negative reviews avoided", legend=True)
        fig.update_layout(barmode="overlay")
        fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=ui.INK)
        ui.show(fig, "tornado")
        st.markdown(f"The result leans most on **{t.assumption[0].lower()}**. That is the first thing to test.")
with c2, ui.panel("Late reduction against the causal share", help="Negative reviews avoided for each pair of assumptions, with your other levers fixed."):
    xs, ys = [0, 0.1, 0.25, 0.5, 0.75], [0.25, 0.5, 0.75, 1.0]
    z = sim.grid(b, current, "late_reduction", xs, ys)
    fig = go.Figure(go.Heatmap(z=z, x=[f"{v:.0%}" for v in xs], y=[f"{v:.0%}" for v in ys], colorscale=ui.BLUES, xgap=2, ygap=2, texttemplate="%{z:,.0f}", showscale=False,
                               hovertemplate="Late orders cut %{x}, causal share %{y}<br>%{z:,.0f} negative reviews avoided<extra></extra>"))
    ui.style(fig, 340, x="Fewer late deliveries", y="Causal share")
    fig.update_xaxes(type="category", showgrid=False)
    fig.update_yaxes(type="category", showgrid=False)
    ui.show(fig, "grid")

with ui.panel("Same effort on each option", help="One option at a time: fix the same share of its orders. Uses your causal share."):
    effort = st.slider("Share of each problem fixed", 5, 100, 25, 5, key="sim_effort", format="%d%%")
    t = pd.DataFrame(sim.compare_options(b, effort / 100, causal / 100, levers["risk_capture"], round(b.orders * target / 100)))
    st.dataframe(t[["option", "volume", "orders_fixed", "orders_touched", "negatives_avoided", "per_100_fixed", "late_rate_change", "negative_rate_change"]].assign(late_rate_change=100 * t.late_rate_change, negative_rate_change=100 * t.negative_rate_change),
                 hide_index=True, width="stretch", column_config={
        "option": st.column_config.TextColumn("Option", width=250), "volume": ui.number_column("In scope", "Late orders, excess late orders, undelivered orders or on-time orders, depending on the option.", "localized"), "orders_fixed": ui.number_column("Fixed", fmt="%.0f"),
        "orders_touched": ui.number_column("Handled", "Orders someone must act on. The risk model needs many, because most flagged orders would have been on time.", "%.0f"),
        "negatives_avoided": ui.number_column("Negatives avoided", fmt="%.0f"), "per_100_fixed": ui.number_column("Per 100 fixed", fmt="%.1f"),
        "late_rate_change": ui.number_column("Late rate (pts)", fmt="%+.2f"), "negative_rate_change": ui.number_column("Neg. rate (pts)", fmt="%+.2f")})
    p = t.sort_values("per_100_fixed", ascending=False).iloc[0]
    if p.per_100_fixed > 0:
        st.markdown(f"**{t.option[0]}** avoids the most negative reviews. **{p.option}** avoids the most per order fixed. Cost is not in the data, so compare these with what each option would cost.")

with st.expander("Every assumption, and where it comes from"):
    st.dataframe(pd.DataFrame([
        ("Negative-rate gap, late vs on time", f"{100 * b.late_gap:.1f} points", "Measured. Adjusted for category, region, month, value and dispatch."),
        ("Negative-rate gap, undelivered vs on time", f"{100 * b.undelivered_gap:.1f} points", "Measured in this selection. Not adjusted."),
        ("Watchlist sellers' gap on on-time orders", f"{100 * b.watch_gap:.1f} points", "Measured in this selection. Flattering, because these sellers were chosen for poor reviews."),
        ("Weak categories' gap on on-time orders", f"{100 * b.category_gap:.1f} points", "Measured in this selection. Same caution."),
        ("Excess late orders in weak states", f"{b.region_excess_late:,.0f}", "Measured in this selection, against the late rate of all other states."),
        ("Late orders the risk model reaches", ui.pct(levers["risk_capture"]), "Measured on unseen May to Aug 2018 orders."),
        ("Causal share of each gap", f"{causal}%", "Your assumption. Only an experiment can measure it."),
        ("Everything else on the sliders", "", "Your assumptions."),
    ], columns=["Assumption", "Value", "Source"]), hide_index=True, width="stretch")
