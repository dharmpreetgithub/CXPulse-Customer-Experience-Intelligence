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
b = sim.baseline_from_orders(df, set(sellers.seller_id[sellers.tier == "Watchlist"]), float(effects.loc["is_late", "adjusted_gap"]))

PRESETS = {"Conservative": (10, 10, 10, 10, 10, 0, 25), "Moderate": (25, 10, 25, 25, 25, 5, 50), "Ambitious": (50, 20, 40, 50, 50, 10, 75)}
KEYS = ("late", "target", "success", "seller", "undelivered", "recovery", "causal")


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
    target = st.slider("Orders covered by risk model", 0, 50, key="sim_target", format="%d%%", help="Riskiest orders at checkout. The share of late orders this reaches comes from the model's test results.")
    success = st.slider("Success on covered late orders", 0, 100, key="sim_success", format="%d%%", help="Share of the late orders reached that would then arrive on time.")
    seller = st.slider("Watchlist sellers close the gap", 0, 100, key="sim_seller", format="%d%%", help="How far watchlist sellers move towards other sellers' negative rate, on on-time orders.")
    und = st.slider("Fewer undelivered orders", 0, 100, key="sim_undelivered", format="%d%%", help="Share of undelivered orders that would arrive on time.")
    rec = st.slider("Negative reviews prevented by service recovery", 0, 50, key="sim_recovery", format="%d%%", help="Direct assumption, applied to the negative reviews that remain.")
    causal = st.slider("How much of each gap is causal", 0, 100, key="sim_causal", format="%d%%", help="Observed gaps are associations. 100% assumes fixing the problem removes the whole gap; 50% assumes half.")

levers = dict(late_reduction=late / 100, risk_capture=float(capture.loc[round(target / 100, 2)]), risk_success=success / 100, seller_gap_closed=seller / 100,
              non_delivery_reduction=und / 100, review_recovery=rec / 100)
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
        ui.show(ui.hbar(s.index, s.values, [f"{k}: {v:,.0f}" for k, v in s.items()], fmt=lambda v: f"{v:,.0f}", percent=False, height=250), "levers")

rows = []
for name, v in PRESETS.items():
    x = sim.simulate(b, v[0] / 100, float(capture.loc[round(v[1] / 100, 2)]), v[2] / 100, v[3] / 100, v[4] / 100, v[5] / 100, v[6] / 100)
    rows.append((name, x))
table = pd.DataFrame([dict(scenario=n, late_rate=x["late_rate"], non_delivery_rate=x["non_delivery_rate"], negative_rate=x["negative_rate"], avg_score=x["avg_score"],
                           late_orders_prevented=round(x["late_orders_prevented"]), negatives_avoided=round(x["negatives_avoided"]))
                      for n, x in [("Today", now), *rows, ("Your scenario", r)]])
with ui.panel("Scenario comparison"):
    P = lambda n: st.column_config.NumberColumn(n, format="percent")
    st.dataframe(table, hide_index=True, width="stretch", column_config={"scenario": "Scenario", "late_rate": P("Late rate"), "non_delivery_rate": P("Non-delivery rate"), "negative_rate": P("Negative rate"),
                 "avg_score": st.column_config.NumberColumn("Average score", format="%.2f"), "late_orders_prevented": st.column_config.NumberColumn("Late prevented", format="localized"),
                 "negatives_avoided": st.column_config.NumberColumn("Negatives avoided", format="localized")})
    lo, hi = (sim.simulate(b, **levers, causal_share=c)["negatives_avoided"] for c in (0.25, 1.0))
    st.markdown(f"With your levers fixed, avoided negative reviews range from **{lo:,.0f}** if a quarter of each gap is causal to **{hi:,.0f}** if all of it is.")
    ui.download(table, "Download scenarios", "cxpulse_scenarios.csv")
