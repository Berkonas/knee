"""Stance-by-stance kinematics and model mechanics for every analysed trial (knee_model applied to the video).

Analysis units
  Stairs, ramp      one descent window per video (video_analysis.descent_task_window).
  Level walking     every straight-line traverse of every repetition (video_analysis.all_traverses), each tracked
                    separately; stances that start in the first or end in the last 0.5 s of a traverse
                    (gait initiation, slowing before the turn) are dropped. Traverses are pooled within their
                    repetition, so one repetition = one trial value (traverses are not independent trials).
Leg
  Every complete stance of both legs is analysed and labelled near/far (camera side). Primary leg per terrain:
  ramp = right (EMG side, facing the camera); stairs = left (facing the camera; the right, EMG-side leg is the
  far leg and is reported as a secondary result); level walking = right leg, traverses in which it faces the
  camera.
Outputs (data/): stances.csv (one row per stance x assumption set), traverses.csv, mechanics_trials.csv.
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd

import front_view as fv
import knee_model as km
import video_analysis as va
from config import COND_SHORT, DATA_DIR, P01, POSE_DIR, VIDEO_TRIALS

COND_LONG = {v: k for k, v in COND_SHORT.items()}
EDGE_S = 0.5
warnings.filterwarnings("ignore", category=RuntimeWarning)

# assumption sets: nominal + one-at-a-time departures (all with 10 % BW per planted pole unless stated)
NOMINAL = dict(share="com_lever", grf="com", cop_frac=0.5, support="static", unknown="absent")
VARIANTS = [("nominal", {})] + [
    (f"share={s}", dict(share=s)) for s in ("linear", "smooth", "full")] + [
    ("grf=vertical", dict(grf="vertical")), ("cop=0.3", dict(cop_frac=0.3)), ("cop=0.7", dict(cop_frac=0.7)),
    ("support=dynamic", dict(support="dynamic")), ("unknown=planted", dict(unknown="planted"))]


def phase_kinematics(w: km.Window, side: str, i0: int, i1: int, nxt: int | None) -> dict:
    """Knee kinematics of one stance, split into phases (deg, deg/s). nxt = index of the next contact of the same
    foot (end of swing) or None."""
    kf = w.kin.angles[f"{side}_knee_flexion"]
    vel = np.gradient(kf, 1 / w.fs)
    other = "left" if side == "right" else "right"
    st = kf[i0:i1 + 1]
    n = len(st)
    ss = (w.contact[side] & ~w.contact[other])[i0:i1 + 1]
    ds = (w.contact[side] & w.contact[other])[i0:i1 + 1]
    lr = st[: max(2, int(0.4 * n))]
    out = dict(knee_at_contact=float(st[0]), knee_loading_peak=float(np.nanmax(lr)),
               knee_stance_peak=float(np.nanmax(st)), knee_stance_peak_pct=float(100 * np.nanargmax(st) / max(n - 1, 1)),
               knee_at_toe_off=float(st[-1]),
               knee_end_single_support=float(st[np.flatnonzero(ss)[-1]]) if ss.any() else np.nan,
               knee_flex_vel_peak_stance=float(np.nanmax(vel[i0:i1 + 1])),
               knee_flex_vel_peak_ss=float(np.nanmax(vel[i0:i1 + 1][ss])) if ss.any() else np.nan,
               initial_ds_s=float(np.argmax(~ds) / w.fs) if ds[0] else 0.0,
               stance_valid_frac=float(np.isfinite(st).mean()))
    out["knee_swing_peak"] = float(np.nanmax(kf[i1:nxt + 1])) if nxt is not None and nxt > i1 + 2 else np.nan
    el = {a: w.kin.angles[f"{a}_elbow_flexion"][i0:i1 + 1] for a in ("left", "right")}
    sh = {a: w.kin.angles[f"{a}_shoulder_flexion"][i0:i1 + 1] for a in ("left", "right")}
    for a in ("left", "right"):
        out[f"{a}_elbow_flexion_mean"] = float(np.nanmean(el[a]))
        out[f"{a}_shoulder_flexion_mean"] = float(np.nanmean(sh[a]))
        ang = w.pole_dir.get(a)
        if ang is not None:
            u = ang[i0:i1 + 1]
            out[f"pole_{a}_incl_deg"] = float(np.nanmedian(np.degrees(np.arctan2(-u[:, 0], u[:, 1]))))
            out[f"pole_{a}_tip_coverage"] = float(w.pole_cov[a][i0:i1 + 1].mean())
    out["trunk_lean_mean"] = float(np.nanmean(w.kin.angles["trunk_lean"][i0:i1 + 1]))
    return out


def window_rows(w: km.Window, base: dict, legs, uses_poles: bool, edge_s: float = 0.0) -> list[dict]:
    rows = []
    cop0 = 0.5 if base["terrain"] == "Stairs" else "progress"
    nominal = dict(NOMINAL, cop_frac=cop0)
    vis = {s: w.kin.quality.get(f"{s}_mean_visibility", 0) for s in ("left", "right")}
    near = max(vis, key=vis.get)
    for side in legs:
        sts = w.stances(side)
        starts = [c.start_i for c in w.gait.contacts.get(side, [])]
        for k, (i0, i1) in enumerate(sts):
            if w.t[i0] - w.t[0] < edge_s or w.t[-1] - w.t[i1] < edge_s:
                continue
            later = [s for s in starts if s > i1]
            ph = phase_kinematics(w, side, i0, i1, later[0] if later else None)
            fb = km.force_balance(w, side, i0, i1, P01.body_mass_workbook_kg, cop0)
            r0 = dict(base, side=side, near_side=side == near, stance=k, t_start_s=float(w.t[i0]),
                      t_end_s=float(w.t[i1]), walk_direction=int(w.kin.direction), scale_m_per_px=w.scale, **ph,
                      **{f"fb_{kk}": v for kk, v in fb.items()})
            pcts = km.POLE_PCT if uses_poles else (0.0,)
            for pct in pcts:
                for vname, var in VARIANTS:
                    if vname != "nominal" and pct != 10.0 and not (not uses_poles and pct == 0.0) \
                            and not (vname.startswith("share=") and pct == 0.0):
                        continue
                    if vname == "unknown=planted" and not uses_poles:
                        continue
                    kw = dict(nominal, **var)
                    o = km.stance_outcomes(w, side, i0, i1, P01.body_mass_workbook_kg, pct, **kw)
                    rows.append(dict(r0, pole_pct_bw=pct, assumption=vname, **o))
            # equivalent-patellar-tendon-force moment-arm range and the alternative body mass (nominal, 10 %/0 %)
            pct = 10.0 if uses_poles else 0.0
            for bm in (63.05,):
                o = km.stance_outcomes(w, side, i0, i1, bm, pct, **nominal)
                rows.append(dict(r0, pole_pct_bw=pct, assumption="body_mass=63.05", **o))
            # arm moments at a standardised 10 % BW axial pole force (both arms)
            if uses_poles:
                for arm in ("left", "right"):
                    ao = km.arm_outcomes(w, arm, i0, i1, P01.body_mass_workbook_kg,
                                         0.10 * P01.body_mass_workbook_kg * km.G)
                    if ao:
                        rows.append(dict(r0, pole_pct_bw=10.0, assumption=f"arm_{arm}",
                                         **{f"arm_{kk}": v for kk, v in ao.items() if kk != "arm"}))
    return rows


def run(verbose: bool = True) -> dict:
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv").set_index("trial_id")
    trav_meta = json.loads((POSE_DIR / "passes" / "traverses.json").read_text())
    rows, trav_rows = [], []
    for vid, date, terrain, cs, stem, reps, front in VIDEO_TRIALS:
        cond = COND_LONG[cs]
        uses = cs != "NP"
        if terrain in ("Stairs", "Ramp"):
            tid = f"{terrain}_{cs}_R{reps[0]}"
            if tid not in man.index or man.loc[tid, "status"] != "analysed":
                continue
            r = man.loc[tid]
            ps, poles = va.load_pose(vid)
            w = km.Window(ps, poles, r.start_s, r.end_s, P01)
            if uses:
                fv.augment(w, tid)
            base = dict(trial_id=tid, terrain=terrain, condition=cond, rep=reps[0], video=vid, traverse=0)
            rows += window_rows(w, base, ("left", "right"), uses)
            if verbose:
                print(f"  {tid:<16s} {len(rows):6d} rows", flush=True)
            continue
        for tr in trav_meta.get(vid, []):
            rep = reps[tr["rep_index"] - 1]
            tid = f"{terrain}_{cs}_R{rep}"
            ps, poles = va.load_pose(vid, f"passes/t{tr['start_s']:.1f}")
            try:
                w = km.Window(ps, poles, tr["start_s"], tr["end_s"], P01)
            except ValueError as e:
                trav_rows.append(dict(trial_id=tid, video=vid, traverse=tr["traverse"], start_s=tr["start_s"],
                                      status=f"not analysable: {e}"))
                continue
            el = np.nanmedian(np.r_[w.kin.angles["left_elbow_flexion"], w.kin.angles["right_elbow_flexion"]])
            cov = {a: float(w.pole_cov[a].mean()) for a in w.pole_cov}
            poles_in_use = bool(el > 50) if uses else False
            vis = {s: w.kin.quality.get(f"{s}_mean_visibility", 0) for s in ("left", "right")}
            trav_rows.append(dict(trial_id=tid, terrain=terrain, condition=cond, rep=rep, video=vid,
                                  rep_index=tr["rep_index"], traverse=tr["traverse"], n_traverses=tr["n_traverses"],
                                  start_s=tr["start_s"], end_s=tr["end_s"], duration_s=tr["end_s"] - tr["start_s"],
                                  direction=tr["direction"], near_side=max(vis, key=vis.get),
                                  elbow_flexion_median=float(el), poles_in_use=poles_in_use,
                                  pole_left_coverage=cov.get("left", np.nan), pole_right_coverage=cov.get("right", np.nan),
                                  pct_interpolated=w.kin.quality.get("pct_interpolated"),
                                  n_right_contacts=len(w.gait.contacts.get("right", [])),
                                  n_left_contacts=len(w.gait.contacts.get("left", [])), status="analysed"))
            base = dict(trial_id=tid, terrain=terrain, condition=cond, rep=rep, video=vid, traverse=tr["traverse"],
                        poles_in_use=poles_in_use)
            rows += window_rows(w, base, ("left", "right"), uses, edge_s=EDGE_S)
            if verbose:
                print(f"  {tid:<16s} traverse {tr['traverse']} ({tr['start_s']:.1f} s) elbow {el:.0f} deg "
                      f"near {max(vis, key=vis.get)}  {len(rows):6d} rows", flush=True)
    st = pd.DataFrame(rows)
    tv = pd.DataFrame(trav_rows)
    st.to_csv(DATA_DIR / "stances.csv", index=False, float_format="%.6g")
    tv.to_csv(DATA_DIR / "traverses.csv", index=False, float_format="%.6g")
    return dict(stances=st, traverses=tv)


PRIMARY_LEG = {"Stairs": "left", "Ramp": "right", "Flat": "right"}


def primary_stances(st: pd.DataFrame, leg: str | None = None, near_only_flat: bool = True) -> pd.DataFrame:
    """Stances used for the primary trial values: primary leg of the terrain; level walking: traverses with the
    poles in use (pole conditions) and the analysed leg facing the camera."""
    out = []
    for terr, g in st.groupby("terrain"):
        side = leg or PRIMARY_LEG[terr]
        g = g[g.side == side]
        if terr == "Flat":
            if near_only_flat:
                g = g[g.near_side]
            g = g[(g.condition == "No poles") | (g.poles_in_use.astype(bool))]
        out.append(g)
    return pd.concat(out, ignore_index=True)


TRIAL_VARS = ["stance_s", "single_support_s", "double_support_s", "knee_at_contact", "knee_loading_peak",
              "knee_stance_peak", "knee_stance_peak_pct", "knee_at_toe_off", "knee_end_single_support",
              "knee_flex_vel_peak_stance", "knee_flex_vel_peak_ss", "knee_swing_peak", "initial_ds_s",
              "moment_peak_nm", "moment_mean_nm", "moment_ss_peak_nm", "moment_ss_mean_nm", "lever_ss_mean_m",
              "lever_ss_at_peak_m", "knee_cop_dx_ss_mean_m", "impulse_nms", "neg_work_j", "power_abs_peak_w",
              "pt_force_peak_n", "pt_force_ss_peak_n", "pole_support_pct_bw", "pole_support_ss_pct_bw",
              "trunk_lean_mean", "left_elbow_flexion_mean", "right_elbow_flexion_mean",
              "left_shoulder_flexion_mean", "right_shoulder_flexion_mean", "pole_left_incl_deg", "pole_right_incl_deg",
              "fb_ay_rms_g", "fb_resid_x_com_rms_pct_bw", "fb_resid_x_vertical_rms_pct_bw", "fb_resid_y_static_rms_pct_bw",
              "fb_fx_com_rms_pct_bw"]


def trial_values(st: pd.DataFrame, assumption: str = "nominal", pct=None) -> pd.DataFrame:
    """Median over the stances of each trial (one value per trial), for one assumption set. pct=None: 10 % BW per
    planted pole for pole trials (0 for no poles); a number: that pole force for every trial."""
    g = st[st.assumption == assumption]
    if pct is None:
        g = g[((g.condition == "No poles") & (g.pole_pct_bw == 0)) | ((g.condition != "No poles") & (g.pole_pct_bw == 10))]
    else:
        g = g[(g.pole_pct_bw == pct) | ((g.condition == "No poles") & (g.pole_pct_bw == 0))]
    keys = ["trial_id", "terrain", "condition", "rep", "side"]
    cols = [c for c in TRIAL_VARS if c in g]
    agg = g.groupby(keys)[cols].median()
    agg["n_stances"] = g.groupby(keys).size()
    agg["n_traverses"] = g.groupby(keys).traverse.nunique()
    return agg.reset_index()


if __name__ == "__main__":
    run()
