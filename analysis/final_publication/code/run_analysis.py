"""Run the complete TrailBuddy analysis for one participant, from raw recordings to publication outputs.

    cd analysis/final_publication/code
    python run_analysis.py                  # use cached intermediate results where they exist
    python run_analysis.py --rebuild        # reprocess EMG and video trials (pose files are always reused)
    python run_analysis.py --no-figures     # data and tables only

Pose tracking is the slow step and is run separately, once per video (results cached in data/pose/):
    python video_analysis.py IMG_1977 ...            stair and ramp side videos (descent windows)
    python video_analysis.py --traverses IMG_1936 ... level-walking side videos (every traverse)
    python track_front.py                            front videos of the stair and ramp descents

Stages
  1  video inventory, front/side pairing, camera-camera audio sync; stair/ramp task windows and
     video-EMG sync                                                     -> video_manifest, trial_manifest
  2  EMG processing: filters, channel quality, clipping, MVC reliability, calibration
                                                                        -> calibration_results, mvc
  3  knee and upper-limb model for every stance (side video; front-view pole timing on stairs and ramp)
                                                                        -> stances, traverses
  4  level-walking video-EMG sync (whole repetition)                    -> sync_level_walking, synchronization
  5  front-camera measures                                              -> front_view, pole_timing_front
  6  EMG in alternative analysis windows; RMS, ARV, iEMG per stride and per task   -> emg_windows
  7  trial-level results, condition summary, model scenarios, sensitivity, verification checks
                                                                        -> trial_results, condition_summary, ...,
                                                                           model_sensitivity, verification_checks
  8  figures (results, methodology, presentation)                       -> figures/
  9  tables and the Excel workbook                                      -> tables/, TrailBuddy_Final_Results.xlsx
 10  manifest: SHA-256 of every deliverable and the run ID               -> MANIFEST.md

All statistics are descriptive (one participant, three trials per condition). Nothing here tests hypotheses.
"""
from __future__ import annotations

import argparse
import pickle
import sys
import warnings

import pandas as pd

from config import APP_SRC, DATA_DIR, P01

if str(APP_SRC) not in sys.path:
    sys.path.insert(0, str(APP_SRC))

import emg_analysis as ea  # noqa: E402
import emg_metrics as em  # noqa: E402
import integrated_analysis as ia  # noqa: E402
import video_analysis as va  # noqa: E402

CACHE = DATA_DIR / ".cache"
warnings.filterwarnings("ignore", category=RuntimeWarning)


def _cached(name: str, fn, rebuild: bool):
    path = CACHE / f"{name}.pkl"
    if path.is_file() and not rebuild:
        with path.open("rb") as fh:
            return pickle.load(fh)
    out = fn()
    CACHE.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fh:
        pickle.dump(out, fh)
    return out


def stage_videos(rebuild: bool):
    print("[1] video inventory, camera sync, stair/ramp task windows and video-EMG sync")
    inv = va.inventory(CACHE / "video_probe.json")
    pairs = _cached("camera_pairs", lambda: va.camera_pairs(inv, CACHE / "audio"), rebuild)
    man = inv.merge(pairs.rename(columns={"side": "video", "offset_s": "front_offset_s",
                                          "confidence": "camera_sync_confidence",
                                          "uncertainty_s": "camera_sync_uncertainty_s"})
                    [["video", "front_offset_s", "camera_sync_confidence", "camera_sync_uncertainty_s"]],
                    on="video", how="left")
    cols = ["video", "file", "camera", "view", "device", "created_local", "duration_s", "fps", "width", "height",
            "date", "terrain", "condition", "emg_stem", "reps", "partner", "paired", "duplicate_of", "analysed",
            "front_offset_s", "camera_sync_confidence", "camera_sync_uncertainty_s"]
    man = man[[c for c in cols if c in man.columns]]
    V = _cached("video_trials", lambda: ia.video_trials(P01), rebuild)
    cam = pairs.rename(columns={"side": "video", "front": "front_video"}).assign(kind="camera-camera (audio)")
    vid = V["sync"].copy()
    vid = vid[~vid.trial_id.astype(str).str.startswith("Flat_")].assign(kind="video-EMG (movement)")
    out = {"video_manifest.csv": man, "trial_manifest.csv": V["trial_manifest"],
           "synchronization.csv": pd.concat([cam, vid], ignore_index=True)}
    for name, df in out.items():
        df.to_csv(DATA_DIR / name, index=False, float_format="%.6g")
    return V


def stage_emg(V: dict, rebuild: bool) -> dict:
    print("[2] EMG processing, quality control, MVC reliability and calibration")
    P01.task_windows = dict(V["task_windows"])
    res = em.process_all(P01, cache=CACHE / "processed.pkl", rebuild=rebuild)
    T = ea.run(res, P01)
    parts = [T[k].assign(block=k) for k in ("body_mass", "scale_single_pole", "scale_two_poles", "effort_response")]
    pd.concat(parts, ignore_index=True).to_csv(DATA_DIR / "calibration_results.csv", index=False, float_format="%.6g")
    T["mvc_reliability"].to_csv(DATA_DIR / "mvc.csv", index=False, float_format="%.6g")
    return T


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rebuild", action="store_true", help="reprocess EMG and video trials")
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args(argv)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    V = stage_videos(a.rebuild)
    T = stage_emg(V, a.rebuild)
    import assemble
    import flat_sync
    import front_view
    import mechanics
    import run_emg_windows
    print("[3] knee and upper-limb model per stance")
    mechanics.run(verbose=False)
    print("[4] level-walking video-EMG synchronisation")
    flat_sync.run()
    flat_sync.update_sync_table()
    print("[5] front-camera measures")
    front_view.run(verbose=False)
    print("[6] EMG analysis windows")
    run_emg_windows.run()
    print("[7] trial results and condition summary")
    assemble.build()
    import figures_final
    import methodology_final
    import verification_checks
    figures_final.sensitivity_table()
    methodology_final.correlations()
    print("[7b] verification checks (force balance, assumptions, carried poles, body mass, speed)")
    verification_checks.run()
    if not a.no_figures:
        import curves
        import presentation
        print("[8] figures")
        curves.build()
        figures_final.make_all()
        methodology_final.make_all()
        presentation.make_all()
    import tables_final
    print("[9] tables and workbook")
    tables_final.make_all(T)
    import manifest
    print("[10] manifest: run ID", manifest.write())
    print("done")


if __name__ == "__main__":
    main()
