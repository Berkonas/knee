"""Synchronisation: camera-to-camera (audio) and video-to-EMG (thigh motion).

Camera to camera
    Both phones recorded audio. The onset envelope of each soundtrack (the
    TrailBuddy app's clap detector: >1 kHz high-pass, 2.5 ms RMS, positive
    log-energy derivative) is resampled to 10 ms and cross-correlated over
    +-30 s around the difference of the creation time stamps. All shared sounds
    (claps, instructions, footsteps, pole taps) contribute, so a single clap is
    not required. Confidence = peak correlation and its ratio to the best peak
    more than 0.5 s away.

Video to EMG
    The Delsys files carry no event marker, and the 4 Dec stair and ramp files
    (7-15 s) start after the clap, so a clap cannot be used for every trial.
    Instead the same physical quantity is measured by both systems: the
    sagittal inclination of the right thigh. EMG side: the angle between the
    1.5 Hz low-passed acceleration vector of the vastus medialis sensor (which
    is fixed to the thigh) and its value during the initial quiet stance.
    Video side: angle of the hip-knee segment from vertical, relative to its
    standing value. The two signals are z-scored and cross-correlated; the lag
    with the highest correlation is the offset. The stand-to-walk transition
    makes the correlation peak unique. Uncertainty is estimated from the width
    of the correlation peak and the disagreement between first- and second-half
    alignments. Convention: t_video = t_emg + offset_s.
"""
from __future__ import annotations

import numpy as np
from scipy import signal
from scipy.io import wavfile

HOP = 0.01   # s, envelope resolution for camera sync


def audio_envelope(wav_path) -> np.ndarray:
    import sys

    from config import APP_SRC
    sys.path.insert(0, str(APP_SRC))
    from trailbuddy.core import sync
    sr, a = wavfile.read(wav_path)
    a = a.astype(float) / 32768.0
    env = sync.onset_envelope(a, sr)                       # 2.5 ms hop
    k = int(round(HOP / sync.HOP_S))
    n = len(env) // k
    return env[: n * k].reshape(n, k).max(axis=1)


def xcorr_offset(a: np.ndarray, b: np.ndarray, lag_center: float, lag_range: float, hop: float,
                 exclude: float = 0.5):
    """Best lag (s) such that a(t) ~ b(t - lag); returns lag, peak r, ratio to the next peak."""
    lags = np.arange(int((lag_center - lag_range) / hop), int((lag_center + lag_range) / hop) + 1)
    r = np.full(len(lags), np.nan)
    for i, L in enumerate(lags):
        if L >= 0:
            aa, bb = a[L:], b
        else:
            aa, bb = a, b[-L:]
        m = min(len(aa), len(bb))
        if m > 50:
            x, y = aa[:m] - aa[:m].mean(), bb[:m] - bb[:m].mean()
            r[i] = float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-12))   # Pearson on overlap
    k = int(np.nanargmax(r))
    far = np.abs(lags - lags[k]) * hop > exclude
    second = np.nanmax(r[far]) if far.any() else np.nan
    return lags[k] * hop, r[k], r[k] / second if second and second > 0 else np.nan, (lags * hop, r)


def strongest_onsets(env: np.ndarray, n: int = 5, t_max: float | None = None):
    e = env if t_max is None else env[: int(t_max / HOP)]
    pk, _ = signal.find_peaks(e, distance=int(0.3 / HOP))
    pk = pk[np.argsort(e[pk])[::-1][:n]]
    ref = np.percentile(env, 99) or 1
    return [(round(p * HOP, 2), round(float(e[p] / ref), 1)) for p in sorted(pk)]


# --------------------------------------------------------------------------- video <-> EMG

def thigh_angle_emg(acc: np.ndarray, fs: float, quiet_s: float = 0.6) -> np.ndarray:
    """Angle (deg) between the low-passed thigh acceleration vector and its quiet-stance direction."""
    sos = signal.butter(2, 1.5, "lowpass", fs=fs, output="sos")
    g = signal.sosfiltfilt(sos, acc, axis=0)
    i0, i1 = int(0.3 * fs), int((0.3 + quiet_s) * fs)
    ref = g[i0:i1].mean(axis=0)
    ref /= np.linalg.norm(ref)
    u = g / np.linalg.norm(g, axis=1, keepdims=True)
    return np.degrees(np.arccos(np.clip(u @ ref, -1, 1)))


def thigh_angle_video(hip: np.ndarray, knee: np.ndarray) -> np.ndarray:
    """Thigh inclination from vertical in the image (deg, unsigned)."""
    v = knee - hip
    return np.degrees(np.arctan2(np.abs(v[:, 0]), v[:, 1]))


def resample(t: np.ndarray, y: np.ndarray, fs: float):
    ok = np.isfinite(y)
    tt = np.arange(t[ok][0], t[ok][-1], 1 / fs)
    return tt, np.interp(tt, t[ok], y[ok])


def video_emg_offset(t_vid, ang_vid, ang_emg, fs_emg_acc, search=None, fs=50.0):
    """offset_s with t_video = t_emg + offset_s; correlation-based uncertainty."""
    tv, yv = resample(t_vid, ang_vid, fs)
    te = np.arange(len(ang_emg)) / fs_emg_acc
    _, ye = resample(te, ang_emg, fs)
    # remove slow drift, keep 0.2-4 Hz movement content
    sos = signal.butter(2, [0.2, 4.0], "bandpass", fs=fs, output="sos")
    yv_f, ye_f = signal.sosfiltfilt(sos, yv), signal.sosfiltfilt(sos, ye)
    dur_v, dur_e = len(yv) / fs, len(ye) / fs
    if search is None:
        search = (0.0, max(0.0, dur_v - dur_e))
    c, half = (search[0] + search[1]) / 2, (search[1] - search[0]) / 2 + 0.5
    lag, r, ratio, curve = xcorr_offset(yv_f, ye_f, c, half, 1 / fs, exclude=0.6)
    # split-half check: align each half of the EMG record separately
    n = len(ye_f)
    halves = []
    for a, b in ((0, n // 2), (n // 2, n)):
        seg = ye_f[a:b]
        l2, r2, _, _ = xcorr_offset(yv_f, seg, lag + a / fs, 0.5, 1 / fs)
        halves.append(l2 - a / fs)
    lags, rr = curve
    above = lags[rr >= r - 0.05 * abs(r)]
    width = float(above.max() - above.min()) if len(above) else np.nan
    unc = max(np.nanmax(np.abs(np.array(halves) - lag)), 1 / 30)
    return dict(offset_s=lag + tv[0], r=r, peak_ratio=ratio, split_half_s=halves, uncertainty_s=unc,
                peak_width_s=width)


# --------------------------------------------------------------------------- video <-> EMG, two-stage

def thigh_signed_emg(acc: np.ndarray, fs: float, quiet_end: float) -> np.ndarray:
    """Signed thigh rotation (deg) from the thigh accelerometer: deviation of the low-passed gravity direction
    from quiet stance, projected on its principal direction of change (sign arbitrary)."""
    sos = signal.butter(2, 3.0, "lowpass", fs=fs, output="sos")
    g = signal.sosfiltfilt(sos, acc, axis=0)
    u = g / np.linalg.norm(g, axis=1, keepdims=True)
    i0 = int(0.6 * fs)
    i1 = max(i0 + 5, int(quiet_end * fs))
    u0 = u[i0:i1].mean(axis=0)
    u0 /= np.linalg.norm(u0)
    d = u - u0
    w, v = np.linalg.eigh(np.cov(d[i1:].T))
    return np.degrees(d @ v[:, -1])


def thigh_signed_video(hip: np.ndarray, knee: np.ndarray, direction: int) -> np.ndarray:
    v = knee - hip
    return np.degrees(np.arctan2(v[:, 0] * direction, v[:, 1]))


def impact_signal_emg(rec, sensors=(2, 5, 3, 13), fs_out: float = 100.0):
    acc = np.mean([np.linalg.norm(rec.acc_g[s], axis=1) for s in sensors if s in rec.acc_g], axis=0)
    h = np.abs(signal.sosfiltfilt(signal.butter(2, 8, "highpass", fs=rec.fs_acc, output="sos"), acc))
    h = signal.sosfiltfilt(signal.butter(2, 10, "lowpass", fs=rec.fs_acc, output="sos"), h)
    te = np.arange(len(h)) / rec.fs_acc
    tt = np.arange(0, te[-1], 1 / fs_out)
    y = np.interp(tt, te, h)
    y[tt < 0.7] = 0.0                     # sensor start-up transient
    return tt, y


def impact_signal_video(t_video: np.ndarray, strike_times, fs_out: float = 100.0, width_s: float = 0.04):
    tv = np.arange(t_video[0], t_video[-1], 1 / fs_out)
    y = np.zeros_like(tv)
    for s in strike_times:
        y += np.exp(-0.5 * ((tv - s) / width_s) ** 2)
    return tv, y


def video_emg_sync(ps, video_onset_s: float, rec, emg_onset_s: float, quiet_end_s: float, direction: int,
                   strike_times, side_hip_knee=(24, 26), search_s: float = 0.6) -> dict:
    """t_video = t_emg + offset_s.

    Stage 1 (coarse): align the movement onsets (first movement after quiet standing) detected independently
    in the video (hip/thigh motion) and in the EMG accelerometers.
    Stage 2 (refinement, +-search_s): (a) signed thigh rotation, video right thigh vs EMG thigh sensor;
    (b) foot-strike impacts, video foot strikes vs high-pass thigh acceleration. The refined value is accepted
    only if (a) and (b) agree within 0.1 s; otherwise the coarse value is kept with +-0.5 s uncertainty.
    """
    fs = 50.0
    coarse = video_onset_s - emg_onset_s
    out = dict(coarse_offset_s=coarse, video_onset_s=video_onset_s, emg_onset_s=emg_onset_s)
    # (a) thigh rotation
    ye = thigh_signed_emg(rec.acc_g[2], rec.fs_acc, quiet_end_s)
    te = np.arange(len(ye)) / rec.fs_acc
    _, ye = resample(te, ye, fs)
    h, k = side_hip_knee
    tv, yv = resample(ps.t, thigh_signed_video(ps.xy[:, h], ps.xy[:, k], direction), fs)
    sos = signal.butter(2, [0.3, 4.0], "bandpass", fs=fs, output="sos")
    a, b = signal.sosfiltfilt(sos, yv), signal.sosfiltfilt(sos, ye)
    best = None
    for sgn in (1, -1):
        lag, r, ratio, _ = xcorr_offset(a, sgn * b, coarse - tv[0], search_s, 1 / fs, exclude=0.3)
        if best is None or r > best[1]:
            best = (lag + tv[0], r, ratio)
    out.update(thigh_offset_s=best[0], thigh_r=best[1], thigh_peak_ratio=best[2])
    # (b) impacts
    ti, yi = impact_signal_emg(rec)
    tvi, yvi = impact_signal_video(ps.t, strike_times)
    lag, r, ratio, _ = xcorr_offset(yvi, yi, coarse - tvi[0], search_s, 0.01, exclude=0.15)
    out.update(impact_offset_s=lag + tvi[0], impact_r=r, impact_peak_ratio=ratio)
    agree = abs(out["thigh_offset_s"] - out["impact_offset_s"])
    out["methods_disagreement_s"] = agree
    if agree <= 0.1 and min(out["thigh_r"], out["impact_r"]) >= 0.3:
        out.update(offset_s=(out["thigh_offset_s"] + out["impact_offset_s"]) / 2, uncertainty_s=max(0.05, agree),
                   method="onset + refined (thigh rotation and foot impacts agree)", confidence="moderate")
    else:
        out.update(offset_s=coarse, uncertainty_s=0.5, method="movement onset only", confidence="low")
    return out


# --------------------------------------------------------------------------- level walking: whole repetition

def masked_xcorr(tv, yv, valid, te, ye, lags):
    """Pearson correlation between the video signal yv(t) (only where ``valid``) and the EMG signal ye shifted by
    each lag (t_video = t_emg + lag). Returns r per lag."""
    r = np.full(len(lags), np.nan)
    for k, L in enumerate(lags):
        e = np.interp(tv - L, te, ye, left=np.nan, right=np.nan)
        m = valid & np.isfinite(e)
        if m.sum() < 200:
            continue
        x, y = yv[m] - yv[m].mean(), e[m] - e[m].mean()
        r[k] = float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-12))
    return r


def repetition_sync(traverses: list[dict], rec, quiet_end_s: float, center: float, half: float = 12.0,
                    fs: float = 100.0) -> dict:
    """Video-EMG offset for one level-walking repetition from all its traverses at once.

    traverses: list of dict(t=video times, strikes=video foot strikes (both feet), thigh=signed right-thigh angle
    (deg) per video frame). Two independent signals are aligned over the whole repetition:
      (a) foot-strike impacts (video strike train vs high-pass thigh/shank acceleration),
      (b) right-thigh rotation (video hip-knee angle vs the thigh accelerometer's gravity direction).
    Each traverse is also aligned on its own (impacts, +-0.4 s around the repetition offset): the spread of these
    per-traverse offsets is an independent check of the timing uncertainty.
    t_video = t_emg + offset_s.
    """
    t0 = min(tr["t"][0] for tr in traverses) - 1.0
    t1 = max(tr["t"][-1] for tr in traverses) + 1.0
    tv = np.arange(t0, t1, 1 / fs)
    yv = np.zeros_like(tv)
    valid = np.zeros(len(tv), bool)
    th = np.full(len(tv), np.nan)
    for tr in traverses:
        m = (tv >= tr["t"][0]) & (tv <= tr["t"][-1])
        valid |= m
        for s in tr["strikes"]:
            yv += np.exp(-0.5 * ((tv - s) / 0.04) ** 2)
        ok = np.isfinite(tr["thigh"])
        if ok.sum() > 10:
            th[m] = np.interp(tv[m], tr["t"][ok], tr["thigh"][ok])
    te, ye = impact_signal_emg(rec, fs_out=fs)
    lags = np.arange(center - half, center + half, 1 / fs)
    r_imp = masked_xcorr(tv, yv, valid, te, ye, lags)
    k = int(np.nanargmax(r_imp))
    far = np.abs(lags - lags[k]) > 0.3
    out = dict(rep_impact_offset_s=float(lags[k]), rep_impact_r=float(r_imp[k]),
               rep_impact_peak_ratio=float(r_imp[k] / np.nanmax(r_imp[far])))
    # thigh rotation (both signs tried; band-passed 0.3-4 Hz inside each traverse)
    ang = thigh_signed_emg(rec.acc_g[2], rec.fs_acc, quiet_end_s)
    ta = np.arange(len(ang)) / rec.fs_acc
    sos = signal.butter(2, [0.3, 4.0], "bandpass", fs=rec.fs_acc, output="sos")
    ang = signal.sosfiltfilt(sos, ang)
    thf = np.full_like(th, np.nan)
    sos_v = signal.butter(2, [0.3, 4.0], "bandpass", fs=fs, output="sos")
    for tr in traverses:
        m = (tv >= tr["t"][0]) & (tv <= tr["t"][-1]) & np.isfinite(th)
        if m.sum() > 60:
            thf[m] = signal.sosfiltfilt(sos_v, th[m])
    vth = np.isfinite(thf)
    lag2 = np.arange(lags[k] - 0.6, lags[k] + 0.6, 1 / fs)
    best = None
    for sgn in (1, -1):
        rr = masked_xcorr(tv, np.nan_to_num(thf), vth, ta, sgn * ang, lag2)
        j = int(np.nanargmax(rr))
        if best is None or rr[j] > best[1]:
            best = (float(lag2[j]), float(rr[j]))
    out.update(rep_thigh_offset_s=best[0], rep_thigh_r=best[1])
    # per-traverse alignment
    per = []
    for tr in traverses:
        m = (tv >= tr["t"][0] - 0.3) & (tv <= tr["t"][-1] + 0.3)
        l3 = np.arange(lags[k] - 0.4, lags[k] + 0.4, 1 / fs)
        rr = masked_xcorr(tv[m], yv[m], np.ones(m.sum(), bool), te, ye, l3)
        if np.isfinite(rr).any():
            j = int(np.nanargmax(rr))
            per.append((float(l3[j]), float(rr[j])))
    pt = np.array([p[0] for p in per if p[1] >= 0.3])
    out.update(n_traverses_aligned=len(pt), traverse_offsets_s=[round(p[0], 3) for p in per],
               traverse_offset_sd_s=float(np.std(pt, ddof=1)) if len(pt) > 1 else np.nan,
               traverse_offset_range_s=float(np.ptp(pt)) if len(pt) > 1 else np.nan)
    agree = abs(out["rep_impact_offset_s"] - out["rep_thigh_offset_s"])
    out["methods_disagreement_s"] = agree
    spread = out["traverse_offset_sd_s"]
    if (agree <= 0.1 and out["rep_impact_r"] >= 0.3 and out["rep_impact_peak_ratio"] >= 1.1
            and len(pt) >= 3 and spread <= 0.08):
        unc = max(0.05, agree, 2 * spread)
        out.update(offset_s=out["rep_impact_offset_s"], uncertainty_s=unc, confidence="moderate",
                   method="whole repetition: foot impacts + thigh rotation agree; per-traverse offsets consistent")
    else:
        out.update(offset_s=out["rep_impact_offset_s"], uncertainty_s=0.5, confidence="low",
                   method="whole repetition: methods disagree or traverses inconsistent")
    return out
