# TrailBuddy final integrated analysis (P01)

This folder holds the full, reproducible analysis of the TrailBuddy trekking-pole study. It covers one participant (P01), with EMG on the right side only. Descents on three terrains (level ground, stairs and a ramp) were filmed with and without poles. Three pole lengths were used: standard, tall (+5 cm) and short (−5 cm).

The question is whether poles change how the knee is loaded, and at what cost to the arms. It is answered from four sources:

- side and front video (pose and pole tracking);
- surface EMG;
- a quasi-static knee and upper-limb model;
- a bathroom-scale pole-force calibration.

## Main findings

On the **stairs**, poles slowed the descent and lowered the moment-to-moment demand on the knee extensors:

- Cadence fell 39–43 %.
- Peak knee flexion velocity fell 23–28 %.
- Vastus medialis RMS fell 11–17 % (moderate: 7 of 10 pole trials outside the no-pole range).
- The modelled peak knee moment fell 15–30 % (nominal model). All 10 pole trials were at or below the lowest no-pole trial (one effectively tied), and every one of ten modelling assumptions gave a reduction, from 5 to 67 %. These are model estimates, not measured knee forces.

Because each step took longer, quadriceps activity summed over a stride or over a whole descent *rose* by 20–42 %.

Arm and shoulder muscle activity rose 1.6–14 times (trial ratios; triceps 5–14 times). Elbow flexion rose from about 20° to about 90°.

On the **ramp** and on **level ground**, the modelled peak knee moment did not change consistently. The slower, more cautious pattern appeared there as well. No pole length can be recommended: pole length was confounded with recording order.

Poles and slower movement always occurred together (no speed-matched no-pole trials), so the effect of pole support cannot be separated from the effect of moving more slowly (VERIFICATION §13.12).

See [RESULTS.md](RESULTS.md) and the key-findings table `tables/T1_key_findings.png`.

| Read first | What it holds |
|---|---|
| [RESULTS.md](RESULTS.md) | Six findings, each with values, baseline, % change, variability, evidence class, assumptions, interpretation and figure |
| [METHODOLOGY.md](METHODOLOGY.md) | Every step: equations, inputs, assumptions and a worked numerical example; evidence-class table (§10) |
| [LIMITATIONS.md](LIMITATIONS.md) | What the data cannot show, ordered by impact on the knee conclusions |
| [MARKETING_SUMMARY.md](MARKETING_SUMMARY.md) | Which product claims the data support, with a verdict class for each |
| [VERIFICATION.md](VERIFICATION.md) | Audit record; §13 answers the final verification questions (force balance, residual, assumptions, speed confound, 10/10) |
| [MANIFEST.md](MANIFEST.md) | Run identifier and SHA-256 of every deliverable |
| [REFERENCES.md](REFERENCES.md) | Literature, with how each reference was verified |
| [REPORT_REVIEW.md](REPORT_REVIEW.md) | Corrections to the draft report guide (`study/docs/report/README.md`) |
| `TrailBuddy_Final_Results.xlsx` | All tables and per-trial datasets in one workbook (README sheet first) |

## Layout

```
final_publication/
├── code/                    analysis code; run_analysis.py is the entry point
├── data/                    result tables (CSV); data/pose/ and data/.cache/ are intermediate files
├── figures/
│   ├── results/             Fig01–Fig10: the results storyline
│   ├── methodology/         M01–M06: how the measures were made
│   ├── presentation/        P1–P5: simplified 16:9 slides
│   └── figure_captions.md   captions (kept outside the images)
├── tables/                  T1–T7 as 600 dpi PNG + CSV; table_captions.md
└── *.md, TrailBuddy_Final_Results.xlsx
```

## Figures

| Figure | Shows |
|---|---|
| Fig01 | Pole-force calibration (bathroom scale): what force the participant could apply |
| Fig02 | Movement strategy: cadence, descent time, knee flexion velocity, double support |
| Fig03 | Knee kinematics: flexion curves, peak flexion, flexion velocity |
| Fig04 | Quadriceps (vastus medialis) amplitude, and how robust it is to the analysis window |
| Fig05 | Average vs cumulative quadriceps activity: per second, per stride, per descent |
| Fig06 | Arm and shoulder muscle activity (ratio to no poles) |
| Fig07 | Modelled knee demand (nominal model): peak moment and patellar-tendon force, energy absorbed, impulse |
| Fig08 | Pole-length comparison for the upper limb: elbow and shoulder flexion, arm moments |
| Fig09 | Knee benefit against arm cost |
| Fig10 | Model uncertainty: change in peak knee moment under ten modelling assumptions |
| M01–M06 | Video measurement, EMG pipeline, knee free-body diagram, arm free-body diagram, EMG–video agreement (consistency check), synchronised EMG and video |
| P1–P5 | Presentation versions: pole support, descent strategy, quadriceps, arm muscles, knee model |

Style for all figures: Times New Roman, 600 dpi PNG, 3.5 or 7.16 in wide. Colours: no poles #4D4D4D, standard #0072B2, tall #E69F00, short #009E73.

## Data files (`data/`)

| File | One row per |
|---|---|
| `video_manifest.csv` | Video file: camera, view, recording time, duration, terrain, condition, EMG file, front/side pairing, camera-sync offset |
| `trial_manifest.csv` | Trial: video, front video, EMG file, task window, how the window was found, confidence |
| `synchronization.csv` | Camera pair (audio cross-correlation) or video–EMG trial: offset, uncertainty, confidence |
| `sync_level_walking.csv` | Level-walking repetition: whole-repetition video–EMG alignment |
| `stances.csv` | Stance of either leg: knee angles and velocities, pole timing class, modelled moment, F_PT, energy, arm moments |
| `traverses.csv` | Level-walking traverse of the room: direction, near side, whether poles were in use, tracking coverage |
| `pole_tracking.csv` | Trial × pole: stances with contact detected, no contact detected, filled from the front view, or unknown |
| `front_view.csv`, `pole_timing_front.csv` | Front-camera measures and the side-vs-front comparison of pole timing |
| `emg_windows.csv` | EMG file × muscle × analysis window: RMS, ARV, iEMG, noise floor, iEMG per stride and per task |
| `trial_results.csv` | Trial: every outcome side by side (one row per trial) |
| `condition_summary.csv` | Terrain × outcome × pole condition: mean, SD, change vs no poles, separation k/n, pattern |
| `model_scenarios.csv`, `model_sensitivity.csv` | Knee model under each assumption variant and pole force; % change per assumption (Fig10) |
| `verification_checks.csv` | Force balance, dynamic support, double-support balance, assumption subsets, protocol vs all trials, body mass, speed, separation, worked example |
| `leave_one_out.csv`, `trial_order_check.csv` | Robustness: drop-one-trial changes, and outcome vs trial order |
| `emg_video_correlations.csv` | Within-terrain Spearman correlations between EMG and video or model measures |
| `calibration_results.csv`, `mvc.csv` | Body mass, scale tests, cued-force EMG response; MVC reliability |

## Re-running

```bash
cd analysis/final_publication/code
# 1. pose and pole tracking, once per video (slow; results cached in ../data/pose/)
uv run --project ../../../app python video_analysis.py IMG_1977 IMG_1978 ...             # stair and ramp side videos
uv run --project ../../../app python video_analysis.py --traverses IMG_1936 ...          # level-walking side videos
uv run --project ../../../app python track_front.py                                      # front videos (stairs, ramp)
# 2. everything else (about 2 minutes)
uv run --project ../../../app python run_analysis.py      # --rebuild reprocesses EMG and video trials
```

The code reads the raw data where they are and copies nothing:

- EMG from `analysis/results/emg/P01/P01_EMG_*`;
- videos from `analysis/P01_Videos/`;
- the workbook from `study/TrailBuddy_Testing_SOP.xlsx`.

Paths are relative to the repository and set in `code/config.py`. To add a participant, copy the `P01` block in `config.py`.

Figures need Times New Roman installed. A figure is not saved if any text would fall back to another font.

## Privacy

The repository is public. These files hold participant-level data:

- `data/`;
- the Excel workbook;
- `figures/methodology/M01_video_measurement.png`, a video frame of the participant with the face blurred.

`.gitignore` keeps them out of git until the participant's consent to publication is confirmed. Raw videos and EMG are never committed. Video location metadata are never read.
