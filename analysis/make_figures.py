#!/usr/bin/env python3
"""
Combine everything into publication-ready figures  (PLACEHOLDER)
================================================================

Part (c) of the project layout. This script will merge the three data
sources of the study into the final report figures and tables:

1. **TrailBuddy Analyzer (video app)** – per-trial summary tables exported
   from the app study folder (``study/app_studies/<study>/trials/<trial>/``):
   knee flexion, knee extensor moment (scenario or measured), quadriceps
   force, shoulder/elbow moments, pole plant timing, trunk lean, speed.
2. **EMG** – MVC baselines and walking-trial %MVC from
   ``analysis/emg_processing.py`` (``analysis/results/emg/P01_Emma/``).
3. **Testing workbook** – trial conditions, pole-push calibration and
   validity flags from ``study/TrailBuddy_Testing_SOP.xlsx`` (Emma tab).

Nothing here is computed yet. Each figure function below documents what it
will show and which inputs it needs, and currently only writes a labelled
"placeholder" panel so the report layout can be drafted. Replace each
``TODO`` once the walking trials are processed.

Run from the repository root::

    uv run --project app python analysis/make_figures.py   # writes analysis/results/figures/
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OUT_DIR = REPO / "analysis" / "results" / "figures"
STUDY_DIR = REPO / "study" / "app_studies"         # TrailBuddy app studies (local only)
EMG_DIR = REPO / "analysis" / "results" / "emg" / "P01_Emma"  # from emg_processing.py
WORKBOOK = REPO / "study" / "TrailBuddy_Testing_SOP.xlsx"

# One style for every figure in the report (journal-like defaults).
STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 300,
    "pdf.fonttype": 42,          # editable text in PDFs
}
# Colour per pole condition, kept identical across all figures.
CONDITION_COLOURS = {
    "No poles": "#7f7f7f",
    "Standard": "#2a78d6",
    "Standard -5 cm": "#1baf7a",
    "Standard +5 cm": "#eb6834",
}


# ---------------------------------------------------------------------------
# Loaders (TODO)
# ---------------------------------------------------------------------------

def load_app_trials(study_dir: Path):
    """TODO: read every trial summary from the app study and return one row per
    trial with: trial_id, terrain, condition, rep, knee_moment, quad_force,
    knee_flex_peak, shoulder_moment, elbow_moment, plant_timing, trunk_lean,
    speed, evidence label (video / scenario / measured)."""
    raise NotImplementedError


def load_emg(emg_dir: Path):
    """TODO: read Table1_EMG_baselines.csv (MVC per muscle) and, once exported,
    the walking-trial %MVC table written by emg_processing.py."""
    raise NotImplementedError


def load_workbook_conditions(workbook: Path):
    """TODO: read the Emma tab trial log (terrain, condition, cue, valid flag)
    and the pole-push calibration (scale kg → N, % body weight)."""
    raise NotImplementedError


def merge_sources(app, emg, workbook):
    """TODO: join on trial ID (e.g. P01-RAMP-STD-R2), drop trials with
    Valid = N, and keep the evidence label of every quantity."""
    raise NotImplementedError


# ---------------------------------------------------------------------------
# Figures (placeholders)
# ---------------------------------------------------------------------------

FIGURES = {
    "Fig3_knee_moment_by_condition":
        "Peak knee extensor moment (N·m/kg) per pole condition, one panel per terrain; "
        "trial dots + mean; Δ vs No poles with the noise threshold. (RQ1, RQ2, RQ4)",
    "Fig4_knee_vs_shoulder_tradeoff":
        "Paired change from No poles: knee moment (%) vs shoulder moment (N·m/kg). (RQ3)",
    "Fig5_pressure_cue_emg":
        "Ramp, standard poles: leg, arm and total %MVC at No poles / Natural / Light / "
        "Medium / Strong cue, plus estimated pole load. (pressure-cue block)",
    "Fig6_pole_calibration":
        "Scale calibration: target vs achieved pole force (% BW) for Rest, Light, Medium, "
        "Strong (3 reps each); later EMG %MVC vs force with the fitted line.",
    "Fig7_kinematics_timeseries":
        "Knee flexion over stance (mean ± SD across reps) per condition, stairs and ramp.",
    "Fig8_correlations":
        "Within-participant scatter plots for RQ5–RQ9 with Spearman ρ.",
}


def placeholder(name: str, caption: str, out_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    ax.axis("off")
    ax.text(0.5, 0.62, f"{name}\n(placeholder – data not processed yet)",
            ha="center", va="center", fontsize=11, fontweight="bold")
    ax.text(0.5, 0.28, caption, ha="center", va="center", fontsize=8, wrap=True)
    for ext in ("png", "pdf"):
        fig.savefig(out_dir / f"{name}.{ext}", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description="Publication figures (placeholder)")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(STYLE)

    # TODO: data = merge_sources(load_app_trials(STUDY_DIR), load_emg(EMG_DIR),
    #                            load_workbook_conditions(WORKBOOK))
    for name, caption in FIGURES.items():
        # TODO: replace with the real figure function for each entry.
        placeholder(name, caption, args.out_dir)
    print(f"Wrote {len(FIGURES)} placeholder figures to {args.out_dir}")


if __name__ == "__main__":
    main()
