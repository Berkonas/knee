"""Stride-normalised knee-angle and knee-moment curves of the primary leg (figure data, cached)."""
from __future__ import annotations

import json
import pickle
import warnings

import numpy as np
import pandas as pd

import knee_model as km
import mechanics as me
import video_analysis as va
from config import DATA_DIR, P01, POSE_DIR, VIDEO_TRIALS, COND_SHORT

warnings.filterwarnings("ignore")
COND_LONG = {v: k for k, v in COND_SHORT.items()}
X = np.linspace(0, 100, 101)


def _windows():
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv").set_index("trial_id")
    tv = pd.read_csv(DATA_DIR / "traverses.csv")
    meta = json.loads((POSE_DIR / "passes" / "traverses.json").read_text())
    for vid, date, terrain, cs, stem, reps, front in VIDEO_TRIALS:
        cond = COND_LONG[cs]
        if terrain != "Flat":
            tid = f"{terrain}_{cs}_R{reps[0]}"
            r = man.loc[tid]
            yield tid, terrain, cond, vid, "", r.start_s, r.end_s, 0.0
            continue
        for t in meta[vid]:
            tid = f"Flat_{cs}_R{reps[t['rep_index'] - 1]}"
            row = tv[(tv.trial_id == tid) & (tv.traverse == t["traverse"])]
            if row.empty or row.status.iloc[0] != "analysed":
                continue
            if cond != "No poles" and not bool(row.poles_in_use.iloc[0]):
                continue
            side = me.PRIMARY_LEG["Flat"]
            if row.near_side.iloc[0] != side:
                continue
            yield tid, terrain, cond, vid, f"passes/t{t['start_s']:.1f}", t["start_s"], t["end_s"], 0.5


def build():
    out = {}
    for tid, terrain, cond, vid, kind, a, b, edge in _windows():
        ps, poles = va.load_pose(vid, kind)
        try:
            w = km.Window(ps, poles, a, b, P01)
        except ValueError:
            continue
        side = me.PRIMARY_LEG[terrain]
        other = "left" if side == "right" else "right"
        cs = [c for c in w.gait.contacts.get(side, []) if c.start_i > 0]
        kf = w.kin.angles[f"{side}_knee_flexion"]
        cop = 0.5 if terrain == "Stairs" else "progress"
        for c0, c1 in zip(cs[:-1], cs[1:]):
            if w.t[c0.start_i] - w.t[0] < edge or w.t[-1] - w.t[c1.start_i] < edge:
                continue
            i0, i1 = c0.start_i, c1.start_i
            tt = np.linspace(0, 1, i1 - i0 + 1)
            seg = kf[i0:i1 + 1]
            if np.isfinite(seg).mean() < 0.8:
                continue
            ang = np.interp(X / 100, tt, np.where(np.isfinite(seg), seg, np.nanmean(seg)))
            toe = 100 * (c0.end_i - i0) / (i1 - i0)
            mom = {}
            if c0.end_i < w.n - 1:
                for pct in (0.0, 10.0):
                    s = km.stance_series(w, side, c0.start_i, c0.end_i, P01.body_mass_workbook_kg,
                                         pct if cond != "No poles" else 0.0, share="com_lever", cop_frac=cop)
                    m = s["moment"]
                    ts = np.linspace(0, 1, len(m))
                    mom[pct] = np.interp(np.linspace(0, 1, 101), ts, np.where(np.isfinite(m), m, 0.0))
            out.setdefault(tid, dict(terrain=terrain, condition=cond, strides=[], toe_off=[], moments={0.0: [], 10.0: []}))
            out[tid]["strides"].append(ang)
            out[tid]["toe_off"].append(toe)
            for k, v in mom.items():
                out[tid]["moments"][k].append(v)
    with (DATA_DIR / ".cache" / "curves.pkl").open("wb") as fh:
        pickle.dump(out, fh)
    return out


def load():
    p = DATA_DIR / ".cache" / "curves.pkl"
    if not p.is_file():
        return build()
    with p.open("rb") as fh:
        return pickle.load(fh)


if __name__ == "__main__":
    o = build()
    print({k: len(v["strides"]) for k, v in o.items()})
