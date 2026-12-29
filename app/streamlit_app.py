"""CXPulse dashboard. Start with: streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

import ui  # noqa: E402

st.set_page_config(page_title="CXPulse", page_icon=":material/monitoring:", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)

if not (ui.ROOT / "data" / "processed" / "orders.parquet").exists():
    st.error("Processed data not found. Run `python run_pipeline.py` first, then reload this page.")
    st.stop()

st.logo(str(Path(__file__).parent / "logo.svg"), size="large")

page = st.navigation([
    st.Page("views/overview.py", title="Executive overview", icon=":material/dashboard:", default=True),
    st.Page("views/experience.py", title="Customer experience", icon=":material/reviews:"),
    st.Page("views/delivery.py", title="Delivery and operations", icon=":material/local_shipping:"),
    st.Page("views/root_cause.py", title="Root cause analysis", icon=":material/troubleshoot:"),
    st.Page("views/risk.py", title="Predictive risk", icon=":material/online_prediction:"),
    st.Page("views/simulator.py", title="Decision simulator", icon=":material/tune:"),
    st.Page("views/recommendations.py", title="Recommendations", icon=":material/task_alt:"),
])
st.session_state["scope"] = ui.sidebar_filters(ui.table("orders"))
with st.sidebar:
    st.caption("CXPulse. Olist public dataset, Sep 2016 to Oct 2018. Review scores are a satisfaction proxy, not CSAT or NPS.")
page.run()
