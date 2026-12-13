"""One row per trial with every final outcome (video, EMG, model), and the condition summary.

Outputs
  data/trial_results.csv       one row per trial (38 trials), all outcomes used in the figures and RESULTS.md
  data/condition_summary.csv   per terrain x condition x outcome: n, mean, SD, CV, difference vs no poles,
                               separation (summary.condition_table)
  data/pole_tracking.csv       pole-contact classification per trial and pole
  data/model_scenarios.csv     knee-model outcomes per trial under every load-sharing rule and pole force
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import mechanics as me
import summary as su
from config import DATA_DIR, P01

BM = P01.body_mass_workbook_kg
R_PT = 0.045
EMG_MUSCLES = ["VM", "VL", "BF", "TRI", "BBM", "BBL", "DEL", "UT", "CP"]

OUTCOMES = {
    # key: (label, unit, evidence type)
    "cadence_steps_min": ("Cadence", "steps/min", "video measurement"),
    "stride_s": ("Stride time", "s", "video measurement"),
    "stance_s": ("Stance time", "s", "video measurement"),
    "double_support_s": ("Double-support time per stance", "s", "video measurement"),
    "task_s": ("Task duration (whole staircase/ramp)", "s", "video measurement"),
    "knee_at_contact": ("Knee flexion at foot contact", "deg", "video measurement"),
    "knee_loading_peak": ("Knee flexion, loading response (first 40 % of stance)", "deg", "video measurement"),
    "knee_stance_peak": ("Peak knee flexion in stance", "deg", "video measurement"),
    "knee_end_single_support": ("Knee flexion at end of single support", "deg", "video measurement"),
    "knee_swing_peak": ("Peak knee flexion in swing", "deg", "video measurement"),
    "knee_flex_vel_peak_stance": ("Peak knee flexion velocity in stance", "deg/s", "video measurement"),
    "trunk_lean_mean": ("Trunk forward lean", "deg", "video measurement"),
    "VM_rms_task": ("Vastus medialis RMS (task window)", "uV", "EMG measurement"),
    "VM_rms_cycles": ("Vastus medialis RMS (regular cycles)", "uV", "EMG measurement"),
    "VM_iemg_stride": ("Vastus medialis iEMG per stride", "uV s", "calculated from EMG + video"),
    "VM_iemg_task": ("Vastus medialis iEMG per descent", "uV s", "calculated from EMG + video"),
    "moment_peak_0": ("Peak knee extensor moment, posture only (0 % BW pole force)", "N m/kg", "model"),
    "moment_peak_10": ("Peak knee extensor moment, 10 % BW per planted pole", "N m/kg", "model"),
    "moment_peak_0_min": ("Peak knee moment, posture only: lowest load-sharing rule", "N m/kg", "model"),
    "moment_peak_0_max": ("Peak knee moment, posture only: highest load-sharing rule", "N m/kg", "model"),
    "impulse_0": ("Knee extensor angular impulse per stance, posture only", "N m s/kg", "model"),
    "impulse_10": ("Knee extensor angular impulse per stance, 10 % BW", "N m s/kg", "model"),
    "neg_work_10": ("Energy absorbed at the knee per stance (magnitude of negative work), 10 % BW", "J/kg", "model"),
    "pt_force_10_bw": ("Equivalent patellar-tendon force at peak, 10 % BW", "x BW", "model"),
    "lever_at_peak_0": ("Knee-to-GRF moment arm at peak, posture only", "m", "model geometry"),
    "pole_support_10": ("Mean vertical pole support in stance at 10 % BW per planted pole", "% BW", "model"),
}


def _median_by_trial(st, assumption, pct, side=None, cols=None):
    g = me.primary_stances(st, leg=side)
    return me.trial_values(g, assumption, pct=pct)


def build():
    st = pd.read_csv(DATA_DIR / "stances.csv")
    ew = pd.read_csv(DATA_DIR / "emg_windows.csv")
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv")
    man = man[man.status == "analysed"]
    prim = me.primary_stances(st)
    base = me.trial_values(prim, "nominal", pct=None).set_index("trial_id")
    t0 = me.trial_values(prim, "nominal", pct=0.0).set_index("trial_id")
    rows = []
    for _, m in man.iterrows():
        tid = m.trial_id
        if tid not in base.index:
            continue
        b, z = base.loc[tid], t0.loc[tid]
        r = dict(trial_id=tid, terrain=m.terrain, condition=m.condition, rep=m.rep, video=m.video,
                 emg_file=m.emg_file, primary_leg=b.side, n_stances=b.n_stances, n_traverses=b.n_traverses)
        for k in ("stance_s", "double_support_s", "knee_at_contact", "knee_loading_peak", "knee_stance_peak",
                  "knee_end_single_support", "knee_swing_peak", "knee_flex_vel_peak_stance", "trunk_lean_mean",
                  "left_elbow_flexion_mean", "right_elbow_flexion_mean", "left_shoulder_flexion_mean",
                  "right_shoulder_flexion_mean", "pole_left_incl_deg", "pole_right_incl_deg",
                  "fb_ay_rms_g", "fb_resid_x_com_rms_pct_bw", "fb_resid_x_vertical_rms_pct_bw",
                  "fb_resid_y_static_rms_pct_bw"):
            r[k] = b.get(k, np.nan)
        # stride / cadence from consecutive contacts of the primary leg within a traverse
        g = prim[(prim.trial_id == tid) & (prim.assumption == "nominal")].drop_duplicates(["traverse", "stance"])
        d = [x for _, h in g.groupby("traverse") for x in np.diff(np.sort(h.t_start_s.to_numpy()))]
        r["stride_s"] = float(np.median(d)) if d else np.nan
        r["cadence_steps_min"] = 120 / r["stride_s"] if d else np.nan
        r["task_s"] = m.end_s - m.start_s if m.terrain != "Flat" else np.nan
        # model
        r["moment_peak_0"] = z.moment_peak_nm / BM
        r["moment_peak_10"] = b.moment_peak_nm / BM
        r["impulse_0"] = z.impulse_nms / BM
        r["impulse_10"] = b.impulse_nms / BM
        r["neg_work_10"] = abs(b.neg_work_j) / BM
        r["pt_force_10_bw"] = b.pt_force_peak_n * 0.045 / R_PT / (BM * 9.81)
        r["lever_at_peak_0"] = np.nan
        r["pole_support_10"] = b.pole_support_pct_bw
        sc = []
        for a in ("nominal", "share=linear", "share=smooth", "share=full"):
            v = me.trial_values(prim[prim.trial_id == tid], a, pct=0.0)
            sc.append(v.moment_peak_nm.iloc[0] / BM if len(v) else np.nan)
        r["moment_peak_0_min"], r["moment_peak_0_max"] = np.nanmin(sc), np.nanmax(sc)
        # EMG
        e = ew[(ew.file == m.emg_file)]
        for mus in EMG_MUSCLES:
            em = e[e.muscle == mus]
            task = em[(em.window == "task") & (em.shift_s == 0)]
            cyc = em[em.window == "cycles"]
            r[f"{mus}_rms_task"] = task.rms_uv.iloc[0] if len(task) else np.nan
            r[f"{mus}_rms_cycles"] = cyc.rms_uv.iloc[0] if len(cyc) else np.nan
            r[f"{mus}_noise_floor"] = em.noise_floor_uv.iloc[0] if len(em) else np.nan
            if len(task):
                r[f"{mus}_iemg_stride"] = task.iemg_stride_uvs.iloc[0]
                r[f"{mus}_iemg_task"] = task.iemg_task_uvs.iloc[0] if m.terrain != "Flat" else np.nan
                sh = em[(em.window == "task")]
                r[f"{mus}_rms_task_shift_min"] = sh.rms_uv.min()
                r[f"{mus}_rms_task_shift_max"] = sh.rms_uv.max()
            for wname in ("whole", "movement", "mid50", "task_hp10", "task_hp30", "stance"):
                ww = em[em.window == wname]
                r[f"{mus}_rms_{wname}"] = ww.rms_uv.iloc[0] if len(ww) else np.nan
        r["sync_confidence"] = e.sync_confidence.iloc[0] if len(e) else ""
        rows.append(r)
    tr = pd.DataFrame(rows)
    # arm model and pole tracking
    arm = st[st.assumption.str.startswith("arm_")]
    arm = arm.assign(arm=arm.assumption.str.replace("arm_", ""))
    arm = me.primary_stances(arm.assign(poles_in_use=arm.poles_in_use if "poles_in_use" in arm else True))
    a = arm.groupby(["trial_id", "arm"])[["arm_elbow_moment_pole_nm", "arm_elbow_moment_weight_nm",
                                          "arm_shoulder_moment_pole_nm", "arm_shoulder_moment_weight_nm",
                                          "arm_elbow_pole_lever_m", "arm_shoulder_pole_lever_m"]].median().unstack("arm")
    a.columns = [f"{c}_{s}" for c, s in a.columns]
    tr = tr.merge(a, left_on="trial_id", right_index=True, how="left")
    nom = prim[prim.assumption == "nominal"].drop_duplicates(["trial_id", "traverse", "side", "stance"])
    pt = []
    for (tid, cond), g in nom.groupby(["trial_id", "condition"]):
        if cond == "No poles":
            continue
        for pole in ("left", "right"):
            c = g[f"pole_{pole}"].value_counts()
            n = len(g)
            pt.append(dict(trial_id=tid, pole=pole, n_stances=n,
                           detected_contact=int(sum(v for k, v in c.items() if k.startswith("detected contact"))),
                           detected_no_contact=int(sum(v for k, v in c.items()
                                                       if k.startswith("detected no contact"))),
                           from_front_view=int(sum(v for k, v in c.items() if "front view" in k)),
                           unknown=int(c.get("unknown", 0) + c.get("not tracked", 0)),
                           tip_coverage_mean=float(g[f"pole_{pole}_tip_coverage"].mean())))
    pt = pd.DataFrame(pt)
    pt["known_pct"] = 100 * (pt.detected_contact + pt.detected_no_contact) / pt.n_stances
    known = pt.groupby("trial_id").known_pct.mean()
    tr["pole_timing_known_pct"] = tr.trial_id.map(known)
    tr.to_csv(DATA_DIR / "trial_results.csv", index=False, float_format="%.6g")
    pt.to_csv(DATA_DIR / "pole_tracking.csv", index=False, float_format="%.4g")
    # condition summary
    cs = []
    for k, (lab, unit, ev) in OUTCOMES.items():
        if k in tr and tr[k].notna().any():
            t = su.condition_table(tr, k, label=k)
            t.insert(2, "label", lab)
            t.insert(3, "unit", unit)
            t.insert(4, "evidence", ev)
            cs.append(t)
    for mus in EMG_MUSCLES:
        for v in (f"{mus}_rms_task", f"{mus}_iemg_stride", f"{mus}_iemg_task"):
            if v in tr and tr[v].notna().any() and v not in OUTCOMES:
                t = su.condition_table(tr, v, label=v)
                t.insert(2, "label", v.replace("_", " "))
                t.insert(3, "unit", "uV" if "rms" in v else "uV s")
                t.insert(4, "evidence", "EMG measurement" if "rms" in v else "calculated from EMG + video")
                cs.append(t)
    cs = pd.concat(cs, ignore_index=True)
    cs.to_csv(DATA_DIR / "condition_summary.csv", index=False, float_format="%.5g")
    # model scenarios per trial
    ms = []
    for a in ("nominal", "share=linear", "share=smooth", "share=full", "grf=vertical", "cop=0.3", "cop=0.7",
              "support=dynamic", "unknown=planted", "body_mass=63.05"):
        for pct in (0.0, 5.0, 10.0, 15.0):
            v = me.trial_values(prim, a, pct=pct)
            if len(v):
                v = v[(v.condition != "No poles") | (pct == 0.0) | True]
                ms.append(v.assign(assumption=a, pole_pct_bw=pct)[["trial_id", "terrain", "condition", "rep",
                                                                   "assumption", "pole_pct_bw", "moment_peak_nm",
                                                                   "impulse_nms", "neg_work_j", "pole_support_pct_bw",
                                                                   "moment_ss_peak_nm", "n_stances"]])
    ms = pd.concat(ms, ignore_index=True)
    for c in ("moment_peak_nm", "impulse_nms", "neg_work_j", "moment_ss_peak_nm"):
        ms[c.replace("_nm", "_nm_kg").replace("_nms", "_nms_kg").replace("_j", "_j_kg")] = ms[c] / np.where(
            ms.assumption == "body_mass=63.05", 63.05, BM)
    ms.to_csv(DATA_DIR / "model_scenarios.csv", index=False, float_format="%.5g")
    order_checks(tr)
    return tr, cs, pt, ms


ORDER_OUTCOMES = ["cadence_steps_min", "knee_flex_vel_peak_stance", "VM_rms_task", "TRI_rms_task", "moment_peak_10",
                  "neg_work_10", "task_s"]


def order_checks(tr: pd.DataFrame) -> None:
    """Trial-order check and leave-one-out sensitivity.

    data/trial_order_check.csv: within each terrain, Spearman correlation between the chronological order of the
    pole trials and each outcome (a drift / learning / fatigue check; the no-pole trials were always recorded
    first on the stairs and the ramp, so condition and order are partly confounded), plus the condition order.
    data/leave_one_out.csv: % change vs no poles with each no-pole trial left out in turn."""
    from scipy.stats import spearmanr
    vm = pd.read_csv(DATA_DIR / "video_manifest.csv").set_index("video")
    t = tr.copy()
    t["created"] = pd.to_datetime(t.video.map(vm.created_local))
    t = t.sort_values(["terrain", "created", "rep"])
    t["order"] = t.groupby("terrain").cumcount()
    rows = []
    for v in ORDER_OUTCOMES:
        for terr, g in t.groupby("terrain"):
            p = g[g.condition != "No poles"]
            if p[v].notna().sum() < 4:
                continue
            r = spearmanr(p.order, p[v], nan_policy="omit")
            rows.append(dict(outcome=v, terrain=terr, condition_order=" > ".join(dict.fromkeys(g.condition)),
                             rho_order_pole_trials=r.statistic, p_value=r.pvalue, n=int(p[v].notna().sum()),
                             nopole_values_in_order="; ".join(f"{x:.3g}" for x in g[g.condition == "No poles"][v])))
    pd.DataFrame(rows).to_csv(DATA_DIR / "trial_order_check.csv", index=False, float_format="%.3g")
    loo = pd.concat([su.leave_one_out(tr, v).assign(outcome=v) for v in ORDER_OUTCOMES if v in tr],
                    ignore_index=True)
    loo.to_csv(DATA_DIR / "leave_one_out.csv", index=False, float_format="%.3g")


if __name__ == "__main__":
    tr, cs, pt, ms = build()
    print(len(tr), "trials;", len(cs), "summary rows;", len(ms), "scenario rows")
