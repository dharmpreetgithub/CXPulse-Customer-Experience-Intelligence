"""Statistics toolkit, checked against hand calculations and independent libraries."""
import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep, proportions_ztest

from cxpulse import stats


def test_two_proportions_matches_statsmodels():
    r = stats.two_proportions(60, 200, 90, 450)
    assert r["diff"] == pytest.approx(0.3 - 0.2)
    assert r["p_value"] == pytest.approx(proportions_ztest([60, 90], [200, 450])[1])
    lo, hi = confint_proportions_2indep(60, 200, 90, 450, method="newcomb")
    assert (r["low"], r["high"]) == (pytest.approx(lo, abs=1e-4), pytest.approx(hi, abs=1e-4))


def test_benjamini_hochberg_matches_statsmodels_and_handles_gaps():
    p = [0.001, 0.2, 0.03, 0.04, 0.9]
    np.testing.assert_allclose(stats.benjamini_hochberg(p), multipletests(p, method="fdr_bh")[1])
    assert stats.benjamini_hochberg([0.01, np.nan])[1] == 1
    assert len(stats.benjamini_hochberg([])) == 0


def frame(rows):
    return pd.DataFrame([dict(seg=s, y=v) for s, n, k in rows for v in [True] * k + [False] * (n - k)])


def test_decomposition_adds_up_and_separates_mix_from_rate():
    before, after = frame([("A", 100, 10), ("B", 100, 30)]), frame([("A", 100, 10), ("B", 300, 90)])
    d = stats.decompose_change(before, after, "seg", "y")
    assert d.contribution.sum() == pytest.approx(100 / 400 - 40 / 200)
    assert d.rate_effect.abs().sum() == pytest.approx(0)          # no segment changed, only the mix did
    after = frame([("A", 100, 20), ("B", 100, 30)])
    d = stats.decompose_change(before, after, "seg", "y").set_index("segment")
    assert d.loc["A", "rate_effect"] == pytest.approx(0.05) and d.mix_effect.abs().sum() == pytest.approx(0)


def test_decomposition_survives_new_vanished_and_missing_segments():
    before, after = frame([("A", 50, 5), ("Gone", 50, 25)]), frame([("A", 50, 5), ("New", 50, 40)])
    d = stats.decompose_change(before, after, "seg", "y")
    assert d.contribution.sum() == pytest.approx(0.45 - 0.30) and d.notna().all().all()
    assert stats.decompose_change(before.iloc[:0], after, "seg", "y").empty


def test_sample_size_known_value_and_direction():
    assert stats.sample_size(0.10, 0.08) == pytest.approx(3213, abs=5)      # standard two-proportion result
    assert stats.sample_size(0.10, 0.05) < stats.sample_size(0.10, 0.08)
    with pytest.raises(ValueError):
        stats.sample_size(0.1, 0.1)


def test_detectable_drop_inverts_sample_size():
    n = stats.sample_size(0.2, 0.15)
    assert stats.detectable_drop(0.2, n) == pytest.approx(0.05, abs=0.0005)
    assert stats.detectable_drop(0.05, 10) is None
