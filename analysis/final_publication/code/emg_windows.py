"""EMG amplitude and cumulative activity in alternative analysis windows (window-sensitivity analysis).

For every locomotion EMG file and every usable channel (status from the main EMG quality control), on the
20-450 Hz band-passed signal x(t) with clipped samples (+-10 ms) removed:

    RMS  = sqrt( (1/N) sum x_i^2 )                       amplitude (activation intensity), uV
    ARV  = (1/N) sum |x_i|                                average rectified value, uV
    iEMG = ARV * T                                        integrated rectified EMG over a window of duration T, uV s
                                                          (= integral of |x(t)| dt; clipped samples are replaced
                                                          by the window's ARV, i.e. not counted as zero)

Windows
    whole        entire recording after the 0.6 s sensor start-up                   (diagnostic only)
    movement     accelerometer movement window (first to last movement above quiet stance)
    cycles       regular accelerometer/video cycles (0.70-1.40 x the median cycle time), the previous primary
    mid50        middle 50 % of the movement window (steady part)
    task         the video task window in EMG time: stairs/ramp = first to last step down (same staircase or
                 ramp in every condition); level walking = the straight traverses of the repetition. Computed at
                 the estimated video-EMG offset and at offset +- its uncertainty; the spread is reported
    stance       right-foot stance phases from the video (only where the synchronisation is moderate or better)

Per-task and per-stride cumulative activity
    iEMG_task    = ARV_task * T_task                     T_task from the video (s)
    iEMG_stride  = ARV_task * stride time                 stride time = median right-foot stride (video)
These are cumulative quantities (amplitude x time), not mechanical work, energy, muscle force or fatigue.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

import emg_processing as pr
import emg_quality as qc
from config import P01
from emg_io import read_delsys_csv

warnings.filterwarnings("ignore", category=RuntimeWarning)
SESSION_DIR = {"2026-12-02": "P01_EMG_12_2_2026", "2026-12-04": "P01_EMG_12_4_2026"}


def _metrics(filt, keep, idx, fs):
    idx = idx[(idx >= 0) & (idx < len(filt))]
    T = len(idx) / fs
    idx = idx[keep[idx]]
    if len(idx) < 0.25 * fs:
        return dict(rms_uv=np.nan, arv_uv=np.nan, iemg_uvs=np.nan, dur_s=T, clean_frac=np.nan)
    x = filt[idx]
    arv = float(np.mean(np.abs(x)))
    return dict(rms_uv=float(np.sqrt(np.mean(x ** 2))), arv_uv=arv, iemg_uvs=arv * T, dur_s=T,
                clean_frac=len(idx) / max(1, T * fs))


def _span(a, b, fs, n):
    return np.arange(max(0, int(a * fs)), min(n, int(b * fs)))


def file_windows(res: dict, file: str, session: str, video: dict | None) -> list[dict]:
    """video: dict(task=[(a, b), ...] in EMG time, unc=s, stance=[(a, b), ...] or None, stride_s, task_s, n_steps)"""
    rec = read_delsys_csv(P01.data_dir / SESSION_DIR[session] / file)
    fs = rec.fs_emg
    ch = res["channels"]
    ch = ch[ch.file == file]
    cyc = res["cycles"]
    cyc = cyc[(cyc.file == file)]
    t0, t1 = res["windows"][file]["t"]
    rows = []
    for _, c in ch.iterrows():
        if not str(c.status).startswith("ok") or str(c.muscle).startswith("S"):
            continue
        raw = rec.emg_uv.get(int(c.sensor))
        if raw is None:
            continue
        filt = pr.bandpass(raw, fs)
        keep = ~qc.clip_mask(raw, fs)
        n = len(filt)
        nf = qc.noise_floor(filt, fs)
        base = dict(file=file, muscle=c.muscle, terrain=c.terrain, condition=c.condition, rep=c.rep,
                    status=c.status, noise_floor_uv=nf)
        wins = {"whole": _span(0.6, n / fs, fs, n), "movement": _span(t0, t1, fs, n)}
        cu = cyc[(cyc.muscle == c.muscle) & cyc.used]
        if len(cu):
            wins["cycles"] = np.concatenate([_span(a, a + d, fs, n) for a, d in zip(cu.t_start_s, cu.duration_s)])
        q = (t1 - t0) / 4
        wins["mid50"] = _span(t0 + q, t1 - q, fs, n)
        for name, idx in wins.items():
            rows.append(dict(base, window=name, shift_s=0.0, **_metrics(filt, keep, idx, fs)))
        if video and video.get("task"):
            for sh in (-video["unc"], 0.0, video["unc"]):
                idx = np.concatenate([_span(a + sh, b + sh, fs, n) for a, b in video["task"]])
                m = _metrics(filt, keep, idx, fs)
                inside = sum(min(b + sh, n / fs) - max(a + sh, 0) for a, b in video["task"]) / max(
                    1e-9, sum(b - a for a, b in video["task"]))
                rows.append(dict(base, window="task", shift_s=sh, inside_frac=inside,
                                 task_s=video.get("task_s"), stride_s=video.get("stride_s"), n_steps=video.get("n_steps"),
                                 iemg_task_uvs=m["arv_uv"] * video.get("task_s", np.nan),
                                 iemg_stride_uvs=m["arv_uv"] * video.get("stride_s", np.nan), **m))
            for lo in (10.0, 30.0):
                f2 = pr.bandpass(raw, fs, lo=lo)
                idx = np.concatenate([_span(a, b, fs, n) for a, b in video["task"]])
                rows.append(dict(base, window=f"task_hp{int(lo)}", shift_s=0.0, **_metrics(f2, keep, idx, fs)))
        if video and video.get("stance"):
            idx = np.concatenate([_span(a, b, fs, n) for a, b in video["stance"]])
            rows.append(dict(base, window="stance", shift_s=0.0, **_metrics(filt, keep, idx, fs)))
    return rows
