"""Arm muscle activity with poles compared with everyday arm tasks (9 Dec 2026 recordings).

Inputs
  * Everyday tasks, right arm, P01, 9 Dec 2026 (Delsys CSV exports):
    analysis/results/emg/P01/<initials>_EMG_12_9_2026/EMG_Works Analysis/<initials>_<task>_T<n>.csv
    tasks: water_bottle (drinking from a water bottle), pump_arms (brisk arm pumping, no poles),
    elevated_pushup (incline push-up, hands on a raised surface); two trials each.
  * Walking with and without poles: task-window RMS from data/emg_windows.csv (run_analysis.py),
    i.e. the values in Fig06.

Metric (identical to Fig06): RMS of the 20-450 Hz band-passed EMG over the task window, in µV.
Everyday-task window = the whole recording minus the first 1.0 s (sensor start-up) and the last 0.5 s.
Noise floor = 1st percentile of the 250 ms moving RMS (as in Fig06).

Sensor map for 9 Dec: NOT documented in the exports. TASK_SENSORS below is inferred from the signals
(sensor 2 bursts on every push-up -> triceps) and must be confirmed by the investigator. Edit it and
rerun:  python arm_tasks.py

Caveat: the everyday tasks were recorded in a different session (electrodes re-applied), so the µV
comparison across sessions is approximate; differences of a few µV are not meaningful.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from matplotlib.ticker import MaxNLocator

import style
from config import DATA_DIR, FIG_DIR, REPO
from emg_io import read_delsys_csv
from emg_processing import bandpass, moving_rms

plt = style.plt

_P01_EMG = REPO / "analysis" / "results" / "emg" / "P01"
# The 9 Dec export folder is named after the participant; find it by its date suffix.
TASK_DIR = next(iter(sorted(_P01_EMG.glob("*_EMG_12_9_2026"))), _P01_EMG / "EMG_12_9_2026") / "EMG_Works Analysis"
# 9 Dec sensor -> muscle code (locomotion codes). INFERRED, to be confirmed.
TASK_SENSORS = {2: "TRI", 1: "BBM", 3: "DEL", 5: "UT"}
MAPPING_CONFIRMED = False

MUSCLES = [("TRI", "Triceps brachii"), ("BBM", "Biceps brachii"), ("DEL", "Deltoid"), ("UT", "Upper trapezius")]
SHORT = {"TRI": "Triceps", "BBM": "Biceps", "DEL": "Deltoid", "UT": "Upper trapezius"}

# Display order = rows/bars, roughly easiest to hardest.
ACTS = ["walk_np", "pump", "bottle", "walk_pole", "pushup"]
ACT_LABEL = {"walk_np": "Walking, no poles", "pump": "Arm pumping (no poles)",
             "bottle": "Drinking from a bottle", "walk_pole": "Walking with poles",
             "pushup": "Incline push-up"}
ACT_SHORT = {"walk_np": "Walking,\nno poles", "pump": "Arm\npumping", "bottle": "Drinking\nwater",
             "walk_pole": "Walking\nwith poles", "pushup": "Incline\npush-up"}
TASK_FILES = {"bottle": "water_bottle", "pump": "pump_arms", "pushup": "elevated_pushup"}
ACT_COLOR = {"walk_np": style.COLORS["No poles"], "pump": "#D4D4D4", "bottle": "#A3A3A3",
             "walk_pole": style.COLORS["Standard poles"], "pushup": "#882255"}
TERR_LABEL = {"Flat": "Level", "Stairs": "Stairs", "Ramp": "Ramp"}

OUT_TABLE = DATA_DIR / "arm_tasks.csv"
FIG_REPORT = FIG_DIR / "results" / "Fig11_arm_activity_vs_daily_tasks.png"
FIG_SLIDE = FIG_DIR / "presentation" / "P6_arm_vs_daily_tasks.png"


# --------------------------------------------------------------------------- data
def task_rows(task_dir: Path = TASK_DIR) -> pd.DataFrame:
    rows = []
    for act, stem in TASK_FILES.items():
        for f in sorted(task_dir.glob(f"*_{stem}_T*.csv")):
            rec = read_delsys_csv(f)
            fs = rec.fs_emg
            for s, code in TASK_SENSORS.items():
                x = rec.emg_uv.get(s)
                if x is None or len(x) < fs * 3 or not np.any(x):
                    continue
                y = bandpass(x, fs)
                seg = y[int(1.0 * fs): len(y) - int(0.5 * fs)]
                rows.append(dict(source="everyday task 2026-12-09", activity=act, terrain="", condition="",
                                 file=f.name, trial=f.stem.split("_")[-1], sensor=s, muscle=code,
                                 rms_uv=float(np.sqrt(np.mean(seg ** 2))),
                                 peak500_uv=float(moving_rms(seg, fs, 0.5).max()),
                                 noise_floor_uv=float(np.percentile(moving_rms(y, fs, 0.25), 1)),
                                 dur_s=len(seg) / fs,
                                 clipped_frac=float(np.mean(np.abs(x) >= 5400.0))))
    return pd.DataFrame(rows)


def walking_rows() -> pd.DataFrame:
    w = pd.read_csv(DATA_DIR / "emg_windows.csv")
    w = w[(w.window == "task") & (w.shift_s == 0) & (w.status == "ok")
          & w.muscle.isin([m for m, _ in MUSCLES]) & w.condition.isin(["No poles", "Standard poles"])]
    out = pd.DataFrame(dict(source="locomotion 2026-12-02/04",
                            activity=np.where(w.condition == "No poles", "walk_np", "walk_pole"),
                            terrain=w.terrain, condition=w.condition, file=w.file, trial=w.rep.astype(str),
                            sensor=np.nan, muscle=w.muscle, rms_uv=w.rms_uv, peak500_uv=np.nan,
                            noise_floor_uv=w.noise_floor_uv, dur_s=w.dur_s, clipped_frac=np.nan))
    return out


def build_table(task_dir: Path = TASK_DIR) -> pd.DataFrame:
    df = pd.concat([walking_rows(), task_rows(task_dir)], ignore_index=True)
    df.to_csv(OUT_TABLE, index=False)
    return df


def summary(df: pd.DataFrame) -> pd.DataFrame:
    s = df.groupby(["muscle", "activity"]).rms_uv.agg(["mean", "min", "max", "count"]).reset_index()
    pole = s[s.activity == "walk_pole"].set_index("muscle")["mean"]
    s["pole_walk_pct_of_this"] = [100 * pole[m] / v for m, v in zip(s.muscle, s["mean"])]
    return s


# --------------------------------------------------------------------------- report figure
def fig_report(df: pd.DataFrame) -> Path:
    style.apply()
    fig, axes = plt.subplots(1, 4, figsize=(style.DOUBLE, 2.9), sharey=True)
    rows = ACTS[::-1]                                   # hardest at the top
    tm = style.TERRAIN_MARKERS
    for ax, (code, name) in zip(axes, MUSCLES):
        d = df[df.muscle == code]
        xmax = d.rms_uv.max()
        for i, act in enumerate(rows):
            v = d[d.activity == act]
            if v.empty:
                continue
            col = ACT_COLOR[act]
            if act == "walk_pole":
                ax.axhspan(i - 0.45, i + 0.45, color=style.COLORS["Standard poles"], alpha=0.08, lw=0)
            ax.barh(i, v.rms_uv.mean(), 0.55, color=col, alpha=0.85,
                    edgecolor=col, lw=0.6)
            if act.startswith("walk"):
                for terr, g in v.groupby("terrain"):
                    jit = {"Flat": -0.15, "Stairs": 0.0, "Ramp": 0.15}[terr]
                    ax.plot(g.rms_uv, np.full(len(g), i + jit), tm[terr], ms=3, mfc="white", mec="black", mew=0.5)
            else:
                ax.plot(v.rms_uv, i + np.linspace(-0.1, 0.1, len(v)), "o", ms=2.8, mfc="black", mec="black", mew=0.5)
            ax.text(v.rms_uv.max() + 0.03 * xmax, i, f"{v.rms_uv.mean():.0f}", va="center", ha="left", fontsize=7)
        nf = df[(df.muscle == code)].noise_floor_uv.median()
        ax.axvline(nf, color="black", ls=":", lw=0.7)
        ax.set_xlim(0, xmax * 1.22)
        ax.set_title(name)
        ax.set_xlabel("RMS amplitude (µV)")
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(rows)), [ACT_LABEL[a] for a in rows])
    style.label_panels(axes, dx=-0.08, dy=1.04)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], ls="", marker=tm[t], mfc="white", mec="black", label=f"{TERR_LABEL[t]} trial") for t in tm]
    h += [Line2D([], [], ls="", marker="o", ms=2.8, mfc="black", mec="black", label="Everyday-task trial"),
          Line2D([], [], color="black", ls=":", lw=0.7, label="Noise floor")]
    fig.legend(handles=h, loc="lower center", ncol=5, bbox_to_anchor=(0.55, -0.02))
    fig.tight_layout(rect=(0, 0.07, 1, 1), w_pad=0.6)
    return style.save(fig, FIG_REPORT)


# --------------------------------------------------------------------------- slide figure
def fig_slide(df: pd.DataFrame) -> Path:
    style.apply()
    FS = 15
    plt.rcParams.update({"font.size": FS, "axes.labelsize": FS, "axes.titlesize": FS + 1,
                         "xtick.labelsize": FS - 3, "ytick.labelsize": FS - 2, "legend.fontsize": FS - 1})
    fig, axes = plt.subplots(1, 4, figsize=(10.0, 5.625))
    for ax, (code, _) in zip(axes, MUSCLES):
        d = df[df.muscle == code]
        means = [d[d.activity == a].rms_uv.mean() for a in ACTS]
        top = max(means)
        for k, (a, m) in enumerate(zip(ACTS, means)):
            ax.bar(k, m, 0.75, color=ACT_COLOR[a], alpha=0.9,
                   edgecolor=ACT_COLOR[a], lw=0.8)
            ax.text(k, m + 0.025 * top, f"{m:.0f}", ha="center", va="bottom", fontsize=FS - 2,
                    fontweight="bold" if a == "walk_pole" else "normal")
        ax.set_ylim(0, top * 1.15)
        ax.set_title(SHORT[code])
        ax.set_xticks([])
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.spines["bottom"].set_visible(True)
    axes[0].set_ylabel("Muscle activity, RMS (µV)")
    h = [plt.Rectangle((0, 0), 1, 1, color=ACT_COLOR[a], alpha=0.9,
                       label=ACT_LABEL[a].replace(" (no poles)", "")) for a in ACTS]
    fig.legend(handles=h, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.01), frameon=False)
    fig.suptitle("With poles, most arm muscles work about as hard as when drinking from a bottle;\n"
                 "the triceps works harder, but at about a quarter of a push-up", fontsize=FS + 2, y=0.995)
    fig.subplots_adjust(left=0.08, right=0.99, top=0.80, bottom=0.17, wspace=0.32)
    return style.save(fig, FIG_SLIDE)


def main(task_dir: Path = TASK_DIR):
    df = build_table(task_dir)
    s = summary(df)
    print(s.round(1).to_string(index=False))
    if not MAPPING_CONFIRMED:
        print("NOTE: 9 Dec sensor-to-muscle map is inferred:", TASK_SENSORS)
    print(fig_report(df))
    print(fig_slide(df))
    return df, s


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else TASK_DIR)
