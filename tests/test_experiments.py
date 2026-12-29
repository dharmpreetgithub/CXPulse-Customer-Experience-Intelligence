import numpy as np
import pandas as pd
import pytest

from cxpulse import experiments as ex
from cxpulse.config import PROCESSED


def test_every_design_is_complete_and_has_a_baseline():
    b = pd.read_parquet(PROCESSED / "experiment_baselines.parquet").set_index("key")
    assert set(b.index) == set(ex.BY_KEY)
    assert b.baseline.between(0, 1).all() and (b.weekly_orders > 0).all() and (b.design_effect >= 1).all()
    for d in ex.DESIGNS:
        assert all(d[k] for k in ("control", "treatment", "primary", "guardrails", "success", "risk", "eligible", "owner"))


def test_plan_scales_as_expected():
    p = ex.plan(0.20, 1000, 0.10)
    assert p["total"] == 2 * p["per_group"] and p["weeks"] == int(np.ceil(p["total"] / 1000))
    assert ex.plan(0.20, 1000, 0.10, design_effect=4)["per_group"] == pytest.approx(4 * p["per_group"], abs=1)
    assert ex.plan(0.20, 1000, 0.10, allocation=0.5)["weeks"] >= 2 * p["weeks"] - 1
    assert not ex.plan(0.05, 10, 0.05)["feasible"]


def test_design_effect_extremes():
    g = np.repeat(np.arange(50), 20)
    assert ex.design_effect(g, np.random.default_rng(0).random(1000) < 0.3)[0] < 1.6       # unrelated orders
    deff, icc = ex.design_effect(g, (g % 2).astype(float))                                   # identical orders within a seller
    assert icc == pytest.approx(1) and deff == pytest.approx(20)


def test_reading_results():
    assert "lowered" in ex.read_result(610, 1000, 540, 1000)["verdict"]
    assert "raised" in ex.read_result(540, 1000, 610, 1000)["verdict"]
    assert "No reliable" in ex.read_result(500, 1000, 495, 1000)["verdict"]
    assert "Do not trust" in ex.read_result(500, 1000, 300, 700)["verdict"]
    with pytest.raises(ValueError):
        ex.read_result(11, 10, 1, 10)


def test_false_alarm_rate_is_about_five_percent():
    rng = np.random.default_rng(3)
    a, b = rng.binomial(2000, 0.2, 2000), rng.binomial(2000, 0.2, 2000)
    from cxpulse.stats import two_proportions
    assert 0.035 < (two_proportions(a, 2000, b, 2000)["p_value"] < 0.05).mean() < 0.065
