import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from cxpulse import insights, kpis
from cxpulse.stats import decompose_change

df, everything = ui.scope()
ui.header("Executive intelligence", "What changed, why, and what to do about it.")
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

marked = insights.add_undelivered(df)
with ui.panel("What changed", help="Written from the numbers in the current selection. Changes that could be chance are not reported as insights."):
    choice = st.segmented_control("Compare", list(insights.COMPARISONS), default=list(insights.COMPARISONS)[0], key="compare") or list(insights.COMPARISONS)[0]
    before, after, period = insights.periods(marked, choice)
    if len(before) < 100 or len(after) < 100:
        st.info("This selection has too few orders in one of the two periods for a fair comparison. Widen the filters.")
        found, changes = [], pd.DataFrame()
    else:
        found, changes = insights.headline_insights(before, after)
        a, b = st.columns([1, 1])
        with a:
            st.caption(period)
            for i in found:
                st.markdown(f'<div class="insight" style="--c:{ui.ORANGE if i["kind"] == "Worse" else ui.AQUA}"><div class="t">{i["kind"]}: {i["title"]}</div>'
                            f'<div class="d">{i["detail"]} {i["context"]}</div></div>', unsafe_allow_html=True)
            if not found:
                st.markdown("No KPI moved by more than chance would explain.")
        b.dataframe(changes.assign(change=100 * changes.change, reliable=changes.significant.map({True: "Yes", False: "Could be chance"}))[["name", "before", "after", "change", "reliable"]],
                    hide_index=True, width="stretch", column_config={"name": st.column_config.TextColumn("KPI", width=155), "before": ui.percent_column("Before"), "after": ui.percent_column("After"),
                                                                     "change": ui.number_column("Points", fmt="%+.1f"), "reliable": "Reliable?"})
        if found:
            with st.expander("Evidence behind each insight"):
                for i in found:
                    st.markdown(f"**{i['title']}**\n" + "\n".join(f"- {x}" for x in i["evidence"]))

if len(changes):
    c1, c2 = st.columns(2)
    with c1, ui.panel("Which segments moved the KPI", help="Each segment's contribution in percentage points. Contributions of all segments add up exactly to the total change."):
        a, b = st.columns(2)
        metric = a.selectbox("KPI", list(insights.METRICS), format_func=lambda m: insights.METRICS[m][0], key="driver_metric")
        dim = b.selectbox("Split by", list(insights.DRIVERS), format_func=lambda d: insights.DRIVERS[d].capitalize(), key="driver_dim")
        d = decompose_change(before, after, dim, metric)
        top = d.head(8)     # largest contribution first, in either direction
        fig = go.Figure(go.Bar(x=100 * top.contribution, y=top.segment.map(ui.pretty) if dim == "category" else top.segment, orientation="h",
                               marker_color=[ui.ORANGE if v > 0 else ui.BLUE for v in top.contribution], text=[f"{100 * v:+.2f}" for v in top.contribution], textposition="outside",
                               cliponaxis=False, textfont_color=ui.INK, customdata=top[["rate_before", "rate_after", "n_after"]],
                               hovertemplate="%{y}: %{x:+.2f} points<br>%{customdata[0]:.1%} to %{customdata[1]:.1%}, %{customdata[2]:,} orders<extra></extra>"))
        ui.style(fig, 320, x="Contribution to the change, points. Orange = worse.")
        lim = max(100 * top.contribution.abs().max() * 1.3, 0.05)
        fig.update_xaxes(range=[-lim if top.contribution.min() < 0 else -lim * 0.05, lim if top.contribution.max() > 0 else lim * 0.05])
        fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=ui.INK, type="category")
        ui.show(fig, "drivers")
        st.caption(f"{100 * d.contribution.sum():+.2f} points in total: {100 * d.rate_effect.sum():+.2f} from rates changing inside segments, {100 * d.mix_effect.sum():+.2f} from the order mix shifting.")
    with c2, ui.panel("Emerging risks", help="States, categories and sellers with 100+ orders in both periods whose rate rose by more than chance, after allowing for how many were tested."):
        r = insights.emerging_risks(before, after)
        if r.empty:
            st.success("No state, category or seller got reliably worse between these periods.", icon=":material/check_circle:")
            st.caption("Try the latest month against the previous one for a more recent signal.")
        else:
            st.dataframe(r.head(8).assign(segment=lambda x: x.segment.where(x.dimension != "category", x.segment.map(ui.pretty)).str[:22])[["segment", "dimension", "metric", "before", "after", "extra_orders"]],
                         hide_index=True, width="stretch", column_config={"segment": "Segment", "dimension": "Type", "metric": "KPI", "before": ui.percent_column("Before"), "after": ui.percent_column("After"),
                                                                          "extra_orders": ui.number_column("Extra orders", "Orders affected beyond the earlier rate.", "%.0f")})
            st.caption(f"{len(r)} segment and KPI pairs flagged. Sorted by extra orders affected.")

w = insights.weekly_control(df)
with ui.panel("Unusual weeks for late delivery", help="Each week against its trailing eight weeks. Flagged at three standard errors, counting both normal week-to-week swings and small numbers of orders."):
    if w.empty:
        st.info("At least nine weeks of data are needed.")
    else:
        fig = go.Figure()
        fig.add_scatter(x=w.week, y=w.rate, name="Late rate", mode="lines", line=dict(color=ui.BLUE, width=2), customdata=w.n, hovertemplate="Week of %{x|%d %b %Y}: %{y:.1%} of %{customdata:,} orders<extra></extra>")
        fig.add_scatter(x=w.week, y=w.baseline, name="Trailing 8 weeks", mode="lines", line=dict(color=ui.GREY, width=2, dash="dot"), hoverinfo="skip")
        f = w[w.is_anomaly]
        fig.add_scatter(x=f.week, y=f.rate, name="Unusual week", mode="markers", marker=dict(color=ui.ORANGE, size=10, line=dict(color="#fff", width=2)), customdata=f[["n", "baseline"]],
                        hovertemplate="Week of %{x|%d %b %Y}: %{y:.1%} late<br>Expected about %{customdata[1]:.1%}<extra></extra>")
        ui.style(fig, 280, legend=True)
        fig.update_yaxes(tickformat=".0%", rangemode="tozero")
        ui.show(fig, "control")
        if len(f):
            last = f.iloc[-1]
            st.markdown(f"**{len(f)}** unusual weeks. The latest is the week of **{last.week:%d %b %Y}**: {ui.pct(last.rate)} late against an expected {ui.pct(last.baseline)}.")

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

with ui.panel("Highest-priority actions", help="Full dataset. Scoring rules are on the Action centre page."):
    first = [r for r in ui.report("recommendations") if r["priority"] == "P1"]
    for col, r in zip(st.columns(len(first)), first):
        col.markdown(f"**{r['title']}**  \n{r['problem']}")
    st.page_link("views/recommendations.py", label="Open the action centre", icon=":material/task_alt:")

kpi_table = pd.DataFrame([dict(kpi=n, value=k[key], all_orders=base[key], definition=d) for key, (n, d) in kpis.KPI_DEFINITIONS.items()])
with st.expander("KPI definitions and values"):
    st.dataframe(kpi_table, hide_index=True, width="stretch")
ui.download(kpi_table, "Download KPI report", "cxpulse_kpis.csv")
