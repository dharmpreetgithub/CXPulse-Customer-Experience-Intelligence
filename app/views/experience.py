import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui

df, _ = ui.scope()
ui.header("Customer experience", "Review-based satisfaction by score, month, category and order value.")

rev = df[df.review_score.notna()]
c1, c2 = st.columns(2)
with c1, ui.panel("Review score distribution"):
    n = rev.review_score.astype(int).value_counts().reindex([5, 4, 3, 2, 1], fill_value=0)
    share = n / max(n.sum(), 1)
    ui.show(ui.hbar([f"{i} star" + ("s" if i > 1 else "") for i in n.index], share, [f"{v:,} reviews" for v in n],
                    height=300, highlight={"1 star", "2 stars"}), "dist")
    st.caption("Orange marks the scores counted as negative.")
with c2, ui.panel("Negative reviews by month"):
    m = rev[(rev.purchased_at >= "2017-01-01") & (rev.purchased_at < "2018-09-01")]
    t = m.groupby("purchase_month").agg(neg=("is_negative", lambda s: int(ui.flag(s).sum())), rate=("is_negative", ui.rate)).reset_index()
    fig = go.Figure(go.Bar(x=t.purchase_month, y=t.neg, marker_color=ui.ORANGE, customdata=t.rate,
                           hovertemplate="%{x|%b %Y}: %{y:,} negative reviews<br>%{customdata:.1%} of reviews<extra></extra>"))
    ui.show(ui.style(fig, 300, y="Negative reviews"), "negmonth")
    st.caption("Counts. The overview page shows the rate.")

d = df[df.is_delivered.astype(bool) & df.category.notna()]
d = d.assign(clean=(~ui.flag(d.is_late)) & (d.n_sellers == 1))
cat = d.groupby("category").agg(orders=("order_id", "size"), reviews=("review_score", "count"), avg_score=("review_score", "mean"),
                                negative_rate=("is_negative", ui.rate), late_rate=("is_late", ui.rate)).reset_index()
cat = cat.merge(d[d.clean].groupby("category").is_negative.apply(ui.rate).rename("negative_rate_on_time").reset_index(), how="left")
with ui.panel("Which categories disappoint customers"):
    a, b = st.columns([2, 1])
    metric = a.radio("Measure", ["All delivered orders", "On-time, single-seller orders only"], horizontal=True,
                     help="The second option removes delivery problems, leaving product, listing and packaging issues.")
    floor = b.slider("Minimum reviews per category", 50, 2000, 300, 50, help="Small categories have unstable rates.")
    col = "negative_rate" if metric.startswith("All") else "negative_rate_on_time"
    ranked = cat[(cat.reviews >= floor) & cat[col].notna()].sort_values(col, ascending=False)
    if ranked.empty:
        st.info("No category has that many reviews in this selection. Lower the minimum.")
    else:
        top = ranked.head(12)
        ui.show(ui.hbar(top.category.map(ui.pretty), top[col],
                        [f"{ui.pretty(r.category)}<br>{r.reviews:,} reviews, average {r.avg_score:.2f}<br>{ui.pct(r.late_rate)} late" for r in top.itertuples()]), "cats")
    ui.download(cat.sort_values("negative_rate", ascending=False), "Download category table", "cxpulse_categories.csv")

with ui.panel("Negative rate by order value"):
    x = df[df.is_delivered.astype(bool) & df.item_value.notna()]
    bands = pd.cut(x.item_value, [0, 50, 100, 200, 500, float("inf")], labels=["Under R$50", "R$50-100", "R$100-200", "R$200-500", "Over R$500"])
    g = x.groupby(bands, observed=True).agg(rate=("is_negative", ui.rate), n=("order_id", "size"))
    ui.show(ui.hbar(g.index.astype(str), g.rate, [f"{n:,} orders" for n in g.n], height=260), "value")
    st.caption("Item value, delivered orders. Customer segments, cohorts and repeat purchases are on the Customer intelligence page.")
