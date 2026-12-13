# analysis/

All study analysis lives in one place: [`final_publication/`](final_publication/). Its
[README](final_publication/README.md) explains the layout, the outputs and how to re-run everything.

| Folder | Contents | In git |
|---|---|---|
| [`final_publication/`](final_publication/) | Code (`code/run_analysis.py` is the entry point), results docs, figures, tables | yes, except `data/`, the Excel workbook and the video-frame figure (participant-level, local only) |
| `results/emg/P01/` | Raw Delsys EMG exports and EMGworks `.hpf` files per session (`P01_EMG_11_20_2026`, `_12_2_`, `_12_4_`) | no (participant data) |
| `P01_Videos/` | Raw side and front videos of every trial | no (participant data, GPS metadata) |

```bash
cd analysis/final_publication/code
uv run --project ../../../app python run_analysis.py
```

The earlier scripts (`emg_processing.py`, `emg_walking_*.py`, `emg_ext/`, `make_figures.py`,
`legacy/workbook_analysis.py`) were replaced by `final_publication/code/` on 6 December 2026.
