"""KPI engine. Works on any slice of the order mart, so the dashboard filters reuse one definition.

tests/test_kpis.py checks that these results equal sql/analysis/01_kpi_summary.sql.
"""
import numpy as np

KPI_DEFINITIONS = {
    "avg_review_score": ("Average review score", "Mean of the 1-5 star review, one review per order (latest answered). A review-based satisfaction proxy, not CSAT or NPS."),
    "negative_review_rate": ("Negative review rate", "Orders reviewed 1 or 2 stars / orders with a review."),
    "on_time_rate": ("On-time delivery rate", "Delivered on or before the promised calendar day / delivered orders."),
    "late_rate": ("Late delivery rate", "Delivered after the promised calendar day / delivered orders."),
    "avg_delay_days": ("Average delay", "Mean days past the promised date, late orders only."),
    "cancellation_rate": ("Cancellation rate", "Orders with status canceled or unavailable / all orders."),
    "non_delivery_rate": ("Non-delivery rate", "Orders with no completed delivery in the data (cancelled, unavailable, or stuck in an earlier status) / all orders."),
    "repeat_purchase_rate": ("Repeat purchase rate", "Unique customers with 2+ orders / unique customers, inside the selected scope."),
    "freight_share": ("Freight as % of item value", "Total freight / total item value."),
    "avg_delivery_days": ("Average delivery time", "Mean calendar days from purchase to delivery, delivered orders."),
}


def _rate(s):
    s = s.dropna()
    return float(s.astype(float).mean()) if len(s) else np.nan


def compute(df):
    late = df["is_late"].eq(True).fillna(False).astype(bool)
    per_customer = df["customer_unique_id"].value_counts()
    late_rate = _rate(df["is_late"])
    value = df["item_value"].sum()
    return {
        "orders": len(df),
        "delivered_orders": int(df["is_delivered"].sum()),
        "reviewed_orders": int(df["review_score"].notna().sum()),
        "avg_review_score": _rate(df["review_score"]),
        "negative_review_rate": _rate(df["is_negative"]),
        "on_time_rate": 1 - late_rate,
        "late_rate": late_rate,
        "late_orders": int(late.sum()),
        "avg_delay_days": _rate(df.loc[late, "days_vs_promise"]),
        "avg_delivery_days": _rate(df["delivery_days"]),
        "cancellation_rate": _rate(df["is_cancelled"]),
        "non_delivery_rate": 1 - _rate(df["is_delivered"]) if len(df) else np.nan,
        "item_value": float(value),
        "freight_share": float(df["freight_value"].sum() / value) if value else np.nan,
        "repeat_purchase_rate": float((per_customer >= 2).mean()) if len(per_customer) else np.nan,
        "customers": int(len(per_customer)),
    }


def wilson(k, n, z=1.96):
    """95% Wilson interval for a proportion. Keeps small groups from looking extreme."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = k / n
        mid = (p + z**2 / (2 * n)) / (1 + z**2 / n)
        half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return mid - half, mid + half
