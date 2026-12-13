"""Signal processing: filters, envelopes, movement window and movement cycles.

Movement cycles come from the thigh accelerometer until video events exist.
They are *accelerometer-derived cycles*, not heel strikes: 0 % is a thigh
orientation landmark (maximum of the 0.3-3 Hz thigh-axis acceleration), which
is consistent across conditions but cannot be mapped to stance and swing.

Video hook: if ``<gait_events_dir>/<csv stem>.csv`` exists with columns
``event`` (``RHS`` = right heel strike) and ``time_s`` (EMG clock), those
events replace the accelerometer events and the cycles are labelled ``video``.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal

from config import PROC
from emg_io import Recording

THIGH_SENSORS = (2, 3, 5)          # VM, BF, VL: movement onset
CYCLE_ACC = ((2, 1), (5, 1))       # (sensor, axis): thigh long-axis acceleration, VM first


def bandpass(x, fs, lo=None, hi=None, order=None):
    lo = PROC["bandpass_hz"][0] if lo is None else lo
    hi = PROC["bandpass_hz"][1] if hi is None else hi
    order = PROC["filter_order"] if order is None else order
    sos = signal.butter(order, [lo, min(hi, 0.45 * fs)], btype="bandpass", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x - np.mean(x))


def envelope(x_filt, fs, lp_hz=None):
    """Linear envelope: full-wave rectification + 4th-order zero-phase low-pass."""
    lp_hz = PROC["envelope_lp_hz"] if lp_hz is None else lp_hz
    sos = signal.butter(4, lp_hz, btype="lowpass", fs=fs, output="sos")
    return np.clip(signal.sosfiltfilt(sos, np.abs(x_filt)), 0, None)


def moving_rms(x, fs, window_s):
    w = max(1, int(round(window_s * fs)))
    c = np.cumsum(np.concatenate([[0.0], np.asarray(x, float) ** 2]))
    return np.sqrt((c[w:] - c[:-w]) / w)


def spectrum(x, fs):
    if len(x) < 256:
        return np.array([]), np.array([])
    return signal.welch(x - np.mean(x), fs=fs, nperseg=min(len(x), 1024))


def thigh_acc_magnitude(rec: Recording):
    mags = [np.linalg.norm(rec.acc_g[s], axis=1) for s in THIGH_SENSORS
            if s in rec.acc_g and np.any(rec.acc_g[s])]
    if not mags:
        return None
    n = min(len(m) for m in mags)
    return np.mean([m[:n] for m in mags], axis=0)


def movement_window(rec: Recording) -> tuple[float, float, float]:
    """(onset, end, quiet_end) in s, from the thigh accelerometers.

    Onset = first time the 0.5 s moving SD of thigh acceleration exceeds 12 % of
    its range and stays active for most of the next 1.5 s. The same detector is
    used for every terrain (several level trials begin with standing).
    """
    dur = rec.duration_s
    a = thigh_acc_magnitude(rec)
    if a is None:
        return 0.5, dur - 0.5, 0.0
    fs = rec.fs_acc
    skip = int(0.6 * fs)                         # sensor start-up step
    w = int(0.5 * fs)
    sd = pd.Series(a[skip:]).rolling(w, center=True, min_periods=w // 2).std().to_numpy()
    rest, hi = np.nanpercentile(sd, 10), np.nanpercentile(sd, 95)
    above = np.nan_to_num(sd) > rest + 0.12 * (hi - rest)
    k = int(1.5 * fs)
    frac = np.convolve(above.astype(float), np.ones(k) / k, mode="full")[k - 1:]
    on = np.flatnonzero(frac > 0.5)
    t0 = 0.5 if on.size == 0 else max(0.5, (on[0] + skip) / fs - 0.25)
    return float(t0), float(dur - 0.25), float(max(0.0, t0 - 0.25))


def _cycle_period(x, fs):
    x = x - x.mean()
    ac = signal.correlate(x, x, mode="full", method="fft")[len(x) - 1:]
    ac /= ac[0] if ac[0] else 1
    lags = np.arange(len(ac)) / fs
    m = (lags >= 0.8) & (lags <= min(1.9, 0.6 * lags[-1]))
    return float(lags[m][np.argmax(ac[m])]) if m.sum() >= 3 else np.nan


def thigh_signal(rec: Recording):
    for s, ax in CYCLE_ACC:
        a = rec.acc_g.get(s)
        if a is not None and np.any(a[:, ax]):
            return s, a[:, ax]
    return None, None


def accelerometer_events(rec: Recording, t0: float, t1: float) -> np.ndarray:
    """One event per cycle at the maximum of the 0.3-3 Hz thigh long-axis acceleration."""
    s, y = thigh_signal(rec)
    if y is None:
        return np.array([])
    fs = rec.fs_acc
    x = signal.sosfiltfilt(signal.butter(2, [0.3, 3.0], btype="bandpass", fs=fs, output="sos"), y)
    i0, i1 = int(t0 * fs), min(int(t1 * fs), len(x))
    seg = x[i0:i1]
    if len(seg) < 2 * fs:
        return np.array([])
    T = _cycle_period(seg, fs)
    if np.isnan(T):
        return np.array([])
    prom = 0.25 * (np.percentile(seg, 95) - np.percentile(seg, 5))
    pk, _ = signal.find_peaks(seg, distance=int(0.7 * T * fs), prominence=prom)
    times = (pk + i0) / fs
    if len(times) >= 3:
        d = np.diff(times)
        times = times[np.r_[True, (d > 0.6 * T) & (d < 1.5 * T)]]
    return times


def video_events(events_dir: Path | None, csv_name: str):
    if events_dir is None:
        return None
    p = Path(events_dir) / (Path(csv_name).stem + ".csv")
    if not p.is_file():
        return None
    ev = pd.read_csv(p)
    hs = ev.loc[ev["event"].astype(str).str.upper().isin(["RHS", "HS", "HEEL_STRIKE"]), "time_s"]
    return np.sort(hs.to_numpy(float))


def cycle_events(rec, csv_name, t0, t1, events_dir=None):
    v = video_events(events_dir, csv_name)
    if v is not None and len(v) >= 2:
        return v[(v >= t0) & (v <= t1)], "video"
    return accelerometer_events(rec, t0, t1), "accelerometer"


def cycles_from_events(ev: np.ndarray):
    """(start, end, regular) for consecutive events; regular = within tolerance of the median."""
    if len(ev) < 2:
        return []
    med = np.median(np.diff(ev))
    lo, hi = PROC["cycle_tolerance"]
    return [(float(a), float(b), bool(lo * med <= b - a <= hi * med)) for a, b in zip(ev[:-1], ev[1:])]
