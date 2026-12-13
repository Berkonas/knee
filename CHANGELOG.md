# Changelog

## Unreleased – final integrated analysis (2026-12-06)

- New `analysis/final_publication/`: one pipeline for EMG, side/front video (participant-seeded RTMPose pose and pole tracking via the app core), video-EMG and camera synchronisation, pole-force calibration, knee and upper-limb model with sensitivity analysis, 10 results figures, methodology and presentation figures, tables (PNG + CSV) and one Excel workbook, plus RESULTS / METHODOLOGY / LIMITATIONS / MARKETING_SUMMARY / REFERENCES / REPORT_REVIEW.
- Removed the superseded scripts and their outputs: `analysis/emg_processing.py`, `make_figures.py`, `legacy/`, `emg_walking_analysis.py`, `emg_walking_figures.py`, `emg_ext/`, `run_emg_extended.py`, `results/figures/`, `results/legacy_analysis/`, `results/emg/P01/walking_analysis*/` and the old Table 1 / Fig 1–2 files.
- `study/emg/P01/` removed: its files were byte-identical to `analysis/results/emg/P01/P01_EMG_11_20_2026/CSV/`, except the three vastus lateralis MVC exports, which were moved there. The 10 zero-byte `.hpf` placeholders in that session folder were deleted (the originals are in `EMGworks/`, where the Rep_1 pushdown `.hpf` now also lives).
- Removed caches, `.DS_Store` files, `app/build/` and old logs.

## Unreleased – repository reorganisation (2026-12-01)

- New layout: (a) the app in `src/trailbuddy/`; (b) `analysis/emg_processing.py` (was `EMG Data Collections/emg_baselines.py`); (c) `analysis/make_figures.py` placeholder for the publication figures; the workbook's calibration-model and analysis tabs parked as `analysis/legacy/workbook_analysis.py`.
- Docs regrouped into `docs/app/`, `docs/protocol/`, `docs/report/` and `docs/research/`; `DEVELOPER.md`, `RESEARCH_PIPELINE.md` and `KNOWN_ISSUES.md` moved into `docs/app/`.
- New: testing protocol (`docs/protocol/README.md`), EMG muscles reference (`docs/protocol/emg-muscles.md`) and report guide (`docs/report/README.md`).
- Removed the outdated `docs/development.md` (duplicate of the developer guide) and `docs/TrailBuddy_Methods_Summary.docx` (v1 summary, superseded by `docs/app/methods.md`).
- Top level is now three folders: `app/` (the app: source, tests, packaging, scripts, assets, app docs, `pyproject.toml`/`uv.lock`), `study/` (testing workbook, protocol and report docs, P01's EMG exports and videos, app study folders) and `analysis/` (Python scripts and their local `results/`). Run the scripts with `uv run --project app python analysis/…`.
- Participant data in `study/` and generated `analysis/results/` stay local (public repo); CI runs in `app/` and lints `analysis/`.

## 3.1.0 (2026-11-18)
These changes follow ideas from [jeremyipark/vision-demos](https://github.com/jeremyipark/vision-demos) (Apache-2.0). All of it is re-implemented here and runs offline. Its cloud ViTPose model was not adopted, because it would upload participant videos.
- Leg length is now the median thigh plus the median shank. The hip-to-ankle distance shrinks whenever the knee bends. This affects the spike-removal floor, the descent window and movement segmentation.
- Foot-contact overlay: each planted foot is ringed on the video, and every foot strike flashes for 0.25 s. It shows in both views and follows the sync offset.
- Trajectories now draw as fading, tapering trails.
- Left/right leg swaps were checked on all 21 recordings: 1 frame in total. No correction is needed with the current tracker.

## 3.0.0 (2026-11-17)

**Study data**
- No placeholder body metrics. Mass and height are *missing* until entered, and studies from earlier versions are
  migrated on opening (70 kg and 1.70 m placeholders become missing).
- New participant fields: age, sex or gender, dominant and lead leg, footwear, carried load.
- New trial fields: task, date, number of poles, grip, stair riser, tread and step count, ramp angle, surface,
  force data.
- The study file is backed up on every save (last 20 kept in `backups/`).

**Load analysis modes**
- A, video only (default): no forces or moments.
- B, scenario: loads from editable assumptions.
- C, measured: imported force data. Mode C never falls back to scenario values.
- The same pole force drives the knee and arm models, with ±50% pole-force sensitivity.
- New outputs: absolute knee moment (N·m) and arm moments per kg.

**Biomechanics page**
- Free-body diagram: COP, foot force, knee moment arm, pole force and shoulder lever arm at any frame.
- Loads with ranges and evidence labels.
- Assumptions can be edited and recalculated in about 0.1 s without re-tracking.
- "Show in video" jumps to the frame.

**Tracking**
- RTMPose-x on a crop that follows the previous skeleton. Re-detection runs only when confidence drops.
- Side-view jitter fell 53–70% and tracking runs faster.
- Separate display smoothing (zero-lag 8 Hz) with implausible points hidden. Measurements are not affected.

**Pole tips**
- The tip now includes the dark rubber tip (7.1% extension calibrated on hand labels).
- Median tip error fell from 30 px to 13 px with the full pipeline (12 px when each frame is left out of the calibration).

**Events, technique and segments**
- Foot strike and toe-off, single and double support.
- Pole technique (alternating, simultaneous, single, mixed) with plant timing class, variability, steps without
  a pole and confidence.
- Movement segments are detected and listed, can be used as the analysis interval, and never cut the videos.
- Playback starts at the analysis interval.

**Trial management**
- Multi-select in the browser.
- Delete trials to the study trash, then restore them. Delete a study to the system trash.
- Duplicate, re-analyse selected trials, clear tracking caches, and edit trial details.
- Changing a trial's condition or number moves its results and refuses duplicates.

**Compare, Study, Methods**
- Compare: paired knee-vs-shoulder trade-off per participant, with repetition SD.
- Study: data-quality panel and per-trial checks.
- Methods: one compact screen plus a searchable metric list.

**Study design and extra data**
- *TrailBuddy full design* template: 4 pole conditions × 3 terrains × 3 repetitions (108 trials).
- The terrain code is part of each trial ID (stair-descent IDs unchanged). Compare has a terrain filter, and
  comparisons never pool terrains.
- EMG: import trial CSVs, MVC tests per participant, %MVC peak and stance mean per muscle. The processing is a
  20–450 Hz band-pass, then rectification, a 50 ms RMS and a 6 Hz low-pass.
- Pole force calibration: scale-test points, a linear fit and its inverse convert raw sensor columns to newtons.
  R² and the error are reported.
- A participant's scale-test readings set their scenario pole force (% body weight).
- Compare, *Correlations*: any two metrics, per-participant Spearman ρ and slope, no pooled p-values.
- `docs/research-questions.md` maps the 10 research questions to app views and required data.

**Specialist review fixes**
- Exact frame times from tracking caches. Support-phase durations had been inflated by about 20%.
- Tighter identity gates; crops clipped to the image; keypoints outside the image dropped.
- No dark-tip extension on cut-off poles.
- Arm ranges are computed per pole-force scale.
- A vertical foot force is described as an alternative assumption, not an upper bound.
- Data safety: thread-safe saves and backups that are never overwritten. Rename and restore never half-apply.
  A changed condition marks results stale. Edits are refused while an analysis runs.
- Dark-theme contrast, themed charts, and clearer empty states. The pairing warning is always shown. Playback
  keys work only on Analyse.

**Docs**
- `docs/calculation-audit.md`: every output linked to its equation, inputs, assumptions and validation state.
- `docs/open-source-evaluation.md`: the tool review.

**Fixes**
- Tests no longer write to the user's real preferences.
- Pages paint the theme background.
- Segmented-control labels no longer clip.

## 2.1.0 (2026-11-17)
- **Estimated loads are blocked without measured body metrics.** Until a participant's mass and height are entered, every force, moment, power, impulse and work value is *unavailable* and is left out of the time series and exports. Placeholder values (70 kg, 1.70 m) are no longer used.
- **Knee moment model corrected.** The quasi-static foot force now points from the centre of pressure toward the whole-body centre of mass instead of straight up. On real data the vertical force gave 2.9 N·m/kg, about twice the published stair-descent range (1.0–1.6 N·m/kg); the new default gives 1.5–1.8 N·m/kg. The vertical model remains available as an upper bound and is part of the sensitivity range. The exact equations are in `RESEARCH_PIPELINE.md`.
- New analytic tests: a force line through the knee gives zero moment, the COM model reduces to the vertical model when the COM is above the COP, and a hand-calculated tilted force.
- Dashboard groups: Joint kinematics, Movement and timing, Pole mechanics and Estimated loading, with category rows in the summary table.
- Video titles sit above each video instead of on the image. Angle labels and trajectories are off by default, and every overlay toggles independently. The plot legend has its own row and never covers data.
- Mode changes cross-fade in 160 ms. The fade is skipped when *Reduce motion* is on in TrailBuddy or in macOS.
- Per-recording validation report: `docs/VALIDATION_REPORT.md`, generated by `scripts/validation_report.py`.
- Packaged builds: macOS `.app` and `.dmg` with the pose models bundled (works offline), a Windows installer built on CI, and a headless `--acceptance <videos> <out>` check that runs import → pair → sync → track → calculate → export inside the packaged app.

## 2.0.1 (evaluation pass, 2026-11-17)
- Pole tips now extend through the dark ferrule. Before this fix, automatic tips sat about 28 px above hand-labelled tips on all 10 detected poles (median error 31 px).
- A pole shaft can no longer be assigned to both hands. When both hands pick the same shaft (common in the side view), the less confident hand is left empty. An earlier version re-searched for the hidden pole, and in validation it picked wrong lines 3 times. The minimum pole confidence is lowered to 0.15.
- Export no longer fails for front-only trials. Figures that need side-view data are skipped and listed in `figures_skipped.txt`. A new front-view figure is added.
- Analysis-interval input is validated: an end before the start is rejected with a message.
- At small window sizes, the plot selector is now a drop-down menu, the time label is compact, and the slider keeps a minimum width. The plot legend follows the light or dark theme.
- Time-series and summary CSVs are written with 9 significant digits, and a `frame_index` column links every sample to its video frame.
- New test checks that the exported CSV matches the in-memory result and that each timestamp falls exactly on a video frame.

## 2.0.0 (2026-11-16)
- Dataset import, audio pairing, RTMPose + YOLOX tracking, markerless pole detection, synchronised front and side workspace, and light/dark interface (see README and RESEARCH_PIPELINE.md).
