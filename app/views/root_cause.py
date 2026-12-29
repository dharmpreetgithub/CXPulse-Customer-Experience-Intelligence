import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui

df, _ = ui.scope()
ui.header("Root cause analysis", "What is linked to negative reviews, how strongly, and what to fix first.")
st.info("Everything here is an association in historical data. Adjusted figures remove the influence of the other listed factors, but only an experiment can prove cause.", icon=":material/info:")

with ui.panel("Problem priority ranking", help="Score = 40% excess negative reviews + 25% severity + 20% frequency + 15% order value touched, each scaled to the largest in its list. Full dataset."):
    p = ui.table("problems")
    kind = st.segmented_control("Show", ["What goes wrong", "Where it concentrates"], default="What goes wrong") or "What goes wrong"
    q = p[p.kind == ("Problem" if kind.startswith("What") else "Hotspot")]
    P = lambda n, h=None: st.column_config.NumberColumn(n, format="percent", help=h)
    st.dataframe(q[["rank", "problem", "priority_score", "affected_orders", "negative_rate", "comparison_rate", "excess_negatives", "value", "first_place_share", "owner"]],
                 hide_index=True, width="stretch", column_config={
        "rank": "#", "problem": "Problem", "owner": "Owner", "affected_orders": st.column_config.NumberColumn("Orders affected", format="localized"),
        "negative_rate": P("Negative rate"), "comparison_rate": P("Without it", "Negative rate among comparable orders without this problem."),
        "excess_negatives": st.column_config.NumberColumn("Excess negatives", format="localized", step=1, help="Reviewed orders affected x gap in negative rate."),
        "value": st.column_config.NumberColumn("Order value (R$)", format="compact", help="Item value of affected orders. Exposure, not loss."),
        "priority_score": st.column_config.ProgressColumn("Priority", min_value=0, max_value=100, format="%.0f"),
        "first_place_share": P("Ranks first", "How often this ranks first across 2,000 random choices of weights.")})
    st.caption("One order can have several problems, so rows must not be added together. Hotspot groups were chosen for poor results, so their gaps are flattering; the persistence check below is the fair test.")
    ui.download(p, "Download problem ranking", "cxpulse_problem_ranking.csv")

c1, c2 = st.columns(2)
with c1, ui.panel("Negative rate climbs steeply after day 2"):
    b = ui.table("delay_vs_review")
    late = {"1-2 late", "3-6 late", "7-14 late", "15+ late"}
    fig = go.Figure(go.Bar(x=b.delay_bucket.str.replace(" ", "<br>", n=1), y=b.negative_review_rate, marker_color=[ui.ORANGE if x in late else ui.BLUE for x in b.delay_bucket],
                           text=[ui.pct(v, 0) for v in b.negative_review_rate], textposition="outside", cliponaxis=False, textfont_color=ui.INK,
                           customdata=b[["orders", "pct_reviewed_before_delivery"]],
                           hovertemplate="%{x}: %{y:.1%} negative<br>%{customdata[0]:,} orders<br>%{customdata[1]:.0%} reviewed before arrival<extra></extra>"))
    ui.style(fig, 340, x="Days compared with promised date")
    fig.update_xaxes(tickangle=0, tickfont_size=11)
    fig.update_yaxes(tickformat=".0%", range=[0, 0.92])
    ui.show(fig, "dose")
    st.caption("From day 3, most review requests go out before the parcel arrives, so customers are rating the wait. Full dataset.")
with c2, ui.panel("Effect size after adjustment", help="Logistic regression with all factors together plus category, region and month. Gap = change in the predicted negative rate when that one factor is switched off."):
    e = ui.table("effects").dropna(subset="adjusted_gap").sort_values("adjusted_gap", ascending=False)
    fig = go.Figure()
    for col, name, color in (("raw_gap", "Raw gap", ui.GREY), ("adjusted_gap", "Adjusted gap", ui.BLUE)):
        fig.add_bar(y=e.label, x=100 * e[col], orientation="h", name=name, marker_color=color, text=[f"{100 * v:.0f}" for v in e[col]], textposition="outside",
                    cliponaxis=False, textfont_color=ui.INK, customdata=e[["odds_ratio", "ci_low", "ci_high", "orders"]],
                    hovertemplate="%{y}<br>%{x:.1f} points<br>Odds ratio %{customdata[0]:.2f} (95% CI %{customdata[1]:.2f} to %{customdata[2]:.2f})<br>%{customdata[3]:,} orders<extra>" + name + "</extra>")
    ui.style(fig, 340, x="Percentage points of negative rate", legend=True)
    fig.update_layout(bargap=0.25, bargroupgap=0.05)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=ui.INK)
    ui.show(fig, "adj")
    st.caption("Seller late handoff looks large in raw data, but most of its gap runs through late delivery. Full dataset.")

d = df[df.is_delivered.astype(bool)]
with ui.panel("Correlation with a negative review", help="Spearman rank correlation, delivered orders in the current selection. Ranges from -1 to 1."):
    cols = {"days_vs_promise": "Days past promise", "delivery_days": "Delivery time", "n_sellers": "Sellers in order", "n_items": "Items in order",
            "item_value": "Order value", "freight_value": "Freight (R$)", "freight_ratio": "Freight / item value", "distance_km": "Distance"}
    x = d[d.is_negative.notna()]
    y = x.is_negative.astype(float)
    corr = pd.Series({n: x[c].astype(float).corr(y, method="spearman") if x[c].nunique() > 1 and y.nunique() > 1 else np.nan for c, n in cols.items()}).dropna().sort_values(key=abs, ascending=False)
    if corr.empty:
        st.info("Not enough variation in this selection to measure correlation.")
    else:
        fig = go.Figure(go.Bar(x=corr.values, y=corr.index, orientation="h", marker_color=[ui.ORANGE if v > 0 else ui.BLUE for v in corr], text=[f"{v:+.2f}" for v in corr],
                               textposition="outside", cliponaxis=False, textfont_color=ui.INK, hovertemplate="%{y}: %{x:+.3f}<extra></extra>"))
        ui.style(fig, 300)
        lim = max(0.12, corr.abs().max() * 1.25)
        fig.update_xaxes(range=[-lim if corr.min() < -0.01 else -0.02, lim])
        fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=ui.INK)
        ui.show(fig, "corr")
        st.caption("All are weak, partly because the negative rate jumps at the promised date instead of rising steadily. Freight burden is close to zero: it is not a meaningful driver here.")

with ui.panel("Category by region", help="Delivered orders in the current selection. Cells with under 50 orders are blank."):
    measure = st.segmented_control("Measure", ["Late rate", "Negative rate"], default="Negative rate") or "Negative rate"
    col = "is_late" if measure == "Late rate" else "is_negative"
    from cxpulse.rca import REGION
    x = d.assign(region=d.customer_state.map(REGION))
    top = x.category.value_counts().index[:12]
    x = x[x.category.isin(top)]
    if x.empty:
        st.info("No categories to compare in this selection.")
    else:
        g = x.groupby(["category", "region"]).agg(rate=(col, ui.rate), n=("order_id", "size")).reset_index()
        g.loc[g.n < 50, "rate"] = np.nan
        z = g.pivot(index="category", columns="region", values="rate").reindex(index=top)
        n = g.pivot(index="category", columns="region", values="n").reindex(index=top)
        fig = go.Figure(go.Heatmap(z=z.values, x=z.columns, y=[ui.pretty(c) for c in z.index], colorscale=ui.BLUES, xgap=2, ygap=2, customdata=n.values,
                                   texttemplate="%{z:.0%}", hovertemplate="%{y}, %{x}<br>%{z:.1%} of %{customdata:,} orders<extra></extra>", colorbar=dict(tickformat=".0%", thickness=10)))
        ui.style(fig, 430)
        fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=ui.INK)
        fig.update_xaxes(showgrid=False, side="top", tickfont_color=ui.INK)
        ui.show(fig, "heat")

c1, c2 = st.columns(2)
with c1, ui.panel("Do weak groups stay weak?", help="Groups were flagged using orders before Feb 2018 only, then measured on later orders."):
    q = ui.table("persistence")
    st.dataframe(q, hide_index=True, width="stretch", column_config={"group": "Flagged before Feb 2018", "flagged_reviews": st.column_config.NumberColumn("Later reviews", format="localized"),
                 "flagged_rate": P("Negative rate"), "other_rate": P("Others")})
    st.caption("Yes. The gap holds on orders that played no part in the flagging.")
with c2, ui.panel("Freight and order value", help="Equal-sized fifths of delivered orders, lowest to highest."):
    b = ui.table("bands")
    fig = go.Figure()
    for (name, g), color in zip(b.groupby("measure"), (ui.BLUE, ui.ORANGE)):
        fig.add_scatter(x=g.quintile, y=g.negative_review_rate, name=name, mode="lines+markers", line=dict(color=color, width=2), marker_size=8,
                        customdata=g[["band_min", "band_max"]], hovertemplate="%{y:.1%} negative<br>Range %{customdata[0]:.2f} to %{customdata[1]:.2f}<extra>" + name + "</extra>")
    ui.style(fig, 240, x="Fifth (1 = lowest)", legend=True)
    fig.update_yaxes(tickformat=".0%", range=[0, 0.2])
    fig.update_xaxes(dtick=1)
    ui.show(fig, "bands")
