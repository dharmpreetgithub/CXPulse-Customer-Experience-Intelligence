import streamlit as st

import ui

ui.header("Recommendations", "What to do, in priority order, with the evidence behind each action.", scoped=False)
recs = ui.report("recommendations")
levels = st.pills("Priority", ["P1", "P2", "P3", "Pilot"], selection_mode="multi", default=["P1", "P2", "P3", "Pilot"],
                  help="P1: start now. P2: this quarter. P3: plan. Pilot: test before scaling.")
chosen = [r for r in recs if r["priority"] in levels]
if not chosen:
    st.info("Select at least one priority.")
for i, r in enumerate(chosen, 1):
    with st.container(border=True, key=f"panel_rec_{i}"):
        st.subheader(f"{i}. {r['title']}", anchor=False)
        st.markdown(f'<div class="rec-meta">{r["priority"]} &nbsp;|&nbsp; Owner: {r["owner"]}</div>', unsafe_allow_html=True)
        st.markdown(r["problem"])
        a, b = st.columns(2)
        a.markdown("**Evidence**\n" + "\n".join(f"- {e}" for e in r["evidence"]))
        a.markdown(f"**Why it matters**  \n{r['significance']}")
        b.markdown(f"**Action**  \n{r['action']}")
        b.markdown(f"**Affected**  \n{r['segment']}")
        b.markdown(f"**KPIs to monitor**  \n{r['kpi']}")
        b.caption(f"Caveat: {r['caveat']}")

k = ui.report("kpis")
lines = ["# CXPulse recommendations", "", f"Based on {k['orders']:,} Olist orders. Negative review rate {ui.pct(k['negative_review_rate'])}, late rate {ui.pct(k['late_rate'])}.", ""]
for i, r in enumerate(recs, 1):
    lines += [f"## {i}. {r['title']} ({r['priority']})", "", r["problem"], "", *[f"- {e}" for e in r["evidence"]], "", f"**Affected:** {r['segment']}", "",
              f"**Why it matters:** {r['significance']}", "", f"**Action:** {r['action']}", "", f"**Owner:** {r['owner']}", "", f"**KPIs:** {r['kpi']}", "", f"**Caveat:** {r['caveat']}", ""]
st.download_button("Download full report", "\n".join(lines), "cxpulse_recommendations.md", "text/markdown", icon=":material/download:")
