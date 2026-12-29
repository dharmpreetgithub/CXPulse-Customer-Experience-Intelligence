import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import model as cxmodel

ui.header("Delivery risk", "Which orders are likely to arrive late, scored at checkout.", scoped=False)
m = ui.report("model_metrics")
win = next(t for t in m["test"] if t["model"] == m["winner"])
st.info("This model predicts late delivery. It does not predict whether a customer will be dissatisfied.", icon=":material/info:")
ui.kpi_row([
    ("ROC-AUC on unseen months", f"{win['roc_auc']:.3f}", f"95% interval {m['test_auc_ci'][0]:.3f} to {m['test_auc_ci'][1]:.3f}", "Chance that a random late order scores above a random on-time order. 0.5 is guessing."),
    ("Late orders found in top 10%", ui.pct(win["top10_recall"]), f"{win['top10_recall'] / 0.1:.1f}x better than random", "Recall when acting on the riskiest 10% of orders."),
    ("Precision in top 10%", ui.pct(win["top10_precision"]), f"base rate {ui.pct(win['base_rate'])}", "Share of flagged orders that really were late."),
    ("Test orders", f"{win['orders']:,}", f"{win['late_orders']:,} late, May to Aug 2018", "Purchased after every training outcome was known."),
])

s = ui.table("risk_scores")
ev = ui.report("model_evaluation")
attention, quality, robust, recovery = st.tabs(["What needs attention", "Model quality", "Stress tests", "Service recovery"])

with attention:
    with ui.panel("Where the high-risk orders are", help="Test orders, May to Aug 2018. High risk = the riskiest 10% by score. Groups with 100+ orders."):
        o = ui.table("orders")[["order_id", "seller_state"]]
        q = s.merge(o, on="order_id")
        q["lane"] = q.seller_state + " to " + q.customer_state
        dims = {"Lane": "lane", "Customer state": "customer_state", "Category": "category"}
        by = st.segmented_control("Group by", list(dims), default="Lane", key="risk_by") or "Lane"
        g = q.assign(high=q.tier == "High", hit=(q.tier == "High") & (q.is_late == 1)).groupby(dims[by]).agg(orders=("order_id", "size"), high=("high", "sum"), late=("is_late", "sum"), hit=("hit", "sum")).reset_index()
        g = g[(g.orders >= 100) & (g.high > 0)]
        g["share_high"], g["found"], g["late_rate"], g["precision"] = g.high / g.orders, g.hit / g.late.where(g.late > 0), g.late / g.orders, g.hit / g.high
        g = g.sort_values("high", ascending=False).head(12)
        g[dims[by]] = g[dims[by]].map(ui.pretty) if by == "Category" else g[dims[by]]
        st.dataframe(g[[dims[by], "orders", "high", "share_high", "late_rate", "precision", "found"]], hide_index=True, width="stretch", column_config={
            dims[by]: by, "orders": ui.number_column("Orders"), "high": ui.number_column("High-risk orders"), "share_high": ui.percent_column("Share high-risk"), "late_rate": ui.percent_column("Actual late rate"),
            "precision": ui.percent_column("High-risk that were late"), "found": ui.percent_column("Late orders found", "Share of the group's late orders that were flagged high-risk.")})
        top = g.iloc[0]
        st.markdown(f"Start with **{top[dims[by]]}**: {top.high:,} high-risk orders in four months, {ui.pct(top.share_high, 0)} of its volume.")
    with ui.panel("When is acting on the score worth it?", help="No money values are assumed. You set how much preventing one late delivery is worth, in units of what one action costs."):
        a, b = st.columns(2)
        worth = a.slider("Value of preventing one late delivery, compared with the cost of one action", 5, 200, 60, 5, key="risk_worth", format="%dx")
        works = b.slider("Share of late orders the action would save", 5, 100, 30, 5, key="risk_works", format="%d%%")
        c = ui.table("risk_capture")
        n, late = win["orders"], win["late_orders"]
        net = c.capture * late * works / 100 * worth - c["share"] * n
        best = int(net.idxmax())
        fig = go.Figure(go.Scatter(x=c["share"], y=net, mode="lines", line=dict(color=ui.BLUE, width=2), hovertemplate="Act on %{x:.0%}: net %{y:,.0f} action costs<extra></extra>"))
        fig.add_hline(y=0, line=dict(color=ui.INK, width=1, dash="dot"))
        ui.style(fig, 280, x="Share of orders acted on, riskiest first", y="Net benefit, in action costs")
        fig.update_xaxes(tickformat=".0%", range=[0, 0.5])
        near = net[c["share"] <= 0.5]
        pad = (near.max() - near.min()) * 0.08 or 1
        fig.update_yaxes(range=[near.min() - pad, near.max() + pad])
        ui.show(fig, "net")
        need = 1 / (win["top10_precision"] * works / 100)
        verdict = f"Acting on the riskiest **{c['share'][best]:.0%}** gives the best result under these assumptions." if net[best] > 0 else "Under these assumptions **no share of orders is worth acting on**."
        st.markdown(f"{verdict} For the top 10%, preventing a late delivery must be worth at least **{need:.0f} times** the cost of one action.")

with quality:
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

with robust:
    ui.kpi_row([
        ("Monthly ROC-AUC", f"{ev['auc_min']:.2f} to {ev['auc_max']:.2f}", f"median {ev['auc_median']:.2f} over {ev['months']} months", "The model is retrained at the start of each month and scored on that month."),
        ("Late orders found in top 10%", f"{ui.pct(ev['capture_min'], 0)} to {ui.pct(ev['capture_max'], 0)}", f"median {ui.pct(ev['capture_median'], 0)}", "Range over the same months."),
        ("Months ahead of LightGBM", f"{ev['months_beating_lightgbm']} of {ev['months']}", "by ROC-AUC", "The simple model also wins over time, not only in the test window."),
        ("Months ahead of a simple rule", f"{ev['months_beating_state_rule']} of {ev['months']}", "ranking by the state's recent late rate", "What the model adds over a rule that needs no model."),
    ])
    with ui.panel("Does it hold up month after month?", help="ROC-AUC on each month's orders. 0.5 is guessing."):
        t = ui.table("backtest")
        fig = go.Figure()
        for (name, x), color, dash in zip(t.groupby("model"), (ui.AQUA, ui.BLUE, ui.GREY), ("solid", "solid", "dot")):
            fig.add_scatter(x=x.month, y=x.roc_auc, name=name, mode="lines+markers", line=dict(color=color, width=2, dash=dash), marker_size=7, hovertemplate="%{y:.3f}<extra>" + name + "</extra>")
        ui.style(fig, 320, legend=True)
        fig.update_layout(hovermode="x unified")
        fig.update_yaxes(range=[0.4, 0.82])
        ui.show(fig, "backtest")
        st.caption("August 2018 was the weakest month for every method. Late deliveries were rising again and the past gave little warning.")
    c1, c2 = st.columns(2)
    F3 = lambda n, h=None: ui.number_column(n, h, "%.3f")
    with c1, ui.panel("Would re-weighting rare late orders help?", help="Validation months. Balanced weights make each late order count as much as many on-time ones."):
        st.dataframe(ui.table("class_imbalance")[["model", "imbalance_handling", "roc_auc", "pr_auc", "calibration_error"]], hide_index=True, width="stretch", column_config={
            "model": "Model", "imbalance_handling": "Re-weighting", "roc_auc": F3("ROC-AUC"), "pr_auc": F3("PR-AUC"), "calibration_error": F3("Calib. error", "Average gap between predicted and actual late rate across ten risk groups.")})
        st.caption("For the chosen model it makes ranking slightly worse and ruins the probabilities. It helps LightGBM rank, though not past the chosen model's ROC-AUC. So no re-weighting is used, and the 10% policy handles the imbalance instead.")
    with c2, ui.panel("Can the probabilities be corrected?", help="Shifts all predictions so that they match the recent late rate. Averages over months."):
        q = ui.table("calibration")
        q = q.assign(period=q.period.str.split(" ").str[0], method=q.method.str.replace("Re-centred on last", "Re-centre,"))
        st.dataframe(q, hide_index=True, width="stretch", column_config={"method": "Method", "period": st.column_config.TextColumn("Months", help="Choose: Jul 2017 to Apr 2018. Check: May to Aug 2018."), "brier": ui.number_column("Brier", "Lower is better.", "%.4f"), "calibration_error": F3("Calib. error")})
        st.caption(f"Judged on the earlier months, the best choice was: {ev['calibration_choice'].lower()}. A 30-day correction would have helped in the later months, but that was not knowable in advance, so scores are used for ranking only.")

with recovery:
    rm = ui.report("recovery_metrics")
    best = next(x for x in rm["test"] if x["model"] == rm["winner"])
    rule = next(x for x in rm["test"] if x["model"].startswith("Simple"))
    st.markdown("A second question: **which customers should be contacted before they are asked for a review?** Each order is scored once, on delivery day or the day after a missed promise. This model predicts a negative review, not a late delivery.")
    ui.kpi_row([
        ("Negatives found in top 10%", ui.pct(best["top10_recall"]), f"simple rule: {ui.pct(rule['top10_recall'])}", "Share of all negative reviews among the 10% of customers contacted first."),
        ("Precision in top 10%", ui.pct(best["top10_precision"]), f"base rate {ui.pct(best['base_rate'])}", "Share of contacted customers who did leave a negative review."),
        ("ROC-AUC on unseen months", f"{best['roc_auc']:.3f}", f"simple rule: {rule['roc_auc']:.3f}", "May to Aug 2018."),
        ("Negative when overdue", ui.pct(rm["overdue_negative_rate"], 0), f"against {ui.pct(rm['not_overdue_negative_rate'], 0)} when not", "A missed promise is the strongest signal by far."),
    ])
    lo, hi = rm["extra_recall_over_rule_ci"]
    c1, c2 = st.columns([3, 2])
    with c1, ui.panel("Negative reviews found by share of customers contacted"):
        c = ui.table("recovery_capture")
        fig = go.Figure()
        for (name, x), color in zip(c.groupby("method", sort=False), (ui.BLUE, ui.ORANGE)):
            fig.add_scatter(x=x["share"], y=x.capture, name=name, mode="lines", line=dict(color=color, width=2), hovertemplate="Contact %{x:.0%}, find %{y:.0%}<extra>" + name + "</extra>")
        ui.style(fig, 330, x="Share of customers contacted", y="Share of negative reviews found", legend=True)
        fig.update_xaxes(tickformat=".0%")
        fig.update_yaxes(tickformat=".0%")
        ui.show(fig, "recgain")
    with c2, ui.panel("Is the model worth it?"):
        st.markdown(f"**Barely, at 10%.** The rule is: overdue orders first, then orders from several sellers, then orders with several items. The model finds only {100 * (best['top10_recall'] - rule['top10_recall']):.1f} points more negative reviews "
                    f"(95% interval {100 * lo:.1f} to {100 * hi:.1f}).\n\n**Recommendation:** start with the rule. It needs no model, anyone can check it, and it captures almost all of the benefit. Revisit the model only if the team can contact well over 10% of customers.")
        with st.expander("Model comparison"):
            st.dataframe(pd.DataFrame(rm["test"])[["model", "roc_auc", "pr_auc", "top10_precision", "top10_recall"]], hide_index=True, width="stretch", column_config={
                "model": "Model", "roc_auc": F3("ROC-AUC"), "pr_auc": F3("PR-AUC"), "top10_precision": F3("Precision"), "top10_recall": F3("Recall")})
    st.caption("Cancelled orders are left out because the data has no cancellation date. Contact must not be used to discourage honest reviews; the aim is to solve the problem.")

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
