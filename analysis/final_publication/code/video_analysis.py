"""Video analysis: inventory, pose and pole tracking (cached), kinematics per trial.

Pose estimation and pole detection reuse the TrailBuddy Analyzer implementation
(``app/src/trailbuddy/core``: RTMPose-x Halpe-26 via rtmlib with crop tracking,
and the wrist-anchored colour + Hough pole detector), so the computation is not
duplicated between the application and this analysis.

Every video is tracked once over its full length and the result is cached in
``data/pose/<video>.npz``; later steps (synchronisation, segmentation,
kinematics) read the cache, so an interrupted run resumes where it stopped.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from config import APP_SRC, POSE_DIR, VIDEO_DIR

sys.path.insert(0, str(APP_SRC))
from trailbuddy.core import pole_auto, pose_rtm, segmentation  # noqa: E402
from trailbuddy.core.landmarks import PoseSeries  # noqa: E402


def probe(path: Path) -> dict:
    """Container metadata via ffprobe (creation time, duration, size, frame rate, device)."""
    out = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams",
                          str(path)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    f, tags = d["format"], d["format"].get("tags", {})
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = (int(x) for x in v["avg_frame_rate"].split("/"))
    return dict(file=path.name, created=tags.get("com.apple.quicktime.creationdate", tags.get("creation_time")),
                device=tags.get("com.apple.quicktime.model", ""), duration_s=float(f["duration"]),
                width=int(v["width"]), height=int(v["height"]), nominal_fps=v["r_frame_rate"],
                mean_fps=num / den if den else np.nan, n_frames=int(v.get("nb_frames", 0)),
                n_audio=sum(s["codec_type"] == "audio" for s in d["streams"]), size_bytes=int(f["size"]))


def pose_path(video: str, kind: str = "") -> Path:
    sub = POSE_DIR / kind if kind else POSE_DIR
    return sub / (Path(video).stem.replace(" ", "_") + ".npz")


def track_video(video: Path, mode: str = "accurate", stride: int = 1, poles: bool = True,
                start_s: float | None = None, end_s: float | None = None, kind: str = "",
                seed: dict | None = None) -> Path:
    """Pose (and pole) tracking of frames [start_s, end_s) of a video, cached as an .npz file."""
    out = pose_path(video.name, kind)
    if out.is_file():
        return out
    t0 = time.time()
    fps = probe(video)["mean_fps"]
    f0 = 0 if start_s is None else max(0, int(round(start_s * fps)))
    f1 = None if end_s is None else int(round(end_s * fps))
    if seed is not None:
        ps = seeded_estimate(video, seed["seed_hip"], seed["seed_h"], f0 / fps, None if f1 is None else f1 / fps, mode)
    else:
        ps = pose_rtm.estimate(video, start_frame=f0, end_frame=f1, mode=mode, stride=stride)
    arrays = dict(t=ps.t, xy=ps.xy.astype(np.float32), vis=ps.visibility.astype(np.float32),
                  fps=ps.fps, width=ps.width, height=ps.height)
    if poles:
        tracks = pole_auto.track_poles(str(video), ps, frame0=f0)
        for side, tr in tracks.items():
            arrays[f"pole_{side}_tip"] = tr.tip.astype(np.float32)
            arrays[f"pole_{side}_conf"] = tr.confidence.astype(np.float32)
    arrays["meta"] = json.dumps({**ps.meta, "seconds": time.time() - t0, "video": video.name})
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **arrays)
    tmp.rename(out)
    return out


def people_pass(video: Path, stride: int = 5) -> Path:
    """Fast pass: every person the TrailBuddy detector finds in every ``stride``-th frame (hip centre,
    body height, mean keypoint score). Used only to identify the participant and the trial window."""
    out = pose_path(video.name, "people")
    if out.is_file():
        return out
    from trailbuddy.core.video import FrameReader
    det = pose_rtm.detector("balanced")
    reader = FrameReader(video)
    fps = reader.info.fps
    rows = []
    for i, frame in reader.iter_range(0, reader.info.n_frames):
        if i % stride:
            continue
        kps, sc = det(frame)
        for k, s_ in zip(kps, sc):
            good = s_ > 0.3
            hips = [j for j in (11, 12) if s_[j] > 0.3]
            if good.sum() < 8 or not hips:
                continue
            hip = np.mean(k[hips], axis=0)
            h = float(np.ptp(k[good][:, 1]))
            rows.append((i, i / fps, hip[0], hip[1], h, float(np.mean(s_))))
    reader.close()
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, det=np.array(rows, float).reshape(-1, 6), fps=fps, stride=stride)
    return out


def participant_track(video: str, terrain: str):
    """Link the fast-pass detections into tracks and pick the participant's trial.

    Stairs/ramp: the track whose hips descend the most (in body heights) while travelling sideways.
    Returns dict(start_s, end_s, seed_hip, seed_h) or None.
    """
    z = np.load(pose_path(video, "people"))
    d, stride = z["det"], int(z["stride"])
    tracks: list[list[np.ndarray]] = []
    for f in np.unique(d[:, 0]):
        cur = d[d[:, 0] == f]
        used = set()
        for tr in tracks:
            last = tr[-1]
            gap = (f - last[0]) / stride
            if gap > 15:
                continue
            dist = np.hypot(cur[:, 2] - last[2], cur[:, 3] - last[3]) / max(last[4], 1)
            dist[list(used)] = np.inf
            j = int(np.argmin(dist)) if len(dist) else -1
            if j >= 0 and dist[j] < 0.15 * gap + 0.1 and abs(cur[j, 4] - last[4]) / max(last[4], 1) < 0.4:
                tr.append(cur[j])
                used.add(j)
        for j in range(len(cur)):
            if j not in used:
                tracks.append([cur[j]])
    best, best_score = None, 0.0
    for tr in tracks:
        a = np.array(tr)
        if len(a) < 10:
            continue
        h = np.median(a[:, 4])
        y = a[:, 3] / h
        x = a[:, 2] / h
        # largest drop of the hips (image y grows downward) between an earlier and a later sample, with the
        # body size roughly constant (walking toward the camera also moves the hips down the image, but
        # the body grows) and a sideways component (stairs/ramp run across the image)
        hs = a[:, 4]
        drop, k0, k1 = 0.0, 0, 0
        for j in range(1, len(a)):
            i = int(np.argmin(y[: j + 1]))
            dj = y[j] - y[i]
            if dj > drop and abs(hs[j] / hs[i] - 1) < 0.25 and abs(x[j] - x[i]) > 0.3:
                drop, k0, k1 = dj, i, j
        if drop > 0:
            # descent start = last sample before the drop still within 5 % of the drop of the top position
            k0 = int(np.flatnonzero(y[: k1 + 1] <= y[k0] + 0.05 * drop)[-1])
        score = drop
        if terrain == "Flat":
            score = float(np.ptp(x)) * len(a)
        if score > best_score:
            best_score, best = score, (a, k0, k1, h)
    if best is None:
        return None
    a, k0, k1, h = best
    return dict(start_s=float(a[k0, 1]), end_s=float(a[k1, 1]), seed_hip=a[k0, 2:4].tolist(), seed_h=float(a[k0, 4]),
                drop_body_heights=float((a[k1, 3] - a[k0, 3]) / h), track_start_s=float(a[0, 1]),
                track_end_s=float(a[-1, 1]))


def walking_bouts(video: str, min_travel_h: float = 2.0, v_min: float = 0.3, gap_s: float = 1.0) -> list[dict]:
    """Level-walking traverses in a long recording, from the fast detection pass.

    The participant is the tallest person in the image in these recordings (a seated person and objects on
    the desk are smaller), so in each sampled frame the tallest detection is taken if it is at least 70 % of
    the 80th percentile of the per-frame tallest body height. A traverse is a run of samples with horizontal hip speed above
    ``v_min`` body heights per second in one direction (gaps up to ``gap_s`` bridged) that covers at least
    ``min_travel_h`` body heights and lasts at least 2 s.
    """
    z = np.load(pose_path(video, "people"))
    d = z["det"]
    if not len(d):
        return []
    fmax = np.array([d[d[:, 0] == f, 4].max() for f in np.unique(d[:, 0])])
    href = np.percentile(fmax, 80)          # robust to brief close-ups of people near the camera
    tall = d[d[:, 4] >= 0.7 * href]
    rows = [c[np.argmax(c[:, 4])] for f in np.unique(tall[:, 0]) for c in [tall[tall[:, 0] == f]]]
    a = np.array(rows)
    if len(a) < 3:
        return []
    t, x, h = a[:, 1], a[:, 2], a[:, 4]
    v = np.gradient(x, t) / np.median(h)
    idx = np.flatnonzero(np.abs(v) > v_min)
    if not idx.size:
        return []
    groups = [[idx[0]]]
    for k in idx[1:]:
        last = groups[-1][-1]
        if t[k] - t[last] <= gap_s and np.sign(v[k]) == np.sign(v[last]):
            groups[-1].append(k)
        else:
            groups.append([k])
    out = []
    for g in groups:
        g = np.array(g)
        travel = abs(x[g[-1]] - x[g[0]]) / np.median(h[g])
        if travel >= min_travel_h and t[g[-1]] - t[g[0]] >= 2.0:
            out.append(dict(start_s=float(t[g[0]]), end_s=float(t[g[-1]]), seed_hip=a[g[0], 2:4].tolist(),
                            seed_h=float(h[g[0]]), travel_h=float(travel), direction=int(np.sign(v[g[0]]))))
    return out


def rep_groups(bouts: list[dict], n_reps: int, rep_gap_s: float = 8.0) -> list[list[dict]]:
    """Group traverses into repetitions: pauses longer than ``rep_gap_s`` separate repetitions; if that gives
    fewer than ``n_reps`` groups, the longest remaining pauses of at least 3 s also split. The ``n_reps``
    groups with the most walking are kept (walking before or after the task is dropped), in time order."""
    if not bouts:
        return []
    groups = [[bouts[0]]]
    for b in bouts[1:]:
        if b["start_s"] - groups[-1][-1]["end_s"] > rep_gap_s:
            groups.append([b])
        else:
            groups[-1].append(b)
    while len(groups) < n_reps:
        cands = [(g[i + 1]["start_s"] - g[i]["end_s"], gi, i) for gi, g in enumerate(groups)
                 for i in range(len(g) - 1)]
        if not cands or max(cands)[0] < 3.0:
            break
        _, gi, i = max(cands)
        groups[gi:gi + 1] = [groups[gi][:i + 1], groups[gi][i + 1:]]
    groups = sorted(groups, key=lambda g: -sum(b["end_s"] - b["start_s"] for b in g))[:n_reps]
    return sorted(groups, key=lambda g: g[0]["start_s"])


def rep_passes(bouts: list[dict], n_reps: int, rep_gap_s: float = 8.0) -> list[dict]:
    """The longest traverse of each repetition (see ``rep_groups``)."""
    out = []
    for g in rep_groups(bouts, n_reps, rep_gap_s):
        best = max(g, key=lambda b: b["end_s"] - b["start_s"])
        out.append(dict(best, rep_start_s=g[0]["start_s"], rep_end_s=g[-1]["end_s"], n_traverses=len(g)))
    return out


def all_traverses(video: str, n_reps: int) -> list[dict]:
    """Every straight-line traverse of every repetition, labelled with its repetition (1-based, in time order)
    and its index within the repetition."""
    out = []
    for r, g in enumerate(rep_groups(walking_bouts(video), n_reps), start=1):
        for k, b in enumerate(g, start=1):
            out.append(dict(b, rep_index=r, traverse=k, n_traverses=len(g), rep_start_s=g[0]["start_s"],
                            rep_end_s=g[-1]["end_s"]))
    return out


def track_traverses(video: Path, n_reps: int, mode: str = "accurate", pad_s: float = 0.7) -> list[dict]:
    """Seeded pose + pole tracking of every traverse (one cache file per traverse; existing ones reused)."""
    trs = all_traverses(video.stem, n_reps)
    for i, p in enumerate(trs):
        t0 = time.time()
        f = track_video(video, mode=mode, start_s=max(0.0, p["start_s"] - pad_s), end_s=p["end_s"] + pad_s,
                        kind=f"passes/t{p['start_s']:.1f}", seed=dict(seed_hip=p["seed_hip"], seed_h=p["seed_h"]))
        p["cache"] = str(f.relative_to(POSE_DIR))
        print(f"  {video.stem} rep {p['rep_index']} traverse {p['traverse']}/{p['n_traverses']} "
              f"t={p['start_s']:.1f} s  {time.time() - t0:.0f} s", flush=True)
    return trs


def track_passes(video: Path, passes: list[dict], mode: str = "accurate", pad_s: float = 0.7) -> Path:
    """Seeded pose + pole tracking of each pass, merged into one file on the video's frame grid (frames
    outside the passes are missing)."""
    out = pose_path(video.name)
    if out.is_file():
        return out
    t0 = time.time()
    fps = probe(video)["mean_fps"]
    parts = []
    for p in passes:
        seed = dict(seed_hip=p["seed_hip"], seed_h=p["seed_h"])
        f = track_video(video, mode=mode, start_s=max(0.0, p["start_s"] - pad_s), end_s=p["end_s"] + pad_s,
                        kind=f"passes/t{p['start_s']:.1f}", seed=seed)
        parts.append(np.load(f, allow_pickle=False))
    fr = [np.round(z["t"] * fps).astype(int) for z in parts]
    lo, hi = min(f.min() for f in fr), max(f.max() for f in fr)
    n = hi - lo + 1
    xy = np.full((n,) + parts[0]["xy"].shape[1:], np.nan, np.float32)
    vis = np.zeros((n,) + parts[0]["vis"].shape[1:], np.float32)
    arrays = dict(t=(lo + np.arange(n)) / fps, xy=xy, vis=vis, fps=parts[0]["fps"], width=parts[0]["width"],
                  height=parts[0]["height"])
    for side in ("left", "right"):
        if all(f"pole_{side}_tip" in z for z in parts):
            arrays[f"pole_{side}_tip"] = np.full((n, 2), np.nan, np.float32)
            arrays[f"pole_{side}_conf"] = np.zeros(n, np.float32)
    for z, f in zip(parts, fr):
        i = f - lo
        xy[i], vis[i] = z["xy"], z["vis"]
        for side in ("left", "right"):
            if f"pole_{side}_tip" in arrays:
                arrays[f"pole_{side}_tip"][i] = z[f"pole_{side}_tip"]
                arrays[f"pole_{side}_conf"][i] = z[f"pole_{side}_conf"]
    meta = json.loads(str(parts[0]["meta"]))
    arrays["meta"] = json.dumps({**meta, "seconds": time.time() - t0, "video": video.name,
                                 "passes": [{k: v for k, v in p.items() if k not in ("seed_hip",)} for p in passes]})
    tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **arrays)
    tmp.rename(out)
    return out


def seeded_estimate(video: Path, seed_hip, seed_h, start_s: float, end_s: float | None, mode: str = "accurate"):
    """TrailBuddy pose tracking started from a known participant position (instead of 'largest person')."""
    orig = pose_rtm.select_target

    def select(kps, scores, prev, img_w, img_h):
        if prev is None:
            prev = {"hip": np.asarray(seed_hip, float), "h": float(seed_h), "frames_since": 3}
        return orig(kps, scores, prev, img_w, img_h)

    fps = probe(video)["mean_fps"]
    pose_rtm.select_target = select
    try:
        return pose_rtm.estimate(video, start_frame=max(0, int(round(start_s * fps))),
                                 end_frame=None if end_s is None else int(round(end_s * fps)), mode=mode)
    finally:
        pose_rtm.select_target = orig


def load_pose(video: str, kind: str = "") -> tuple[PoseSeries, dict]:
    z = np.load(pose_path(video, kind), allow_pickle=False)
    ps = PoseSeries(z["t"], z["xy"].astype(float), z["vis"].astype(float), float(z["fps"]), int(z["width"]),
                    int(z["height"]), video, json.loads(str(z["meta"])))
    poles = {s: dict(tip=z[f"pole_{s}_tip"].astype(float), conf=z[f"pole_{s}_conf"].astype(float))
             for s in ("left", "right") if f"pole_{s}_tip" in z}
    return ps, poles





# --------------------------------------------------------------------------- inventory and pairing

def extract_audio(video: Path, cache_dir: Path) -> Path:
    """Mono 8 kHz WAV of the soundtrack (cached; used for camera-to-camera synchronisation only)."""
    out = cache_dir / (video.stem.replace(" ", "_") + ".wav")
    if not out.is_file():
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "8000",
                        str(out)], check=True)
    return out


def inventory(probe_cache: Path | None = None):
    """One row per video file: metadata, camera view, terrain, condition, trial(s), front/side partner.

    Location tags in the files are deliberately not read or stored.
    """
    import pandas as pd
    from datetime import datetime

    from config import DUPLICATE_VIDEOS, VIDEO_TRIALS
    files = sorted(VIDEO_DIR.glob("*.mov"))
    if probe_cache is not None and probe_cache.is_file():
        cached = json.loads(probe_cache.read_text())
    else:
        cached = {}
    rows = []
    for name in sorted({p.name for p in files} | {k for k in cached}):
        p = VIDEO_DIR / name
        rows.append(probe(p) if p.is_file() else cached[name])
    if probe_cache is not None:
        probe_cache.parent.mkdir(parents=True, exist_ok=True)
        probe_cache.write_text(json.dumps({r["file"]: r for r in rows}, indent=1, default=str))
    inv = pd.DataFrame(rows)
    inv["video"] = inv["file"].str.replace(".mov", "", regex=False)
    inv["camera"] = np.where(inv["device"].str.contains("15 Pro"), "front", "side")
    inv["view"] = np.where(inv["camera"] == "front", "frontal (anterior)", "sagittal (right side)")
    side = {v[0]: v for v in VIDEO_TRIALS}
    front = {v[6]: v for v in VIDEO_TRIALS if v[6]}
    recs = []
    for _, r in inv.iterrows():
        v = r["video"]
        key = DUPLICATE_VIDEOS.get(v, v)
        t = side.get(key) or front.get(key)
        rec = dict(date=None, terrain=None, condition=None, emg_stem=None, reps=None, partner=None,
                   duplicate_of=DUPLICATE_VIDEOS.get(v, ""))
        if t:
            reps = "" if t[5] is None else ";".join(str(x) for x in t[5])
            rec.update(date=t[1], terrain=t[2], condition=t[3], emg_stem=t[4], reps=reps,
                       partner=(t[6] or "") if key in side else t[0])
        recs.append(rec)
    inv = pd.concat([inv, pd.DataFrame(recs)], axis=1)
    inv["created_local"] = inv["created"].map(lambda s: datetime.fromisoformat(s).strftime("%Y-%m-%d %H:%M:%S"))
    inv["paired"] = inv["partner"].fillna("").ne("")
    inv["analysed"] = inv["duplicate_of"].eq("") & inv["terrain"].notna()
    return inv


def camera_pairs(inv, audio_dir: Path):
    """Audio cross-correlation offset for every side/front pair (t_front = t_side - offset_s)."""
    import pandas as pd
    from datetime import datetime

    from synchronization import HOP, audio_envelope, xcorr_offset
    rows = []
    sides = inv[(inv["camera"] == "side") & inv["analysed"]]
    for _, r in sides.iterrows():
        if not r["partner"]:
            rows.append(dict(side=r["video"], front="", status="no front recording"))
            continue
        f = inv.set_index("video").loc[r["partner"]]
        ws = extract_audio(VIDEO_DIR / r["file"], audio_dir)
        wf = extract_audio(VIDEO_DIR / f["file"], audio_dir)
        es, ef = audio_envelope(ws), audio_envelope(wf)
        dct = (datetime.fromisoformat(f["created"]) - datetime.fromisoformat(r["created"])).total_seconds()
        lag, rr, ratio, _ = xcorr_offset(es, ef, dct, 5.0, HOP)
        consistent = abs(lag - dct) < 1.0     # creation times are truncated to whole seconds
        conf = "high" if (ratio >= 3 and consistent) else ("moderate" if consistent else "low")
        rows.append(dict(side=r["video"], front=r["partner"], creation_diff_s=dct, offset_s=round(lag, 2),
                         peak_r=round(rr, 3), peak_ratio=round(ratio, 2), consistent_with_clock=consistent,
                         confidence=conf, uncertainty_s=0.02 if conf == "high" else 0.05,
                         status="synchronised"))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    # python video_analysis.py [--mode balanced] [--stride 2] [--full] IMG_1977 IMG_1978 ...
    # Level-walking side videos (IMG_1936-1939): the fast pass finds the traverses; the longest traverse of
    # each repetition is tracked with the accurate model, seeded on the participant.
    # Stair/ramp side videos: a fast detection pass identifies the participant's descent (bystanders walk
    # through several clips), then the accurate model tracks the participant from 2 s before to 1.5 s after
    # it. --full tracks the whole file (level walking, front videos). Cached results are skipped.
    import argparse

    from config import VIDEO_TRIALS
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--mode", default="accurate")
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    terrain = {v[0]: v[2] for v in VIDEO_TRIALS}
    reps = {v[0]: v[5] for v in VIDEO_TRIALS}
    for n in a.videos:
        t = time.time()
        v = VIDEO_DIR / f"{n}.mov"
        s0 = s1 = seed = None
        if not a.full and terrain.get(n) == "Flat":
            people_pass(v)
            passes = rep_passes(walking_bouts(n), len(reps.get(n, ())) or 3)
            p = track_passes(v, passes, mode=a.mode)
            print(f"{n}: {p.name} passes {[(round(q['start_s'], 1), round(q['end_s'], 1)) for q in passes]} "
                  f"{time.time() - t:.0f} s", flush=True)
            continue
        if not a.full and terrain.get(n) in ("Stairs", "Ramp"):
            people_pass(v)
            seed = participant_track(n, terrain[n])
            if seed:
                s0, s1 = max(0.0, seed["start_s"] - 2.0), seed["end_s"] + 1.5
                seed = dict(seed, seed_hip=seed["seed_hip"], seed_h=seed["seed_h"])
        p = track_video(v, mode=a.mode, stride=a.stride, start_s=s0, end_s=s1, seed=seed)
        print(f"{n}: {p.name} window {s0}-{s1} {time.time() - t:.0f} s", flush=True)


# --------------------------------------------------------------------------- trial windows and kinematics

def sub_pose(ps: PoseSeries, poles: dict, a: float, b: float):
    """Pose and pole tracks restricted to [a, b] s (video clock), as TrailBuddy objects."""
    from trailbuddy.core.pole import PoleTrack
    m = (ps.t >= a) & (ps.t <= b)
    sub = PoseSeries(ps.t[m], ps.xy[m], ps.visibility[m], ps.fps, ps.width, ps.height, ps.source, dict(ps.meta))
    tracks = {}
    for side, p in poles.items():
        conf = p["conf"][m]
        tip = np.where(conf[:, None] > 0.15, p["tip"][m], np.nan)
        tracks[side] = PoleTrack(sub.t, tip, confidence=conf, method="auto")
    return sub, tracks


def _smooth_hip(ps: PoseSeries, a: float, b: float):
    from scipy.ndimage import median_filter
    m = (ps.t >= a) & (ps.t <= b)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            hip = np.nanmean(ps.xy[:, [23, 24]], axis=1)
    ok = m & np.isfinite(hip).all(axis=1)
    tt = ps.t[m]
    x = np.interp(tt, ps.t[ok], hip[ok, 0])
    y = np.interp(tt, ps.t[ok], hip[ok, 1])
    w = max(3, int(round(0.5 * ps.fps)) | 1)
    return tt, median_filter(x, w, mode="nearest"), median_filter(y, w, mode="nearest"), float(ok.sum() / max(m.sum(), 1))


def _body_size_px(ps: PoseSeries, a: float, b: float) -> float:
    """Median mid-shoulder to mid-ankle distance (px) in [a, b]."""
    import warnings
    m = (ps.t >= a) & (ps.t <= b)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        sh = np.nanmean(ps.xy[m][:, [11, 12]], axis=1)
        an = np.nanmean(ps.xy[m][:, [27, 28]], axis=1)
        return float(np.nanmedian(np.hypot(*(an - sh).T)))


def _approach_cut(ps: PoseSeries, a: float, b: float, max_ratio: float = 1.25, gap_s: float = 0.5) -> float:
    """End of the part of a movement bout that stays at one camera distance.

    The image-space hip also drops when the participant walks toward the camera after the descent, and a
    single bout can contain both. The bout is cut where the body (mid-shoulder to mid-ankle distance, px)
    becomes more than ``max_ratio`` times its size in the first second, or where the participant leaves the
    image for more than ``gap_s``.
    """
    import warnings
    from scipy.ndimage import median_filter
    m = (ps.t >= a) & (ps.t <= b)
    idx = np.flatnonzero(m)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        sh = np.nanmean(ps.xy[idx][:, [11, 12]], axis=1)
        an = np.nanmean(ps.xy[idx][:, [27, 28]], axis=1)
    size = np.hypot(*(an - sh).T)
    ok = np.isfinite(size)
    if ok.sum() < 10:
        return b
    tt = ps.t[idx]
    s = median_filter(np.interp(tt, tt[ok], size[ok]), max(3, int(round(0.5 * ps.fps)) | 1), mode="nearest")
    s0 = np.median(s[tt <= tt[0] + 1.0])
    big = np.flatnonzero(s > max_ratio * s0)
    cut = tt[big[0]] if len(big) else b
    # long tracking gaps (participant out of the image)
    edges = np.flatnonzero(np.diff(np.concatenate(([0], (~ok).astype(int), [0]))))
    for g0, g1 in zip(edges[::2], edges[1::2]):
        if tt[min(g1, len(tt) - 1)] - tt[g0] > gap_s and tt[g0] > tt[0] + 1.0:
            cut = min(cut, tt[g0])
            break
    return float(cut)


def descent_task_window(ps: PoseSeries, lo: float = 0.03, hi: float = 0.95, pad_after_s: float = 0.3) -> dict | None:
    """Stair/ramp task window: from the start of the hip drop to the end of the travel along the stairs/ramp.

    The TrailBuddy segmentation gives the movement bout with the largest hip drop. Inside it, the window
    starts when the hips have dropped by ``lo`` of the bout's drop (backed up to the last quiet frame, i.e.
    the first step down) and ends 0.3 s after the hips reach 97 % of their lowest level (the last step down),
    searched only before the sideways travel ends (``hi``), so that walking on at the bottom, turning, or
    walking toward the camera is excluded, as is standing at the top.
    """
    segs = segmentation.candidate_segments(ps)
    # the TrailBuddy rule (largest hip drop) is applied to each bout after cutting off any walk toward the
    # camera, and only to bouts with sideways travel of at least 0.3 body heights
    best, b_end, best_drop = None, None, 0.0
    for sg in segs:
        cut = _approach_cut(ps, sg["start_s"], sg["end_s"])
        if cut - sg["start_s"] < 1.0:
            continue
        tt_, x_, y_, _ = _smooth_hip(ps, sg["start_s"], cut)
        size = _body_size_px(ps, sg["start_s"], cut)
        drop = (y_.max() - y_[0]) / size
        if (x_.max() - x_.min()) / size < 0.3 or drop <= best_drop:
            continue
        best, b_end, best_drop = sg, cut, drop
    if best is None or best_drop < 0.15:
        return None
    tt, x, y, tracked = _smooth_hip(ps, best["start_s"], b_end)
    # walking direction = sideways motion while the hips drop from 5 % to 50 % of the bout's drop
    dy = y - y[0]
    i05 = int(np.argmax(dy >= 0.05 * dy.max()))
    i50 = int(np.argmax(dy >= 0.5 * dy.max()))
    d = 1 if x[i50] >= x[i05] else -1
    k = i50 + int(np.argmax(d * x[i50:]))
    trav = d * (x[: k + 1] - x[0])
    i_trav = int(np.argmax(trav >= hi * trav.max()))
    # end of the descent: the hips reach 97 % of their lowest level before the end of the sideways travel
    # (afterwards the participant walks on the floor, turns, or walks toward the camera), + 0.3 s so that
    # the loading phase of the last step is included
    drop = y[: i_trav + 1] - y[0]
    i97 = int(np.argmax(drop >= 0.97 * drop.max()))
    i1 = min(i_trav, int(np.searchsorted(tt, tt[i97] + pad_after_s)))
    i0 = int(np.argmax(drop > lo * max(drop.max(), 1e-6)))
    # back up to the last quiet frame before the first step (hip speed below 10 % of its median)
    v = np.hypot(np.gradient(x, tt), np.gradient(y, tt))
    vq = 0.1 * np.median(v[i0:i1 + 1])
    j = i0
    while j > 0 and v[j] > vq:
        j -= 1
    return dict(start_s=float(tt[j]), end_s=float(tt[i1]), direction=d, bout_start_s=best["start_s"],
                bout_end_s=best["end_s"], tracked_fraction=tracked, hip_drop_px=float(y[i1] - y[j]),
                method="first step down to last step down (hip height), video")


MIN_SWING_REL = 0.35   # a foot "swing" must move the foot >= 35 % of the 75th-percentile swing of that foot


def detect_gait_validated(kin, rel_threshold: float = 0.15, min_duration: float = 0.08):
    """TrailBuddy contact detection plus a swing-displacement check.

    The app detects stance as intervals in which the heel or toe is stationary. When the foot is briefly
    re-adjusted on a step (seen in the slower pole trials on the stairs), one stance is split in two and a
    spurious foot strike appears. Two consecutive contacts of the same foot are therefore merged when the foot
    moved less than ``MIN_SWING_REL`` of the 75th percentile of that foot's swing displacements (the median is biased by the split stances themselves) between them (displacement of
    the less-moving of heel and toe), or when the heel rose less than ``MIN_SWING_REL`` of its 75th-percentile swing
    clearance (heel lowering after a forefoot landing is not a swing) while the foot also moved less than 70 % of
    that 75th percentile.
    """
    from trailbuddy.core.events import ContactInterval, GaitEvents, contact_intervals
    contacts = {}
    for s in ("left", "right"):
        iv = contact_intervals(kin.t, kin.get(s, "heel"), rel_threshold, None, min_duration,
                               pos2=kin.get(s, "foot_index"))
        # displacement of the less-moving of heel and toe: a real swing moves both, whereas lowering the heel
        # after a forefoot landing (stairs) or lowering the forefoot after a heel strike (level) moves only one
        he, to = kin.get(s, "heel"), kin.get(s, "foot_index")
        disp = np.array([min(np.hypot(*(he[b.start_i] - he[a.end_i])), np.hypot(*(to[b.start_i] - to[a.end_i])))
                         for a, b in zip(iv[:-1], iv[1:])])
        # heel clearance: how far the heel rises (image up) between the two contacts; a real swing lifts the heel,
        # whereas a split stance does not
        rise = np.array([np.nanmax(he[a.end_i, 1] - he[a.end_i:b.start_i + 1, 1]) if b.start_i > a.end_i else 0.0
                         for a, b in zip(iv[:-1], iv[1:])])
        p75 = np.nanpercentile(disp, 75) if np.isfinite(disp).sum() >= 2 else np.nan
        thr = MIN_SWING_REL * p75 if np.isfinite(p75) else 0.0
        thr_r = MIN_SWING_REL * np.nanpercentile(rise, 75) if np.isfinite(rise).sum() >= 2 else 0.0
        out = list(iv[:1])
        for k, nxt in enumerate(iv[1:]):
            d, r = disp[k], rise[k]
            # the heel-rise test applies only when the foot also travelled clearly less than a typical swing:
            # on level ground a far-side heel barely rises in the image although the foot swings a full step
            short = np.isfinite(d) and np.isfinite(p75) and d < 0.7 * p75
            if (np.isfinite(d) and d < thr) or (np.isfinite(r) and r < thr_r and short):
                a = out[-1]
                out[-1] = ContactInterval(a.start_s, nxt.end_s, a.start_i, nxt.end_i)
            else:
                out.append(nxt)
        contacts[s] = out
    return GaitEvents(contacts, len(kin.t))


def analyse_window(ps: PoseSeries, poles: dict, a: float, b: float, p, uses_poles: bool, side: str = "right",
                   load_mode: str = "video", pole_pct_bw: float = 0.0, body_mass: float | None = None,
                   **settings):
    """Run the TrailBuddy trial analysis (kinematics, gait events, optional scenario kinetics) on [a, b]."""
    import warnings

    import trailbuddy.core.analysis as tba
    from trailbuddy.core.analysis import AnalysisSettings, analyse
    tba.detect_gait = detect_gait_validated          # swing-displacement check (see detect_gait_validated)
    sub, tracks = sub_pose(ps, poles, a, b)
    s = AnalysisSettings(side=side, load_mode=load_mode, pole_pct_bw=pole_pct_bw,
                         pole_force_mode="scenario" if (uses_poles and load_mode == "scenario") else "none",
                         **settings)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return analyse(sub, body_mass or p.body_mass_workbook_kg, p.height_m, s, uses_poles=uses_poles,
                       poles=tracks if uses_poles else None,
                       segments={"thigh_m": p.thigh_m, "shank_m": p.shank_m})


KIN_KEYS = ["knee_flexion_peak", "knee_flexion_at_contact", "knee_flexion_velocity_peak", "hip_flexion_peak",
            "ankle_dorsiflexion_peak", "trunk_lean_mean", "shoulder_flexion_peak", "elbow_flexion_mean", "speed",
            "cadence", "step_time_mean", "step_time_cv", "stance_time_mean", "pole_contact_time",
            "pole_angle_at_contact", "pole_plant_timing", "pole_simultaneous_fraction", "steps_without_pole"]


def _strikes(events: "pd.DataFrame", side: str) -> np.ndarray:
    e = events[events.event == f"{side}_foot_strike"]
    return np.sort(e.start_s.to_numpy())


def kinematic_metrics(res, side: str = "right") -> dict:
    """Trial-level kinematic and gait measures from a TrailBuddy TrialResult (video estimates, 2D)."""
    import warnings

    from trailbuddy.core.events import normalize_cycle
    ts, ev = res.timeseries, res.events
    t = ts.time_s.to_numpy()
    out = {k: res.metric(k).value if res.metric(k) else np.nan for k in KIN_KEYS}
    out = {k: (np.nan if v is None else float(v)) for k, v in out.items()}
    rs, ls = _strikes(ev, side), _strikes(ev, "left" if side == "right" else "right")
    out["task_time_s"] = float(t[-1] - t[0])
    out["n_steps"] = int(len(rs) + len(ls))                      # foot strikes of either foot
    out["n_strides"] = int(max(0, len(rs) - 1))                  # complete strides of the analysed leg
    st = np.diff(rs)
    out["stride_time_mean"] = float(st.mean()) if len(st) else np.nan
    out["stride_time_sd"] = float(st.std(ddof=1)) if len(st) > 1 else np.nan
    me = ts.get(f"{side}_stance", pd.Series(np.zeros(len(t)))).to_numpy() > 0
    ot = ts.get(f"{'left' if side == 'right' else 'right'}_stance", pd.Series(np.zeros(len(t)))).to_numpy() > 0
    out["double_support_pct"] = float(100 * (me & ot).mean())
    kf = ts[f"{side}_knee_flexion_deg"].to_numpy()
    el = ts[f"{side}_elbow_flexion_deg"].to_numpy()
    sh = ts[f"{side}_shoulder_flexion_deg"].to_numpy()
    roms, el_roms, sh_roms, curves, stride_len = [], [], [], [], []
    hx = ts.get(f"{side}_heel_x_m")
    for a, b in zip(rs[:-1], rs[1:]):
        m = (t >= a) & (t <= b)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            if np.isfinite(kf[m]).mean() > 0.8:
                roms.append(np.nanmax(kf[m]) - np.nanmin(kf[m]))
                curves.append(normalize_cycle(t, kf, a, b))
            if np.isfinite(el[m]).mean() > 0.8:
                el_roms.append(np.nanmax(el[m]) - np.nanmin(el[m]))
            if np.isfinite(sh[m]).mean() > 0.8:
                sh_roms.append(np.nanmax(sh[m]) - np.nanmin(sh[m]))
        if hx is not None:
            ia, ib = np.searchsorted(t, a), min(np.searchsorted(t, b), len(t) - 1)
            stride_len.append(abs(hx.iloc[ib] - hx.iloc[ia]))
    out["knee_rom_stride_median"] = float(np.median(roms)) if roms else np.nan
    out["elbow_rom_stride_median"] = float(np.median(el_roms)) if el_roms else np.nan
    out["shoulder_rom_stride_median"] = float(np.median(sh_roms)) if sh_roms else np.nan
    out["stride_length_m"] = float(np.nanmedian(stride_len)) if stride_len else np.nan
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        out["knee_flexion_mean_stance"] = float(np.nanmean(kf[me])) if me.any() else np.nan
        out["elbow_flexion_peak"] = float(np.nanmax(el)) if np.isfinite(el).any() else np.nan
        out["shoulder_flexion_mean"] = float(np.nanmean(sh))
    y = ts.get("mid_hip_y_m")
    if y is not None and y.notna().sum() > 10:
        yy = y.to_numpy()
        n = max(3, int(0.3 * res.quality.get("fps", 30)))
        out["vertical_drop_m"] = float(np.nanmedian(yy[:n]) - np.nanmedian(yy[-n:]))
    # pole tip relative to the shoulder at each plant (m, + = ahead in the walking direction)
    rel = []
    for pside in ("left", "right"):
        tip = ts.get(f"pole_{pside}_tip_x_m")
        shx = ts.get(f"{side}_shoulder_x_m")
        if tip is None or shx is None:
            continue
        for _, e in ev[ev.event == f"pole_{pside}_contact"].iterrows():
            i = int(np.searchsorted(t, e.start_s))
            if i < len(t) and np.isfinite(tip.iloc[i]) and np.isfinite(shx.iloc[i]):
                rel.append(tip.iloc[i] - shx.iloc[i])
    out["pole_tip_ahead_of_shoulder_m"] = float(np.median(rel)) if rel else np.nan
    out["n_pole_plants"] = int(ev.event.str.startswith("pole_").sum())
    q = res.quality
    out.update(scale_m_per_px=q.get("scale_m_per_px"), thigh_shank_ratio_video=q.get("thigh_shank_ratio_video"),
               mean_visibility=q.get(f"{side}_mean_visibility"), pct_interpolated=q.get("pct_interpolated"),
               pct_outliers_removed=q.get("pct_outliers_removed"))
    return out, (np.array(curves) if curves else np.empty((0, 101)))


def level_walk_windows(ps: PoseSeries, min_travel_legs: float = 2.0, min_s: float = 2.0) -> list[dict]:
    """Level-walking passes inside one long recording (2 Dec files hold three passes each).

    Each movement bout of the TrailBuddy segmentation that travels at least ``min_travel_legs`` leg lengths
    sideways across the image is a pass; it is trimmed to the steady part (horizontal hip speed at least
    half of the bout's median speed, one walking direction), which removes gait initiation, stopping and
    turning. Passes are returned in time order.
    """
    from trailbuddy.core.landmarks import leg_length_px
    leg = leg_length_px(ps.xy)
    out = []
    for s in segmentation.candidate_segments(ps):
        if s["label"] != "level movement" or s["end_s"] - s["start_s"] < min_s:
            continue
        tt, x, y, tracked = _smooth_hip(ps, s["start_s"], s["end_s"])
        if np.ptp(x) / leg < min_travel_legs:
            continue
        vx = np.gradient(x, tt)
        d = 1 if np.median(vx) >= 0 else -1
        fast = d * vx >= 0.5 * np.median(np.abs(vx))
        idx = np.flatnonzero(fast)
        if idx.size < 2:
            continue
        # longest run of steady walking in one direction
        runs = np.split(idx, np.flatnonzero(np.diff(idx) > int(0.3 * ps.fps)) + 1)
        r = max(runs, key=len)
        a, b = float(tt[r[0]]), float(tt[r[-1]])
        if b - a < min_s:
            continue
        out.append(dict(start_s=a, end_s=b, direction=d, tracked_fraction=tracked,
                        travel_legs=float(abs(x[r[-1]] - x[r[0]]) / leg), onset_s=s["start_s"],
                        method="steady part of a level-walking pass (horizontal hip speed >= 50 % of median)"))
    return out
