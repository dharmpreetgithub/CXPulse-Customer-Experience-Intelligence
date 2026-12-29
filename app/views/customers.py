import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui

df = ui.scoped_prepared()
ui.header("Customer intelligence", "Who the customers are, what they experience, and whether they come back.")
people = df.customer_unique_id.value_counts()
vc = ui.table("value_concentration")
co = ui.table("cohorts")
fair = co[(co.month_no >= 1) & (co.month_no <= 3)].groupby("cohort").agg(n=("customers", "first"), back=("returned", "sum"), months=("month_no", "size"))
fair = fair[fair.months == 3]
ui.kpi_row([
    ("Customers", f"{len(people):,}", "in this selection", "Unique customers with at least one order."),
    ("Repeat purchase rate", ui.pct((people >= 2).mean()), "2+ orders in this selection", ui.definition("repeat_purchase_rate")),
    ("Monthly return rate, months 1-3", ui.pct(fair.back.sum() / fair.n.sum() / 3, 2), "average per month, all customers", "Average share of a monthly cohort that orders again in a given one of the three months after its first purchase."),
    ("Spend held by top 10%", ui.pct(vc.cumulative.iloc[0], 0), f"R${vc.average_spend.iloc[0]:,.0f} each on average", "Share of item value from the highest-spending tenth of customers. Full dataset."),
])

seg = ui.table("customer_segments").merge(ui.table("segment_experience")[["segment", "late_rate", "negative_rate", "undelivered"]], on="segment")
with ui.panel("Customer segments and their experience", help="Recency and spend in quintiles; frequency as a yes/no flag because about 3% of customers order twice. Full dataset."):
    st.dataframe(seg[["segment", "customers", "share_of_customers", "share_of_spend", "avg_spend", "late_rate", "undelivered", "negative_rate", "action"]], hide_index=True, width="stretch", column_config={
        "segment": "Segment", "customers": ui.number_column("Customers"), "share_of_customers": ui.percent_column("% of customers"), "share_of_spend": ui.percent_column("% of spend"),
        "avg_spend": ui.number_column("Avg spend (R$)", fmt="%.0f"), "late_rate": ui.percent_column("Late"), "undelivered": ui.percent_column("Undelivered"), "negative_rate": ui.percent_column("Negative reviews"),
        "action": st.column_config.TextColumn("Suggested action")})
    w = seg.sort_values("negative_rate", ascending=False).iloc[0]
    st.markdown(f"**{w.segment}** customers have the worst experience: {ui.pct(w.negative_rate)} negative reviews. They are {ui.pct(w.share_of_customers, 0)} of customers and {ui.pct(w.share_of_spend, 0)} of spend, which makes them the first group to protect.")
    ui.download(seg, "Download segments", "cxpulse_segments.csv")

with ui.panel("Do customers come back?", help="Share of each monthly cohort that ordered again N months after the first order. Orders within 24 hours of the first count as one shopping trip. Blank = the month is not fully in the data."):
    z = co[co.month_no >= 1].pivot(index="cohort", columns="month_no", values="retention_rate")
    size = co.groupby("cohort").customers.first().reindex(z.index)
    fig = go.Figure(go.Heatmap(z=z.values, x=[f"M{c}" for c in z.columns], y=[f"{pd.Timestamp(i):%b %Y}" for i in z.index], colorscale=ui.BLUES, xgap=2, ygap=2, texttemplate="%{z:.1%}", textfont_size=11,
                               customdata=[[n] * z.shape[1] for n in size], hovertemplate="%{y} cohort (%{customdata:,} customers)<br>%{x}: %{z:.2%} returned<extra></extra>", colorbar=dict(tickformat=".1%", thickness=10)))
    ui.style(fig, 520)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=ui.INK, type="category")
    fig.update_xaxes(showgrid=False, side="top", tickfont_color=ui.INK)
    ui.show(fig, "cohort")
    st.markdown(f"No month after the first purchase brings back more than **{ui.pct(z.max().max(), 1)}** of any cohort. Growth in this data comes almost entirely from new customers.")

c1, c2 = st.columns(2)
with c1, ui.panel("Is a bad first experience linked to returning?", help="First orders Jan 2017 to Feb 2018, each with the same 180-day window. Adjusted for category, region, month and order value. Full dataset."):
    r = ui.table("return_effects")
    rows = [(f"{x.factor.replace('First ', '').capitalize()}: {k}", v, n) for x in r.itertuples() for k, v, n in (("yes", x.rate, f"{x.customers:,} customers"), ("no", x.rate_without, "all other first orders"))]
    ui.show(ui.hbar([x[0] for x in rows], [x[1] for x in rows], [x[2] for x in rows], fmt=lambda v: ui.pct(v, 2), height=260).update_xaxes(tickformat=".1%"), "return")
    lines = [f"{x.factor}: adjusted odds ratio {x.odds_ratio:.2f} (95% interval {x.or_low:.2f} to {x.or_high:.2f})." for x in r.itertuples()]
    unclear = (r.adjusted_p >= 0.05).all()
    st.caption(" ".join(lines) + (" Both intervals include 1, so this data does not show a reliable link. So few customers return that a modest effect would be missed." if unclear else ""))
with c2, ui.panel("First orders against later orders", help="Orders in the current selection."):
    g = df.groupby("customer_type").agg(orders=("order_id", "size"), value=("item_value", "mean"), late=("is_late", ui.rate), negative=("is_negative", ui.rate)).reset_index()
    st.dataframe(g, hide_index=True, width="stretch", column_config={"customer_type": "Order type", "orders": ui.number_column("Orders"), "value": ui.number_column("Avg value (R$)", fmt="%.0f"),
                                                                     "late": ui.percent_column("Late"), "negative": ui.percent_column("Negative reviews")})
    ce = ui.table("cohort_experience")
    fig = go.Figure()
    fig.add_scatter(x=ce.purchase_month, y=ce.negative_rate, name="First order rated negative", mode="lines+markers", line=dict(color=ui.ORANGE, width=2), marker_size=7, hovertemplate="%{x|%b %Y}: %{y:.1%} negative<extra></extra>")
    fig.add_scatter(x=ce.purchase_month, y=ce.return_rate, name="Returned within 180 days", mode="lines+markers", line=dict(color=ui.BLUE, width=2), marker_size=7, hovertemplate="%{x|%b %Y}: %{y:.1%} returned<extra></extra>")
    ui.style(fig, 210, legend=True)
    fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    ui.show(fig, "cohortcx")
    st.caption("Monthly cohorts, full dataset. Experience swings widely between cohorts while the return rate barely moves.")

c1, c2 = st.columns([2, 3])
with c1, ui.panel("Who holds the value", help="Customers ranked by total item value and split into ten equal groups. Full dataset."):
    ui.show(ui.hbar(["Top 10%" if d == 1 else f"{10 * (d - 1)}-{10 * d}%" for d in vc.decile], vc.share_of_spend, [f"R${a:,.0f} average spend" for a in vc.average_spend], height=380), "value")
with c2, ui.panel("Customers by state", help="Full dataset. States with 300+ customers."):
    g = ui.table("customer_geography")
    g = g[g.customers >= 300]
    st.dataframe(g[["customer_state", "customers", "share_of_customers", "median_spend", "freight_share", "repeat_rate", "customers_with_negative_review"]], hide_index=True, width="stretch", height=380, column_config={
        "customer_state": "State", "customers": ui.number_column("Customers"), "share_of_customers": ui.percent_column("% of customers"), "median_spend": ui.number_column("Median spend (R$)", fmt="%.0f"),
        "freight_share": ui.percent_column("Freight share"), "repeat_rate": ui.percent_column("Repeat rate"), "customers_with_negative_review": ui.percent_column("Ever left a negative review")})
