"""Pole-effort calibration and bathroom-scale measurements.

Three kinds of evidence are kept apart:

1. Instructed-effort walks (2 Dec, level, standard poles): no / medium / high
   instructed push. No force was measured during these walks, so the levels
   are ORDINAL (0 < 1 < 2); no Newton value is attached to them.
2. Static bathroom-scale measurements, not synchronised with walking:
   a) single pole, one hand, participant standing on the scale (lb);
   b) workbook section 3: both pole tips pushed onto a board on the scale (kg),
      against cued targets of 25 / 50 / 75 % body weight.
3. EMG recorded during static scale pushes (2 Dec). The pairing of the push
   epochs with individual scale readings was not recorded.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as sps

from config import CALIB_LEVELS, Participant

LB_TO_N = 4.4482216
G = 9.81
OK = ("ok", "ok (clean cycles only)")


def body_mass_reconciliation(p: Participant) -> pd.DataFrame:
    lb = p.scale_single_pole_lb.get("standing", np.nan)
    rows = [dict(source="Workbook, section 1 (digital scale, no shoes)", value=p.body_mass_workbook_kg,
                 unit="kg", mass_kg=p.body_mass_workbook_kg, weight_N=p.body_mass_workbook_kg * G),
            dict(source="Bathroom scale, standing before the single-pole test", value=lb, unit="lb",
                 mass_kg=lb * LB_TO_N / G, weight_N=lb * LB_TO_N)]
    df = pd.DataFrame(rows)
    df["diff_vs_workbook_pct"] = 100 * (df.mass_kg / p.body_mass_workbook_kg - 1)
    return df


def instructed_walks(ch: pd.DataFrame, trials: pd.DataFrame) -> pd.DataFrame:
    c = ch[ch.status.isin(OK) & ch.region.ne("Unmapped")]
    cal = c[c.kind == "calibration"].assign(level=lambda d: d.condition, block="Instructed effort")
    self_sel = c[(c.kind == "locomotion") & (c.terrain == "Flat")].assign(
        level=lambda d: d.condition, block="Self-selected")
    keep = ["session", "file", "trial_id", "block", "level", "rep", "run_index", "muscle", "region",
            "rms_uv", "p95_uv", "arv_uv"]
    out = pd.concat([cal[keep], self_sel[keep]], ignore_index=True)
    out["cadence_cycles_min"] = out.file.map(trials.set_index("file").cadence_cycles_min)
    return out


def effort_response(cw: pd.DataFrame) -> pd.DataFrame:
    rows = []
    cal = cw[cw.block == "Instructed effort"]
    for mus, g in cal.groupby("muscle", sort=False):
        means = g.groupby("level").rms_uv.mean()
        m = [means.get(k, np.nan) for k in CALIB_LEVELS]
        rho = sps.spearmanr(g.level.map({k: i for i, k in enumerate(CALIB_LEVELS)}), g.rms_uv).statistic
        selfsel = cw[(cw.block == "Self-selected") & (cw.muscle == mus) & (cw.level == "Standard poles")]
        nopole = cw[(cw.block == "Self-selected") & (cw.muscle == mus) & (cw.level == "No poles")]
        rows.append(dict(muscle=mus, region=g.region.iloc[0], n_trials=len(g),
                         no_force_uv=m[0], medium_uv=m[1], high_uv=m[2],
                         medium_ratio=m[1] / m[0], high_ratio=m[2] / m[0],
                         monotonic=bool(np.all(np.diff(m) > 0)), spearman_rho=rho,
                         self_selected_std_uv=selfsel.rms_uv.mean() if len(selfsel) else np.nan,
                         no_poles_uv=nopole.rms_uv.mean() if len(nopole) else np.nan))
    df = pd.DataFrame(rows)
    df["self_selected_ratio"] = df.self_selected_std_uv / df.no_force_uv
    return df.sort_values("high_ratio", ascending=False).reset_index(drop=True)


def scale_single_pole(p: Participant) -> pd.DataFrame:
    d = p.scale_single_pole_lb
    w = d["standing"]
    rows = [dict(reading=f"Push {i}", scale_lb=v, pole_lb=w - v, pole_N=(w - v) * LB_TO_N,
                 pct_bw_scale=100 * (w - v) / w,
                 pct_bw_workbook=100 * (w - v) * LB_TO_N / (p.body_mass_workbook_kg * G))
            for i, v in enumerate(d["pushes"], 1)]
    df = pd.DataFrame(rows)
    s = df.drop(columns="reading").agg(["mean", "std"])
    s.insert(0, "reading", ["Mean", "SD"])
    return pd.concat([df, s.reset_index(drop=True)], ignore_index=True)


def scale_two_poles(p: Participant, wb: pd.DataFrame) -> pd.DataFrame:
    if wb.empty:
        return wb
    rest = wb.loc[wb.level == "Rest", "reading_kg"].mean()
    m_wb = p.body_mass_workbook_kg
    m_sc = p.scale_single_pole_lb["standing"] * LB_TO_N / G
    df = wb.assign(net_kg=wb.reading_kg - rest, net_N=(wb.reading_kg - rest) * G,
                   target_kg=wb.target_frac_bw * m_wb)
    df["pct_bw_workbook"] = 100 * df.net_kg / m_wb
    df["pct_bw_scale"] = 100 * df.net_kg / m_sc
    s = df.groupby("level", sort=False).agg(
        target_pct_bw=("target_frac_bw", lambda v: 100 * v.iloc[0]), n=("rep", "count"),
        reading_kg_mean=("reading_kg", "mean"), net_N_mean=("net_N", "mean"), net_N_sd=("net_N", "std"),
        pct_bw_workbook_mean=("pct_bw_workbook", "mean"), pct_bw_workbook_sd=("pct_bw_workbook", "std"),
        pct_bw_scale_mean=("pct_bw_scale", "mean")).reset_index()
    s["achieved_of_target_pct"] = 100 * s.pct_bw_workbook_mean / s.target_pct_bw.replace(0, np.nan)
    return s


def scale_emg(res: dict, p: Participant, detect: list[str]):
    """Arm EMG during the static scale pushes, epochs found from the effort-responsive muscles."""
    sc = res.get("scale")
    if not sc:
        return pd.DataFrame(), {}
    fs, st = sc["fs"], sc["status"]
    arm = [m for m in p.muscles if m.code in detect and m.sensor in sc["channels"] and st.get(m.sensor) == "ok"]
    norm = np.mean([sc["channels"][m.sensor] / np.percentile(sc["channels"][m.sensor], 95) for m in arm], axis=0)
    sm = pd.Series(norm).rolling(int(0.5 * fs), center=True, min_periods=1).median().to_numpy()
    on = sm > 0.4
    d = np.diff(np.r_[0, on.astype(int), 0])
    epochs = [(a / fs, b / fs) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1))
              if b - a >= int(1.5 * fs)]
    quiet = ~(pd.Series(on).rolling(int(1.0 * fs), center=True, min_periods=1).max().to_numpy() > 0)
    rows = []
    for m in p.muscles:
        if m.sensor not in sc["channels"] or st.get(m.sensor) != "ok":
            continue
        x = sc["channels"][m.sensor]
        push = [float(np.median(x[int(a * fs):int(b * fs)])) for a, b in epochs]
        rows.append(dict(muscle=m.code, region=m.region, n_push_epochs=len(epochs),
                         quiet_hold_uv=float(np.median(x[quiet])) if quiet.any() else np.nan,
                         push_median_uv=float(np.median(push)) if push else np.nan,
                         push_epochs_uv="; ".join(f"{v:.1f}" for v in push)))
    trace = dict(t=np.arange(len(norm)) / fs, norm=norm, epochs=epochs, detect=[m.code for m in arm],
                 channels={m.code: sc["channels"][m.sensor] for m in p.muscles
                           if m.sensor in sc["channels"] and st.get(m.sensor) == "ok"})
    return pd.DataFrame(rows), trace
