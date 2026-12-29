"""Service-recovery targeting: which customers should we contact before the review request goes out?

Scored once per order at its service checkpoint: the delivery day, or the day after a missed promise.
Unlike model.py this predicts a negative review, using what is known AFTER the delivery outcome.
It is compared with a rule any team could apply without a model, because a model has to earn its place.

Protocol: train on orders whose checkpoint was 30+ days before the cut-off, so nearly every review had
been answered by then. Choose on Mar-Apr 2018, refit, and score May-Aug 2018 once.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score

from .model import END, START, TARGET_SHARE, TEST_START, VAL_START, bootstrap_auc, candidates, top_share_mask

BASE = {
    "overdue": "Past the promised date", "not_shipped": "Not shipped yet", "late_handoff": "Seller missed the shipping limit",
    "days_elapsed": "Days since purchase", "days_early": "Days ahead of promise", "n_items": "Items in order", "n_sellers": "Sellers in order",
    "log_item_value": "Item value (log)", "log_freight": "Freight (log)", "freight_ratio": "Freight / item value", "log_weight": "Weight (log)",
    "distance_km": "Distance (km)", "is_boleto": "Paid by boleto", "installments": "Instalments",
}
HISTORY = {"category_rate": ("category", 50, "Category's past negative rate"), "seller_rate": ("seller_id", 20, "Seller's past negative rate")}
FEATURES = {**BASE, **{k: v[2] for k, v in HISTORY.items()}}
F = list(FEATURES)
LAG = pd.Timedelta(days=30)


def add_history(train, score, folds=5):
    """Smoothed past negative rates, learned from training rows only.

    A training row must not see its own outcome, so each fifth of the rows gets rates learned from the other four.
    """
    train, score = train.copy(), score.copy()

    def rates(rows, key, k):
        overall, g = rows.is_negative.mean(), rows.groupby(key).is_negative.agg(["sum", "size"])
        return (g["sum"] + k * overall) / (g["size"] + k), overall

    fold = np.random.default_rng(7).integers(0, folds, len(train))
    for col, (key, k, _) in HISTORY.items():
        values = np.empty(len(train))
        for f in range(folds):
            table, overall = rates(train[fold != f], key, k)
            values[fold == f] = train.loc[fold == f, key].map(table).fillna(overall)
        train[col] = values
        table, overall = rates(train, key, k)
        score[col] = score[key].map(table).fillna(overall)
    return train, score


def simple_rule(d):
    """No model: overdue orders first, then several sellers, then several items."""
    return (d.overdue * 100 + (d.n_sellers > 1) * 10 + (d.n_items > 1)).to_numpy(float)


def _windows(d):
    d = d.assign(checkpoint_date=pd.to_datetime(d.checkpoint_date)).sort_values(["checkpoint_date", "order_id"])
    known = lambda cut: d[(d.checkpoint_date >= START) & (d.checkpoint_date < pd.Timestamp(cut) - LAG) & (d.review_answered_at < cut)]
    pick = lambda a, b: d[(d.checkpoint_date >= a) & (d.checkpoint_date < b)]
    return dict(train=known(VAL_START), val=pick(VAL_START, TEST_START), refit=known(TEST_START), test=pick(TEST_START, END))


def _score(y, p):
    top = top_share_mask(p, TARGET_SHARE)
    return dict(orders=len(y), negatives=int(y.sum()), base_rate=float(y.mean()), roc_auc=float(roc_auc_score(y, p)),
                pr_auc=float(average_precision_score(y, p)), top10_precision=float(precision_score(y, top)), top10_recall=float(recall_score(y, top)))


def _compare(y, a, b, n=300):
    """95% bootstrap interval for the difference in negatives found in the top 10%, model minus rule."""
    rng, out = np.random.default_rng(7), []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        yy = y[i]
        out.append((yy[top_share_mask(a[i], TARGET_SHARE)].sum() - yy[top_share_mask(b[i], TARGET_SHARE)].sum()) / yy.sum())
    return [float(v) for v in np.percentile(out, [2.5, 97.5])]


def train(features):
    w = _windows(features)
    names = ["Logistic regression", "LightGBM"]
    results, scored = {"validation": [], "test": []}, {}
    for stage, fit_on, score_on in (("validation", "train", "val"), ("test", "refit", "test")):
        tr, te = add_history(w[fit_on], w[score_on])
        y = te.is_negative.to_numpy()
        for name in names:
            m = candidates()[name].fit(tr[F], tr.is_negative)
            p = m.predict_proba(te[F])[:, 1]
            results[stage].append(dict(model=name, **_score(y, p)))
            scored[stage, name] = (m, p)
        results[stage].append(dict(model="Simple rule (no model)", **_score(y, simple_rule(te))))
    winner = max(results["validation"][:2], key=lambda r: r["roc_auc"])["model"]
    p = scored["test", winner][1]
    rule = simple_rule(te)
    shares = np.arange(0, 101) / 100
    capture = pd.concat([pd.DataFrame(dict(share=shares, method=name, capture=[y[top_share_mask(q, s)].sum() / y.sum() for s in shares]))
                         for name, q in ((winner, p), ("Simple rule (no model)", rule))], ignore_index=True)
    out = te[["order_id", "checkpoint_date", "customer_state", "category", "overdue", "not_shipped", "n_sellers", "n_items", "days_early", "is_negative"]].copy()
    out["risk"] = p
    out["contact_first"] = top_share_mask(p, TARGET_SHARE)
    lr = scored["test", "Logistic regression"][0]
    odds = pd.DataFrame(dict(feature=F, label=list(FEATURES.values()), odds_ratio_per_sd=np.exp(lr[-1].coef_[0]))).sort_values("odds_ratio_per_sd", key=lambda s: abs(np.log(s)), ascending=False)
    summary = dict(winner=winner, selection_rule="highest ROC-AUC on validation (Mar-Apr 2018)", **results, train_orders=len(w["train"]), refit_orders=len(w["refit"]),
                   test_auc_ci=bootstrap_auc(y, p), extra_recall_over_rule_ci=_compare(y, p, rule),
                   overdue_negative_rate=float(te.is_negative[te.overdue == 1].mean()), not_overdue_negative_rate=float(te.is_negative[te.overdue == 0].mean()))
    return dict(summary=summary, scores=out, capture=capture, odds=odds)
