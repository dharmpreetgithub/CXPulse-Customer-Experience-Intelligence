"""Backtest, calibration and the service-recovery model."""
import json

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from cxpulse import evaluation, recovery
from cxpulse.config import PROCESSED, REPORTS


def test_calibration_error_known_values():
    y = np.array([0, 1] * 500)
    assert evaluation.calibration_error(y, np.full(1000, 0.5)) == pytest.approx(0)
    assert evaluation.calibration_error(y, np.full(1000, 0.8)) == pytest.approx(0.3)


def test_intercept_shift_hits_the_target_and_keeps_the_ranking():
    p = np.random.default_rng(0).beta(1, 8, 5000)
    q = evaluation._sigmoid(evaluation._logit(p) + evaluation.intercept_shift(p, 0.05))
    assert q.mean() == pytest.approx(0.05, abs=1e-6) and (np.argsort(p) == np.argsort(q)).all()


def test_backtest_summary_matches_its_table():
    t, s = pd.read_parquet(PROCESSED / "backtest.parquet"), json.loads((REPORTS / "model_evaluation.json").read_text())
    lr = t[t.model == "Logistic regression"]
    assert len(lr) == s["months"] == 14 and lr.roc_auc.median() == pytest.approx(s["auc_median"])
    assert lr.roc_auc.min() > 0.5


def test_recovery_features_only_use_what_was_known(con):
    """Nothing after the checkpoint may leak in: no review existed yet and no future delivery is revealed."""
    n = con.execute("""SELECT COUNT(*) FROM recovery_features f JOIN mart_orders o USING (order_id)
        WHERE CAST(o.review_created_at AS DATE) <= f.checkpoint_date
           OR (f.overdue = 1 AND f.checkpoint_date <> o.promised_date + 1)
           OR (f.overdue = 0 AND f.checkpoint_date <> CAST(o.delivered_at AS DATE))
           OR (f.not_shipped = 0 AND CAST(o.shipped_at AS DATE) > f.checkpoint_date)""").fetchone()[0]
    assert n == 0
    assert not [c for c in recovery.F if "review" in c or "is_negative" in c]


def test_recovery_windows_are_in_time_order(con):
    w = recovery._windows(con.execute("SELECT * FROM recovery_features").df())
    assert w["train"].review_answered_at.max() < pd.Timestamp("2018-03-01") <= w["val"].checkpoint_date.min()
    assert w["refit"].review_answered_at.max() < pd.Timestamp("2018-05-01") <= w["test"].checkpoint_date.min()
    assert not set(w["refit"].order_id) & set(w["test"].order_id)


def test_history_does_not_reveal_a_rows_own_outcome():
    """With pure noise, past rates must carry no signal. A leave-one-out version of this encoding failed here."""
    rng = np.random.default_rng(1)
    d = pd.DataFrame(dict(is_negative=(rng.random(6000) < 0.2).astype(int), category="one", seller_id=rng.integers(0, 300, 6000).astype(str)))
    train, score = recovery.add_history(d, d.head(10))
    for col in recovery.HISTORY:
        assert 0.45 < roc_auc_score(train.is_negative, train[col]) < 0.55
    unseen = recovery.add_history(d, pd.DataFrame(dict(category=["new"], seller_id=["new"])))[1]
    assert unseen.seller_rate.iloc[0] == pytest.approx(d.is_negative.mean())


def test_recovery_metrics_match_saved_scores():
    s, r = pd.read_parquet(PROCESSED / "recovery_scores.parquet"), json.loads((REPORTS / "recovery_metrics.json").read_text())
    best = next(x for x in r["test"] if x["model"] == r["winner"])
    assert roc_auc_score(s.is_negative, s.risk) == pytest.approx(best["roc_auc"], abs=1e-9)
    assert s.is_negative[s.contact_first].mean() == pytest.approx(best["top10_precision"], abs=1e-9)
