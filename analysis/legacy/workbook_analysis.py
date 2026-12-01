#!/usr/bin/env python3
"""
Legacy workbook analysis: pole-force calibration model + condition summaries
=============================================================================

This script replaces two tabs that used to live in ``TrailBuddy_Testing_SOP.xlsx``:

* **Calibration Model** – a straight-line fit, per EMG channel, of %MVC (y)
  against the pole force pushed onto the bathroom scale (x). The inverse,
  ``F = (%MVC − b) / m``, turns the EMG of a walking trial into an estimated
  pole force (N) and pole load (% body weight).
* **Analysis** – trial averages per terrain × pole condition, the change from
  No poles with a noise threshold, the pressure-cue (light / medium / strong)
  leg-vs-arm effort table, within-participant correlations for RQ5–RQ9 and the
  repeatability (coefficient of variation) for RQ10.

It is parked here, unchanged in logic, for when we return to the analysis.
It reads only the values typed into the participant tab (not the Excel
formulas), so it works on a workbook that has never been opened in Excel.

Run from the repository root::

    uv run --project app python analysis/legacy/workbook_analysis.py
    uv run --project app python analysis/legacy/workbook_analysis.py --estimator "Anterior deltoid"
    uv run --project app python analysis/legacy/workbook_analysis.py --write-workbook   # fill column AM

Outputs (CSV) go to ``analysis/results/legacy_analysis/``. Sections that have no data
yet are written with empty cells rather than guessed.

Caveats carried over from the workbook
--------------------------------------
* Static pushing on a scale is not dynamic walking, and EMG–force is only
  roughly linear. Treat the pole-force estimate as relative, for comparing
  conditions within the participant.
* One participant: no significance tests. A change is called "larger than
  noise" when |Δ| > 1.96·√(SD₁²/n₁ + SD₂²/n₂) of the repeated trials
  (Hopkins 2000).
* Summing %MVC over muscles overweights small arm muscles (10 % of the vastus
  lateralis is far more force than 10 % of the triceps); the force-weighted
  index multiplies %MVC by an approximate PCSA (cm²) to correct for this.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
WORKBOOK = REPO / "study" / "TrailBuddy_Testing_SOP.xlsx"
OUT_DIR = REPO / "analysis" / "results" / "legacy_analysis"
G = 9.81

# The 8 EMG channels of the participant tab, in order, with the approximate
# physiological cross-sectional area (cm²) used for the force-weighted index.
CHANNELS = [
    # (channel, muscle, group, PCSA cm²)
    (1, "Vastus lateralis", "leg", 35.1),
    (2, "Gastrocnemius (medial head)", "leg", 21.1),
    (3, "Vastus medialis", "leg", 20.6),
    (4, "Biceps femoris (long head)", "leg", 11.3),
    (5, "Triceps brachii (lateral head)", "arm", 6.0),
    (6, "Upper trapezius", "arm", 9.0),
    (7, "Anterior deltoid", "arm", 8.0),
    (8, "Latissimus dorsi", "arm", 12.0),
]
CONDITIONS = ["No poles", "Standard", "Standard -5 cm", "Standard +5 cm"]
TERRAINS = ["Flat", "Ramp", "Stairs"]
CUES = ["No poles", "Natural", "Light", "Medium", "Strong"]
CUE_TARGET = {"Light": 0.25, "Medium": 0.50, "Strong": 0.75}

# App outputs copied into the trial log (header text → short name)
APP_COLS = {
    "App: walking speed (m/s)": "speed_app",
    "App: cadence (steps/min)": "cadence",
    "App: peak knee flexion (°)": "knee_flex_peak",
    "App: peak knee extensor moment (N·m/kg)": "knee_moment",
    "App: peak quadriceps force (N)": "quad_force",
    "App: knee negative work (J/kg)": "knee_neg_work",
    "App: peak shoulder moment (N·m/kg)": "shoulder_moment",
    "App: peak elbow moment (N·m)": "elbow_moment",
    "App: pole plant timing (s, plant − foot strike)": "plant_timing",
    "App: mean trunk lean (°)": "trunk_lean",
}


# ---------------------------------------------------------------------------
# Reading the participant tab
# ---------------------------------------------------------------------------

def _num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return np.nan


def _find_row(ws, text: str, col: int = 1) -> int:
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, col).value
        if isinstance(v, str) and v.strip().startswith(text):
            return r
    raise ValueError(f"row starting with {text!r} not found in column {col}")


def read_participant(path: Path, tab: str) -> dict:
    from openpyxl import load_workbook

    ws = load_workbook(path, data_only=False)[tab]
    mass = _num(ws["B18"].value)
    pid = ws["B6"].value or "P01"

    # Section 2: MVC per channel = max of the three trial peaks (G:I)
    hdr = _find_row(ws, "Muscle (channel)")
    mvc = {}
    for ch, *_ in CHANNELS:
        peaks = [_num(ws.cell(hdr + ch, c).value) for c in (7, 8, 9)]
        peaks = [p for p in peaks if np.isfinite(p)]
        mvc[ch] = max(peaks) if peaks else np.nan

    # Section 3: pole calibration (level, target, rep, actual kg, ch1–8 RMS)
    cal_hdr = _find_row(ws, "Level")
    cal = []
    r = cal_hdr + 2                      # skip the "Channel →" row
    while isinstance(ws.cell(r, 1).value, str) and ws.cell(r, 1).value.strip():
        row = {"level": ws.cell(r, 1).value, "target_bw": _num(ws.cell(r, 2).value),
               "rep": _num(ws.cell(r, 3).value), "actual_kg": _num(ws.cell(r, 5).value)}
        for ch, *_ in CHANNELS:
            row[f"rms{ch}"] = _num(ws.cell(r, 7 + ch).value)          # H..O
        cal.append(row)
        r += 1
    cal = pd.DataFrame(cal)
    cal["force_n"] = cal["actual_kg"] * G
    cal["actual_bw"] = cal["actual_kg"] / mass
    for ch, *_ in CHANNELS:
        cal[f"mvc{ch}"] = cal[f"rms{ch}"] / mvc[ch]

    # Section 4: trial log, columns found by their header text
    t_hdr = _find_row(ws, "Trial ID")
    heads = {ws.cell(t_hdr, c).value: c for c in range(1, ws.max_column + 1)
             if ws.cell(t_hdr, c).value}
    rows = []
    for r in range(t_hdr + 2, ws.max_row + 1):        # skip the "Channel →" row
        terrain = ws.cell(r, heads["Terrain"]).value
        if not terrain:
            continue
        d = {"run_order": _num(ws.cell(r, heads["Run order"]).value),
             "block": ws.cell(r, heads["Block"]).value,
             "terrain": terrain,
             "condition": ws.cell(r, heads["Pole condition"]).value,
             "rep": _num(ws.cell(r, heads["Rep"]).value),
             "cue": ws.cell(r, heads["Pressure cue"]).value,
             "technique": ws.cell(r, heads["Pole technique"]).value,
             "descent_s": _num(ws.cell(r, heads["Descent time, stopwatch (s)"]).value),
             "valid": ws.cell(r, heads["Valid trial? (N = exclude)"]).value}
        for ch, *_ in CHANNELS:
            d[f"rms{ch}"] = _num(ws.cell(r, heads[f"ch{ch} RMS (µV)"]).value)
        for h, k in APP_COLS.items():
            d[k] = _num(ws.cell(r, heads[h]).value) if h in heads else np.nan
        rows.append(d)
    trials = pd.DataFrame(rows)
    code = {"No poles": "NP", "Standard": "STD", "Standard -5 cm": "M5", "Standard +5 cm": "P5"}
    trials["trial_id"] = [
        f"{pid}-{t.upper()}-{code.get(c, c)}" + (f"-{q.upper()}" if q in CUE_TARGET else "")
        + f"-R{int(rep)}"
        for t, c, q, rep in zip(trials.terrain, trials.condition, trials.cue, trials.rep)]
    return {"ws_path": path, "tab": tab, "pid": pid, "mass": mass, "bw": mass * G,
            "mvc": mvc, "cal": cal, "trials": trials, "trial_header_row": t_hdr,
            "heads": heads}


# ---------------------------------------------------------------------------
# Calibration model (was the "Calibration Model" tab)
# ---------------------------------------------------------------------------

def calibration_model(cal: pd.DataFrame, bw: float) -> pd.DataFrame:
    out = []
    for ch, name, group, _ in CHANNELS:
        d = cal[["force_n", f"mvc{ch}"]].dropna()
        row = {"channel": ch, "muscle": name, "group": group, "n_points": len(d),
               "slope_mvc_per_n": np.nan, "intercept_mvc": np.nan, "r2": np.nan}
        if len(d) >= 2 and d["force_n"].nunique() > 1:
            m, b = np.polyfit(d["force_n"], d[f"mvc{ch}"], 1)
            r = np.corrcoef(d["force_n"], d[f"mvc{ch}"])[0, 1]
            row.update(slope_mvc_per_n=m, intercept_mvc=b, r2=r ** 2)
        row["mvc_change_per_10pct_bw"] = row["slope_mvc_per_n"] * 0.1 * bw
        r2 = row["r2"]
        row["fit_quality"] = ("" if np.isnan(r2) else "Good" if r2 >= 0.8
                              else "Fair" if r2 >= 0.5 else "Weak – don't use")
        out.append(row)
    return pd.DataFrame(out)


def pick_estimator(model: pd.DataFrame, name: str | None) -> pd.Series | None:
    """Named muscle, or the arm muscle with the highest R² (default: triceps)."""
    usable = model.dropna(subset=["slope_mvc_per_n"])
    usable = usable[usable["slope_mvc_per_n"] != 0]
    if usable.empty:
        return None
    if name:
        hit = usable[usable["muscle"] == name]
        return hit.iloc[0] if not hit.empty else None
    arms = usable[usable["group"] == "arm"]
    return (arms if not arms.empty else usable).sort_values("r2").iloc[-1]


# ---------------------------------------------------------------------------
# Trial-level derived values (were formulas in the trial log)
# ---------------------------------------------------------------------------

def derive_trials(p: dict, est: pd.Series | None) -> pd.DataFrame:
    t = p["trials"].copy()
    for ch, *_ in CHANNELS:
        t[f"mvc{ch}"] = t[f"rms{ch}"] / p["mvc"][ch]
    leg = [f"mvc{ch}" for ch, _, g, _ in CHANNELS if g == "leg"]
    arm = [f"mvc{ch}" for ch, _, g, _ in CHANNELS if g == "arm"]
    t["leg_sum_mvc"] = t[leg].sum(axis=1, min_count=1)
    t["arm_sum_mvc"] = t[arm].sum(axis=1, min_count=1)
    t["total_mvc"] = t[leg + arm].sum(axis=1, min_count=1)
    w = {f"mvc{ch}": pcsa for ch, _, _, pcsa in CHANNELS}
    t["leg_force_weighted"] = sum(t[c].fillna(0) * w[c] for c in leg).where(t[leg].notna().any(axis=1))
    t["arm_force_weighted"] = sum(t[c].fillna(0) * w[c] for c in arm).where(t[arm].notna().any(axis=1))
    if est is not None:
        y = t[f"mvc{int(est.channel)}"]
        t["pole_force_emg_n"] = ((y - est.intercept_mvc) / est.slope_mvc_per_n).clip(lower=0)
    else:
        t["pole_force_emg_n"] = np.nan
    t["pole_load_emg_bw"] = t["pole_force_emg_n"] / p["bw"]
    t["is_valid"] = t["valid"].astype(str).str.upper() != "N"
    return t


# ---------------------------------------------------------------------------
# Summaries (were the "Analysis" tab, sections A–E)
# ---------------------------------------------------------------------------

def noise_threshold(sd1, n1, sd2, n2) -> float:
    if min(n1, n2) < 2:
        return np.nan
    return 1.96 * np.sqrt(sd1 ** 2 / n1 + sd2 ** 2 / n2)


def table_a(t: pd.DataFrame) -> pd.DataFrame:
    """Terrain × pole condition (RQ1 knee offloading, RQ2 length, RQ3 arms, RQ4 terrain)."""
    v = t[t.is_valid]
    metrics = ["quad_force", "shoulder_moment", "elbow_moment", "knee_flex_peak",
               "knee_neg_work", "speed_app", "mvc1", "mvc5", "leg_sum_mvc",
               "arm_sum_mvc", "total_mvc", "pole_load_emg_bw"]
    out = []
    for terr in TERRAINS:
        base = v[(v.terrain == terr) & (v.condition == "No poles")]["knee_moment"].dropna()
        for cond in CONDITIONS:
            s = v[(v.terrain == terr) & (v.condition == cond) & (v.block == "Main")]
            k = s["knee_moment"].dropna()
            row = {"terrain": terr, "condition": cond, "n_valid": len(k),
                   "knee_moment_mean": k.mean(), "knee_moment_sd": k.std(ddof=1),
                   "knee_moment_cv": k.std(ddof=1) / k.mean() if len(k) > 1 else np.nan}
            if cond != "No poles" and len(base) and len(k):
                row["delta_vs_no_poles_pct"] = (k.mean() - base.mean()) / base.mean()
                thr = noise_threshold(base.std(ddof=1), len(base), k.std(ddof=1), len(k))
                row["noise_threshold"] = thr
                row["larger_than_noise"] = (None if np.isnan(thr)
                                            else bool(abs(k.mean() - base.mean()) > thr))
            for m in metrics:
                row[f"{m}_mean"] = s[m].mean()
            out.append(row)
    return pd.DataFrame(out)


def table_b(t: pd.DataFrame) -> pd.DataFrame:
    """Pressure-cue trade-off on the ramp with standard poles."""
    v = t[t.is_valid & (t.terrain == "Ramp")]
    sel = {"No poles": (v.condition == "No poles"),
           "Natural": (v.condition == "Standard") & (v.cue == "Natural"),
           **{c: (v.condition == "Standard") & (v.cue == c) for c in CUE_TARGET}}
    out = []
    for cue in CUES:
        s = v[sel[cue]]
        out.append({"cue": cue, "target_bw": CUE_TARGET.get(cue, np.nan),
                    "n_valid": int(s["total_mvc"].notna().sum()),
                    "pole_load_emg_bw": s["pole_load_emg_bw"].mean(),
                    "knee_moment_mean": s["knee_moment"].mean(),
                    "leg_sum_mvc": s["leg_sum_mvc"].mean(),
                    "arm_sum_mvc": s["arm_sum_mvc"].mean(),
                    "total_mvc": s["total_mvc"].mean(),
                    "leg_force_weighted": s["leg_force_weighted"].mean(),
                    "arm_force_weighted": s["arm_force_weighted"].mean()})
    b = pd.DataFrame(out)
    base = b.loc[b.cue == "No poles"].iloc[0]
    b["delta_knee_vs_no_poles_pct"] = (b["knee_moment_mean"] - base.knee_moment_mean) / base.knee_moment_mean
    b["delta_total_vs_no_poles_pts"] = b["total_mvc"] - base.total_mvc
    b["total_force_weighted"] = b[["leg_force_weighted", "arm_force_weighted"]].sum(axis=1, min_count=1)
    if b["total_mvc"].notna().any():
        b["lowest_total"] = b["total_mvc"] == b["total_mvc"].min()
    return b


def table_d(t: pd.DataFrame) -> pd.DataFrame:
    """Within-participant correlations (Pearson r and Spearman ρ), RQ5–RQ9."""
    v = t[t.is_valid]
    pairs = [("RQ5 pole load (EMG) vs knee moment", "pole_force_emg_n", "knee_moment"),
             ("RQ6 plant timing vs knee moment", "plant_timing", "knee_moment"),
             ("RQ7 VL %MVC vs quad force", "mvc1", "quad_force"),
             ("RQ8 triceps %MVC vs shoulder moment", "mvc5", "shoulder_moment"),
             ("RQ9 trunk lean vs knee moment", "trunk_lean", "knee_moment"),
             ("RQ9 trunk lean vs shoulder moment", "trunk_lean", "shoulder_moment")]
    out = []
    for label, x, y in pairs:
        d = v[[x, y]].dropna()
        out.append({"question": label, "n": len(d),
                    "pearson_r": d[x].corr(d[y]) if len(d) > 2 else np.nan,
                    "spearman_rho": d[x].corr(d[y], method="spearman") if len(d) > 2 else np.nan})
    return pd.DataFrame(out)


def write_pole_force_to_workbook(p: dict, t: pd.DataFrame) -> None:
    """Fill column AM (Est. pole force from EMG, N) of the trial log."""
    from openpyxl import load_workbook

    wb = load_workbook(p["ws_path"])
    ws = wb[p["tab"]]
    col = next(c for h, c in p["heads"].items() if str(h).startswith("Est. pole force from EMG"))
    r = p["trial_header_row"] + 2
    for val in t["pole_force_emg_n"]:
        while not ws.cell(r, p["heads"]["Terrain"]).value:
            r += 1
        ws.cell(r, col).value = None if pd.isna(val) else round(float(val), 1)
        r += 1
    wb.save(p["ws_path"])
    print(f"Wrote estimated pole force into {p['ws_path']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Legacy calibration model + condition summaries")
    ap.add_argument("--workbook", type=Path, default=WORKBOOK)
    ap.add_argument("--tab", default="Emma", help="participant tab name")
    ap.add_argument("--estimator", default=None,
                    help="muscle used for pole force (default: arm muscle with highest R²)")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--write-workbook", action="store_true",
                    help="write the estimated pole force into the trial log (column AM)")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    p = read_participant(args.workbook, args.tab)
    model = calibration_model(p["cal"], p["bw"])
    est = pick_estimator(model, args.estimator)
    trials = derive_trials(p, est)

    p["cal"].to_csv(args.out_dir / "calibration_points.csv", index=False)
    model.to_csv(args.out_dir / "calibration_model.csv", index=False)
    trials.to_csv(args.out_dir / "trials_derived.csv", index=False)
    table_a(trials).to_csv(args.out_dir / "A_terrain_by_condition.csv", index=False)
    table_b(trials).to_csv(args.out_dir / "B_pressure_cue_tradeoff.csv", index=False)
    table_d(trials).to_csv(args.out_dir / "D_correlations.csv", index=False)

    cal = p["cal"]
    print(f"Participant {p['pid']}  mass {p['mass']} kg  BW {p['bw']:.1f} N")
    print("Scale calibration (actual vs target):")
    print(cal.groupby("level", sort=False).agg(target_bw=("target_bw", "first"),
                                               mean_kg=("actual_kg", "mean"),
                                               mean_force_n=("force_n", "mean"),
                                               mean_bw=("actual_bw", "mean")).round(3).to_string())
    if est is None:
        print("No calibration fit yet: enter the EMG RMS of the calibration holds (ch1–8).")
    else:
        print(f"Estimator: {est.muscle}  m={est.slope_mvc_per_n:.5f} %MVC/N  "
              f"b={est.intercept_mvc:.3f}  R²={est.r2:.2f}")
    if args.write_workbook:
        write_pole_force_to_workbook(p, trials)
    print(f"Outputs written to {args.out_dir}")


if __name__ == "__main__":
    main()
