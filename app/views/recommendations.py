import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import experiments, prioritise

ui.header("Action centre", "What to do, in priority order, with the evidence behind each action.", scoped=False)
recs = ui.report("recommendations")
m = ui.table("priority_matrix")
titles = {r["key"]: r["title"] for r in recs}
short = {"late": "Late orders", "stalled": "Stalled orders", "lane": "SP to RJ lane", "sellers": "Weak sellers", "split": "Split orders", "category": "Weak categories", "risk": "Risk pilot"}
on_chart = m[m.key != "risk"]
c1, c2 = st.columns([1, 1])
with c1, ui.panel("Priority matrix", help="Impact is measured. Actionability is a judgement, explained in the table. Bubble size shows the share of orders affected."):
    fig = go.Figure(go.Scatter(x=on_chart.actionability_score, y=on_chart.excess_negatives, mode="markers+text", text=on_chart.key.map(short), textposition=["middle left" if a >= 4 else "middle right" for a in on_chart.actionability_score], textfont_color=ui.INK,
                               marker=dict(size=14 + 60 * on_chart.share_of_orders, color=[ui.ORANGE if q == "Do first" else ui.BLUE for q in on_chart.quadrant], line=dict(color="#fff", width=2)),
                               customdata=on_chart[["quadrant", "share_of_orders"]], hovertemplate="%{text}: %{customdata[0]}<br>%{y:,.0f} excess negative reviews<br>%{customdata[1]:.1%} of orders<extra></extra>"))
    fig.add_vline(x=2.5, line=dict(color=ui.GREY, width=1))
    fig.add_hline(y=prioritise.CUTS["impact"][2], line=dict(color=ui.GREY, width=1))
    ui.style(fig, 380, x="Actionability (1 to 5)", y="Excess negative reviews")
    fig.update_xaxes(range=[1.2, 4.8], tickvals=[2, 3, 4])
    fig.update_yaxes(range=[0, m.excess_negatives.max() * 1.15])
    ui.show(fig, "matrix")
    st.caption("Orange: do first. High impact and one team can act. The pilot is left out because it is a test, not a fix.")
with c2, ui.panel("How the priorities are scored"):
    st.dataframe(m.assign(title=m.key.map(short))[["title", "priority", "severity", "impact_score", "scale_score", "urgency_score", "actionability_score", "total"]], hide_index=True, width="stretch", column_config={
        "title": "Recommendation", "priority": "Priority", "severity": st.column_config.TextColumn("Severity", help="Harm per affected order: gap in negative rate of 40+ points is critical, 20+ high, 8+ medium."),
        **{f"{k}_score": st.column_config.NumberColumn({"actionability": "Action"}.get(k, k.capitalize()), help=v) for k, v in prioritise.RULES.items()}, "total": st.column_config.NumberColumn("Score", format="%.1f", help="Impact counts double."),
        })
    with st.expander("Scoring rules and the reasons for actionability"):
        st.markdown("\n".join([*(f"- **{k.capitalize()}:** {v}" for k, v in prioritise.RULES.items()), *(f"- **{short[r.key]}, actionability {r.actionability_score}:** {r.actionability_reason}" for r in m.itertuples())]))
    st.caption("P1: impact of 4 or more and one team can act. P2: impact of 3 or more, or rising. Urgency is low for late orders because the late rate fell after March 2018, although it rose again in August.")
levels = st.pills("Priority", ["P1", "P2", "Pilot"], selection_mode="multi", default=["P1", "P2", "Pilot"],
                  help="P1: start now. P2: this quarter. Pilot: test before scaling.")
chosen = [r for r in recs if r["priority"] in levels]
if not chosen:
    st.info("Select at least one priority.")
for i, r in enumerate(chosen, 1):
    with st.container(border=True, key=f"panel_rec_{i}"):
        st.subheader(f"{i}. {r['title']}", anchor=False)
        st.markdown(f'<div class="rec-meta">{r["priority"]} &nbsp;|&nbsp; Severity: {r["severity"]} &nbsp;|&nbsp; {r["affected_orders"]:,} orders &nbsp;|&nbsp; Owner: {r["owner"]}</div>', unsafe_allow_html=True)
        st.markdown(r["problem"])
        a, b = st.columns(2)
        a.markdown("**Evidence**\n" + "\n".join(f"- {e}" for e in r["evidence"]))
        a.markdown(f"**Why it matters**  \n{r['significance']}")
        b.markdown(f"**Action**  \n{r['action']}")
        b.markdown(f"**Affected**  \n{r['segment']}")
        b.markdown(f"**KPIs to monitor**  \n{r['kpi']}")
        b.caption(f"Limitation: {r['caveat']}")
        with st.expander("Investigate, measure and monitor"):
            st.markdown(f"- **Where to investigate:** {r['investigate']}\n- **Expected direction:** {r['direction']}\n- **How to measure it:** {r['measurement']}\n- **Monitoring:** {r['monitoring']}")
            if r["experiment"]:
                st.page_link("views/experiments.py", label=f"Test design: {experiments.BY_KEY[r['experiment']]['name']}", icon=":material/science:")

k = ui.report("kpis")
lines = ["# CXPulse recommendations", "", f"Based on {k['orders']:,} Olist orders. Negative review rate {ui.pct(k['negative_review_rate'])}, late rate {ui.pct(k['late_rate'])}.", ""]
for i, r in enumerate(recs, 1):
    lines += [f"## {i}. {r['title']} ({r['priority']})", "", r["problem"], "", *[f"- {e}" for e in r["evidence"]], "", f"**Affected:** {r['segment']}", "",
              f"**Why it matters:** {r['significance']}", "", f"**Action:** {r['action']}", "", f"**Owner:** {r['owner']}", "", f"**KPIs:** {r['kpi']}", "", f"**Expected direction:** {r['direction']}", "", f"**How to measure:** {r['measurement']}", "", f"**Monitoring:** {r['monitoring']}", "", f"**Limitation:** {r['caveat']}", ""]
a, b, _ = st.columns([1, 1, 2])
a.download_button("Executive report (HTML)", (ui.ROOT / "reports" / "executive_report.html").read_text(encoding="utf-8"), "cxpulse_executive_report.html", "text/html",
                  icon=":material/download:", help="One page that opens in any browser and prints to PDF.", width="stretch")
b.download_button("Plain text (Markdown)", "\n".join(lines), "cxpulse_recommendations.md", "text/markdown", icon=":material/download:", width="stretch")
