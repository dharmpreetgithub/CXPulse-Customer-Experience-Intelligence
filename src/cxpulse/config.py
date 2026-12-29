"""Paths and business definitions shared by every module."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
SQL = ROOT / "sql"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
DB_PATH = PROCESSED / "cxpulse.duckdb"

RAW_TABLES = {
    "raw_orders": "olist_orders_dataset.csv",
    "raw_customers": "olist_customers_dataset.csv",
    "raw_order_items": "olist_order_items_dataset.csv",
    "raw_products": "olist_products_dataset.csv",
    "raw_sellers": "olist_sellers_dataset.csv",
    "raw_payments": "olist_order_payments_dataset.csv",
    "raw_reviews": "olist_order_reviews_dataset.csv",
    "raw_geolocation": "olist_geolocation_dataset.csv",
    "raw_category_translation": "product_category_name_translation.csv",
}

# Olist publishes the same files in its own public GitHub repository, so no Kaggle login is needed.
SOURCE_URL = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/"

NEGATIVE_MAX_SCORE = 2          # a review of 1 or 2 stars is "negative"
MIN_SELLER_ORDERS = 30          # sellers below this are not ranked
MIN_SEGMENT_ORDERS = 300        # categories / states below this are not ranked
TREND_START, TREND_END = "2017-01-01", "2018-08-31"   # full months only
