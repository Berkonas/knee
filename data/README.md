# data/ (local only)

Everything in this folder except this README is ignored by git, because the repository is public and these files
hold participant data. Keep a backup elsewhere (shared drive / project folder).

```
data/
├── TrailBuddy_Testing_SOP.xlsx     participant data sheet: Emma (P01) tab only
├── emg/
│   └── P01_Emma/                   raw Delsys Trigno CSV exports (MVC tests)
└── archive/
    └── TrailBuddy_Testing_SOP_before_cleanup_2026-12-01.xlsx   original 8-tab workbook
```

**The workbook (Emma tab)**
1. Participant info and body measurements, plus walking distances for speed (N5:P8).
2. MVC: resting RMS and trial peaks per channel (filled by `analysis/emg_processing.py`).
3. Pole-push calibration: Rest / Light / Medium / Strong × 3, scale readings and EMG RMS.
4. Trial log: 45 trials in run order, EMG, app outputs and validity.

The SOP, equipment, EMG-muscle, calibration-model and analysis tabs were removed on 2026-12-01. Their content is
in [docs/protocol/](../docs/protocol/) and [analysis/legacy/](../analysis/legacy/). The baseline jumps section and
the Berk and Richard tabs were dropped because the study now tests one participant.

Videos stay in `Videos/` at the repository root and app studies in `studies/` (both local only).
