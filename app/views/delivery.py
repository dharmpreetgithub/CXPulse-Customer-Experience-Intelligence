import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import kpis

df, _ = ui.scope()
ui.header("Delivery and operations", "Where delays happen, how long they last, and who is involved.")
d = df[df.is_delivered.astype(bool)]
if d.empty:
    st.info("No delivered orders in this selection.")
    st.stop()
k = kpis.compute(df)
ui.kpi_row([
    ("Delivered orders", f"{k['delivered_orders']:,}", f"{k['late_orders']:,} late", "Orders with a recorded delivery date."),
    ("Late delivery rate", ui.pct(k["late_rate"]), "after the promised day", ui.definition("late_rate")),
    ("Average delivery time", f"{k['avg_delivery_days']:.1f} days", f"{d.promised_days.mean():.1f} days promised on average", ui.definition("avg_delivery_days")),
    ("Seller late handoff", ui.pct(ui.rate(d.is_late_handoff)), "missed the shipping limit", "Seller gave the parcel to the carrier after the agreed shipping limit / delivered orders."),
])

c1, c2 = st.columns([3, 2])
with c1, ui.panel("Arrival compared with the promised date", help="Values beyond 30 days are grouped at the edges."):
    v = d.days_vs_promise.clip(-30, 30).astype(int)
    n = v.value_counts().sort_index()
    fig = go.Figure()
    for name, part, color in (("On time", n[n.index <= 0], ui.BLUE), ("Late", n[n.index > 0], ui.ORANGE)):
        fig.add_bar(x=part.index, y=part.values, name=name, marker_color=color, hovertemplate="%{x} days: %{y:,} orders<extra>" + name + "</extra>")
    ui.style(fig, 320, x="Days after promised date (negative = early)", y="Orders", legend=True)
    fig.update_layout(bargap=0.12)
    ui.show(fig, "delay")
    st.markdown(f"The typical order arrives **{-d.days_vs_promise.median():.0f} days before** its promised date, so promises carry a large buffer, yet {k['late_orders']:,} orders still miss them.")
with c2, ui.panel("Who loses the time on late orders", help="Orders where the seller met the shipping limit but delivery was still late point to transit or an unrealistic promise."):
    late = d[ui.flag(d.is_late)]
    if len(late):
        miss = ui.flag(late.is_late_handoff)
        ui.show(ui.hbar(["Seller shipped on time", "Seller missed limit"], [(~miss).mean(), miss.mean()],
                        [f"{(~miss).sum():,} late orders", f"{miss.sum():,} late orders"], height=180), "who")
        s = ui.table("late_stages")
        st.dataframe(s[["outcome", "median_seller_days", "median_transit_days"]], hide_index=True, width="stretch", column_config={
            "outcome": st.column_config.TextColumn("Outcome", width=190), "median_seller_days": st.column_config.NumberColumn("Seller", format="%.1f"),
            "median_transit_days": st.column_config.NumberColumn("Transit", format="%.1f")})
        st.caption("Median days at each stage. Full dataset.")
    else:
        st.info("No late orders in this selection.")

g = d.groupby("customer_state").agg(orders=("order_id", "size"), late_orders=("is_late", lambda s: int(ui.flag(s).sum())), late_rate=("is_late", ui.rate),
                                    delivery_days=("delivery_days", "mean"), freight=("freight_value", "mean"), negative_rate=("is_negative", ui.rate)).reset_index()
g["low"], g["high"] = kpis.wilson(g.late_orders, g.orders)
with ui.panel("Regional performance"):
    a, b = st.columns(2)
    order = a.segmented_control("Rank states by", ["Late orders", "Late rate"], default="Late orders") or "Late orders"
    small = b.slider("Minimum delivered orders", 0, 1000, 100, 50)
    r = g[g.orders >= small].sort_values("late_orders" if order == "Late orders" else "late_rate", ascending=False).head(15)
    if r.empty:
        st.info("No state has that many orders in this selection.")
    else:
        overall = ui.rate(d.is_late)
        fig = ui.hbar(r.customer_state, r.late_orders if order == "Late orders" else r.late_rate,
                      [f"{x.customer_state}: {x.late_orders:,} late of {x.orders:,}<br>{ui.pct(x.late_rate)} late (95% interval {ui.pct(x.low)} to {ui.pct(x.high)})<br>{x.delivery_days:.1f} days average" for x in r.itertuples()],
                      fmt=(lambda v: f"{v:,.0f}") if order == "Late orders" else ui.pct, percent=order == "Late rate",
                      highlight=set(r.customer_state[r.low > overall]))
        ui.show(fig, "states")
        st.caption(f"Orange: late rate reliably above the {ui.pct(overall)} average of this selection.")
    ui.download(g, "Download state table", "cxpulse_states.csv")

with ui.panel("Slowest lanes", help="Seller state to customer state, 200+ delivered orders. Excess = late orders above what the national rate implies. Full dataset."):
    l = ui.table("lanes").head(10)
    st.dataframe(l.assign(lane=l.seller_state + " to " + l.customer_state)[["lane", "delivered_orders", "late_orders", "late_rate", "excess_late_orders", "median_distance_km", "negative_review_rate"]],
                 hide_index=True, width="stretch", column_config={
        "lane": "Lane", "delivered_orders": st.column_config.NumberColumn("Delivered", format="localized"),
        "late_orders": st.column_config.NumberColumn("Late", format="localized"), "late_rate": st.column_config.NumberColumn("Late rate", format="percent"),
        "excess_late_orders": st.column_config.NumberColumn("Excess late", format="%.0f"), "median_distance_km": st.column_config.NumberColumn("Median km", format="%.0f"),
        "negative_review_rate": st.column_config.NumberColumn("Negative reviews", format="percent")})

with ui.panel("Seller performance", help="Tiers need 30+ orders and a 95% interval entirely above or below the network average. Full dataset."):
    s = ui.table("sellers")
    t = s.groupby("tier").agg(sellers=("seller_id", "size"), orders=("orders", "sum"), neg=("negative_reviews", "sum"), rev=("reviewed_orders", "sum"),
                              lh=("late_handoffs", "sum"), h=("handoffs", "sum")).reindex(["Star", "Core", "Dispatch risk", "Watchlist", "Low volume"]).reset_index()
    t["negative_rate"], t["late_handoff_rate"] = t.neg / t.rev, t.lh / t.h
    from cxpulse.segments import SELLER_ACTIONS
    t["action"] = t.tier.map(SELLER_ACTIONS)
    P = lambda n: st.column_config.NumberColumn(n, format="percent")
    st.dataframe(t[["tier", "sellers", "orders", "negative_rate", "late_handoff_rate", "action"]], hide_index=True, width="stretch", column_config={
        "tier": "Tier", "sellers": "Sellers", "orders": st.column_config.NumberColumn("Orders", format="localized"), "negative_rate": P("Negative reviews"),
        "late_handoff_rate": P("Late handoffs"), "action": st.column_config.TextColumn("What to do")})
    pick = st.selectbox("Show sellers in tier", ["Watchlist", "Dispatch risk", "Star", "Core"])
    show = s[s.tier == pick].sort_values("orders", ascending=False)[["seller_id", "seller_state", "orders", "item_value", "avg_review_score", "negative_review_rate", "late_handoff_rate", "late_rate"]]
    st.dataframe(show, hide_index=True, width="stretch", height=280, column_config={
        "seller_id": "Seller", "seller_state": "State", "orders": "Orders", "item_value": st.column_config.NumberColumn("Item value (R$)", format="localized"),
        "avg_review_score": st.column_config.NumberColumn("Score", format="%.2f"), "negative_review_rate": P("Negative reviews"), "late_handoff_rate": P("Late handoffs"), "late_rate": P("Late deliveries")})
    ui.download(s, "Download seller scorecard", "cxpulse_sellers.csv")
