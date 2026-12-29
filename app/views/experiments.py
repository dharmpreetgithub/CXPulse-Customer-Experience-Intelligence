import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import experiments as ex

ui.header("Experiment design", "How to find out whether an action really works before scaling it.", scoped=False)
st.info("The rest of this dashboard shows associations. A randomised test is what turns a recommendation into a measured effect. No test has been run here; these are designs.", icon=":material/science:")
base = ui.table("experiment_baselines").set_index("key")

a, b, c, d = st.columns(4)
pick = a.selectbox("Test", [x["key"] for x in ex.DESIGNS], format_func=lambda k: ex.BY_KEY[k]["name"], key="ex_pick")
drop = b.slider("Improvement worth detecting", 5, 60, 20, 5, format="%d%%", key="ex_drop", help="Relative fall in the primary KPI. Choose the smallest change that would justify the cost. It is not a prediction.")
power = c.select_slider("Power", [70, 80, 90], 80, format_func=lambda v: f"{v}%", key="ex_power", help="Chance of detecting the improvement if it is real.")
share = d.slider("Eligible orders in the test", 10, 100, 100, 10, format="%d%%", key="ex_share")
x, s = ex.BY_KEY[pick], base.loc[pick]
r = ex.plan(s.baseline, s.weekly_orders, drop / 100, share / 100, s.design_effect, power=power / 100, lag_weeks=x["lag_weeks"])
ui.kpi_row([
    ("Baseline", ui.pct(s.baseline), f"target {ui.pct(s.baseline * (1 - drop / 100))}", x["primary"] + ", Mar to Aug 2018."),
    ("Orders needed", f"{r['total']:,}", f"{r['per_group']:,} in each group", "Two-sided test at 5% significance."),
    ("Eligible orders a week", f"{s.weekly_orders * share / 100:,.0f}", f"from {int(s.orders):,} orders observed", "Average weekly volume in the baseline period."),
    ("Duration", f"{r['total_weeks']:,} weeks", f"{r['weeks']:,} enrolling, {x['lag_weeks']} waiting for outcomes", "Enrolment time plus the time for deliveries and reviews to arrive."),
])
if not r["feasible"]:
    alt = f"The smallest improvement detectable in 26 weeks is about {ui.pct(r['detectable_relative'], 0)}." if r["detectable_relative"] else "No realistic improvement could be detected in 26 weeks."
    st.warning(f"This test would need more than 26 weeks of enrolment. {alt} Test a bolder change, widen eligibility, or use a leading indicator as the primary KPI.", icon=":material/schedule:")

c1, c2 = st.columns([3, 2])
with c1, ui.panel("Test plan"):
    if s.design_effect > 1:
        x = {**x, "unit": f"{x['unit']} (orders of one seller are alike: correlation {s.icc:.2f}, so {s.design_effect:.0f} times more orders are needed)"}
    st.markdown("\n".join(["| | |", "|---|---|", *[f"| **{k}** | {v} |" for k, v in (("Owner", x["owner"]), ("Randomise by", x["unit"]), ("Eligible", x["eligible"]), ("Control", x["control"]), ("Treatment", x["treatment"]),
                ("Primary KPI", x["primary"]), ("Guardrails", ", ".join(x["guardrails"])), ("Success criteria", x["success"]), ("Main risk", x["risk"]))]]))
with c2, ui.panel("What each duration can detect", help="Smallest relative improvement that would be detected with the chosen power."):
    weeks = [2, 4, 6, 8, 12, 16, 20, 26]
    drops = [ex.plan(s.baseline, s.weekly_orders, drop / 100, share / 100, s.design_effect, power=power / 100, max_weeks=w)["detectable_relative"] for w in weeks]
    fig = go.Figure(go.Scatter(x=weeks, y=drops, mode="lines+markers", line=dict(color=ui.BLUE, width=2), marker_size=8, hovertemplate="%{x} weeks: a %{y:.0%} improvement<extra></extra>"))
    fig.add_hline(y=drop / 100, line=dict(color=ui.ORANGE, width=2, dash="dot"), annotation_text="Your target", annotation_font_color=ui.INK)
    ui.style(fig, 340, x="Weeks of enrolment", y="Smallest detectable improvement")
    fig.update_yaxes(tickformat=".0%", range=[0, min(1, max([v for v in drops if v] + [drop / 100]) * 1.15)])
    ui.show(fig, "power")

rows = []
for q in ex.DESIGNS:
    t = base.loc[q["key"]]
    p = ex.plan(t.baseline, t.weekly_orders, drop / 100, share / 100, t.design_effect, power=power / 100, lag_weeks=q["lag_weeks"])
    rows.append(dict(test=q["name"], baseline=t.baseline, weekly=t.weekly_orders * share / 100, needed=p["total"], weeks=p["weeks"], detectable=p["detectable_relative"], verdict="Can be tested now" if p["feasible"] else "Too slow as designed"))
t = pd.DataFrame(rows).sort_values("weeks")
with ui.panel("Which recommendations can be tested", help="All tests at the settings chosen above."):
    st.dataframe(t, hide_index=True, width="stretch", column_config={"test": st.column_config.TextColumn("Test", width=260), "baseline": ui.percent_column("Baseline"), "weekly": ui.number_column("Orders a week", fmt="%.0f"),
                 "needed": ui.number_column("Orders needed"), "weeks": ui.number_column("Weeks to enrol"), "detectable": ui.percent_column("Detectable in 26 weeks"), "verdict": "Verdict"})
    st.caption("Severe problems with a high baseline are quick to test. Rare outcomes, small groups and tests run by seller need far more orders.")
    ui.download(t, "Download test plans", "cxpulse_experiments.csv")

with ui.panel("Read a finished test", help="Enter the results of a 50/50 test. The starting numbers are an example, not real results."):
    a, b, c, d = st.columns(4)
    n0 = a.number_input("Control: orders", 1, 10_000_000, 1000, key="ex_n0")
    k0 = b.number_input("Control: events", 0, 10_000_000, 610, key="ex_k0")
    n1 = c.number_input("Treatment: orders", 1, 10_000_000, 1000, key="ex_n1")
    k1 = d.number_input("Treatment: events", 0, 10_000_000, 540, key="ex_k1")
    if k0 > n0 or k1 > n1:
        st.error("Events cannot be more than orders.")
    else:
        q = ex.read_result(k0, n0, k1, n1)
        st.markdown(f"**{q['verdict']}** Control {ui.pct(q['control_rate'])}, treatment {ui.pct(q['treatment_rate'])}, difference {100 * q['diff']:+.1f} points (95% interval {100 * q['low']:+.1f} to {100 * q['high']:+.1f}, p = {q['p_value']:.3f}). "
                    f"Check the guardrails before deciding.")
