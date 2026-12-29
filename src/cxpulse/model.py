"""Late-delivery risk at checkout. Predicts delivery risk, not customer dissatisfaction.

Protocol
  train       purchases from Jan 2017 whose promised date is before 1 Mar 2018
  validation  purchases in Mar-Apr 2018: chooses the model and the threshold
  test        purchases in May-Aug 2018: scored once by the winner, refitted on all orders
              whose promised date is before 1 May 2018
Cutting on the promised date (known at checkout, for late and on-time orders alike) guarantees
every training label was already known at the cut-off, without dropping late orders selectively.
"""
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = {
    "promised_days": "Days promised for delivery",
    "distance_km": "Seller-customer distance (km)",
    "is_same_state": "Seller in customer's state",
    "item_value": "Item value (R$)",
    "freight_value": "Freight (R$)",
    "freight_ratio": "Freight / item value",
    "weight_g": "Total weight (g)",
    "volume_cm3": "Total volume (cm3)",
    "n_items": "Items in order",
    "n_sellers": "Sellers in order",
    "is_boleto": "Paid by boleto (bank slip)",
    "purchase_dow": "Day of week",
    "purchase_hour": "Hour of day",
    "seller_orders_7d": "Seller's orders, last 7 days",
    "seller_hist_orders": "Seller's completed orders so far",
    "seller_hist_late_rate": "Seller's past late rate",
    "seller_hist_late_handoff_rate": "Seller's past late-handoff rate",
    "state_late_rate_30d": "State late rate, last 30 days",
    "network_late_rate_30d": "Network late rate, last 30 days",
}
F = list(FEATURES)
START, VAL_START, TEST_START, END = "2017-01-01", "2018-03-01", "2018-05-01", "2018-09-01"
TARGET_SHARE = 0.10     # operating policy: act on the riskiest 10% of orders


def candidates():
    return {
        "Logistic regression": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                             LogisticRegression(max_iter=2000)),
        "Random forest": make_pipeline(SimpleImputer(strategy="median"),
                                       RandomForestClassifier(300, min_samples_leaf=30, max_features=0.4,
                                                              n_jobs=-1, random_state=7)),
        "LightGBM": LGBMClassifier(n_estimators=250, learning_rate=0.03, num_leaves=15, min_child_samples=100,
                                   subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=5,
                                   random_state=7, verbose=-1),
    }


def split(d):
    d = d[(d.purchased_at >= START) & (d.purchased_at < END)].sort_values(["purchased_at", "order_id"])
    return dict(train=d[d.promised_date < VAL_START],
                val=d[(d.purchased_at >= VAL_START) & (d.purchased_at < TEST_START)],
                refit=d[d.promised_date < TEST_START],
                test=d[d.purchased_at >= TEST_START])


def top_share_mask(p, share):
    k = int(round(len(p) * share))
    mask = np.zeros(len(p), bool)
    mask[np.argsort(-p, kind="stable")[:k]] = True
    return mask


def metrics(y, p, threshold):
    y = np.asarray(y)
    out = dict(orders=int(len(y)), late_orders=int(y.sum()), base_rate=float(y.mean()),
               roc_auc=roc_auc_score(y, p), pr_auc=average_precision_score(y, p), brier=brier_score_loss(y, p))
    for name, hit in (("threshold", p >= threshold), ("top10", top_share_mask(p, TARGET_SHARE))):
        out |= {f"{name}_precision": precision_score(y, hit, zero_division=0), f"{name}_recall": recall_score(y, hit),
                f"{name}_f1": f1_score(y, hit), f"{name}_flagged": float(hit.mean())}
    return {k: float(v) if isinstance(v, (float, np.floating)) else v for k, v in out.items()}


def bootstrap_auc(y, p, n=300):
    rng, y = np.random.default_rng(7), np.asarray(y)
    vals = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        vals.append(roc_auc_score(y[i], p[i]))
    return [float(v) for v in np.percentile(vals, [2.5, 97.5])]


def train(features):
    s = split(features)
    val_rows, test_rows, thresholds, final = [], [], {}, {}
    for name, m in candidates().items():
        m.fit(s["train"][F], s["train"].is_late)
        p = m.predict_proba(s["val"][F])[:, 1]
        prec, rec, thr = precision_recall_curve(s["val"].is_late, p)
        f1 = 2 * prec * rec / np.clip(prec + rec, 1e-9, None)
        thresholds[name] = float(thr[np.argmax(f1[:-1])])
        val_rows.append({"model": name, "threshold": thresholds[name], **metrics(s["val"].is_late, p, thresholds[name])})
    # The rule was fixed before scoring: highest ROC-AUC on validation wins.
    winner = max(val_rows, key=lambda r: r["roc_auc"])["model"]
    y = s["test"].is_late.to_numpy()
    for name, m in candidates().items():
        m.fit(s["refit"][F], s["refit"].is_late)
        final[name] = p = m.predict_proba(s["test"][F])[:, 1]
        test_rows.append({"model": name, "threshold": thresholds[name], **metrics(y, p, thresholds[name])})
        if name == winner:
            model = m
    # Reference point: rank orders by the state's recent late rate alone, with no model.
    naive = s["test"].state_late_rate_30d.to_numpy()
    naive_top = top_share_mask(naive, TARGET_SHARE)
    naive_row = dict(roc_auc=float(roc_auc_score(y, naive)), top10_recall=float(y[naive_top].sum() / y.sum()))
    p = final[winner]

    imp = permutation_importance(model, s["test"][F], y, scoring="roc_auc", n_repeats=5, random_state=7, n_jobs=-1)
    importance = pd.DataFrame(dict(feature=F, label=list(FEATURES.values()), auc_drop=imp.importances_mean,
                                   auc_drop_sd=imp.importances_std))
    if winner == "Logistic regression":
        importance["odds_ratio_per_sd"] = np.exp(model[-1].coef_[0])
    importance = importance.sort_values("auc_drop", ascending=False)

    scores = s["test"][["order_id", "purchased_at", "customer_state", "category", "seller_id", "is_late"] + F].copy()
    scores["risk"] = p
    scores["risk_pct"] = scores.risk.rank(pct=True, method="first")
    scores["tier"] = np.select([top_share_mask(p, 0.10), top_share_mask(p, 0.30)], ["High", "Medium"], "Low")
    scores["decile"] = np.ceil(scores.risk_pct * 10).astype(int)
    deciles = scores.groupby("decile").agg(orders=("is_late", "size"), predicted=("risk", "mean"),
                                           actual=("is_late", "mean"), late=("is_late", "sum")).reset_index()
    capture = pd.DataFrame([dict(share=k / 100, capture=float(y[top_share_mask(p, k / 100)].sum() / y.sum()))
                            for k in range(0, 101)])
    fpr, tpr, _ = roc_curve(y, p)
    keep = np.unique(np.linspace(0, len(fpr) - 1, 200).astype(int))
    curves = pd.DataFrame(dict(fpr=fpr[keep], tpr=tpr[keep]))
    summary = dict(winner=winner, selection_rule="highest ROC-AUC on validation (Mar-Apr 2018)",
                   validation=val_rows, test=test_rows, naive_rule=naive_row, test_auc_ci=bootstrap_auc(y, p),
                   train_orders=len(s["train"]), refit_orders=len(s["refit"]),
                   mean_predicted_test=float(p.mean()), actual_late_test=float(y.mean()))
    return model, dict(summary=summary, importance=importance, scores=scores, deciles=deciles,
                       capture=capture, roc=curves)


def explain(model, row):
    """Exact contribution of each feature to one order's log-odds, relative to an average order."""
    x = model[:-1].transform(pd.DataFrame([row])[F].astype(float))[0]
    return pd.DataFrame(dict(label=list(FEATURES.values()), value=[row[f] for f in F],
                             contribution=x * model[-1].coef_[0])).sort_values("contribution", key=abs, ascending=False)
