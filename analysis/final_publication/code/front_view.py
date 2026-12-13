"""Front-camera (frontal-plane) measurements for the stair and ramp descents.

The front camera films the participant walking down towards it. It is used for four things only (2D; no
3D reconstruction, no step width: the camera is not calibrated and the distance to the camera changes along the
descent, so frontal-plane distances in pixels are not comparable between frames):

1. Step-count verification: foot contacts (heel and toe stationary in the image, same detector as the side view)
   counted per foot inside the descent window, compared with the side-view count.
2. Pole contact timing: pole-tip stationary intervals in the front view. The front view sees both poles and both
   tips, so it can classify pole timing for stances where the side view lost the far pole tip. A stance whose
   side-view timing is "unknown" receives the front-view classification ("front contact" / "front no contact")
   when the front tip is tracked in >= 50 % of that stance (front time mapped to side time with the audio offset,
   +-0.02 s). Exported for the knee model (augment()).
3. Bilateral pole pattern: share of the descent with both poles planted, one pole, or none.
4. Trunk lateral lean: angle of the mid-hip -> mid-shoulder line from the image vertical (deg; + = towards the
   participant's left). Reported as the mean and the peak-to-peak range within the descent (sway amplitude).
   Arm symmetry: left and right wrist height relative to the shoulders, normalised by trunk length.

Angles in the image plane of a camera that is roughly in front of the participant are projections; they are
reported as within-trial comparisons between conditions, not as anatomical frontal-plane angles.
"""
from __future__ import annotations

import sys
import warnings

import numpy as np
import pandas as pd

import video_analysis as va
from config import APP_SRC, DATA_DIR, P01

if str(APP_SRC) not in sys.path:
    sys.path.insert(0, str(APP_SRC))
from trailbuddy.core.pole import contact_intervals, pole_contacts  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
L_SH, R_SH, L_WR, R_WR, L_HIP, R_HIP, L_HE, R_HE, L_TO, R_TO = 11, 12, 15, 16, 23, 24, 29, 30, 31, 32


def _mask(t, ivs):
    m = np.zeros(len(t), bool)
    for c in ivs:
        m[c.start_i:c.end_i + 1] = True
    return m


def front_trial(r, off: float) -> dict | None:
    """Front-view measures for one trial (side-video window r.start_s..r.end_s; offset t_front = t_side - off)."""
    try:
        ps, poles = va.load_pose(r.front_video, "front")
    except FileNotFoundError:
        return None
    a, b = r.start_s - off, r.end_s - off
    sub, tracks = va.sub_pose(ps, poles, a, b)
    t = sub.t
    if len(t) < 10:
        return None
    xy = sub.xy
    out = dict(trial_id=r.trial_id, terrain=r.terrain, condition=r.condition, front_video=r.front_video,
               front_offset_s=off, front_fps=float(1 / np.median(np.diff(t))))
    feet = {}
    for side, he, to in (("left", L_HE, L_TO), ("right", R_HE, R_TO)):
        iv = [c for c in contact_intervals(t, xy[:, he], 0.2, None, 0.12, pos2=xy[:, to])
              if c.start_i > 0 and c.end_i < len(t) - 1]
        feet[side] = iv
        out[f"front_contacts_{side}"] = len(iv)
    pc = {}
    for side, tr in tracks.items():
        cov = float(np.isfinite(tr.tip[:, 0]).mean())
        out[f"front_pole_{side}_coverage"] = cov
        ivs = pole_contacts(tr, 0.2, 0.12)
        pc[side] = None if ivs is None else _mask(t, ivs)
        out[f"front_pole_{side}_plants"] = np.nan if ivs is None else len(ivs)
    if all(pc.get(s) is not None for s in ("left", "right")):
        n = pc["left"].astype(int) + pc["right"].astype(int)
        out.update(both_poles_planted_pct=100 * float((n == 2).mean()), one_pole_pct=100 * float((n == 1).mean()),
                   no_pole_pct=100 * float((n == 0).mean()))
    mid_sh = (xy[:, L_SH] + xy[:, R_SH]) / 2
    mid_hip = (xy[:, L_HIP] + xy[:, R_HIP]) / 2
    v = mid_sh - mid_hip
    # image x grows to the camera's right = the participant's left when she faces the camera
    lean = np.degrees(np.arctan2(v[:, 0], -v[:, 1]))
    trunk = np.linalg.norm(v, axis=1)
    out.update(trunk_lean_mean_deg=float(np.nanmean(lean)), trunk_lean_range_deg=float(np.nanpercentile(lean, 95)
                                                                                         - np.nanpercentile(lean, 5)),
               trunk_lean_abs_mean_deg=float(np.nanmean(np.abs(lean - np.nanmean(lean)))))
    for side, wr, sh in (("left", L_WR, L_SH), ("right", R_WR, R_SH)):
        out[f"wrist_below_shoulder_{side}"] = float(np.nanmedian((xy[:, wr, 1] - xy[:, sh, 1]) / trunk))
    out["wrist_height_asymmetry"] = out["wrist_below_shoulder_left"] - out["wrist_below_shoulder_right"]
    out["_t_side"] = t + off
    out["_pole_contact"] = pc
    out["_pole_cov"] = {s: np.isfinite(tracks[s].tip[:, 0]) for s in tracks}
    out["_feet"] = feet
    return out


def run(verbose: bool = True) -> pd.DataFrame:
    """Front-view table (data/front_view.csv) plus the per-stance pole-timing comparison
    (data/pole_timing_front.csv) and step-count check against the side view."""
    import knee_model as km
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv")
    vm = pd.read_csv(DATA_DIR / "video_manifest.csv").set_index("video")
    man = man[man.terrain.isin(["Stairs", "Ramp"]) & man.front_video.notna() & (man.status == "analysed")]
    rows, stance_rows = [], []
    for _, r in man.iterrows():
        off = vm.loc[r.video, "front_offset_s"]
        if pd.isna(off):
            continue
        f = front_trial(r, float(off))
        if f is None:
            continue
        ps, poles = va.load_pose(r.video)
        w = km.Window(ps, poles, r.start_s, r.end_s, P01)
        for side in ("left", "right"):
            f[f"side_contacts_{side}"] = len([c for c in w.gait.contacts.get(side, [])
                                              if c.start_i > 0 and c.end_i < w.n - 1])
        for leg in ("left", "right"):
            for i0, i1 in w.stances(leg):
                st = km.pole_status(w, i0, i1)
                fr = _front_status(f, w.t[i0], w.t[i1])
                for pole in ("left", "right"):
                    stance_rows.append(dict(trial_id=r.trial_id, terrain=r.terrain, condition=r.condition, leg=leg,
                                            t_start_s=w.t[i0], t_end_s=w.t[i1], pole=pole,
                                            side_status=st.get(pole, "not tracked"),
                                            front_status=fr.get(pole, "not tracked")))
        rows.append({k: v for k, v in f.items() if not k.startswith("_")})
        if verbose:
            print(f"  {r.trial_id:<16s} front contacts L/R {f['front_contacts_left']}/{f['front_contacts_right']}  "
                  f"side {f['side_contacts_left']}/{f['side_contacts_right']}", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(DATA_DIR / "front_view.csv", index=False, float_format="%.4g")
    sr = pd.DataFrame(stance_rows)
    sr.to_csv(DATA_DIR / "pole_timing_front.csv", index=False, float_format="%.4g")
    return df


def _front_status(f: dict, ta: float, tb: float) -> dict:
    t = f["_t_side"]
    sel = (t >= ta) & (t <= tb)
    out = {}
    for side, pc in f["_pole_contact"].items():
        cov = f["_pole_cov"][side][sel].mean() if sel.any() else 0.0
        if pc is None or cov < 0.5:
            out[side] = "unknown"
        else:
            out[side] = "front contact" if pc[sel].any() else "front no contact"
    return out


_CACHE: dict = {}


def augment(w, trial_id: str) -> int:
    """Fill the side-view pole timing of ``w`` (knee_model.Window) from the front view where the side view has
    too little tip tracking. Frames are mapped by time. Returns the number of poles augmented."""
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv").set_index("trial_id")
    if trial_id not in man.index or pd.isna(man.loc[trial_id, "front_video"]):
        return 0
    if trial_id not in _CACHE:
        vm = pd.read_csv(DATA_DIR / "video_manifest.csv").set_index("video")
        r = man.loc[trial_id].copy()
        r["trial_id"] = trial_id
        off = vm.loc[r.video, "front_offset_s"]
        _CACHE[trial_id] = None if pd.isna(off) else front_trial(r, float(off))
    f = _CACHE[trial_id]
    if f is None:
        return 0
    n = 0
    tf = f["_t_side"]
    for side in ("left", "right"):
        pcf = f["_pole_contact"].get(side)
        if pcf is None:
            continue
        covf = f["_pole_cov"][side]
        idx = np.clip(np.searchsorted(tf, w.t), 0, len(tf) - 1)
        near = np.abs(tf[idx] - w.t) < 0.04
        cov_s = w.pole_cov.get(side, np.zeros(w.n, bool))
        pc_s = w.pole_contact.get(side)
        cov_f = near & covf[idx]
        con_f = near & pcf[idx]
        # side-view timing kept where its tip is tracked; front-view timing used elsewhere
        if not hasattr(w, "pole_source"):
            w.pole_source = {}
        if pc_s is None:
            w.pole_cov[side], w.pole_contact[side] = cov_f, con_f
            w.pole_source[side] = cov_f.copy()
        else:
            w.pole_cov[side] = cov_s | cov_f
            w.pole_contact[side] = np.where(cov_s, pc_s, con_f).astype(bool)
            w.pole_source[side] = ~cov_s & cov_f
        n += 1
    return n


if __name__ == "__main__":
    run()
