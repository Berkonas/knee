"""Channel-level quality control and recording diagnostics.

Exclusion is always channel-by-trial: a bad channel is removed only from the
trial in which it is bad, and the rest of that trial is kept. Low amplitude
alone never excludes a channel (quiet arm muscles without poles are real data).
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from config import PROC
from emg_processing import moving_rms, spectrum


def spectral_stats(f: np.ndarray, p: np.ndarray) -> dict:
    """Median and mean frequency, share of power below 20 Hz, 60 Hz line ratio (dB)."""
    if f.size == 0 or p.sum() <= 0:
        return dict(mdf_hz=np.nan, mnf_hz=np.nan, lowfreq_share=np.nan, line60_db=np.nan)
    c = np.cumsum(p)
    band = (f >= 59) & (f <= 61)
    ref = np.median(p[((f >= 45) & (f < 57)) | ((f > 63) & (f <= 75))])
    line = p[band].max() if band.any() else np.nan
    return dict(mdf_hz=float(f[np.searchsorted(c, c[-1] / 2)]),
                mnf_hz=float(np.sum(f * p) / np.sum(p)),
                lowfreq_share=float(p[f < 20].sum() / p.sum()),
                line60_db=float(10 * np.log10(line / ref)) if ref > 0 else np.nan)


def channel_flags(raw: np.ndarray | None, filt: np.ndarray | None, fs: float) -> dict:
    """Status of one channel over the whole recording, before any per-cycle salvage."""
    if raw is None:
        return dict(base_status="not recorded", clip_pct=np.nan, p5_rms_uv=np.nan, mdf_all_hz=np.nan)
    if not np.any(raw):
        return dict(base_status="no signal", clip_pct=0.0, p5_rms_uv=0.0, mdf_all_hz=np.nan)
    clip = float(np.mean(np.abs(raw) >= PROC["sat_uv"]))
    p5 = float(np.percentile(moving_rms(filt, fs, 0.5), 5))
    f, p = spectrum(filt, fs)
    mdf = spectral_stats(f, p)["mdf_hz"]
    if clip > PROC["sat_fraction"]:
        st = "saturated"
    elif p5 < PROC["dead_floor_uv"]:
        st = "no signal"
    elif mdf > PROC["noise_mdf_hz"]:
        st = "noise only"
    else:
        st = "ok"
    return dict(base_status=st, clip_pct=100 * clip, p5_rms_uv=p5, mdf_all_hz=mdf)


def clip_mask(raw: np.ndarray, fs: float) -> np.ndarray:
    m = np.abs(raw) >= PROC["sat_uv"]
    g = int(PROC["clip_guard_s"] * fs)
    if m.any() and g > 0:
        m = np.convolve(m.astype(float), np.ones(2 * g + 1), mode="same") > 0
    return m


def gravity_angles(acc: dict, fs_acc: float, t0: float, t1: float) -> dict:
    """Unit gravity vector of every sensor during movement (sensor orientation check)."""
    out = {}
    i0, i1 = int(t0 * fs_acc), int(t1 * fs_acc)
    for s, a in acc.items():
        seg = a[i0:i1]
        if len(seg) > 10 and np.any(seg):
            v = seg.mean(axis=0)
            out[s] = v / (np.linalg.norm(v) or 1)
    return out


def timing_check(path: Path) -> list[dict]:
    """Header sample counts vs rows, sampling-interval regularity, gaps and start offsets."""
    hdr, h = [], None
    with Path(path).open(errors="replace") as fh:
        for i, line in enumerate(fh):
            if line.startswith("X [s],"):
                h = i
                break
            hdr.append(line)
    npts = {}
    for line in hdr:
        m = re.search(r"sensor (\d+): EMG \d+ Sampling frequency: (\S+) Number of points: (\d+) "
                      r"X start: (\S+)", line)
        if m:
            npts[int(m.group(1))] = (float(m.group(2)), int(m.group(3)))
    df = pd.read_csv(path, skiprows=h, low_memory=False)
    rows = []
    for j, c in enumerate(df.columns):
        m = re.search(r"sensor (\d+): EMG", c)
        if not m:
            continue
        s = int(m.group(1))
        t = df.iloc[:, j - 1].dropna().to_numpy(float)
        x = df.iloc[:, j].dropna().to_numpy(float)
        fs, n_hdr = npts.get(s, (np.nan, -1))
        dt = np.diff(t)
        nz = np.flatnonzero(x != 0)
        rows.append(dict(file=Path(path).name, sensor=s, fs_header_hz=fs, n_header=n_hdr,
                         n_rows=len(x), counts_match=len(x) == n_hdr,
                         t_start_s=float(t[0]) if len(t) else np.nan,
                         dt_max_dev_us=float(np.max(np.abs(dt - 1 / fs)) * 1e6) if len(dt) else np.nan,
                         n_gaps=int(np.sum(dt > 1.5 / fs)) if len(dt) else 0,
                         all_zero=not nz.size,
                         trailing_zero_s=float((len(x) - (nz[-1] + 1 if nz.size else 0)) / fs)))
    return rows


def noise_floor(filt: np.ndarray, fs: float) -> float:
    """1st percentile of the 250 ms moving RMS: electrode + amplifier noise floor."""
    return float(np.percentile(moving_rms(filt, fs, 0.25), 1))

