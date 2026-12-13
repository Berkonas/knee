"""Assemble every result table from the processed recordings."""
from __future__ import annotations

import numpy as np
import pandas as pd


import calibration as cal
import stats_descriptive as st
from config import CONDITIONS, LOWER, TERRAINS, UPPER, Participant

OK = cal.OK
PRIMARY = "rms_uv"
METRICS = ["rms_uv", "rms_median_uv", "p95_uv", "peak_uv", "arv_uv", "iemg_cycle_uvs", "active_pct",
           "active_s_cycle", "cycle_rms_cv_pct"]
SENS_VARIANTS = {"Primary (20-450 Hz, regular cycles)": "rms_uv", "High-pass 10 Hz": "rms_hp10_uv",
                 "High-pass 30 Hz": "rms_hp30_uv", "Whole movement window": "rms_window_uv",
                 "Middle 50 % of window": "rms_mid50_uv", "Noise-floor subtracted": "rms_denoised_uv",
                 "Median of cycle RMS": "rms_median_uv"}


def inventory_table(res) -> pd.DataFrame:
    inv = res["inventory"]
    loc = inv[inv.kind == "locomotion"]
    rows = []
    for t in TERRAINS:
        for c in CONDITIONS:
            g = loc[(loc.terrain == t) & (loc.condition == c)]
            rows.append(dict(block="Locomotion", terrain=t, condition=c, session=g.session.iloc[0] if len(g) else "",
                             n_trials=len(g), files=", ".join(f"Rep {r}" for r in sorted(g.rep))))
    calb = inv[inv.kind == "calibration"]
    for c in ["No force", "Medium force", "High force"]:
        g = calb[calb.condition == c]
        rows.append(dict(block="Instructed pole effort", terrain="Flat", condition=c, session="2026-12-02",
                         n_trials=len(g), files=", ".join(f"Rep {r}" for r in sorted(g.rep))))
    rows.append(dict(block="Static scale push (EMG)", terrain="-", condition="Scale push", session="2026-12-02",
                     n_trials=int((inv.kind == "scale").sum()), files="Rep 1"))
    mvc = res["mvc"]
    for (mus, ses), g in mvc.groupby(["muscle", "mvc_session"], sort=False):
        rows.append(dict(block="MVC", terrain="-", condition=mus, session=ses, n_trials=len(g),
                         files=f"{int((g.status != 'empty export (all zeros)').sum())} with signal"))
    return pd.DataFrame(rows)


def sensor_table(p: Participant) -> pd.DataFrame:
    mvc = {s.code: s for s in p.mvc_sources}
    rows = []
    for m in p.muscles:
        s = mvc.get(m.code)
        rows.append(dict(code=m.code, muscle=m.name, region=m.region, locomotion_sensor=m.sensor,
                         mvc_sensor=s.sensor if s else np.nan, mvc_session=s.session if s else "none",
                         mvc_test=s.test if s else "none", note=m.note))
    for s, why in p.unmapped_sensors.items():
        rows.append(dict(code=f"S{s}", muscle=f"Sensor {s}", region="Not analysed", locomotion_sensor=s,
                         mvc_sensor=np.nan, mvc_session="", mvc_test="", note=why))
    return pd.DataFrame(rows)


def quality_tables(res):
    ch = res["channels"]
    ch = ch[ch.kind.isin(["locomotion", "calibration"])]
    mapped = ch[ch.region != "Unmapped"]
    q = mapped.assign(usable=mapped.status.isin(OK)).groupby(["muscle", "session"], sort=False).agg(
        recorded=("usable", "size"), usable=("usable", "sum"),
        salvaged=("status", lambda s: int((s == "ok (clean cycles only)").sum())),
        median_clip_pct=("clip_pct", "median"), median_mdf_hz=("mdf_hz", "median"),
        median_noise_uv=("noise_floor_uv", "median"), median_snr_db=("snr_db", "median")).reset_index()
    excl = ch[~ch.status.isin(OK)][["session", "trial_id", "file", "muscle", "sensor", "status",
                                    "exclusion_reason", "clip_pct", "p5_rms_uv", "mdf_all_hz"]]
    reasons = (mapped[~mapped.status.isin(OK)].groupby(["muscle", "session"]).exclusion_reason
               .agg(lambda s: "; ".join(sorted(set(r.split(":")[0] for r in s)))))
    q["exclusion_reason"] = [reasons.get((m, s), "") for m, s in zip(q.muscle, q.session)]
    return q, excl.reset_index(drop=True)


def mvc_tables(res, loc: pd.DataFrame):
    mvc = res["mvc"]
    rows = []
    for mus, g in mvc.groupby("muscle", sort=False):
        v = g.peak500_uv.dropna().sort_values(ascending=False).to_numpy()
        ref = float(v[0]) if len(v) else np.nan
        diff = float(100 * (v[0] - v[1]) / v[0]) if len(v) >= 2 else np.nan
        lp = loc[loc.muscle == mus]
        p95 = lp.groupby("session").p95_uv.max()
        same = g.mvc_session.iloc[0] in set(lp.session)
        loc_max_pct = 100 * lp.p95_uv.max() / ref if len(lp) and ref else np.nan
        issues = []
        if len(v) < 2:
            issues.append("one usable trial")
        if np.isfinite(diff) and diff > 10:
            issues.append(f"best two trials differ by {diff:.0f} %")
        if not same:
            issues.append("different session from locomotion")
        if np.isfinite(loc_max_pct) and loc_max_pct > 100:
            issues.append(f"locomotion envelope reaches {loc_max_pct:.0f} % of MVC")
        if not len(lp):
            issues.append("no locomotion channel")
        rows.append(dict(muscle=mus, mvc_session=g.mvc_session.iloc[0], mvc_test=g.mvc_test.iloc[0],
                         trials_with_signal=len(v), trials_recorded=len(g), mvc_uv=ref,
                         trial_values_uv="; ".join(f"{x:.1f}" for x in g.peak500_uv.dropna()),
                         best_two_diff_pct=diff, locomotion_p95_max_uv=lp.p95_uv.max() if len(lp) else np.nan,
                         locomotion_p95_max_pct_mvc=loc_max_pct,
                         locomotion_sessions_p95=", ".join(f"{s}: {x:.0f}" for s, x in p95.items()),
                         reliable=not issues, issues="; ".join(issues) if issues else "none"))
    return pd.DataFrame(rows)


def run(res: dict, p: Participant) -> dict:
    T = {}
    ch, tr = res["channels"], res["trials"]
    loc = ch[(ch.kind == "locomotion") & ch.status.isin(OK) & ch.region.ne("Unmapped")].copy()
    loc = loc.merge(tr[["file", "cycle_time_s", "cadence_cycles_min", "n_regular_cycles", "movement_s"]],
                    on="file", how="left")
    # within-terrain normalisation: % of the no-pole mean of the same terrain and muscle
    np_mean = loc[loc.condition == "No poles"].groupby(["terrain", "muscle"])[PRIMARY].mean()
    loc["pct_of_nopole"] = 100 * loc[PRIMARY] / [np_mean.get((t, m), np.nan) for t, m in zip(loc.terrain, loc.muscle)]
    npi = loc[loc.condition == "No poles"].groupby(["terrain", "muscle"])["iemg_cycle_uvs"].mean()
    loc["iemg_pct_of_nopole"] = 100 * loc.iemg_cycle_uvs / [npi.get((t, m), np.nan) for t, m in zip(loc.terrain, loc.muscle)]
    T["mvc_reliability"] = mvc_tables(res, loc)
    mvc_ref = T["mvc_reliability"].set_index("muscle")
    loc["pct_mvc"] = 100 * loc[PRIMARY] / loc.muscle.map(mvc_ref.mvc_uv)
    loc["mvc_reliable"] = loc.muscle.map(mvc_ref.reliable).fillna(False)
    T["trial_metrics"] = st.ordered(loc).sort_values(["terrain", "muscle", "condition", "rep"])
    T["inventory"] = inventory_table(res)
    T["sensors"] = sensor_table(p)
    T["channel_quality"], T["exclusions"] = quality_tables(res)
    T["mvc_trials"] = res["mvc"]
    # descriptive summaries
    T["summary"] = pd.concat([st.describe(loc, ["terrain", "muscle", "region", "condition"], m) for m in METRICS
                              + ["pct_of_nopole", "pct_mvc"]], ignore_index=True)
    T["contrasts"] = pd.concat([st.contrasts(loc, m) for m in ["rms_uv", "p95_uv", "iemg_cycle_uvs",
                                                               "active_pct"]], ignore_index=True)
    # cadence and duration (trial level)
    tl = tr[tr.kind == "locomotion"].copy()
    tl["muscle"] = "-"
    T["cadence_trials"] = st.ordered(tl).sort_values(["terrain", "condition", "rep"])
    T["cadence_summary"] = pd.concat([st.describe(tl, ["terrain", "condition"], m) for m in
                                      ["cycle_time_s", "cadence_cycles_min", "n_regular_cycles", "movement_s",
                                       "cycle_time_cv_pct"]], ignore_index=True)
    T["cadence_contrasts"] = pd.concat([st.contrasts(tl, m, keys=("terrain",)) for m in
                                        ["cycle_time_s", "cadence_cycles_min"]], ignore_index=True)
    # sensitivity of the pole effect to processing choices
    sens = []
    for lab, col in SENS_VARIANTS.items():
        if col in loc:
            c = st.contrasts(loc.dropna(subset=[col]), col)
            sens.append(c.assign(variant=lab))
    T["sensitivity"] = pd.concat(sens, ignore_index=True)
    T["repetition_trend"] = st.repetition_trend(loc, PRIMARY)
    # timing / dropout diagnostics
    tm = res["timing"]
    T["timing"] = tm
    # calibration
    cw = cal.instructed_walks(ch, tr)
    T["effort_walks"] = cw
    T["effort_response"] = cal.effort_response(cw)
    T["body_mass"] = cal.body_mass_reconciliation(p)
    T["scale_single_pole"] = cal.scale_single_pole(p)
    from emg_io import read_workbook_scale
    T["scale_two_poles"] = cal.scale_two_poles(p, read_workbook_scale(p))
    resp = T["effort_response"]
    detect = resp[resp.monotonic & (resp.region == "Upper extremity")].muscle.tolist()
    T["scale_emg"], res["_scale_trace"] = cal.scale_emg(res, p, detect)
    return T


__all__ = ["run", "LOWER", "UPPER"]
