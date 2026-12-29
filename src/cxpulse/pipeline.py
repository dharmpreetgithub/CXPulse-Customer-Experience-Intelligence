"""End-to-end build: download -> warehouse -> checks -> analysis -> model -> artefacts for the dashboard."""
import json
import time

import joblib
import pandas as pd

from . import ingest, kpis, model, rca, recommendations, segments, validate, warehouse
from .config import MODELS, PROCESSED, REPORTS, SQL

ORDER_COLUMNS = [
    "order_id", "customer_unique_id", "order_status", "purchased_at", "purchase_month", "customer_state",
    "seller_state", "category", "main_seller_id", "n_items", "n_sellers", "item_value", "freight_value",
    "freight_ratio", "distance_km", "payment_type", "review_score", "is_negative", "is_delivered", "is_late",
    "is_cancelled", "is_late_handoff", "days_vs_promise", "delivery_days", "promised_days",
]


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, default=float), encoding="utf-8")


def main():
    t0 = time.time()

    def step(msg):
        print(f"[{time.time() - t0:5.1f}s] {msg}", flush=True)

    for d in (PROCESSED, MODELS, REPORTS):
        d.mkdir(parents=True, exist_ok=True)
    step("Checking raw data")
    ingest.download()
    step("Building DuckDB warehouse")
    con = warehouse.build()

    step("Running data quality checks")
    checks = validate.run_checks(con)
    checks.to_csv(REPORTS / "data_quality.csv", index=False)
    failed = checks[checks.status == "FAIL"]
    if len(failed):
        raise SystemExit("Data quality checks failed:\n" + failed.to_string())

    step("Running SQL analysis")
    sql = {p.stem: warehouse.query(con, p.stem) for p in sorted((SQL / "analysis").glob("*.sql"))}
    orders = con.execute("SELECT * FROM mart_orders ORDER BY purchased_at, order_id").df()
    order_sellers = con.execute("SELECT * FROM mart_order_sellers").df()
    k = kpis.compute(orders)

    step("Segmenting sellers, states, categories and customers")
    handoff = float(order_sellers.is_late_handoff.dropna().astype(float).mean())
    sellers = segments.tier_sellers(sql["05_seller_scorecard"], k["negative_review_rate"], handoff)
    states = segments.tier_states(sql["04_state_performance"], k["late_rate"])
    clean = orders[orders.is_late.eq(False).fillna(False).astype(bool) & (orders.n_sellers == 1)]
    clean_rate = float(clean.is_negative.dropna().astype(float).mean())
    categories = segments.tier_categories(sql["03_category_performance"], clean_rate)
    customers = segments.summarise_customers(sql["08_customer_rfm"])
    persistence = segments.persistence(order_sellers, orders)

    step("Root cause analysis")
    effects, fit = rca.adjusted_effects(orders)
    watch = sellers.loc[sellers.tier == "Watchlist", "seller_id"]
    problems = rca.rank_problems(orders, watch, states.loc[states.tier == "Weak", "customer_state"],
                                 categories.loc[categories.tier == "High dissatisfaction", "category"])

    step("Training and evaluating the delivery-risk model")
    features = con.execute("SELECT * FROM model_features ORDER BY purchased_at, order_id").df()
    fitted, m = model.train(features)
    joblib.dump(fitted, MODELS / "late_delivery_model.joblib")

    step("Generating recommendations")
    recs = recommendations.build(k, problems, sql["06_delay_vs_review"], sql["07_late_order_stages"], states,
                                 sql["10_lane_performance"], sellers, categories, effects, persistence,
                                 m["summary"], handoff)

    step("Writing artefacts")
    slim = orders[ORDER_COLUMNS]
    frames = {
        "orders": slim, "sellers": sellers, "states": states, "categories": categories,
        "customer_segments": customers, "persistence": persistence, "effects": effects, "problems": problems,
        "delay_vs_review": sql["06_delay_vs_review"], "late_stages": sql["07_late_order_stages"],
        "repeat_behaviour": sql["09_repeat_after_first_experience"], "lanes": sql["10_lane_performance"],
        "bands": sql["11_freight_and_value_bands"], "monthly": sql["02_monthly_trend"],
        "risk_scores": m["scores"], "risk_deciles": m["deciles"], "risk_capture": m["capture"],
        "risk_roc": m["roc"], "risk_importance": m["importance"],
    }
    for name, df in frames.items():
        df.to_parquet(PROCESSED / f"{name}.parquet", index=False)
    for name in ("problems", "effects", "states", "categories", "customer_segments", "persistence", "lanes",
                 "delay_vs_review", "late_stages", "repeat_behaviour", "bands"):
        frames[name].round(6).to_csv(REPORTS / f"{name}.csv", index=False)
    write_json(REPORTS / "kpis.json", {**k, "seller_late_handoff_rate": handoff, "clean_negative_rate": clean_rate,
                                       "rca_fit": fit})
    write_json(REPORTS / "model_metrics.json", m["summary"])
    write_json(REPORTS / "recommendations.json", recs)
    con.close()
    step("Done")
    print(pd.Series(k).to_string())


if __name__ == "__main__":
    main()
