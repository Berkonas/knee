<p align="center"><img src="app/assets/icon.png" width="120" alt="TrailBuddy icon"></p>

# TrailBuddy trekking-pole study

Our biomechanics class project: do **trekking poles reduce knee loading during downhill and stair descent**, which
pole length works best, and does the load shift to the **arms and shoulders**? One participant (P01),
three terrains (flat, ramp, stairs), four pole conditions (no poles, standard, −5 cm, +5 cm), video + surface EMG.

> **Results:** the full analysis, findings and figures are in [analysis/final_publication](analysis/final_publication/README.md).

## The three folders

```
knee/
├── app/        (a) TrailBuddy Analyzer: the desktop app that turns front + side videos into
│                   joint angles, pole timing and knee / shoulder load estimates
├── study/      the experiment: testing workbook, protocol and report READMEs,
│                   P01's EMG exports and videos
└── analysis/   Python scripts: (b) EMG processing, (c) combined publication figures,
                    and the parked calibration / analysis script
```

| Folder | Open this first | What's inside |
|---|---|---|
| [`app/`](app/) | [app/README.md](app/README.md) | App source (`src/`), tests, packaging and install scripts, icons, app documentation (`docs/`: user guide, methods, calculation audit, validation report, developer guide). Local only: `models/`, `build/`, `dist/`, `logs/`. |
| [`study/`](study/) | [study/README.md](study/README.md) | `TrailBuddy_Testing_SOP.xlsx` (participant tab), `docs/protocol` (SOP, equipment, EMG muscles), `docs/report` (report guide), `docs/research` (literature, reference values, research questions), `docs/project` (brief, original protocol). Local only: `videos/`, `app_studies/`, `archive/`. |
| [`analysis/`](analysis/) | [analysis/README.md](analysis/README.md) | `final_publication/`: the complete EMG + video + model analysis (`code/run_analysis.py`), results docs, figures and tables. Raw EMG and videos stay local. |

## Quick start

```bash
cd app && uv sync --extra dev && cd ..                       # one-time: Python environment (app/.venv)
uv run --project app python -m trailbuddy                     # start the app
cd analysis/final_publication/code && uv run --project ../../../app python run_analysis.py   # full analysis
```

The app can also be installed as a ready-made program; see [app/README.md](app/README.md).

## Data

This public repository holds code, documentation, figures and summary tables only. No participant data are
committed: the testing workbook (body measurements), raw EMG exports, videos (they carry GPS metadata), pose
caches, app study folders and the named final report are ignored by git. The study dataset is archived offline
by the project owner and is not distributed. To run the analysis on your own recordings, place them in the
folders described in [study/README.md](study/README.md) and [analysis/README.md](analysis/README.md); the
pose models are downloaded by the app on first run. Use participant codes (P01, P02, ...) in anything you commit.

## Licence

MIT. Third-party components and biomechanics references are listed in [app/README.md](app/README.md) and
[app/docs/methods.md](app/docs/methods.md). This is a class project, and the TrailBuddy scenario is fictional.
