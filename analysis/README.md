# Analysis scripts

Python scripts that sit next to the TrailBuddy Analyzer app. Run them from the repository root with the app's
Python environment (`cd app && uv sync` once, then `uv run --project app python …`). Inputs come from `study/`
(the workbook and Emma's EMG exports, local only); outputs go to `analysis/results/` (local only).

| Script | Status | What it does | Inputs → outputs |
|---|---|---|---|
| [`emg_processing.py`](emg_processing.py) | **Working** | Reads Emma's (P01) Delsys Trigno CSV exports, filters 20–450 Hz, computes resting RMS, trial peaks and MVC per muscle, checks reliability, writes Table 1 and Figures 1–2, and fills the MVC section of the workbook. Has a placeholder for walking-trial %MVC. | `study/emg/P01_Emma/*.csv` → `analysis/results/emg/P01_Emma/`, `study/TrailBuddy_Testing_SOP.xlsx` §2 |
| [`make_figures.py`](make_figures.py) | **Placeholder** | Will merge app outputs, EMG and the workbook into the publication figures (Fig 3–8). Today it writes labelled placeholder panels so the report layout can be drafted. | (later) `study/app_studies` + EMG + workbook → `analysis/results/figures/` |
| [`legacy/workbook_analysis.py`](legacy/workbook_analysis.py) | **Parked** | The old *Calibration Model* and *Analysis* tabs of the workbook, as code: %MVC–pole-force fit and inverse, terrain × condition summaries with noise threshold, pressure-cue trade-off, correlations (RQ5–RQ9), repeatability. | `study/TrailBuddy_Testing_SOP.xlsx` → `analysis/results/legacy_analysis/*.csv` |

```bash
uv run --project app python analysis/emg_processing.py                 # add --no-excel to leave the workbook alone
uv run --project app python analysis/legacy/workbook_analysis.py       # add --write-workbook to fill the pole-force column
uv run --project app python analysis/make_figures.py
```

Methods behind the EMG numbers: [study/docs/protocol/emg-muscles.md](../study/docs/protocol/emg-muscles.md).
