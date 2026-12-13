"""Per-trial video windows and video-EMG synchronisation (stage 1 of run_analysis).

``video_trials``: for every side-view trial
    task window (video) -> TrailBuddy kinematics and gait events (right = EMG side)
    -> synchronisation with the trial's EMG file (synchronization)
    -> video task window and foot strikes expressed in EMG time (fed back to the EMG processing).
The knee model, trial-level results and condition summaries are in mechanics.py and assemble.py. The
level-walking synchronisation produced here is superseded by flat_sync.py (whole-repetition synchronisation).
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

import stats_descriptive as st
import synchronization as sy
import video_analysis as va
from config import AMBIGUOUS_EMG_MATCH, COND_SHORT, CONDITIONS, P01, VIDEO_TRIALS
from emg_io import read_delsys_csv
from emg_processing import movement_window

COND_LONG = {v: k for k, v in COND_SHORT.items()}
SESSION_DIR = {"2026-12-02": "P01_EMG_12_2_2026", "2026-12-04": "P01_EMG_12_4_2026"}


def emg_file(stem: str, rep: int) -> str:
    return f"{P01.name}_{stem}_Plot_and_Store_Rep_{rep}.csv"


def trial_windows(video: str, terrain: str, ps, n_reps: int = 1) -> list[dict]:
    """Task windows inside one side video: one per repetition.

    Stairs and ramp: one descent per video. Level walking: each 2 December video holds all repetitions of a
    condition; the steady passes across the image are grouped into repetitions by the pauses between them
    (gaps > 8 s), and the longest pass of each repetition is analysed."""
    if terrain in ("Stairs", "Ramp"):
        w = va.descent_task_window(ps)
        return [w] if w else []
    passes = sorted(va.level_walk_windows(ps), key=lambda w: w["start_s"])
    if not passes:
        return []
    groups = [[passes[0]]]
    for w in passes[1:]:
        if w["start_s"] - groups[-1][-1]["end_s"] > 8.0:
            groups.append([w])
        else:
            groups[-1].append(w)
    if len(groups) > n_reps:      # keep the n_reps groups with the most walking
        keep = sorted(sorted(groups, key=lambda g: -sum(w["end_s"] - w["start_s"] for w in g))[:n_reps],
                      key=lambda g: g[0]["start_s"])
        groups = keep
    tracked = ps.meta.get("passes", [])   # traverse detection of the fast pass (seeded tracking)
    out = []
    for g in groups:
        w = dict(max(g, key=lambda w: w["end_s"] - w["start_s"]))
        w["n_passes_in_rep"] = len(g)
        w["rep_start_s"], w["rep_end_s"] = g[0]["start_s"], g[-1]["end_s"]
        for p in tracked:
            if p["start_s"] - 1.0 <= w["start_s"] <= p["end_s"] + 1.0:
                w["n_passes_in_rep"] = p.get("n_traverses", len(g))
                w["rep_start_s"], w["rep_end_s"] = p.get("rep_start_s"), p.get("rep_end_s")
        out.append(w)
    return out


def video_trials(p=P01, verbose: bool = True) -> dict:
    """Run the per-trial video, model and synchronisation analysis for every analysed side video."""
    man, kin_rows, ev_rows, sync_rows, curves = [], [], [], [], {}
    task_windows, strike_files = {}, {}
    for vid, date, terrain, cs, stem, reps, front in VIDEO_TRIALS:
        cond = COND_LONG[cs]
        uses = cs != "NP"
        if not va.pose_path(vid).is_file():
            man.append(dict(video=vid, terrain=terrain, condition=cond, status="not tracked"))
            continue
        ps, poles = va.load_pose(vid)
        wins = trial_windows(vid, terrain, ps, len(reps or ()))
        for k, rep in enumerate(reps or ()):
            tid = f"{terrain}_{cs}_R{rep}"
            efile = emg_file(stem, rep)
            base = dict(trial_id=tid, participant=p.pid, video=vid, front_video=front or "", camera_view="sagittal (side)",
                        terrain=terrain, condition=cond, rep=rep, emg_file=efile, session=date)
            if k >= len(wins):
                man.append(dict(base, status="no task window found", segmentation_confidence="none"))
                continue
            w = wins[k]
            a, b = w["start_s"], w["end_s"]
            res = va.analyse_window(ps, poles, a, b, p, uses, side="right")
            km, cv = va.kinematic_metrics(res, "right")
            curves[tid] = cv
            row = dict(base, side="right", start_s=a, end_s=b, **km)
            kin_rows.append(row)
            if terrain == "Stairs":         # the near (left) leg is the better-tracked leg on the stairs
                res_l = va.analyse_window(ps, poles, a, b, p, uses, side="left")
                km_l, _ = va.kinematic_metrics(res_l, "left")
                kin_rows.append(dict(base, side="left", start_s=a, end_s=b, **km_l))
            for _, e in res.events.iterrows():
                ev_rows.append(dict(trial_id=tid, video=vid, terrain=terrain, condition=cond, rep=rep, **e.to_dict()))
            # synchronisation with the EMG file
            conf = "high" if (w.get("tracked_fraction", 1) > 0.95 and km["n_strides"] >= 2) else "moderate"
            notes = []
            if vid in AMBIGUOUS_EMG_MATCH:
                notes.append("EMG Rep 1/Rep 2 assignment to this video is ambiguous (EMGworks .9/.11)")
            path = p.data_dir / SESSION_DIR[date] / efile
            srow = dict(kind="video-EMG", trial_id=tid, video=vid, emg_file=efile)
            if path.is_file():
                rec = read_delsys_csv(path)
                on, _, quiet_end = movement_window(rec)
                strikes = np.sort(np.r_[va._strikes(res.events, "right"), va._strikes(res.events, "left")])
                s = sy.video_emg_sync(ps, w.get("onset_s", a), rec, on + 0.25, quiet_end, w["direction"], strikes)
                srow.update(s)
                off = s["offset_s"]
                ta, tb = a - off, b - off
                srow.update(emg_duration_s=rec.duration_s, task_start_emg_s=ta, task_end_emg_s=tb,
                            task_inside_emg_pct=100 * max(0, min(tb, rec.duration_s) - max(ta, 0)) / (b - a))
                task_windows[efile] = (max(0.0, ta), min(rec.duration_s, tb))
                if s["confidence"] != "low":
                    rs = va._strikes(res.events, "right") - off
                    strike_files[efile] = rs[(rs > 0) & (rs < rec.duration_s)]
            else:
                notes.append("EMG file missing")
            sync_rows.append(srow)
            man.append(dict(base, status="analysed", start_s=a, end_s=b, duration_s=b - a,
                            window_method=w.get("method", ""), clap_s=np.nan,
                            clap_note="no clap identified in the trial window (sync uses movement onset)",
                            segmentation_confidence=conf, tracked_fraction=w.get("tracked_fraction"),
                            notes="; ".join(notes)))
            if verbose:
                print(f"  {tid:<16s} {vid} {a:7.2f}-{b:7.2f} s  knee peak {km['knee_flexion_peak']:.0f} deg  "
                      f"sync {srow.get('confidence', '-')}", flush=True)
    return dict(trial_manifest=pd.DataFrame(man), kinematics=pd.DataFrame(kin_rows), gait_events=pd.DataFrame(ev_rows),
                sync=pd.DataFrame(sync_rows), curves=curves, task_windows=task_windows, strikes=strike_files)


def write_video_events(strikes: dict, out_dir) -> None:
    """Right-foot strikes in EMG time, one CSV per EMG file (read by emg_processing.cycle_events)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("*.csv"):
        f.unlink()
    for efile, t in strikes.items():
        if len(t) >= 2:
            pd.DataFrame(dict(event="RHS", time_s=t)).to_csv(out_dir / efile, index=False)
