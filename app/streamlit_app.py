"""CXPulse dashboard. Start with: streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

import refresh  # noqa: E402

refresh.drop_stale()     # must run before the project modules are imported
import ui  # noqa: E402

st.set_page_config(page_title="CXPulse", page_icon=":material/monitoring:", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)

if not (ui.ROOT / "data" / "processed" / "orders.parquet").exists():
    st.error("Processed data not found. Run `python run_pipeline.py` first, then reload this page.")
    st.stop()

st.logo(str(Path(__file__).parent / "logo.svg"), size="large")

P = lambda file, title, icon, **kw: st.Page(f"views/{file}.py", title=title, icon=f":material/{icon}:", **kw)
page = st.navigation({
    "Monitor": [
        P("overview", "Executive intelligence", "dashboard", default=True),
        P("journey", "Customer journey", "route"),
        P("experience", "Customer experience", "reviews"),
        P("delivery", "Delivery and operations", "local_shipping"),
    ],
    "Diagnose": [
        P("root_cause", "Root cause analysis", "troubleshoot"),
        P("investigate", "Investigation", "manage_search"),
        P("customers", "Customer intelligence", "groups"),
    ],
    "Predict and decide": [
        P("risk", "Delivery risk", "online_prediction"),
        P("simulator", "Decision simulator", "tune"),
        P("experiments", "Experiment design", "science"),
    ],
    "Act": [P("recommendations", "Action centre", "task_alt")],
})
st.session_state["scope"] = ui.sidebar_filters(ui.table("orders"))
with st.sidebar:
    st.caption("CXPulse. Olist public dataset, Sep 2016 to Oct 2018. Review scores are a satisfaction proxy, not CSAT or NPS.")
page.run()
