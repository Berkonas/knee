"""Per-trial EMG metrics and condition summaries.

Metric definitions (all on the 20-450 Hz band-passed signal x(t), in the
analysed samples = regular, unclipped movement cycles):

* ``rms_uv``        mean RMS amplitude, sqrt(mean x^2)                       [uV]
* ``rms_median_uv`` median of the per-cycle RMS values                      [uV]
* ``peak_uv``       maximum of the linear envelope                          [uV]
* ``p95_uv``        95th percentile of the linear envelope                  [uV]
* ``arv_uv``        average rectified value = time-normalised iEMG          [uV]
* ``iemg_cycle_uvs`` integrated EMG per movement cycle, mean over cycles    [uV s]
* ``active_pct``    share of the cycle with the envelope above quiet-stance
                    mean + 3 SD for >=25 ms (needs a quiet-stance period)   [%]
* ``active_s_cycle`` active time per cycle = active_pct x cycle time        [s]
* ``cycle_rms_cv_pct`` within-trial cycle-to-cycle CV of the RMS            [%]
"""
from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import pandas as pd

import emg_processing as pr
import emg_quality as qc
from config import PROC, Participant
from emg_io import Recording, Trial, discover, read_delsys_csv


def _runs_min(mask: np.ndarray, n_min: int) -> np.ndarray:
    if not mask.any():
        return mask
    d = np.diff(np.r_[0, mask.astype(int), 0])
    out = np.zeros_like(mask)
    for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
        if b - a >= n_min:
            out[a:b] = True
    return out


def _seg_metrics(x, env, fs):
    return dict(rms_uv=float(np.sqrt(np.mean(x ** 2))), arv_uv=float(np.mean(np.abs(x))),
                iemg_uvs=float(np.sum(np.abs(x)) / fs), peak_uv=float(np.max(env)),
                p95_uv=float(np.percentile(env, 95)))


def process_trial(rec: Recording, tr: Trial, p: Participant) -> dict:
    fs = rec.fs_emg
    n = len(next(iter(rec.emg_uv.values())))
    t0, t1, quiet_end = pr.movement_window(rec)
    quiet = (0.6, quiet_end) if quiet_end - 0.6 >= PROC["onset_min_quiet_s"] else None
    ev, source = pr.cycle_events(rec, tr.file, t0, t1, p.gait_events_dir)
    cyc = pr.cycles_from_events(ev)
    reg = np.array([b - a for a, b, ok in cyc if ok])
    trial = dict(session=tr.session, file=tr.file, trial_id=tr.trial_id, kind=tr.kind,
                 terrain=tr.terrain, condition=tr.condition, rep=tr.rep, run_index=tr.run_index,
                 recording_s=rec.duration_s, onset_s=t0, end_s=t1, movement_s=t1 - t0,
                 quiet_stance_s=(quiet[1] - quiet[0]) if quiet else 0.0, cycle_source=source,
                 n_events=len(ev), n_cycles=len(cyc), n_regular_cycles=len(reg),
                 cycle_time_s=float(np.median(reg)) if len(reg) else np.nan,
                 cycle_time_cv_pct=float(100 * reg.std(ddof=1) / reg.mean()) if len(reg) > 1 else np.nan,
                 cadence_cycles_min=float(60 / np.median(reg)) if len(reg) else np.nan,
                 analysed_s=float(reg.sum()) if len(reg) else np.nan)
    grav = qc.gravity_angles(rec.acc_g, rec.fs_acc, t0, t1)
    sensors = {m.sensor: m for m in p.muscles}
    for s in p.unmapped_sensors:
        sensors.setdefault(s, None)
    channels, cycles, env_store, psd, examples = [], [], {}, {}, {}
    i0, i1 = int(t0 * fs), int(t1 * fs)
    for s, m in sorted(sensors.items()):
        raw = rec.emg_uv.get(s)
        filt = pr.bandpass(raw, fs) if raw is not None and np.any(raw) else None
        flags = qc.channel_flags(raw, filt, fs)
        code = m.code if m else f"S{s}"
        row = dict(session=tr.session, file=tr.file, trial_id=tr.trial_id, kind=tr.kind,
                   terrain=tr.terrain, condition=tr.condition, rep=tr.rep, run_index=tr.run_index,
                   muscle=code, region=m.region if m else "Unmapped", sensor=s, **flags)
        if s in grav:
            row.update(grav_x=grav[s][0], grav_y=grav[s][1], grav_z=grav[s][2])
        if filt is None:
            row.update(status=flags["base_status"], exclusion_reason=flags["base_status"])
            channels.append(row)
            continue
        f_raw, p_raw = pr.spectrum(raw[i0:i1], fs)
        f_f, p_f = pr.spectrum(filt[i0:i1], fs)
        psd[code] = dict(f=f_f.astype(np.float32), raw=p_raw.astype(np.float32),
                         filt=p_f.astype(np.float32))
        row.update(qc.spectral_stats(f_f, p_f))
        row["lowfreq_share_raw"] = qc.spectral_stats(f_raw, p_raw)["lowfreq_share"]
        row["clip_pct_window"] = float(100 * np.mean(np.abs(raw[i0:i1]) >= PROC["sat_uv"]))
        row["noise_floor_uv"] = qc.noise_floor(filt, fs)
        if m is None:
            row.update(status=flags["base_status"], exclusion_reason="not on the sensor map")
            channels.append(row)
            continue
        env = pr.envelope(filt, fs)
        cmask = qc.clip_mask(raw, fs)
        info, used = [], []
        for k, (a, b, ok) in enumerate(cyc):
            ia, ib = int(a * fs), int(b * fs)
            clipped = bool(cmask[ia:ib].any())
            info.append((k, a, b, ok, clipped))
            if ok and not clipped:
                used.append((ia, ib))
        n_reg = sum(1 for c in info if c[3])
        status, reason = flags["base_status"], ""
        if status == "saturated":
            if (len(used) >= PROC["min_clean_cycles"] and row["clip_pct"] <= PROC["max_salvage_clip_pct"]
                    and len(used) >= PROC["min_clean_fraction"] * max(n_reg, 1)):
                status = "ok (clean cycles only)"
                reason = f"clipping: {len(used)} of {n_reg} cycles clean and kept"
            else:
                reason = f"saturated: {row['clip_pct']:.1f} % of samples at the amplifier limit"
        elif status != "ok":
            reason = status
        row.update(status=status, exclusion_reason=reason, n_cycles_used=len(used))
        if not status.startswith("ok"):
            channels.append(row)
            continue
        if used:
            idx = np.concatenate([np.arange(a, b) for a, b in used])
            row["window_basis"] = "regular cycles"
        else:
            idx = np.arange(i0, i1)
            idx = idx[~cmask[idx]]
            row["window_basis"] = "movement window (no cycles)"
        row.update(_seg_metrics(filt[idx], env[idx], fs))
        per = []
        for k, a, b, ok, clipped in info:
            ia, ib = int(a * fs), int(b * fs)
            mm = _seg_metrics(filt[ia:ib], env[ia:ib], fs)
            if ok and not clipped:
                per.append(mm)
            cycles.append(dict(session=tr.session, file=tr.file, trial_id=tr.trial_id, kind=tr.kind,
                               terrain=tr.terrain, condition=tr.condition, rep=tr.rep, muscle=code,
                               cycle=k, t_start_s=a, duration_s=b - a, regular=ok, clipped=clipped,
                               used=ok and not clipped, **mm))
        if per:
            r = np.array([q["rms_uv"] for q in per])
            row["rms_median_uv"] = float(np.median(r))
            row["cycle_rms_cv_pct"] = float(100 * r.std(ddof=1) / r.mean()) if len(r) > 1 else np.nan
            row["iemg_cycle_uvs"] = float(np.mean([q["iemg_uvs"] for q in per]))
        nf = row["noise_floor_uv"]
        row["rms_denoised_uv"] = float(np.sqrt(max(row["rms_uv"] ** 2 - nf ** 2, 0)))
        row["snr_db"] = float(20 * np.log10(row["rms_uv"] / nf)) if nf > 0 else np.nan
        if quiet:
            qa, qb = int(quiet[0] * fs), int(quiet[1] * fs)
            q_env = env[qa:qb]
            thr = q_env.mean() + PROC["hodges_k_sd"] * q_env.std()
            act = _runs_min(env > thr, int(PROC["hodges_min_s"] * fs))
            row["quiet_rms_uv"] = float(np.sqrt(np.mean(filt[qa:qb] ** 2)))
            row["active_pct"] = float(100 * act[idx].mean())
            row["active_s_cycle"] = row["active_pct"] / 100 * trial["cycle_time_s"]
        # processing-sensitivity variants (same analysed samples)
        for lo in (10.0, 30.0):
            row[f"rms_hp{int(lo)}_uv"] = float(np.sqrt(np.mean(pr.bandpass(raw, fs, lo=lo)[idx] ** 2)))
        for lp in (3.0, 10.0):
            row[f"p95_lp{int(lp)}_uv"] = float(np.percentile(pr.envelope(filt, fs, lp)[idx], 95))
        ok = ~cmask[i0:i1]
        row["rms_window_uv"] = float(np.sqrt(np.mean(filt[i0:i1][ok] ** 2)))
        q = (i1 - i0) // 4
        mid = np.arange(i0 + q, i1 - q)
        mid = mid[~cmask[mid]]
        row["rms_mid50_uv"] = float(np.sqrt(np.mean(filt[mid] ** 2))) if mid.size > fs else np.nan
        # task window taken from the synchronised video (stair/ramp descent only), when available
        tw = (p.task_windows or {}).get(tr.file)
        if tw is not None:
            wa, wb = max(0, int(tw[0] * fs)), min(n, int(tw[1] * fs))
            w_idx = np.arange(wa, wb)
            w_idx = w_idx[~cmask[w_idx]]
            if w_idx.size > fs:
                row["rms_taskwin_uv"] = float(np.sqrt(np.mean(filt[w_idx] ** 2)))
                row["iemg_taskwin_uvs"] = float(np.sum(np.abs(filt[w_idx])) / fs)
                row["taskwin_s"] = (wb - wa) / fs
        pct = np.linspace(0, 1, PROC["norm_points"])
        env_store[code] = np.array([np.interp(pct, np.linspace(0, 1, b - a), env[a:b]) for a, b in used],
                                   dtype=np.float32).reshape(-1, PROC["norm_points"])
        a = int(t0 * fs)
        b = min(n, a + int(6 * fs))
        examples[code] = dict(raw=raw[a:b].astype(np.float32), filt=filt[a:b].astype(np.float32),
                              env=env[a:b].astype(np.float32), t0=a / fs, fs=fs)
        channels.append(row)
    _, thigh = pr.thigh_signal(rec)
    return dict(trial=trial, channels=channels, cycles=cycles, env=env_store, psd=psd,
                example=examples, events=ev, window=(t0, t1), quiet=quiet,
                thigh=None if thigh is None else dict(fs=rec.fs_acc, y=thigh.astype(np.float32)))


def mvc_table(p: Participant):
    """Every MVC file: peak 500 ms RMS, resting level, clipping and the most active sensor."""
    rows, traces = [], {}
    for src in p.mvc_sources:
        for f in sorted(p.data_dir.glob(src.pattern)):
            rec = read_delsys_csv(f)
            raw = rec.emg_uv.get(src.sensor)
            r = dict(muscle=src.code, mvc_session=src.session, mvc_test=src.test, sensor=src.sensor,
                     file=f.name, note=src.note)
            if raw is None or not np.any(raw):
                r.update(peak500_uv=np.nan, rest_uv=np.nan, status="empty export (all zeros)")
                rows.append(r)
                continue
            fs = rec.fs_emg
            filt = pr.bandpass(raw, fs)
            mr = pr.moving_rms(filt, fs, PROC["mvc_window_s"])
            others = {s: float(pr.moving_rms(pr.bandpass(v, fs), fs, 0.5).max())
                      for s, v in rec.emg_uv.items() if np.any(v)}
            clip = float(100 * np.mean(np.abs(raw) >= PROC["sat_uv"]))
            r.update(peak500_uv=float(mr.max()), rest_uv=float(np.percentile(mr, 5)),
                     peak_to_rest=float(mr.max() / max(np.percentile(mr, 5), 1e-9)), clip_pct=clip,
                     most_active_sensor=max(others, key=others.get),
                     status="ok" if clip < 0.1 else "clipped")
            rows.append(r)
            traces.setdefault(src.code, []).append(dict(file=f.name, fs=fs / 20, mr=mr[::20].astype(np.float32)))
    return pd.DataFrame(rows), traces


def scale_recording(rec: Recording) -> dict:
    """250 ms moving RMS of every channel in the bathroom-scale push recording."""
    fs = rec.fs_emg
    out = dict(fs=fs / 48, channels={}, status={})
    for s, raw in rec.emg_uv.items():
        if not raw.any():
            continue
        f = pr.bandpass(raw, fs)
        out["status"][s] = qc.channel_flags(raw, f, fs)["base_status"]
        out["channels"][s] = pr.moving_rms(f, fs, 0.25)[::48].astype(np.float32)
    return out


def process_all(p: Participant, cache: Path | None = None, rebuild: bool = False) -> dict:
    if cache and cache.is_file() and not rebuild:
        with cache.open("rb") as fh:
            return pickle.load(fh)
    res = dict(inventory=[], trials=[], channels=[], cycles=[], env={}, psd={}, example={},
               events={}, thigh={}, windows={}, timing=[], scale=None)
    for tr in discover(p):
        path = p.data_dir / tr.folder / tr.file
        res["inventory"].append(dict(session=tr.session, folder=tr.folder, file=tr.file, kind=tr.kind,
                                     terrain=tr.terrain, condition=tr.condition, rep=tr.rep,
                                     run_index=tr.run_index, trial_id=tr.trial_id))
        if tr.kind == "other":
            continue
        res["timing"].extend(qc.timing_check(path))
        if tr.kind == "mvc":
            continue
        rec = read_delsys_csv(path)
        if tr.kind == "scale":
            res["scale"] = scale_recording(rec)
            continue
        out = process_trial(rec, tr, p)
        res["trials"].append(out["trial"])
        res["channels"].extend(out["channels"])
        res["cycles"].extend(out["cycles"])
        k = tr.file
        for key in ("env", "psd", "example", "events", "thigh"):
            res[key][k] = out[key]
        res["windows"][k] = dict(t=out["window"], quiet=out["quiet"])
        print(f"  {tr.session} {tr.trial_id:<26s} {out['trial']['n_regular_cycles']:>2d} cycles")
    res["mvc"], res["mvc_traces"] = mvc_table(p)
    for k in ("inventory", "trials", "channels", "cycles", "timing"):
        res[k] = pd.DataFrame(res[k])
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        with cache.open("wb") as fh:
            pickle.dump(res, fh)
    return res
