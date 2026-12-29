"""Shared data loading, filters, chart styling and small components for the dashboard."""
import json
import sys
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from cxpulse import kpis  # noqa: E402

BLUE, ORANGE, AQUA, GREY = "#257de0", "#f47230", "#00b894", "#c3c8cf"
INK, MUTED, GRID = "#191919", "#666666", "#eceef1"
BLUES = ["#e8f1fd", "#b6d5f8", "#84b9f3", "#519ced", "#257de0", "#1757ac", "#0e3d7e"]
CONFIG = {"displayModeBar": False}

CSS = """
<style>
.block-container {padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1360px;}
h1 {font-size: 1.75rem !important; padding-bottom: 0 !important;}
h3 {font-size: 1.05rem !important; padding: 0 0 .2rem 0 !important;}
[class*="st-key-panel"] {background:#fff;}
.kpis {display:grid; grid-template-columns:repeat(var(--n), minmax(0, 1fr)); gap:1rem;}
.kpi {background:#fff; border:1px solid #e3e6ea; border-radius:8px; padding:14px 16px; min-height:104px;}
.kpi .l {color:#666; font-size:.82rem;}
.kpi .v {color:#191919; font-size:1.7rem; font-weight:600; line-height:1.35; white-space:nowrap;}
.kpi .n {color:#666; font-size:.78rem; line-height:1.3;}
.note {color:#555; font-size:.9rem; margin:.1rem 0 .6rem;}
/* Narrow windows: fewer KPI cards a row, and side-by-side panels stack instead of squeezing. */
@media (max-width: 1200px) {
  .kpis {grid-template-columns:repeat(var(--m), minmax(0, 1fr));}
  [data-testid="stHorizontalBlock"]:has([class*="st-key-panel"]) {flex-wrap:wrap;}
  [data-testid="stHorizontalBlock"]:has([class*="st-key-panel"]) > [data-testid="stColumn"] {min-width:100%;}
}
@media (max-width: 640px) {.kpis {grid-template-columns:repeat(2, minmax(0, 1fr));}}
.insight {border-left:3px solid var(--c); padding:2px 0 2px 12px; margin:0 0 14px;}
.insight .t {font-weight:600; color:#191919;}
.insight .d {color:#444; font-size:.92rem;}
.rec-meta {color:#666; font-size:.85rem;}
</style>
"""


@st.cache_resource(show_spinner="Loading data")
def table(name):
    """One copy shared by every visitor, which keeps memory low on small hosts. Never modify it in place."""
    return pd.read_parquet(ROOT / "data" / "processed" / f"{name}.parquet")


@st.cache_data
def report(name):
    return json.loads((ROOT / "reports" / f"{name}.json").read_text(encoding="utf-8"))


def pretty(category):
    return str(category).replace("_", " ").replace("confort", "comfort").capitalize()


def flag(s):
    """Nullable boolean column -> plain bool, treating missing as False."""
    return s.eq(True).fillna(False).astype(bool)


def rate(s):
    s = s.dropna()
    return float(s.astype(float).mean()) if len(s) else float("nan")


def pct(x, d=1):
    return "n/a" if pd.isna(x) else f"{100 * x:.{d}f}%"


def sidebar_filters(orders):
    """Global filters. They apply to every page that analyses orders."""
    with st.sidebar:
        st.markdown("**Filters**")
        lo, hi = orders.purchased_at.min().date(), orders.purchased_at.max().date()
        dates = st.date_input("Purchase date", (lo, hi), min_value=lo, max_value=hi, key="dates",
                              help="Orders are included by purchase date.")
        states = st.multiselect("Customer state", sorted(orders.customer_state.dropna().unique()), key="states",
                                placeholder="All states")
        cats = st.multiselect("Product category", sorted(orders.category.dropna().unique()), key="cats",
                              format_func=pretty, placeholder="All categories",
                              help="Uses the most expensive item in each order.")
    start, end = dates if len(dates) == 2 else (dates[0], hi)     # user may be midway through picking a range
    m = (orders.purchased_at >= pd.Timestamp(start)) & (orders.purchased_at < pd.Timestamp(end) + pd.Timedelta(days=1))
    if states:
        m &= orders.customer_state.isin(states)
    if cats:
        m &= orders.category.isin(cats)
    if m.all():
        return orders
    return orders[m]


@st.cache_resource(show_spinner=False)
def prepared():
    """Orders with the investigation dimensions and journey frictions added. Shared by all visitors; never modify it."""
    from cxpulse import investigate, journey
    return journey.add_frictions(investigate.prepare(table("orders"), table("sellers").set_index("seller_id").tier))


def scoped_prepared():
    df, _ = scope()
    full = prepared()
    return full if len(df) == len(full) else full.loc[df.index]


def scope():
    """Filtered orders for the current run, plus all orders. Stops the page when nothing matches."""
    df = st.session_state["scope"]
    if df.empty:
        st.info("No orders match these filters. Widen the date range or clear a filter.")
        st.stop()
    return df, table("orders")


def is_filtered():
    return len(st.session_state["scope"]) != len(table("orders"))


def header(title, subtitle, scoped=True):
    st.title(title)
    line = escape(subtitle)
    if scoped:
        line += f" Showing <b>{len(st.session_state['scope']):,}</b> orders" + (" (filtered)." if is_filtered() else ".")
    else:
        line += " This page uses the full dataset; sidebar filters do not apply."
    st.markdown(f'<div class="note">{line}</div>', unsafe_allow_html=True)


def kpi_row(cards):
    """cards: list of (label, value, note, tooltip)."""
    html = "".join(f'<div class="kpi" title="{escape(tip, quote=True)}"><div class="l">{escape(label)}</div>'
                   f'<div class="v">{escape(value)}</div><div class="n">{escape(note)}</div></div>'
                   for label, value, note, tip in cards)
    st.markdown(f'<div class="kpis" style="--n:{len(cards)};--m:{2 if len(cards) == 4 else len(cards)}">{html}</div>', unsafe_allow_html=True)
    st.write("")


def definition(key):
    return kpis.KPI_DEFINITIONS[key][1]


def style(fig, height=320, x=None, y=None, legend=False):
    fig.update_layout(
        height=height, margin=dict(l=8, r=16, t=30 if legend else 12, b=8), paper_bgcolor="#fff", plot_bgcolor="#fff",
        font=dict(family="Source Sans Pro, Segoe UI, sans-serif", size=13, color=INK), showlegend=legend,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None), bargap=0.32,
        hoverlabel=dict(bgcolor="#fff", bordercolor="#c3c8cf", font=dict(color=INK, size=13)))
    fig.update_xaxes(title=x, gridcolor=GRID, zeroline=False, linecolor=GRID, title_font_color=MUTED,
                     tickfont_color=MUTED, automargin=True)
    fig.update_yaxes(title=y, gridcolor=GRID, zeroline=False, linecolor=GRID, title_font_color=MUTED,
                     tickfont_color=MUTED, automargin=True)
    fig.update_traces(marker_cornerradius=4, selector=dict(type="bar"))
    return fig


def hbar(labels, values, hover, color=BLUE, fmt=lambda v: pct(v), height=None, x=None, percent=True, highlight=None):
    """Horizontal bars with a direct label on each. highlight: labels drawn in orange."""
    labels, values = list(labels), list(values)
    colors = [ORANGE if highlight is not None and l in highlight else color for l in labels]
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=colors, text=[fmt(v) for v in values],
                           textposition="outside", cliponaxis=False, hovertext=list(hover), hoverinfo="text",
                           textfont=dict(color=INK)))
    style(fig, height or max(200, 30 * len(labels) + 60), x=x)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=INK, type="category")
    fig.update_xaxes(tickangle=0, nticks=5)
    if percent:
        fig.update_xaxes(tickformat=".0%")
    top = max([v for v in values if pd.notna(v)], default=1)
    fig.update_xaxes(range=[0, top * 1.28 or 1])
    return fig


def show(fig, key):
    st.plotly_chart(fig, width="stretch", config=CONFIG, key=f"chart_{key}")


def panel(title, help=None):
    box = st.container(border=True, key="panel_" + "".join(c if c.isalnum() else "_" for c in title.lower()))
    box.subheader(title, help=help, anchor=False)
    return box


def percent_column(name, help=None):
    return st.column_config.NumberColumn(name, format="percent", help=help)


def number_column(name, help=None, fmt="localized"):
    return st.column_config.NumberColumn(name, format=fmt, help=help)


def download(df, label, filename, key=None):
    st.download_button(label, df.to_csv(index=False).encode("utf-8-sig"), filename, "text/csv",
                       icon=":material/download:", key=key or filename)
