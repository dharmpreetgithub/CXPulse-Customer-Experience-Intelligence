"""Small statistical toolkit: comparisons, multiple testing, change decomposition, sample size."""
import numpy as np
import pandas as pd
from scipy.stats import norm

from .kpis import wilson


def two_proportions(k1, n1, k2, n2):
    """Difference between two rates with a 95% Newcombe interval and a pooled z-test p-value."""
    k1, n1, k2, n2 = (np.asarray(x, float) for x in (k1, n1, k2, n2))
    with np.errstate(divide="ignore", invalid="ignore"):
        p1, p2 = k1 / n1, k2 / n2
        lo1, hi1 = wilson(k1, n1)
        lo2, hi2 = wilson(k2, n2)
        diff = p1 - p2
        low = diff - np.sqrt((p1 - lo1) ** 2 + (hi2 - p2) ** 2)
        high = diff + np.sqrt((hi1 - p1) ** 2 + (p2 - lo2) ** 2)
        pool = (k1 + k2) / (n1 + n2)
        se = np.sqrt(pool * (1 - pool) * (1 / n1 + 1 / n2))
        p = np.where(se > 0, 2 * norm.sf(np.abs(diff) / se), 1.0)
    return dict(diff=diff, low=low, high=high, p_value=p)


def benjamini_hochberg(p):
    """Adjusted p-values. Below 0.05 means at most about 5% of the flagged results are expected to be false alarms."""
    p = np.nan_to_num(np.asarray(p, float), nan=1.0)
    m = len(p)
    if m == 0:
        return p
    order = np.argsort(p)
    q = np.minimum.accumulate((p[order] * m / np.arange(1, m + 1))[::-1])[::-1]
    out = np.empty(m)
    out[order] = np.minimum(q, 1)
    return out


def decompose_change(before, after, dimension, flag):
    """Split the change in a rate into segment contributions that add up exactly to the total change.

    rate_effect: the segment itself got better or worse.
    mix_effect:  the segment grew or shrank, and its rate differs from the overall average.
    """
    def side(d):
        d = d[d[flag].notna() & d[dimension].notna()]
        g = d[flag].astype(float).groupby(d[dimension]).agg(n="count", k="sum")
        return g, len(d)

    a, na = side(before)
    b, nb = side(after)
    if not na or not nb:
        return pd.DataFrame(columns=["segment", "n_before", "n_after", "rate_before", "rate_after",
                                     "rate_effect", "mix_effect", "contribution"])
    t = a.join(b, how="outer", lsuffix="_before", rsuffix="_after").fillna(0.0)
    r0 = (t.k_before / t.n_before.where(t.n_before > 0))
    r1 = (t.k_after / t.n_after.where(t.n_after > 0))
    r0, r1 = r0.fillna(r1), r1.fillna(r0)          # a new or vanished segment is purely a mix effect
    w0, w1 = t.n_before / na, t.n_after / nb
    overall = (t.k_before.sum() / na + t.k_after.sum() / nb) / 2
    out = pd.DataFrame(dict(
        segment=t.index.astype(str), n_before=t.n_before.astype(int).to_numpy(), n_after=t.n_after.astype(int).to_numpy(),
        rate_before=r0.to_numpy(), rate_after=r1.to_numpy(),
        rate_effect=((w0 + w1) / 2 * (r1 - r0)).to_numpy(),
        mix_effect=((w1 - w0) * ((r0 + r1) / 2 - overall)).to_numpy()))
    out["contribution"] = out.rate_effect + out.mix_effect
    return out.sort_values("contribution", key=abs, ascending=False).reset_index(drop=True)


def sample_size(p_control, p_treatment, alpha=0.05, power=0.80):
    """Orders needed per group for a two-sided test of two proportions."""
    if not (0 < p_control < 1 and 0 < p_treatment < 1) or p_control == p_treatment:
        raise ValueError("rates must be different and between 0 and 1")
    za, zb = norm.ppf(1 - alpha / 2), norm.ppf(power)
    mid = (p_control + p_treatment) / 2
    top = za * np.sqrt(2 * mid * (1 - mid)) + zb * np.sqrt(p_control * (1 - p_control) + p_treatment * (1 - p_treatment))
    return int(np.ceil((top / (p_control - p_treatment)) ** 2))


def detectable_drop(p_control, n_per_group, alpha=0.05, power=0.80):
    """Smallest fall in the rate that this many orders per group can detect. None if even a fall to zero is too small."""
    grid = np.linspace(p_control * 0.001, p_control * 0.999, 999)
    for drop in grid:
        if sample_size(p_control, p_control - drop, alpha, power) <= n_per_group:
            return float(drop)
    return None
