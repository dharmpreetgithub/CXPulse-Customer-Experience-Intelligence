import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import model as cxmodel

ui.header("Predictive risk", "Which orders are likely to arrive late, scored at checkout.", scoped=False)
m = ui.report("model_metrics")
win = next(t for t in m["test"] if t["model"] == m["winner"])
st.info("This model predicts late delivery. It does not predict whether a customer will be dissatisfied.", icon=":material/info:")
ui.kpi_row([
    ("ROC-AUC on unseen months", f"{win['roc_auc']:.3f}", f"95% interval {m['test_auc_ci'][0]:.3f} to {m['test_auc_ci'][1]:.3f}", "Chance that a random late order scores above a random on-time order. 0.5 is guessing."),
    ("Late orders found in top 10%", ui.pct(win["top10_recall"]), f"{win['top10_recall'] / 0.1:.1f}x better than random", "Recall when acting on the riskiest 10% of orders."),
    ("Precision in top 10%", ui.pct(win["top10_precision"]), f"base rate {ui.pct(win['base_rate'])}", "Share of flagged orders that really were late."),
    ("Test orders", f"{win['orders']:,}", f"{win['late_orders']:,} late, May to Aug 2018", "Purchased after every training outcome was known."),
])

with ui.panel("Model comparison", help="The winner was chosen on validation ROC-AUC, before the test months were scored."):
    pick = st.segmented_control("Data", ["Test (May-Aug 2018)", "Validation (Mar-Apr 2018)"], default="Test (May-Aug 2018)") or "Test"
    t = pd.DataFrame(m["test"] if pick.startswith("Test") else m["validation"])
    N = lambda n, h=None: st.column_config.NumberColumn(n, format="%.3f", help=h)
    st.dataframe(t[["model", "roc_auc", "pr_auc", "top10_precision", "top10_recall", "top10_f1", "threshold_precision", "threshold_recall", "threshold_f1", "threshold_flagged"]],
                 hide_index=True, width="stretch", column_config={
        "model": "Model", "roc_auc": N("ROC-AUC"), "pr_auc": N("PR-AUC"), "top10_precision": N("Prec. top 10%"), "top10_recall": N("Recall, top 10%"), "top10_f1": N("F1, top 10%"),
        "threshold_precision": N("Prec. cut-off", "Fixed probability cut-off that maximised F1 on validation."), "threshold_recall": N("Recall, cut-off"),
        "threshold_f1": N("F1, cut-off"), "threshold_flagged": st.column_config.NumberColumn("Flagged", format="percent")})
    st.markdown(f"**{m['winner']}** wins, and the tree models fall back on later months, most likely because delivery conditions changed and they had fitted the older pattern more closely. "
                f"The fixed cut-off also does not carry over. It flags {ui.pct(win['threshold_flagged'], 0)} of test orders, so the recommended policy is to act on the top 10% by rank.")

c1, c2 = st.columns(2)
with c1, ui.panel("Late orders found by share of orders checked"):
    c = ui.table("risk_capture")
    fig = go.Figure()
    fig.add_scatter(x=c["share"], y=c.capture, name="Model", mode="lines", line=dict(color=ui.BLUE, width=2), hovertemplate="Check %{x:.0%}, find %{y:.0%}<extra>Model</extra>")
    fig.add_scatter(x=[0, 1], y=[0, 1], name="Random", mode="lines", line=dict(color=ui.GREY, width=2, dash="dot"), hoverinfo="skip")
    ui.style(fig, 330, x="Share of orders checked, riskiest first", y="Share of late orders found", legend=True)
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    ui.show(fig, "gain")
with c2, ui.panel("ROC curve"):
    r = ui.table("risk_roc")
    fig = go.Figure()
    fig.add_scatter(x=r.fpr, y=r.tpr, name=m["winner"], mode="lines", line=dict(color=ui.BLUE, width=2), hovertemplate="False alarms %{x:.0%}, found %{y:.0%}<extra></extra>")
    fig.add_scatter(x=[0, 1], y=[0, 1], name="Random", mode="lines", line=dict(color=ui.GREY, width=2, dash="dot"), hoverinfo="skip")
    ui.style(fig, 330, x="False positive rate", y="True positive rate", legend=True)
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    ui.show(fig, "roc")

c1, c2 = st.columns(2)
with c1, ui.panel("What the model relies on", help="Drop in test ROC-AUC when one feature is shuffled. Related features share credit, so small values do not mean irrelevant."):
    i = ui.table("risk_importance").head(8)
    ui.show(ui.hbar(i.label, i.auc_drop.clip(lower=0), [f"{a}: {b:.4f} (sd {s:.4f})" for a, b, s in zip(i.label, i.auc_drop, i.auc_drop_sd)], fmt=lambda v: f"{v:.3f}", percent=False, height=330), "imp")
    st.caption("The promised window dominates. A short promise raises risk, which makes the promise itself a lever.")
with c2, ui.panel("Actual late rate by predicted risk", help="Test orders split into ten equal groups by predicted risk."):
    d = ui.table("risk_deciles")
    fig = go.Figure()
    fig.add_bar(x=d.decile, y=d.actual, name="Actual late rate", marker_color=ui.BLUE, customdata=d[["late", "orders"]], hovertemplate="%{y:.1%} late (%{customdata[0]:,} of %{customdata[1]:,})<extra>Actual</extra>")
    fig.add_scatter(x=d.decile, y=d.predicted, name="Predicted", mode="lines+markers", line=dict(color=ui.ORANGE, width=2), marker_size=8, hovertemplate="%{y:.1%}<extra>Predicted</extra>")
    ui.style(fig, 330, x="Risk group (10 = riskiest)", legend=True)
    fig.update_yaxes(tickformat=".0%")
    fig.update_xaxes(dtick=1)
    ui.show(fig, "decile")
    st.caption(f"The ranking works but the probabilities run high: {ui.pct(m['mean_predicted_test'])} predicted against {ui.pct(m['actual_late_test'])} actual. Use the order of scores, not their level.")

s = ui.table("risk_scores")
with ui.panel("Explain one order", help="Exact contributions from the logistic regression, compared with an average training order."):
    a, b = st.columns(2)
    tier = a.segmented_control("Risk tier", ["High", "Medium", "Low"], default="High", help="High = riskiest 10%, Medium = next 20%.") or "High"
    pool = s[s.tier == tier].sort_values("order_id").head(200).reset_index(drop=True)
    n = b.selectbox("Order", pool.index, format_func=lambda i: f"{pool.order_id[i][:10]}  {pool.customer_state[i]}  {ui.pretty(pool.category[i])}")
    row = pool.loc[n]

    @st.cache_resource
    def load_model():
        return joblib.load(ui.ROOT / "models" / "late_delivery_model.joblib")

    try:
        x = cxmodel.explain(load_model(), row).head(8)
        fig = go.Figure(go.Bar(x=x.contribution, y=x.label, orientation="h", marker_color=[ui.ORANGE if v > 0 else ui.BLUE for v in x.contribution], text=[f"{v:+.2f}" for v in x.contribution],
                               textposition="outside", cliponaxis=False, textfont_color=ui.INK, customdata=x.value, hovertemplate="%{y} = %{customdata:.3g}<extra></extra>"))
        ui.style(fig, 330, x="Effect on risk (log-odds). Orange raises, blue lowers.")
        lim = x.contribution.abs().max() * 1.25
        fig.update_xaxes(range=[-lim, lim])
        fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=ui.INK)
        st.markdown(f"Riskier than **{ui.pct(row.risk_pct, 1)}** of test orders. Promised in {row.promised_days:.0f} days. Actual outcome: **{'late' if row.is_late else 'on time'}**.")
        ui.show(fig, "explain")
    except Exception as err:    # a model file saved by another scikit-learn version may not load
        st.warning(f"The saved model could not be loaded here ({type(err).__name__}). Run `python run_pipeline.py` to rebuild it with your installed version.")

with st.expander("Limitations"):
    st.markdown("""
- Trained on delivered orders only. Orders that never arrived are outside its scope.
- Late rates swing from about 1% to 19% a month, so performance and calibration drift. It would need regular retraining.
- No carrier, weather, holiday or stock data, which probably explains much of what it misses.
- Most flagged orders arrive on time. It suits low-cost actions only.
- Unusually heavy or expensive-to-ship orders can score very high, because freight and weight enter the model untransformed. A log transform was tested and scored slightly lower on validation.
- Coefficients describe patterns, not causes. Some related features have offsetting signs.
""")
ui.download(s[["order_id", "purchased_at", "customer_state", "category", "risk", "tier", "is_late"]], "Download risk scores", "cxpulse_risk_scores.csv")
