"""Descriptive condition summaries for a single participant (no hypothesis tests).

For each terrain and outcome, per condition: number of usable trials, mean, SD, coefficient of variation, and the
difference of each pole condition from the same-terrain no-pole condition:

    absolute difference   = mean(pole) - mean(no poles)                       (outcome units)
    percentage difference = 100 (mean(pole) / mean(no poles) - 1)             (%)

Both use arithmetic means, so they describe the same estimand. No confidence interval is attached: with 3-4
trials per condition an interval would mostly reflect the assumed distribution. Instead each difference is put
next to the trial-to-trial variability of the no-pole condition and a separation count:

    separation = number of pole trials beyond the no-pole range (min-max) in the direction of the mean change,
                 out of all pole trials ("3/3" = every pole trial lies outside the range of the no-pole trials)
    noise ratio = |percentage difference| / CV(no poles)

A change is called "consistent" when every pole trial lies beyond the no-pole range, "mixed" otherwise.
These are descriptions of this participant's trials, not population inferences.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from config import CONDITIONS, TERRAINS


def condition_table(df: pd.DataFrame, value: str, by=("terrain",), label: str | None = None) -> pd.DataFrame:
    rows = []
    for key, g in df.groupby(list(by), sort=False):
        key = key if isinstance(key, tuple) else (key,)
        ref = g[g.condition == "No poles"][value].dropna().to_numpy()
        for cond in CONDITIONS:
            x = g[g.condition == cond][value].dropna().to_numpy()
            if not len(x):
                continue
            r = dict(zip(by, key), outcome=label or value, condition=cond, n=len(x), mean=x.mean(),
                     sd=x.std(ddof=1) if len(x) > 1 else np.nan,
                     cv_pct=100 * x.std(ddof=1) / abs(x.mean()) if len(x) > 1 and x.mean() else np.nan,
                     trials="; ".join(f"{v:.4g}" for v in x))
            if cond != "No poles" and len(ref):
                d = x.mean() - ref.mean()
                r.update(nopole_mean=ref.mean(), nopole_sd=ref.std(ddof=1) if len(ref) > 1 else np.nan,
                         diff=d, diff_pct=100 * d / abs(ref.mean()) if ref.mean() else np.nan)
                above, below = (x > ref.max()).sum(), (x < ref.min()).sum()
                sep = above if d > 0 else below
                r["separation"] = f"{sep}/{len(x)}"
                r["pattern"] = "consistent" if sep == len(x) else ("mixed" if sep else "overlapping")
                cvn = 100 * ref.std(ddof=1) / abs(ref.mean()) if len(ref) > 1 and ref.mean() else np.nan
                r["noise_ratio"] = abs(r["diff_pct"]) / cvn if cvn else np.nan
            rows.append(r)
    out = pd.DataFrame(rows)
    if "terrain" in out:
        out["terrain"] = pd.Categorical(out.terrain, TERRAINS, ordered=True)
        out["condition"] = pd.Categorical(out.condition, CONDITIONS, ordered=True)
        out = out.sort_values([*by, "condition"]).reset_index(drop=True)
        out["terrain"] = out.terrain.astype(str)
        out["condition"] = out.condition.astype(str)
    return out


def leave_one_out(df: pd.DataFrame, value: str) -> pd.DataFrame:
    """Percentage difference vs no poles with each no-pole trial left out in turn (sensitivity to single trials)."""
    rows = []
    for terr, g in df.groupby("terrain"):
        ref = g[g.condition == "No poles"]
        for drop in ref.trial_id:
            r0 = ref[ref.trial_id != drop][value].mean()
            for cond in CONDITIONS[1:]:
                x = g[g.condition == cond][value]
                if len(x):
                    rows.append(dict(terrain=terr, condition=cond, dropped=drop,
                                     diff_pct=100 * (x.mean() / r0 - 1)))
    return pd.DataFrame(rows)
