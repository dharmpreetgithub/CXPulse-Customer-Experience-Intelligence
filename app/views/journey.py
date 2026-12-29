import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import journey

df = ui.scoped_prepared()
ui.header("Customer journey", "Where friction starts, how it builds up, and how it shows in reviews.")

done = df.is_delivered.astype(bool)
med = lambda s: s.dropna().median()
fmt = lambda v, unit: "n/a" if pd.isna(v) else f"{v:.1f} {unit}"
p90 = lambda s: s.dropna().quantile(0.9)
ui.kpi_row([
    ("Payment", fmt(med(df.approval_hours), "hours"), f"slowest tenth over {fmt(p90(df.approval_hours), 'hours')}", "Median time from purchase to payment approval."),
    ("Seller processing", fmt(med(df.handling_days), "days"), f"slowest tenth over {fmt(p90(df.handling_days), 'days')}", "Median time from payment approval to handing the parcel to the carrier."),
    ("Shipping", fmt(med(df.transit_days), "days"), f"slowest tenth over {fmt(p90(df.transit_days), 'days')}", "Median time from carrier handoff to delivery."),
    ("Repeat orders", ui.pct((df.customer_order_no > 1).mean()), "of all orders", "Orders that are not the customer's first."),
])

flag = ui.flag
steps = [("Order placed", pd.Series(True, df.index)), ("Payment approved", df.approval_hours.notna()), ("Handed to carrier", df.is_late_handoff.notna() | done),
         ("Delivered", done), ("Delivered on time", done & ~flag(df.is_late))]
rows, last = [], None
for name, m in steps:
    stopped = last & ~m if last is not None else None
    rows.append(dict(step=name, orders=int(m.sum()), lost=int(stopped.sum()) if last is not None else 0, bad=ui.rate(df.is_negative[stopped]) if last is not None else None))
    last = m
f = pd.DataFrame(rows)
c1, c2 = st.columns([3, 2])
with c1, ui.panel("How far orders get", help="Orders reaching each step. The last step is a quality bar, not a stage."):
    fig = ui.hbar(f.step, f.orders, [f"{r.step}: {r.orders:,} orders" for r in f.itertuples()], fmt=lambda v: f"{v:,.0f} ({v / len(df):.1%})", percent=False, height=300)
    fig.update_xaxes(range=[0, len(df) * 1.32])
    ui.show(fig, "funnel")
with c2, ui.panel("What customers say when an order stops there"):
    g = f[(f.lost > 0) & f.bad.notna()]
    if g.empty:
        st.info("Every order in this selection reached the end.")
    else:
        names = {"Payment approved": "Payment never approved", "Handed to carrier": "Never reached the carrier", "Delivered": "Shipped, never delivered", "Delivered on time": "Delivered late"}
        ui.show(ui.hbar(g.step.map(names), g.bad, [f"{ui.pct(r.bad)} negative, {r.lost:,} orders" for r in g.itertuples()], color=ui.ORANGE, height=300), "stopped")

t = journey.friction_table(df)
with ui.panel("Friction at each stage", help="Delivered orders with the friction compared with delivered orders without it. Associations only."):
    if t.empty:
        st.info("No friction recorded in this selection.")
    else:
        t = t.sort_values("gap", ascending=False)
        st.dataframe(t[["stage", "friction", "orders", "share", "negative_rate", "without", "gap", "became_late", "negative_rate_when_on_time"]].assign(gap=100 * t.gap), hide_index=True, width="stretch", column_config={
            "stage": "Stage", "friction": st.column_config.TextColumn("Friction", width=215), "orders": ui.number_column("Orders"), "share": ui.percent_column("Share"), "negative_rate": ui.percent_column("With it"),
            "without": ui.percent_column("Without it"), "gap": ui.number_column("Gap (pts)", fmt="%+.1f"), "became_late": ui.percent_column("Ended up late"),
            "negative_rate_when_on_time": ui.percent_column("If on time", "What is left of the problem when the promise was kept anyway.")})
        top = t.iloc[0]
        st.markdown(f"The largest gap in this selection: **{top.friction.lower()}**, {100 * top.gap:.0f} points. Early-stage friction matters mostly when it ends in a broken promise, so compare *If on time* with *Without it*. All three rates are negative reviews.")
        ui.download(t, "Download friction table", "cxpulse_journey_friction.csv")

c1, c2 = st.columns([2, 3])
with c1, ui.panel("Frictions add up", help="Number of the five frictions above on the same delivered order."):
    l = journey.friction_ladder(df)
    if l.empty:
        st.info("No reviewed deliveries in this selection.")
    else:
        ui.show(ui.hbar(l.label, l.negative_rate, [f"{r.label}: {r.orders:,} orders" for r in l.itertuples()], height=360, color=ui.ORANGE), "ladder")
        st.caption("Share of negative reviews by number of frictions.")
with c2, ui.panel("From dispatch to review", help="Width shows the number of orders. Orange paths end in a negative review or a broken promise."):
    links = journey.flows(df)
    nodes = list(dict.fromkeys([*links.source, *links.target]))
    bad = {"Delivered late", "Not delivered", "Negative review", "Never shipped", "Shipped late"}
    fig = go.Figure(go.Sankey(
        node=dict(label=nodes, color=[ui.ORANGE if n in bad else ui.BLUE for n in nodes], pad=22, thickness=14, line_width=0),
        link=dict(source=links.source.map(nodes.index), target=links.target.map(nodes.index), value=links.orders,
                  color=["rgba(244,114,48,.35)" if a in bad and b in bad else "rgba(195,200,207,.4)" for a, b in zip(links.source, links.target)],
                  hovertemplate="%{source.label} to %{target.label}<br>%{value:,.0f} orders<extra></extra>")))
    ui.style(fig, 360)
    ui.show(fig, "flow")
    late = links[(links.target == "Delivered late")].set_index("source").orders
    if late.sum():
        st.markdown(f"**{late.get('Shipped on time', 0) / late.sum():.0%}** of late deliveries were handed over on time, so most delay appears after the seller's part is done.")
