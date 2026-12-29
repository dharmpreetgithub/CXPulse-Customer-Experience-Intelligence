import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import kpis

df, everything = ui.scope()
ui.header("Executive overview", "From customer friction to data-driven business decisions.")
k, base = kpis.compute(df), kpis.compute(everything)


def vs(key, fmt=lambda v: ui.pct(v)):
    return f"All orders: {fmt(base[key])}" if ui.is_filtered() else ""


stars = lambda v: "n/a" if pd.isna(v) else f"{v:.2f}"
ui.kpi_row([
    ("Average review score", stars(k["avg_review_score"]) + " / 5", vs("avg_review_score", stars) or f"{k['reviewed_orders']:,} reviewed orders", ui.definition("avg_review_score")),
    ("Negative review rate", ui.pct(k["negative_review_rate"]), vs("negative_review_rate") or "1 or 2 stars", ui.definition("negative_review_rate")),
    ("On-time delivery", ui.pct(k["on_time_rate"]), vs("on_time_rate") or f"{k['late_orders']:,} orders late", ui.definition("on_time_rate")),
    ("Average delay when late", "n/a" if pd.isna(k["avg_delay_days"]) else f"{k['avg_delay_days']:.1f} days", vs("avg_delay_days", lambda v: f"{v:.1f} days") or "past the promised date", ui.definition("avg_delay_days")),
])
ui.kpi_row([
    ("Cancellation rate", ui.pct(k["cancellation_rate"]), vs("cancellation_rate") or "cancelled or unavailable", ui.definition("cancellation_rate")),
    ("Non-delivery rate", ui.pct(k["non_delivery_rate"]), vs("non_delivery_rate") or "includes stalled orders", ui.definition("non_delivery_rate")),
    ("Repeat purchase rate", ui.pct(k["repeat_purchase_rate"]), vs("repeat_purchase_rate") or f"{k['customers']:,} customers", ui.definition("repeat_purchase_rate")),
    ("Freight share", ui.pct(k["freight_share"]), vs("freight_share") or "of item value", ui.definition("freight_share")),
])

neg, late, und = ui.flag(df.is_negative), ui.flag(df.is_late), ~df.is_delivered.astype(bool)
split = (df.n_sellers.fillna(0) > 1) & ~late & ~und
rest = ~late & ~und & ~split
groups = [("Delivered late", late), ("Never delivered", und), ("Split across sellers, on time", split), ("Everything else", rest)]
summary = pd.DataFrame([dict(group=g, orders=int(m.sum()), order_share=m.mean(), negatives=int((neg & m).sum()),
                             negative_share=(neg & m).sum() / max(neg.sum(), 1), rate=ui.rate(df.is_negative[m])) for g, m in groups])

left, right = st.columns([3, 2])
with left, ui.panel("A small share of orders creates a large share of negative reviews",
                    help="Each order appears in one group only, in the order listed."):
    fig = go.Figure()
    for col, name, color in (("order_share", "Share of orders", ui.GREY), ("negative_share", "Share of negative reviews", ui.ORANGE)):
        fig.add_bar(x=summary[col], y=summary.group, orientation="h", name=name, marker_color=color,
                    text=[ui.pct(v) for v in summary[col]], textposition="outside", cliponaxis=False,
                    customdata=summary[["orders", "negatives"]],
                    hovertemplate="%{y}<br>%{customdata[0]:,} orders, %{customdata[1]:,} negative reviews<extra></extra>")
    ui.style(fig, 330, legend=True)
    fig.update_layout(bargap=0.3, bargroupgap=0.08, legend_traceorder="normal")
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=ui.INK)
    fig.update_xaxes(tickformat=".0%", tickangle=0, nticks=5, range=[0, max(summary.order_share.max(), summary.negative_share.max()) * 1.2])
    ui.show(fig, "contrib")
    two = summary.iloc[:2]
    st.markdown(f"Late and undelivered orders are **{ui.pct(two.order_share.sum())}** of orders and **{ui.pct(two.negative_share.sum())}** of negative reviews.")

with right, ui.panel("Negative rate by outcome"):
    s = summary.dropna(subset="rate")
    ui.show(ui.hbar(s.group, s.rate, [f"{g}: {ui.pct(r)} negative<br>{n:,} orders" for g, r, n in zip(s.group, s.rate, s.orders)], height=330), "outcome")

m = df[(df.purchased_at >= "2017-01-01") & (df.purchased_at < "2018-09-01")]
monthly = m.groupby("purchase_month").agg(orders=("order_id", "size"), late=("is_late", ui.rate), negative=("is_negative", ui.rate)).reset_index()
with ui.panel("Late deliveries and negative reviews move together", help="By purchase month, full months only (Jan 2017 to Aug 2018)."):
    if len(monthly) > 1:
        fig = go.Figure()
        for col, name, color in (("negative", "Negative review rate", ui.ORANGE), ("late", "Late delivery rate", ui.BLUE)):
            fig.add_scatter(x=monthly.purchase_month, y=monthly[col], name=name, mode="lines+markers",
                            line=dict(color=color, width=2), marker=dict(size=7), customdata=monthly.orders,
                            hovertemplate="%{y:.1%} of %{customdata:,} orders<extra>" + name + "</extra>")
        ui.style(fig, 320, legend=True)
        fig.update_layout(hovermode="x unified")
        fig.update_yaxes(tickformat=".0%", rangemode="tozero")
        ui.show(fig, "trend")
        worst = monthly.loc[monthly.late.idxmax()] if monthly.late.notna().any() else None
        if worst is not None:
            st.markdown(f"Worst month: **{pd.Timestamp(worst.purchase_month):%B %Y}**, {ui.pct(worst.late)} late and {ui.pct(worst.negative)} negative.")
    else:
        st.info("Choose a range longer than one month to see a trend.")

kpi_table = pd.DataFrame([dict(kpi=n, value=k[key], all_orders=base[key], definition=d) for key, (n, d) in kpis.KPI_DEFINITIONS.items()])
with st.expander("KPI definitions and values"):
    st.dataframe(kpi_table, hide_index=True, width="stretch")
ui.download(kpi_table, "Download KPI report", "cxpulse_kpis.csv")
