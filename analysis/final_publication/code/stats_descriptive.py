"""Descriptive statistics for a single-participant repeated-trial design.

Trials are repeated measurements of one person, so nothing here supports
population inference and no p-values are reported. For each contrast:

* ``pct_diff``     100 x (mean_B / mean_A - 1), from trial means           [%]
* ``diff_abs``     mean_B - mean_A in the metric's own unit
* ``ci_lo/ci_hi``  95 % interval of the ratio of geometric means, from a
                   Welch t interval on log values, back-transformed. It is a
                   *descriptive compatibility interval* for this person's
                   trials (assumes exchangeable trials; n = 2-4 per cell).
* ``dominance``    Cliff's delta over all trial pairs, -1..1: share of pairs
                   with B > A minus share with B < A. +-1 = every trial of one
                   condition exceeds every trial of the other.
* ``mdc_pct``      minimal detectable change, 2.77 x pooled within-condition
                   CV (Weir, 2005); a change below it is within trial-to-trial
                   variability.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from config import CONDITIONS, POLE_CONDITIONS


def cv_pct(x) -> float:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(100 * x.std(ddof=1) / x.mean()) if len(x) > 1 and x.mean() else np.nan


def cliffs_delta(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a) or not len(b):
        return np.nan
    d = np.sign(b[:, None] - a[None, :])
    return float(d.mean())


def log_ratio_ci(a, b, level=0.95):
    a, b = np.log(np.asarray(a, float)), np.log(np.asarray(b, float))
    if len(a) < 2 or len(b) < 2:
        return np.nan, np.nan
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    if se == 0:
        return np.nan, np.nan
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    t = stats.t.ppf(0.5 + level / 2, df)
    d = b.mean() - a.mean()
    return float(100 * (np.exp(d - t * se) - 1)), float(100 * (np.exp(d + t * se) - 1))


def describe(df: pd.DataFrame, by: list, metric: str) -> pd.DataFrame:
    g = df.groupby(by, sort=False)[metric]
    out = g.agg(n="count", mean="mean", sd="std", median="median", min="min", max="max").reset_index()
    out["cv_pct"] = g.apply(cv_pct).to_numpy()
    out.insert(len(by), "metric", metric)
    return out


def contrast(a, b) -> dict:
    a = np.asarray(a, float)[np.isfinite(a)]
    b = np.asarray(b, float)[np.isfinite(b)]
    if not len(a) or not len(b):
        return {}
    lo, hi = log_ratio_ci(a, b) if (a > 0).all() and (b > 0).all() else (np.nan, np.nan)
    cvs = [v for v in (cv_pct(a), cv_pct(b)) if np.isfinite(v)]
    cv = float(np.sqrt(np.mean(np.square(cvs)))) if cvs else np.nan
    return dict(n_a=len(a), n_b=len(b), mean_a=a.mean(), mean_b=b.mean(), diff_abs=b.mean() - a.mean(),
                pct_diff=100 * (b.mean() / a.mean() - 1) if a.mean() else np.nan, ci_lo=lo, ci_hi=hi,
                dominance=cliffs_delta(a, b), mdc_pct=2.77 * cv)


PAIRS = [("No poles", c) for c in POLE_CONDITIONS] + [
    ("Standard poles", "Tall poles"), ("Standard poles", "Short poles"), ("Short poles", "Tall poles")]


def contrasts(df: pd.DataFrame, metric: str, keys=("terrain", "muscle")) -> pd.DataFrame:
    rows = []
    for k, g in df.groupby(list(keys), sort=False):
        for a, b in PAIRS:
            r = contrast(g.loc[g.condition == a, metric], g.loc[g.condition == b, metric])
            if r:
                rows.append(dict(zip(keys, k if isinstance(k, tuple) else (k,)), metric=metric,
                                 reference=a, comparison=b, **r))
    out = pd.DataFrame(rows)
    if len(out):
        out["beyond_mdc"] = out.pct_diff.abs() > out.mdc_pct
        out["consistent"] = out.dominance.abs() == 1
    return out


def repetition_trend(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Within-condition change per repetition (% of condition mean), pooled by terrain x muscle."""
    rows = []
    for (t, m), g in df.groupby(["terrain", "muscle"], sort=False):
        z = []
        for _, h in g.groupby("condition"):
            if len(h) >= 2:
                y = 100 * (h[metric] / h[metric].mean() - 1)
                z.append(pd.DataFrame(dict(rep=h.rep - h.rep.mean(), y=y)))
        if z:
            z = pd.concat(z)
            slope = np.polyfit(z.rep, z.y, 1)[0] if z.rep.nunique() > 1 else np.nan
            rows.append(dict(terrain=t, muscle=m, metric=metric, pct_per_rep=slope, n_trials=len(z)))
    return pd.DataFrame(rows)


def ordered(df: pd.DataFrame) -> pd.DataFrame:
    if "condition" in df:
        df = df.assign(condition=pd.Categorical(df.condition, CONDITIONS, ordered=True))
    return df
