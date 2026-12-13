"""Video-EMG synchronisation of the level-walking repetitions using every traverse (synchronization.repetition_sync).

Writes data/sync_level_walking.csv. t_video = t_emg + offset_s.
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd

import knee_model as km
import synchronization as sy
import video_analysis as va
from config import DATA_DIR, P01, POSE_DIR, VIDEO_TRIALS
from emg_io import read_delsys_csv
from emg_processing import movement_window

warnings.filterwarnings("ignore")


def traverse_signals(vid, tr):
    ps, poles = va.load_pose(vid, f"passes/t{tr['start_s']:.1f}")
    w = km.Window(ps, poles, tr["start_s"], tr["end_s"], P01)
    strikes = [c.start_s for s in ("left", "right") for c in w.gait.contacts.get(s, []) if c.start_i > 0]
    hip, knee = w.get("right", "hip"), w.get("right", "knee")
    th = np.degrees(np.arctan2(knee[:, 0] - hip[:, 0], hip[:, 1] - knee[:, 1]))
    return dict(t=w.t, strikes=np.array(strikes), thigh=th,
                right_stance=[(c.start_s, c.end_s) for c in w.gait.contacts.get("right", []) if c.start_i > 0
                              and c.end_i < w.n - 1],
                right_strikes=[c.start_s for c in w.gait.contacts.get("right", []) if c.start_i > 0])


def run():
    meta = json.loads((POSE_DIR / "passes" / "traverses.json").read_text())
    rows, details = [], {}
    for vid, date, terrain, cs, stem, reps, front in VIDEO_TRIALS:
        if terrain != "Flat":
            continue
        for ri, rep in enumerate(reps, start=1):
            trs = [t for t in meta[vid] if t["rep_index"] == ri]
            sigs = []
            for t in trs:
                try:
                    sigs.append(dict(traverse_signals(vid, t), traverse=t["traverse"], start_s=t["start_s"],
                                     end_s=t["end_s"]))
                except ValueError:
                    print(f"    {vid} traverse at {t['start_s']:.1f} s not analysable (legs not tracked)")
            efile = f"{P01.name}_{stem}_Plot_and_Store_Rep_{rep}.csv"
            rec = read_delsys_csv(P01.data_dir / "P01_EMG_12_2_2026" / efile)
            on, _, quiet_end = movement_window(rec)
            center = trs[0]["rep_start_s"] - on
            s = sy.repetition_sync(sigs, rec, quiet_end, center, half=8.0)
            tid = f"Flat_{cs}_R{rep}"
            covered = [t for t in sigs if t["start_s"] - s["offset_s"] >= 0 and t["end_s"] - s["offset_s"] <= rec.duration_s]
            rows.append(dict(trial_id=tid, video=vid, emg_file=efile, emg_duration_s=rec.duration_s, emg_onset_s=on,
                             rep_start_video_s=trs[0]["rep_start_s"], rep_end_video_s=trs[0]["rep_end_s"],
                             n_traverses=len(trs), n_traverses_inside_emg=len(covered),
                             **{k: v for k, v in s.items() if k != "traverse_offsets_s"},
                             traverse_offsets_s="; ".join(f"{x:.3f}" for x in s["traverse_offsets_s"])))
            details[tid] = dict(offset=s["offset_s"], unc=s["uncertainty_s"], confidence=s["confidence"],
                                traverses=[dict(traverse=t["traverse"], start_s=t["start_s"], end_s=t["end_s"],
                                                right_stance=t["right_stance"], right_strikes=t["right_strikes"])
                                           for t in sigs])
            print(f"  {tid:<14s} offset {s['offset_s']:7.2f} s  impact r {s['rep_impact_r']:.2f} ratio "
                  f"{s['rep_impact_peak_ratio']:.2f}  thigh {s['rep_thigh_offset_s']:7.2f} (r {s['rep_thigh_r']:.2f})  "
                  f"traverses {s['n_traverses_aligned']}/{len(trs)} sd {s['traverse_offset_sd_s']:.3f}  -> {s['confidence']}"
                  f"  inside EMG {len(covered)}/{len(trs)}", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(DATA_DIR / "sync_level_walking.csv", index=False, float_format="%.5g")
    (DATA_DIR / ".cache").mkdir(exist_ok=True)
    (DATA_DIR / ".cache" / "sync_level_walking.json").write_text(json.dumps(details))
    return df, details


def update_sync_table() -> pd.DataFrame:
    """Replace the level-walking rows of data/synchronization.csv (the earlier longest-traverse alignment, which
    placed the task windows 5-30 s off) with the whole-repetition synchronisation from this module."""
    path = DATA_DIR / "synchronization.csv"
    s = pd.read_csv(path)
    lw = pd.read_csv(DATA_DIR / "sync_level_walking.csv")
    keep = ~(s.kind.str.contains("EMG", na=False) & s.trial_id.astype(str).str.startswith("Flat_"))
    new = lw[["trial_id", "video", "emg_file", "offset_s", "uncertainty_s", "confidence", "method",
              "emg_duration_s"]].assign(kind="video-EMG (level walking, whole repetition)", status="synchronised")
    out = pd.concat([s[keep], new], ignore_index=True)
    out.to_csv(path, index=False, float_format="%.6g")
    return out


if __name__ == "__main__":
    run()
    update_sync_table()
