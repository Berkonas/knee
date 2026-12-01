#!/usr/bin/env python3
"""
EMG processing – TrailBuddy knee study, participant P01 (Emma)
==============================================================

Part (b) of the project layout: the script that turns Emma's raw Delsys
Trigno exports into the EMG numbers and figures used in the report.
(Previously ``EMG Data Collections/emg_baselines.py``.)

What this script does
---------------------
1. Reads every Delsys Trigno CSV export in the participant folder
   (``study/emg/P01_Emma``, kept on the local machine and not committed).
2. For each muscle that the testing SOP normalises (8 "sheet channels"),
   it finds the Delsys sensor that was actually on that muscle (see
   ``MUSCLES`` below; this mapping comes from the notes written on the
   participant sheet on test day).
3. For each MVC trial it:
     a. removes the DC offset and converts volts to microvolts,
     b. band-pass filters 20–450 Hz (4th-order Butterworth, zero phase),
     c. computes a 500 ms moving-RMS envelope,
     d. takes the **trial peak** = highest 500 ms RMS value, and
     e. takes the **resting RMS** = RMS of the quietest 1 s of the trial.
4. Per muscle: **MVC = max of the trial peaks**, resting RMS = mean of the
   per-trial resting values, signal-to-noise = MVC / resting RMS, and the
   SOP reliability check "best two trials differ by > 10 % → redo".
5. Writes publication-ready outputs into ``analysis/results/emg/P01_Emma``:
     * ``Table1_EMG_baselines.csv`` / ``.xlsx``     – numbers for the report
     * ``Table1_EMG_baselines.png`` / ``.pdf``      – the same table typeset
     * ``Fig1_baseline_derivation.png`` / ``.pdf``  – how rest and MVC are
       obtained from the raw signal, trial by trial
     * ``Fig2_all_tests_summary.png`` / ``.pdf``    – every test and trial
       recorded, its value, and its data status
6. Optionally (on by default) writes resting RMS and trial peaks into the
   participant's tab of ``study/TrailBuddy_Testing_SOP.xlsx`` (section 2, MVC),
   so the spreadsheet formulas (MVC = max, % difference, %MVC in the pole
   calibration) work off the same numbers as the figures.

Nothing is invented: a trial whose export contains no signal (all channels
exactly zero) is reported as "no signal in export"; a muscle that was not
tested is reported as "not collected" / "skipped".

How to run
----------
From the repository root (uses the project's own environment)::

    uv run --project app python analysis/emg_processing.py

or with any Python ≥ 3.10 that has numpy, pandas, matplotlib and openpyxl
(scipy is used for the filter when available; otherwise an equivalent
zero-phase FFT band-pass is used)::

    python3 analysis/emg_processing.py --no-excel

Paths can be overridden with ``--data-dir``, ``--out-dir`` and ``--workbook``.

Still to do (walking trials)
----------------------------
``trial_mean_rms`` below is a placeholder for the next step: mean RMS over
the descent of each walking trial, normalised to the MVC values above. It is
not run yet because no walking-trial EMG has been exported.

Re-exported recordings are picked up automatically: just overwrite the CSV
files in the participant folder and run the script again.
"""

from __future__ import annotations

import argparse
import re
from copy import copy
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # file output only, no window needed
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

# ---------------------------------------------------------------------------
# 1. Configuration – edit here if the sensor mapping or file names change
# ---------------------------------------------------------------------------

REPO = Path(__file__).resolve().parents[1]          # repository root
PARTICIPANT_ID = "P01"
PARTICIPANT_NAME = "Emma"                            # also the workbook tab name
PARTICIPANT_DIR = REPO / "study" / "emg" / f"{PARTICIPANT_ID}_{PARTICIPANT_NAME}"
OUT_DIR = REPO / "analysis" / "results" / "emg" / f"{PARTICIPANT_ID}_{PARTICIPANT_NAME}"
WORKBOOK = REPO / "study" / "TrailBuddy_Testing_SOP.xlsx"

# Signal-processing parameters (SENIAM / ISEK conventions)
BANDPASS_HZ = (20.0, 450.0)   # surface-EMG band of interest
FILTER_ORDER = 4              # Butterworth order (applied forwards + backwards)
RMS_WINDOW_S = 0.5            # SOP: "peak 500 ms RMS"
REST_WINDOW_S = 1.0           # quietest 1 s in the trial = resting baseline
REDO_THRESHOLD = 0.10         # SOP: redo if best two trials differ by > 10 %


@dataclass
class Muscle:
    """One normalised muscle site and where its MVC data live."""

    name: str                 # muscle name as used in the report
    code: str                 # short code for plots
    sheet_ch: int | None      # SOP sheet channel 1–8 (None = supplementary site)
    sensor: int | None        # Delsys Trigno sensor number on this muscle
    test: str                 # MVC test performed
    files: list[str] = field(default_factory=list)  # one file per trial
    status_if_no_files: str = ""                     # e.g. "Not collected"
    note: str = ""            # where the mapping came from


# Sensor numbers come from the test-day notes on the participant sheet:
#   VL                 : "Sensor 11"
#   Gastrocnemius      : "Sensor 9 lateral, Sensor 14 medial"
#   Triceps / biceps   : "Sensor 9 medial triceps, sensor 14 lateral triceps,
#                         sensor 12 biceps medial, sensor 11 (biceps) lateral"
#   Shoulder tests     : "Sensor 11 anterior shoulder, sensor 12 posterior
#                         shoulder, sensor 9 neck, sensor 14 between deltoid
#                         and neck"
# Upper trapezius is taken as sensor 14 (between deltoid and neck), which is
# the SENIAM site half-way between C7 and the acromion.
MUSCLES: list[Muscle] = [
    # --- the 8 channels of the SOP sheet ---------------------------------
    Muscle("Vastus lateralis", "VL", 1, 11, "Seated knee extension, 90°",
           ["Emma1Vastus lateralis.csv", "Emma2Vastus lateralis.csv",
            "Emma3Vastus lateralis.csv"], note="Sensor 11"),
    Muscle("Gastrocnemius (medial head)", "GM", 2, 14, "Plantar flexion",
           ["Emma_Gas_T1.csv", "Emma_Gas_T2.csv", "Emma_Gas_T3.csv"],
           note="Sensor 14 medial"),
    Muscle("Vastus medialis", "VM", 3, None, "Seated knee extension, 90°",
           status_if_no_files="Not collected (collection later)"),
    Muscle("Biceps femoris (long head)", "BF", 4, None, "Prone knee flexion",
           status_if_no_files="Not collected (collection later)"),
    Muscle("Triceps brachii (lateral head)", "TRI-L", 5, 14,
           "Elbow extension (push-down)",
           ["Emma_Bicep_Tricep_Pushdown_T1.csv",
            "Emma_Bicep_Tricep_Pushdown_T2.csv"], note="Sensor 14 lateral triceps"),
    Muscle("Upper trapezius", "UT", 6, 14, "Shoulder shrug (push-up)",
           ["Emma_Upperbody_Shoulder_pushup_T1.csv",
            "Emma_Upperbody_Shoulder_pushup_T2.csv"],
           note="Sensor 14 between deltoid and neck"),
    Muscle("Anterior deltoid", "AD", 7, 11, "Shoulder flexion, 90°",
           ["Emma_Upperbody_Deltoid_T1.csv", "Emma_Upperbody_Deltoid_T2.csv"],
           note="Sensor 11 anterior shoulder"),
    Muscle("Latissimus dorsi", "LD", 8, None, "Shoulder extension",
           status_if_no_files="Skipped"),
    # --- extra sites recorded on the same trials (not on the SOP sheet) ---
    Muscle("Triceps brachii (medial head)", "TRI-M", None, 9,
           "Elbow extension (push-down)",
           ["Emma_Bicep_Tricep_Pushdown_T1.csv",
            "Emma_Bicep_Tricep_Pushdown_T2.csv"], note="Sensor 9 medial triceps"),
    Muscle("Biceps brachii (medial)", "BIC-M", None, 12, "Elbow flexion (push-up)",
           ["Emma_Bicep_Tricep_Pushup_T1.csv", "Emma_Bicep_Tricep_Pushup_T2.csv"],
           note="Sensor 12 biceps medial"),
    Muscle("Biceps brachii (lateral)", "BIC-L", None, 11, "Elbow flexion (push-up)",
           ["Emma_Bicep_Tricep_Pushup_T1.csv", "Emma_Bicep_Tricep_Pushup_T2.csv"],
           note="Sensor 11 biceps lateral"),
    Muscle("Gastrocnemius (lateral head)", "GL", None, 9, "Plantar flexion",
           ["Emma_Gas_T1.csv", "Emma_Gas_T2.csv", "Emma_Gas_T3.csv"],
           note="Sensor 9 lateral"),
    Muscle("Posterior deltoid", "PD", None, 12, "Shoulder flexion, 90°",
           ["Emma_Upperbody_Deltoid_T1.csv", "Emma_Upperbody_Deltoid_T2.csv"],
           note="Sensor 12 posterior shoulder"),
    # Upper-trapezius site recorded during the deltoid test. This is NOT the
    # SOP shrug MVC (that test is the Shoulder_pushup files); it is listed so
    # the report can show what the trapezius did while the shrug data are
    # missing. Do not use it as the UT normalisation value without saying so.
    Muscle("Upper trapezius (deltoid test)", "UT*", None, 14,
           "Shoulder flexion, 90°",
           ["Emma_Upperbody_Deltoid_T1.csv", "Emma_Upperbody_Deltoid_T2.csv"],
           note="Sensor 14 between deltoid and neck"),
    Muscle("Neck site (deltoid test)", "NECK", None, 9,
           "Shoulder flexion, 90°",
           ["Emma_Upperbody_Deltoid_T1.csv", "Emma_Upperbody_Deltoid_T2.csv"],
           note="Sensor 9 neck"),
]

# Colours: colour-blind-safe categorical slots + neutral greys
C_ENV = "#2a78d6"      # 500 ms RMS envelope (blue)
C_PEAK = "#eb6834"     # MVC peak window (orange)
C_REST = "#1baf7a"     # resting window (aqua)
C_RAW = "#b8b7b1"      # filtered raw EMG (light grey)
C_INK = "#0b0b0b"
C_INK2 = "#52514e"
C_GRID = "#e4e3df"
STATUS_COL = {"ok": "#d6e8f9", "best": "#fbd9c8", "nosignal": "#f3f2ee",
              "missing": "#ffffff"}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.titlesize": 8.5,
    "axes.labelsize": 8,
    "axes.edgecolor": C_INK2,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": C_INK2,
    "ytick.color": C_INK2,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.frameon": False,
    "savefig.dpi": 300,
    "pdf.fonttype": 42,     # editable text in the PDF (journal requirement)
})


# ---------------------------------------------------------------------------
# 2. Reading the Delsys export
# ---------------------------------------------------------------------------

@dataclass
class Recording:
    path: Path
    fs: float                          # EMG sampling rate (Hz)
    emg_uv: dict[int, np.ndarray]      # sensor number -> raw EMG (µV)

    @property
    def has_signal(self) -> bool:
        """False when every EMG channel is exactly zero (empty export)."""
        return any(np.any(v != 0) for v in self.emg_uv.values())


_CACHE: dict[Path, Recording] = {}


def read_delsys_csv(path: Path) -> Recording:
    """Read a Delsys EMGworks/Trigno 'export to CSV' file.

    The file starts with one 'Label: ... Sampling frequency: ...' line per
    channel, then gain/filter metadata, then a header row beginning
    'X [s],' and finally the data, with a time column before every channel.
    """
    if path in _CACHE:
        return _CACHE[path]

    header_row, fs = None, None
    with path.open("r", errors="replace") as fh:
        for i, line in enumerate(fh):
            if fs is None:
                m = re.search(r"EMG \d+ Sampling frequency: ([0-9.eE+-]+)", line)
                if m:
                    fs = float(m.group(1))
            if line.startswith("X [s],"):
                header_row = i
                break
    if header_row is None or fs is None:
        raise ValueError(f"{path.name}: not a recognised Delsys CSV export")

    df = pd.read_csv(path, skiprows=header_row, low_memory=False)
    emg = {}
    for col in df.columns:
        m = re.search(r"sensor (\d+): EMG \d+ \[Volts\]", col)
        if m:
            emg[int(m.group(1))] = df[col].dropna().to_numpy(float) * 1e6  # V→µV
    rec = Recording(path, fs, emg)
    _CACHE[path] = rec
    return rec


# ---------------------------------------------------------------------------
# 3. Signal processing
# ---------------------------------------------------------------------------

def bandpass(x: np.ndarray, fs: float) -> np.ndarray:
    """Zero-phase 20–450 Hz band-pass (Butterworth via scipy, else FFT)."""
    lo, hi = BANDPASS_HZ
    hi = min(hi, 0.45 * fs)
    try:
        from scipy.signal import butter, sosfiltfilt
        sos = butter(FILTER_ORDER, [lo, hi], btype="bandpass", fs=fs, output="sos")
        return sosfiltfilt(sos, x)
    except ImportError:
        # Equivalent zero-phase magnitude response |H|^2 of a Butterworth
        # band-pass applied forwards and backwards, done in the frequency domain.
        f = np.fft.rfftfreq(len(x), 1 / fs)
        with np.errstate(divide="ignore"):
            hp = 1 / (1 + (lo / np.where(f == 0, 1e-9, f)) ** (2 * FILTER_ORDER))
        lp = 1 / (1 + (f / hi) ** (2 * FILTER_ORDER))
        return np.fft.irfft(np.fft.rfft(x) * hp * lp, n=len(x))


def moving_rms(x: np.ndarray, fs: float, window_s: float) -> np.ndarray:
    """Centred moving RMS; same length as x (edges use 'valid' samples only)."""
    w = max(1, int(round(window_s * fs)))
    c = np.cumsum(np.concatenate([[0.0], x ** 2]))
    out = np.full(len(x), np.nan)
    half = w // 2
    out[half:half + len(x) - w + 1] = np.sqrt((c[w:] - c[:-w]) / w)
    return out


@dataclass
class TrialResult:
    muscle: Muscle
    trial: int
    file: str
    status: str                       # "ok" | "nosignal" | "missing file"
    fs: float = np.nan
    t: np.ndarray | None = None
    filt: np.ndarray | None = None
    env: np.ndarray | None = None
    peak_uv: float = np.nan
    peak_t: float = np.nan
    rest_uv: float = np.nan
    rest_t0: float = np.nan


def analyse_trial(m: Muscle, trial: int, fname: str) -> TrialResult:
    path = PARTICIPANT_DIR / fname
    if not path.exists():
        return TrialResult(m, trial, fname, "missing file")
    rec = read_delsys_csv(path)
    raw = rec.emg_uv.get(m.sensor)
    if raw is None or not rec.has_signal or not np.any(raw != 0):
        return TrialResult(m, trial, fname, "nosignal")

    fs = rec.fs
    x = bandpass(raw - raw.mean(), fs)
    t = np.arange(len(x)) / fs
    env = moving_rms(x, fs, RMS_WINDOW_S)
    i_pk = int(np.nanargmax(env))

    # Resting baseline: the quietest 1 s window anywhere in the trial
    rest_env = moving_rms(x, fs, REST_WINDOW_S)
    i_rest = int(np.nanargmin(rest_env))
    return TrialResult(m, trial, fname, "ok", fs, t, x, env,
                       peak_uv=float(env[i_pk]), peak_t=float(t[i_pk]),
                       rest_uv=float(rest_env[i_rest]),
                       rest_t0=float(t[i_rest] - REST_WINDOW_S / 2))


def summarise(m: Muscle, trials: list[TrialResult]) -> dict:
    """Per-muscle baseline values in the same form as the SOP sheet."""
    ok = [tr for tr in trials if tr.status == "ok"]
    peaks = sorted([tr.peak_uv for tr in ok], reverse=True)
    row = {
        "Sheet ch": m.sheet_ch if m.sheet_ch else "–",
        "Muscle": m.name,
        "Code": m.code,
        "Delsys sensor": m.sensor if m.sensor else "–",
        "MVC test": m.test,
        "Trials recorded": len(m.files),
        "Trials with signal": len(ok),
    }
    for k in range(3):
        tr = trials[k] if k < len(trials) else None
        row[f"T{k + 1} peak (µV)"] = (
            round(tr.peak_uv, 1) if tr and tr.status == "ok"
            else ("no signal" if tr and tr.status == "nosignal"
                  else ("file missing" if tr else "–")))
    row["Resting RMS (µV)"] = round(float(np.mean([tr.rest_uv for tr in ok])), 1) if ok else np.nan
    row["MVC (µV)"] = round(peaks[0], 1) if peaks else np.nan
    row["Best-two diff (%)"] = (round(100 * (peaks[0] - peaks[1]) / peaks[0], 1)
                                if len(peaks) >= 2 else np.nan)
    row["SNR (MVC/rest)"] = (round(row["MVC (µV)"] / row["Resting RMS (µV)"], 1)
                             if ok else np.nan)
    # Status / QC text
    if not m.files:
        status = m.status_if_no_files
    elif not ok:
        status = "No signal in export – re-export"
    else:
        notes = []
        if len(ok) < 3:
            notes.append(f"{len(ok)} trial{'s' if len(ok) != 1 else ''} only")
        if len(peaks) >= 2 and (peaks[0] - peaks[1]) / peaks[0] > REDO_THRESHOLD:
            notes.append(">10 % diff, redo")
        status = "Valid" + (" – " + "; ".join(notes) if notes else "")
    row["Status"] = status
    return row


# ---------------------------------------------------------------------------
# 4. Outputs: table
# ---------------------------------------------------------------------------

def fmt(v) -> str:
    if isinstance(v, str):
        return v
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    return f"{v:.1f}" if isinstance(v, float) else str(v)


def write_table(table: pd.DataFrame) -> None:
    table.to_csv(OUT_DIR / "Table1_EMG_baselines.csv", index=False)
    with pd.ExcelWriter(OUT_DIR / "Table1_EMG_baselines.xlsx") as xw:
        table.to_excel(xw, index=False, sheet_name="EMG baselines")

    # Typeset version (booktabs style) for the report
    cols = ["Sheet ch", "Muscle", "Delsys sensor", "MVC test",
            "Resting RMS (µV)", "T1 peak (µV)", "T2 peak (µV)", "T3 peak (µV)",
            "MVC (µV)", "Best-two diff (%)", "SNR (MVC/rest)", "Status"]
    heads = ["Ch", "Muscle", "Sensor", "MVC test", "Rest\nRMS (µV)",
             "Trial 1\npeak (µV)", "Trial 2\npeak (µV)", "Trial 3\npeak (µV)",
             "MVC\n(µV)", "Best-two\ndiff (%)", "SNR\n(MVC/rest)", "Status"]
    widths = [0.035, 0.175, 0.05, 0.155, 0.06, 0.065, 0.065, 0.065, 0.055,
              0.06, 0.06, 0.155]
    n = len(table)
    fig_h = 1.35 + 0.235 * n
    fig = plt.figure(figsize=(11.0, fig_h))
    ax = fig.add_axes([0.01, 0.0, 0.98, 1.0])
    ax.axis("off")
    top = 1 - 0.80 / fig_h
    row_h = 0.235 / fig_h
    x_pos = np.concatenate([[0], np.cumsum(widths)])[:-1]
    numeric = {4, 5, 6, 7, 8, 9, 10, 2, 0}

    fig.text(0.01, 1 - 0.04 / fig_h,
             f"Table 1. Surface-EMG normalisation baselines – participant "
             f"{PARTICIPANT_ID} ({PARTICIPANT_NAME})",
             fontsize=10, fontweight="bold", va="top", color=C_INK)
    for j, h in enumerate(heads):
        ax.text(x_pos[j] + (widths[j] / 2 if j in numeric else 0.003), top,
                h, ha="center" if j in numeric else "left", va="bottom",
                fontsize=7.5, fontweight="bold", color=C_INK, linespacing=1.1)
    ax.plot([0, 1], [top + 0.40 / fig_h, top + 0.40 / fig_h], color=C_INK, lw=1.0)
    ax.plot([0, 1], [top - 0.02 / fig_h] * 2, color=C_INK, lw=0.6)

    supp_start = int((table["Sheet ch"] == "–").idxmax()) if (table["Sheet ch"] == "–").any() else None
    y = top - 0.02 / fig_h
    for i, (_, r) in enumerate(table.iterrows()):
        if i == supp_start:
            ax.plot([0, 1], [y, y], color=C_INK2, lw=0.4, ls=(0, (2, 2)))
            ax.text(0.003, y - row_h * 0.5,
                    "Additional electrode sites recorded during the same MVC trials",
                    fontsize=7, style="italic", color=C_INK2, va="center")
            y -= row_h
        yc = y - row_h / 2
        bad = not str(r["Status"]).startswith("Valid")
        for j, c in enumerate(cols):
            v = fmt(r[c])
            colr = C_INK2 if (bad or v in ("no signal", "–", "file missing")) else C_INK
            weight = "bold" if c == "MVC (µV)" and v != "–" else "normal"
            ax.text(x_pos[j] + (widths[j] / 2 if j in numeric else 0.003), yc, v,
                    ha="center" if j in numeric else "left", va="center",
                    fontsize=7.2, color=colr, fontweight=weight,
                    style="italic" if v in ("no signal", "file missing") else "normal")
        y -= row_h
    ax.plot([0, 1], [y, y], color=C_INK, lw=1.0)
    ax.text(0.003, y - 0.06 / fig_h,
            "Processing: DC removed, 20–450 Hz 4th-order zero-phase Butterworth band-pass, "
            "500 ms moving RMS. Trial peak = maximum 500 ms RMS; MVC = maximum of trial peaks; "
            "resting RMS = mean over trials of the quietest 1 s window.\n"
            "Best-two diff = (largest − second-largest peak) / largest; SOP asks to redo the "
            "MVC when > 10 %. SNR = MVC / resting RMS. 'No signal' = every EMG channel in the "
            "exported file is exactly zero (empty export); no values were imputed.",
            fontsize=6.4, color=C_INK2, va="top", linespacing=1.35)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    for ext in ("png", "pdf"):
        fig.savefig(OUT_DIR / f"Table1_EMG_baselines.{ext}", bbox_inches="tight",
                    pad_inches=0.08, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 5. Outputs: Figure 1 – how the baselines are derived
# ---------------------------------------------------------------------------

def fig_baseline_derivation(results: dict[str, list[TrialResult]],
                            summary: dict[str, dict]) -> None:
    """One row per SOP muscle that has data, one column per trial.

    Each panel shows the band-passed EMG, its 500 ms RMS envelope, the
    quietest 1 s used as resting baseline (aqua) and the 500 ms window that
    gives the trial peak (orange). The trial that sets the MVC is marked.
    """
    rows = [m for m in MUSCLES if m.sheet_ch and any(tr.status == "ok" for tr in results[m.code])]
    if not rows:
        print("Figure 1 skipped: no SOP muscle has a usable recording.")
        return
    ncol = max(len(m.files) for m in rows)
    fig, axes = plt.subplots(len(rows), ncol, figsize=(7.2, 2.25 * len(rows) + 0.7),
                             squeeze=False, sharex=True)
    fig.subplots_adjust(left=0.12, right=0.985, top=1 - 0.75 / (2.25 * len(rows) + 0.7),
                        bottom=0.75 / (2.25 * len(rows) + 0.7),
                        wspace=0.28, hspace=0.75)
    for r, m in enumerate(rows):
        trials = results[m.code]
        valid = [tr for tr in trials if tr.status == "ok"]
        ymax = 1.10 * max(np.nanpercentile(np.abs(tr.filt), 99.5) for tr in valid)
        mvc = summary[m.code]["MVC (µV)"]
        for c in range(ncol):
            ax = axes[r, c]
            ax.grid(axis="y", color=C_GRID, lw=0.5)
            ax.set_axisbelow(True)
            if c >= len(trials):
                ax.set_axis_off()
                ax.text(0.5, 0.5, f"Trial {c + 1}\nnot recorded", transform=ax.transAxes,
                        ha="center", va="center", color=C_INK2, fontsize=7.5)
                continue
            tr = trials[c]
            if tr.status != "ok":
                ax.set_facecolor("#f6f6f3")
                ax.set_yticks([])
                fname = tr.file.replace("_T", "\n_T")  # wrap long file name
                ax.text(0.5, 0.5, f"Trial {c + 1}\nno signal in export\n({fname})",
                        transform=ax.transAxes, ha="center", va="center",
                        color=C_INK2, fontsize=6.5, style="italic", wrap=True)
                ax.set_ylim(-ymax, ymax)
                continue
            ax.plot(tr.t, tr.filt, color=C_RAW, lw=0.25, alpha=0.8, zorder=1,
                    rasterized=True)
            ax.plot(tr.t, tr.env, color=C_ENV, lw=1.2, zorder=3)
            # resting window
            ax.axvspan(tr.rest_t0, tr.rest_t0 + REST_WINDOW_S, color=C_REST,
                       alpha=0.28, lw=0, zorder=0)
            # peak window
            ax.axvspan(tr.peak_t - RMS_WINDOW_S / 2, tr.peak_t + RMS_WINDOW_S / 2,
                       color=C_PEAK, alpha=0.30, lw=0, zorder=0)
            ax.plot(tr.peak_t, tr.peak_uv, "o", ms=4.5, color=C_PEAK,
                    mec="white", mew=1.0, zorder=4)
            is_best = np.isclose(tr.peak_uv, mvc, atol=0.05)
            ax.annotate(f"peak {tr.peak_uv:.1f} µV" + ("  = MVC" if is_best else ""),
                        (tr.peak_t, tr.peak_uv), textcoords="offset points",
                        # keep the label inside the panel: right of early peaks,
                        # left of late peaks
                        xytext=(5, 9) if tr.peak_t < tr.t[-1] / 2 else (-5, 9),
                        ha="left" if tr.peak_t < tr.t[-1] / 2 else "right", fontsize=6.8, color=C_INK,
                        fontweight="bold" if is_best else "normal",
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85),
                        zorder=5)
            ax.text(0.015, 0.04, f"rest {tr.rest_uv:.1f} µV", transform=ax.transAxes,
                    fontsize=6.6, color=C_INK, ha="left", va="bottom",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
            ax.set_ylim(-ymax, ymax)
            ax.set_title(f"Trial {c + 1}", loc="left", color=C_INK2, fontsize=7.5, pad=3)
        axes[r, 0].set_ylabel(f"{m.code}, sensor {m.sensor}\nEMG (µV)", fontsize=7.5)
        s = summary[m.code]
        txt = (f"MVC {s['MVC (µV)']:.1f} µV  ·  rest {s['Resting RMS (µV)']:.1f} µV  ·  "
               f"SNR {s['SNR (MVC/rest)']:.0f}")
        if not np.isnan(s["Best-two diff (%)"]):
            txt += f"  ·  best-two diff {s['Best-two diff (%)']:.1f} %"
        axes[r, 0].text(-0.02, 1.2, f"{m.name} – {m.test.lower()}:   " + txt,
                        transform=axes[r, 0].transAxes, ha="left", va="bottom",
                        fontsize=7.3, color=C_INK, fontweight="bold")
    for c in range(ncol):
        axes[-1, c].set_xlabel("Time (s)")
    handles = [plt.Line2D([], [], color=C_RAW, lw=1.5, label="Band-passed EMG (20–450 Hz)"),
               plt.Line2D([], [], color=C_ENV, lw=1.5, label="500 ms moving RMS"),
               Patch(color=C_REST, alpha=0.4, label="Quietest 1 s → resting RMS"),
               Patch(color=C_PEAK, alpha=0.45, label="Highest 500 ms → trial peak")]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=6.8,
               bbox_to_anchor=(0.5, -0.005), handlelength=1.6, columnspacing=1.2)
    fig.suptitle(f"Figure 1. Derivation of EMG normalisation baselines – {PARTICIPANT_ID}",
                 x=0.01, ha="left", fontsize=9.5, fontweight="bold", y=0.995)
    for ext in ("png", "pdf"):
        fig.savefig(OUT_DIR / f"Fig1_baseline_derivation.{ext}", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 6. Outputs: Figure 2 – every test, every trial, with numbers
# ---------------------------------------------------------------------------

def fig_all_tests(results: dict[str, list[TrialResult]], table: pd.DataFrame) -> None:
    """(a) Grid of all muscles × trials with the trial peak written in each
    cell (or why there is no number). (b) Resting RMS vs MVC per muscle on a
    log scale, so the normalisation range of each channel is visible."""
    n = len(MUSCLES)
    fig = plt.figure(figsize=(7.4, 0.30 * n + 1.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.06)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1], sharey=ax)

    labels = []
    for i, m in enumerate(MUSCLES):
        y = n - 1 - i
        trials = results[m.code]
        peaks = [tr.peak_uv for tr in trials if tr.status == "ok"]
        best = max(peaks) if peaks else None
        tag = f"Ch{m.sheet_ch}" if m.sheet_ch else "extra"
        sens = f"s{m.sensor}" if m.sensor else "–"
        labels.append(f"{m.code:<6} {m.name}  ({tag}, {sens})")
        if not m.files:
            ax.add_patch(Rectangle((-0.5, y - 0.42), 3, 0.84, fc="white", ec=C_GRID,
                                   lw=0.6, hatch="////", zorder=1))
            ax.text(1.0, y, m.status_if_no_files, ha="center", va="center",
                    fontsize=6.8, color=C_INK2, style="italic",
                    bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"))
            continue
        for k in range(3):
            if k >= len(trials):
                ax.text(k, y, "–", ha="center", va="center", color=C_INK2, fontsize=7)
                continue
            tr = trials[k]
            if tr.status == "ok":
                key = "best" if np.isclose(tr.peak_uv, best) else "ok"
                txt = f"{tr.peak_uv:.1f}"
            else:
                key, txt = "nosignal", "no signal"
            ax.add_patch(Rectangle((k - 0.46, y - 0.40), 0.92, 0.80, fc=STATUS_COL[key],
                                   ec="white", lw=1.5, zorder=1))
            ax.text(k, y, txt, ha="center", va="center", zorder=2,
                    fontsize=7.2 if tr.status == "ok" else 6.4,
                    color=C_INK if tr.status == "ok" else C_INK2,
                    fontweight="bold" if key == "best" else "normal",
                    style="normal" if tr.status == "ok" else "italic")
    n_sheet = sum(1 for m in MUSCLES if m.sheet_ch)
    for a in (ax, bx):
        a.axhline(n - n_sheet - 0.5, color=C_INK2, lw=0.5, ls=(0, (2, 2)))
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xticks([0, 1, 2], ["Trial 1", "Trial 2", "Trial 3"])
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", length=0, labelsize=7.5, colors=C_INK)
    ax.set_yticks(range(n)[::-1], labels, fontsize=7, color=C_INK)
    ax.tick_params(axis="y", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("(a) Peak 500 ms RMS per MVC trial (µV)", loc="left", fontsize=8,
                 pad=18, color=C_INK)

    # (b) rest → MVC range on log axis
    bx.grid(axis="x", color=C_GRID, lw=0.5, which="both")
    bx.set_axisbelow(True)
    for i, m in enumerate(MUSCLES):
        y = n - 1 - i
        r = table.iloc[i]
        rest, mvc = r["Resting RMS (µV)"], r["MVC (µV)"]
        if np.isnan(mvc):
            bx.text(1.3, y, "no data", va="center", fontsize=6.6, color=C_INK2, style="italic")
            continue
        bx.plot([rest, mvc], [y, y], color=C_GRID, lw=3, solid_capstyle="round", zorder=1)
        for tr in results[m.code]:
            if tr.status == "ok":
                bx.plot(tr.peak_uv, y, "o", ms=3.5, mfc="white", mec=C_ENV, mew=0.9, zorder=2)
        bx.plot(rest, y, "o", ms=6, color=C_REST, mec="white", mew=1, zorder=3)
        bx.plot(mvc, y, "D", ms=6, color=C_PEAK, mec="white", mew=1, zorder=3)
        bx.text(rest / 1.3, y, f"{rest:.1f}", ha="right", va="center", fontsize=6.6, color=C_INK)
        bx.text(mvc * 1.3, y, f"{mvc:.1f}  (SNR {r['SNR (MVC/rest)']:.0f})", ha="left",
                va="center", fontsize=6.6, color=C_INK)
    bx.set_xscale("log")
    bx.set_xlim(1, 6000)
    bx.set_xticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
    bx.set_xlabel("EMG amplitude, RMS (µV, log scale)")
    bx.tick_params(axis="y", left=False, labelleft=False)
    bx.spines["left"].set_visible(False)
    bx.set_title("(b) Resting RMS → MVC (µV)", loc="left", fontsize=8,
                 pad=18, color=C_INK)

    handles = [Patch(fc=STATUS_COL["best"], label="Trial that sets the MVC"),
               Patch(fc=STATUS_COL["ok"], label="Valid trial"),
               Patch(fc=STATUS_COL["nosignal"], ec=C_GRID, label="Empty export (all zeros)"),
               Patch(fc="white", ec=C_GRID, hatch="////", label="Not tested"),
               plt.Line2D([], [], ls="", marker="o", color=C_REST, ms=6, label="Resting RMS"),
               plt.Line2D([], [], ls="", marker="o", mfc="white", mec=C_ENV, ms=4.5,
                          label="Trial peak"),
               plt.Line2D([], [], ls="", marker="D", color=C_PEAK, ms=6, label="MVC")]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=6.6,
               bbox_to_anchor=(0.5, 0.0), columnspacing=1.2, handlelength=1.4)
    files = {tr.file for trs in results.values() for tr in trs}
    n_files_ok = sum(1 for f in files if (PARTICIPANT_DIR / f).exists()
                     and read_delsys_csv(PARTICIPANT_DIR / f).has_signal)
    fig.suptitle(f"Figure 2. Summary of all MVC tests – {PARTICIPANT_ID} "
                 f"({n_files_ok} of {len(files)} recordings contain signal)",
                 x=0.01, ha="left", fontsize=9.5, fontweight="bold", y=0.995)
    fig.subplots_adjust(left=0.33, right=0.97, top=0.86, bottom=0.17)
    for ext in ("png", "pdf"):
        fig.savefig(OUT_DIR / f"Fig2_all_tests_summary.{ext}", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 7. Spreadsheet update (section 2 of the participant tab)
# ---------------------------------------------------------------------------

def update_workbook(table: pd.DataFrame, results: dict[str, list[TrialResult]]) -> None:
    """Write resting RMS and trial peaks into the SOP workbook.

    Only the yellow entry cells of section 2 (columns C, G, H, I) and a
    QC note in column M are written; the user's own notes in column L and
    all formulas are left untouched.
    """
    if not WORKBOOK.exists():
        print(f"Workbook not found, skipped: {WORKBOOK}")
        return
    from openpyxl import load_workbook
    from openpyxl.styles import Font, Alignment

    wb = load_workbook(WORKBOOK)
    ws = wb[PARTICIPANT_NAME]
    # Find the header row of section 2 ("Muscle (channel)" in column A)
    hdr = next(r for r in range(1, ws.max_row + 1)
               if str(ws.cell(r, 1).value).startswith("Muscle (channel)"))
    ws.cell(hdr, 13, "Data source / QC (from analysis/emg_processing.py)")
    ws.cell(hdr, 13).font = Font(bold=True, color="FFFFFF")
    ws.cell(hdr, 13).fill = copy(ws.cell(hdr, 12).fill)
    ws.cell(hdr, 13).alignment = Alignment(wrap_text=True, vertical="center")
    ws.column_dimensions["M"].width = 52
    grey = Font(italic=True, color="7F7F7F")

    for m in MUSCLES:
        if not m.sheet_ch:
            continue
        row = hdr + m.sheet_ch
        s = table[table["Code"] == m.code].iloc[0]
        trials = results[m.code]
        rest = s["Resting RMS (µV)"]
        c = ws.cell(row, 3)
        c.value = None if np.isnan(rest) else float(rest)
        for k in range(3):
            cell = ws.cell(row, 7 + k)
            if k < len(trials):
                tr = trials[k]
                if tr.status == "ok":
                    cell.value, cell.font = round(tr.peak_uv, 1), Font()
                else:
                    cell.value, cell.font = "no signal", grey
            else:
                cell.value = None
        if m.files:
            src = ", ".join(m.files)
            qc = f"Delsys sensor {m.sensor}; files: {src}. {s['Status']}."
        else:
            qc = s["Status"] + "."
        ws.cell(row, 13, qc).alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(WORKBOOK)
    print(f"Updated workbook: {WORKBOOK}")


# ---------------------------------------------------------------------------
# 8. Main
# ---------------------------------------------------------------------------

def trial_mean_rms(raw_uv: np.ndarray, fs: float, t_start: float, t_end: float) -> float:
    """PLACEHOLDER for walking trials: mean RMS (µV) between two times.

    TODO once walking-trial EMG is exported:
      * find t_start / t_end = first and last foot contact of the descent
        (from the TrailBuddy app's events.csv, shifted by the clap offset
        between video and EMG),
      * use the same band-pass as the MVC trials, then a 100 ms moving RMS,
      * return the mean over [t_start, t_end] and divide by the muscle's MVC
        to get %MVC, then write it into the trial log (columns ch1–8 RMS).
    """
    x = bandpass(raw_uv - raw_uv.mean(), fs)
    env = moving_rms(x, fs, 0.1)
    i0, i1 = int(t_start * fs), int(t_end * fs)
    return float(np.nanmean(env[i0:i1]))


def main() -> None:
    global PARTICIPANT_DIR, OUT_DIR, WORKBOOK
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--no-excel", action="store_true",
                    help="do not write values into TrailBuddy_Testing_SOP.xlsx")
    ap.add_argument("--data-dir", type=Path, default=PARTICIPANT_DIR,
                    help="folder with the Delsys CSV exports")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR,
                    help="folder for tables and figures")
    ap.add_argument("--workbook", type=Path, default=WORKBOOK,
                    help="testing workbook to update")
    args = ap.parse_args()
    PARTICIPANT_DIR, OUT_DIR, WORKBOOK = args.data_dir, args.out_dir, args.workbook
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Report the state of every file first, so empty exports are obvious
    print(f"Participant folder: {PARTICIPANT_DIR}")
    for f in sorted(PARTICIPANT_DIR.glob("*.csv")):
        try:
            rec = read_delsys_csv(f)
        except ValueError:          # e.g. a summary CSV saved in the same folder
            print(f"  (skipped, not a Delsys export)  {f.name}")
            continue
        print(f"  {'OK       ' if rec.has_signal else 'NO SIGNAL'}  {f.name}")

    results = {m.code: [analyse_trial(m, k + 1, f) for k, f in enumerate(m.files)]
               for m in MUSCLES}
    rows = [summarise(m, results[m.code]) for m in MUSCLES]
    table = pd.DataFrame(rows)
    summary = {r["Code"]: r for r in rows}

    write_table(table)
    fig_baseline_derivation(results, summary)
    fig_all_tests(results, table)
    if not args.no_excel:
        update_workbook(table, results)

    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(table[["Muscle", "Delsys sensor", "Resting RMS (µV)", "T1 peak (µV)",
                     "T2 peak (µV)", "T3 peak (µV)", "MVC (µV)", "Best-two diff (%)",
                     "SNR (MVC/rest)", "Status"]].to_string(index=False))
    print(f"\nOutputs written to {OUT_DIR}")


if __name__ == "__main__":
    main()
