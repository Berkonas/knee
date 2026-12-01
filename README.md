<p align="center"><img src="app/assets/icon.png" width="120" alt="TrailBuddy icon"></p>

# TrailBuddy trekking-pole study

Our biomechanics class project: do **trekking poles reduce knee loading during downhill and stair descent**, which
pole length works best, and does the load shift to the **arms and shoulders**? One participant (P01, Emma),
three terrains (flat, ramp, stairs), four pole conditions (no poles, standard, −5 cm, +5 cm), video + surface EMG.

> **Writing the report?** Start with the [report guide](study/docs/report/README.md) (sections 1–5 due Friday 12/4).

## The three folders

```
knee/
├── app/        (a) TrailBuddy Analyzer: the desktop app that turns front + side videos into
│                   joint angles, pole timing and knee / shoulder load estimates
├── study/      the experiment: testing workbook, protocol and report READMEs,
│                   Emma's EMG exports and videos
└── analysis/   Python scripts: (b) EMG processing, (c) combined publication figures,
                    and the parked calibration / analysis script
```

| Folder | Open this first | What's inside |
|---|---|---|
| [`app/`](app/) | [app/README.md](app/README.md) | App source (`src/`), tests, packaging and install scripts, icons, app documentation (`docs/`: user guide, methods, calculation audit, validation report, developer guide). Local only: `models/`, `build/`, `dist/`, `logs/`. |
| [`study/`](study/) | [study/README.md](study/README.md) | `TrailBuddy_Testing_SOP.xlsx` (Emma tab), `docs/protocol` (SOP, equipment, EMG muscles), `docs/report` (report guide), `docs/research` (literature, reference values, research questions), `docs/project` (brief, original protocol). Local only: `emg/`, `videos/`, `app_studies/`, `archive/`. |
| [`analysis/`](analysis/) | [analysis/README.md](analysis/README.md) | `emg_processing.py` (working), `make_figures.py` (placeholder), `legacy/workbook_analysis.py` (parked). Outputs go to `analysis/results/` (local only). |

## Quick start

```bash
cd app && uv sync --extra dev && cd ..                       # one-time: Python environment (app/.venv)
uv run --project app python -m trailbuddy                     # start the app
uv run --project app python analysis/emg_processing.py        # Emma's EMG → tables, figures, workbook
uv run --project app python analysis/legacy/workbook_analysis.py
uv run --project app python analysis/make_figures.py
```

The app can also be installed as a ready-made program; see [app/README.md](app/README.md).

## Privacy

The repository is public. Participant data stay on the local machine and are ignored by git: the testing workbook
(it holds body measurements), EMG exports, videos (they contain GPS metadata), app study folders and generated
results. Use participant codes in anything committed.

## Licence

MIT. Third-party components and biomechanics references are listed in [app/README.md](app/README.md) and
[app/docs/methods.md](app/docs/methods.md). This is a class project, and the TrailBuddy scenario is fictional.
