# study/: the experiment

Everything about the TrailBuddy experiment itself: the testing workbook, the protocol and report READMEs, and
P01's raw data.

```
study/
├── README.md                           this file
├── docs/
│   ├── protocol/README.md              testing SOP, study design, equipment and setup, calibration, run order
│   ├── protocol/emg-muscles.md         EMG channels, electrode sites, MVC tests, muscle anatomy, P01 sensor map
│   ├── report/README.md                report guide (what to write in each section, with sources)
│   ├── research/                       literature, reference ranges, research questions, tool survey
│   └── project/                        summary of the course brief, original protocol drafts
│
│   ── local only (ignored by git: participant data, public repo) ──
├── TrailBuddy_Testing_SOP.xlsx         participant data sheet: participant (P01) tab only
├── emg/P01/                       raw Delsys Trigno CSV exports (MVC tests)
├── videos/                             phone recordings (IMG_*.mov; contain GPS metadata)
├── app_studies/                        TrailBuddy Analyzer study folders (CREATE_2026-11-16) and tracking cache
└── archive/                            original 8-tab workbook from before the 2026-12-01 cleanup
```

Keep a backup of the local-only files elsewhere (shared drive / project folder).

## The workbook (participant tab)

1. Participant info and body measurements, plus walking distances for speed (cells N5:P8).
2. MVC: resting RMS and trial peaks per channel (computed by `analysis/final_publication/code/`).
3. Pole-push calibration: Rest / Light / Medium / Strong × 3, scale readings and EMG RMS.
4. Trial log: 45 trials in run order, EMG, app outputs and validity.

The SOP, Equipment & Setup, EMG Muscles, Calibration Model and Analysis tabs were removed on 2026-12-01. Their
content is in [docs/protocol/](docs/protocol/) and [analysis/final_publication/](../analysis/final_publication/). The baseline-jumps
section and the Berk and Richard tabs were dropped because the study now tests one participant.

## Opening the pilot study in the app

In TrailBuddy Analyzer choose **File → Open study…** and pick `study/app_studies/CREATE_2026-11-16`. Its
recordings point to `study/videos/`.
