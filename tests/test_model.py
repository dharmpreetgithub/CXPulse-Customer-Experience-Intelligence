"""Leakage guards, split integrity and the saved model."""
import json

import joblib
import numpy as np
import pandas as pd
import pytest

from cxpulse import model
from cxpulse.config import MODELS, PROCESSED, REPORTS


@pytest.fixture(scope="module")
def features(con):
    return con.execute("SELECT * FROM model_features").df()


def test_no_outcome_columns_are_features():
    banned = ("deliver", "shipped", "review", "is_late", "days_vs", "negative", "handoff_at")
    assert not [f for f in model.F if any(b in f for b in banned)]


def test_training_labels_known_before_each_cutoff(features):
    s = model.split(features)
    assert s["train"].promised_date.max() < pd.Timestamp(model.VAL_START)
    assert s["refit"].promised_date.max() < pd.Timestamp(model.TEST_START) <= s["test"].purchased_at.min()
    assert not set(s["refit"].order_id) & set(s["test"].order_id)


def test_seller_history_rebuilt_by_hand(con, features):
    """Recount seller history for a sample with a slow, obvious query."""
    sample = features[features.seller_hist_orders > 0].sample(40, random_state=1)
    for r in sample.itertuples():
        n = con.execute("""SELECT COUNT(*) FROM mart_orders WHERE is_delivered AND main_seller_id = ?
            AND LEAST(CAST(delivered_at AS DATE), promised_date) + 1 <= ?""", [r.seller_id, r.purchased_at.to_pydatetime()]).fetchone()[0]
        assert n == r.seller_hist_orders


def test_saved_model_reproduces_saved_scores():
    m = joblib.load(MODELS / "late_delivery_model.joblib")
    s = pd.read_parquet(PROCESSED / "risk_scores.parquet").head(500)
    np.testing.assert_allclose(m.predict_proba(s[model.F])[:, 1], s.risk, rtol=1e-6)


def test_explanation_adds_up_to_the_prediction():
    m = joblib.load(MODELS / "late_delivery_model.joblib")
    row = pd.read_parquet(PROCESSED / "risk_scores.parquet").iloc[10]
    logit = model.explain(m, row).contribution.sum() + m[-1].intercept_[0]
    assert 1 / (1 + np.exp(-logit)) == pytest.approx(row.risk, rel=1e-6)


def test_reported_metrics_match_saved_scores():
    from sklearn.metrics import roc_auc_score
    r = json.loads((REPORTS / "model_metrics.json").read_text())
    s = pd.read_parquet(PROCESSED / "risk_scores.parquet")
    win = next(t for t in r["test"] if t["model"] == r["winner"])
    assert roc_auc_score(s.is_late, s.risk) == pytest.approx(win["roc_auc"], abs=1e-9)
    assert win["roc_auc"] > 0.6
    top = s[s.tier == "High"]
    assert top.is_late.sum() / s.is_late.sum() == pytest.approx(win["top10_recall"], abs=1e-9)
