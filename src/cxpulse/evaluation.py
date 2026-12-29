"""Stress tests for the late-delivery model: monthly backtest, class imbalance and calibration.

These add evidence about the model chosen in model.py. They do not change it or its test scores.
"""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from . import model
from .model import F, TEST_START, top_share_mask

BACKTEST_MONTHS = pd.date_range("2017-07-01", "2018-08-01", freq="MS")
RECALIBRATION_DAYS = (30, 60)


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def _sigmoid(x):
    return 1 / (1 + np.exp(-x))


def calibration_error(y, p, bins=10):
    """Average distance between predicted and actual rate across ten equal-sized risk groups."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    order = np.argsort(p, kind="stable")
    return float(sum(abs(y[i].mean() - p[i].mean()) * len(i) for i in np.array_split(order, bins) if len(i)) / len(p))


def intercept_shift(p, actual_rate):
    """The single number to add to the log-odds so that the average prediction equals actual_rate."""
    low, high, x = -10.0, 10.0, _logit(np.asarray(p))
    for _ in range(50):
        mid = (low + high) / 2
        if _sigmoid(x + mid).mean() > actual_rate:
            high = mid
        else:
            low = mid
    return (low + high) / 2


def class_imbalance(features):
    """Does re-weighting the rare late orders help? Judged on validation months only."""
    s = model.split(features)
    y = s["val"].is_late.to_numpy()
    ratio = float((1 - s["train"].is_late.mean()) / s["train"].is_late.mean())
    settings = [("Logistic regression", "None", {}), ("Logistic regression", "Balanced weights", {"logisticregression__class_weight": "balanced"}),
                ("LightGBM", "None", {}), ("LightGBM", "Balanced weights", {"scale_pos_weight": ratio})]
    rows = []
    for name, handling, params in settings:
        m = clone(model.candidates()[name]).set_params(**params).fit(s["train"][F], s["train"].is_late)
        p = m.predict_proba(s["val"][F])[:, 1]
        rows.append(dict(model=name, imbalance_handling=handling, roc_auc=roc_auc_score(y, p), pr_auc=average_precision_score(y, p),
                         brier=brier_score_loss(y, p), calibration_error=calibration_error(y, p), mean_predicted=p.mean(), actual=y.mean()))
    return pd.DataFrame(rows)


def _month(start, train, test):
    """One backtest step: fit on the past, score one month."""
    y, rows, cal = test.is_late.to_numpy(), [], []

    def record(name, p):
        top = top_share_mask(p, 0.10)
        rows.append(dict(month=start, model=name, orders=len(y), base_rate=y.mean(), roc_auc=roc_auc_score(y, p),
                         pr_auc=average_precision_score(y, p), top10_recall=y[top].sum() / y.sum(), top10_precision=y[top].mean()))

    record("State's recent late rate", test.state_late_rate_30d.to_numpy())
    trees = clone(model.candidates()["LightGBM"]).set_params(n_jobs=1).fit(train[F], train.is_late)
    record("LightGBM", trees.predict_proba(test[F])[:, 1])
    m = clone(model.candidates()["Logistic regression"]).fit(train[F], train.is_late)
    p = m.predict_proba(test[F])[:, 1]
    record("Logistic regression", p)
    versions = {"No adjustment": p}
    for days in RECALIBRATION_DAYS:
        recent = train[train.promised_date >= start - pd.Timedelta(days=days)]
        shift = intercept_shift(m.predict_proba(recent[F])[:, 1], recent.is_late.mean())
        versions[f"Re-centred on last {days} days"] = _sigmoid(_logit(p) + shift)
    cal += [dict(month=start, method=k, brier=brier_score_loss(y, q), calibration_error=calibration_error(y, q),
                 mean_predicted=q.mean(), actual=y.mean()) for k, q in versions.items()]
    return rows, cal


def backtest(features):
    """Retrain at the start of each month on orders already due, then score that month's purchases."""
    d = features[features.purchased_at >= model.START].sort_values(["purchased_at", "order_id"])
    d = d[["purchased_at", "promised_date", "is_late", *F]]
    jobs = (delayed(_month)(a, d[d.promised_date < a], d[(d.purchased_at >= a) & (d.purchased_at < a + pd.offsets.MonthBegin(1))]) for a in BACKTEST_MONTHS)
    done = Parallel(n_jobs=-1)(jobs)
    return pd.DataFrame([r for x in done for r in x[0]]), pd.DataFrame([r for x in done for r in x[1]])


def evaluate(features):
    months, cal = backtest(features)
    cal["period"] = np.where(cal.month < TEST_START, "Choose (Jul 2017 to Apr 2018)", "Check (May to Aug 2018)")
    methods = cal.groupby(["method", "period"], sort=False)[["brier", "calibration_error"]].mean().reset_index()
    choose = methods[methods.period.str.startswith("Choose")].set_index("method").brier
    wide = months.pivot(index="month", columns="model", values="roc_auc")
    lr = months[months.model == "Logistic regression"]
    summary = dict(
        months=len(wide), auc_min=float(lr.roc_auc.min()), auc_median=float(lr.roc_auc.median()), auc_max=float(lr.roc_auc.max()),
        capture_min=float(lr.top10_recall.min()), capture_median=float(lr.top10_recall.median()), capture_max=float(lr.top10_recall.max()),
        months_beating_lightgbm=int((wide["Logistic regression"] > wide["LightGBM"]).sum()),
        months_beating_state_rule=int((wide["Logistic regression"] > wide["State's recent late rate"]).sum()),
        calibration_choice=choose.idxmin(), calibration_rule="lowest average Brier score on Jul 2017 to Apr 2018")
    return dict(backtest=months, calibration=methods, imbalance=class_imbalance(features), summary=summary)
