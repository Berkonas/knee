"""Reading Delsys Trigno CSV exports and cataloguing the recordings."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from config import Participant

# File-name stem (between "<Name>_" and "_Plot_and_Store") -> condition
_COND_WORDS = {
    "nopole": "No poles", "nopoles": "No poles",
    "pole": "Standard poles", "poles": "Standard poles",
    "plus5pole": "Tall poles", "plus5poles": "Tall poles",
    "minus5pole": "Short poles", "minus5poles": "Short poles",
    "minuss5pole": "Short poles",            # spelling used in the 2 Dec exports
}
_CALIB = {"noforce": "No force", "medium": "Medium force", "high": "High force"}
_TERRAIN = {"walking": "Flat", "stairs": "Stairs", "ramp": "Ramp"}


def classify(stem: str) -> tuple[str, str | None, str | None]:
    """(kind, terrain, condition) from a file-name stem."""
    s = stem.lower()
    m = re.fullmatch(r"(walking|stairs|ramp)_([a-z0-9]+)", s)
    if m and m.group(2) in _COND_WORDS:
        return "locomotion", _TERRAIN[m.group(1)], _COND_WORDS[m.group(2)]
    m = re.fullmatch(r"config_walking_([a-z]+)", s)
    if m and m.group(1) in _CALIB:
        return "calibration", "Flat", _CALIB[m.group(1)]
    if s.startswith("scale_pole"):
        return "scale", None, None
    return "mvc", None, None


@dataclass
class Recording:
    path: Path
    fs_emg: float
    fs_acc: float
    emg_uv: dict = field(default_factory=dict)   # sensor -> EMG (uV)
    acc_g: dict = field(default_factory=dict)    # sensor -> (n, 3) acceleration (g)

    @property
    def duration_s(self) -> float:
        return len(next(iter(self.emg_uv.values()))) / self.fs_emg


def _trim_padding(x: np.ndarray) -> np.ndarray:
    nz = np.flatnonzero(x != 0)
    return x[: nz[-1] + 1] if nz.size else x[:0]


def read_delsys_csv(path: Path) -> Recording:
    header_row, fs_emg, fs_acc = None, None, None
    with Path(path).open("r", errors="replace") as fh:
        for i, line in enumerate(fh):
            if fs_emg is None:
                m = re.search(r"EMG \d+ Sampling frequency: ([0-9.eE+-]+)", line)
                fs_emg = float(m.group(1)) if m else None
            if fs_acc is None:
                m = re.search(r"Acc \d+\.X Sampling frequency: ([0-9.eE+-]+)", line)
                fs_acc = float(m.group(1)) if m else None
            if line.startswith("X [s],"):
                header_row = i
                break
    if header_row is None or fs_emg is None:
        raise ValueError(f"{Path(path).name}: not a Delsys CSV export")
    cols = pd.read_csv(path, skiprows=header_row, nrows=0).columns
    want = [i for i, c in enumerate(cols) if ("EMG" in c or "Acc" in c)]
    df = pd.read_csv(path, skiprows=header_row, usecols=want, low_memory=False)
    rec = Recording(Path(path), fs_emg, fs_acc or 148.148)
    acc: dict = {}
    for c in df.columns:
        m = re.search(r"sensor (\d+): EMG \d+ \[Volts\]", c)
        if m:
            rec.emg_uv[int(m.group(1))] = df[c].dropna().to_numpy(float) * 1e6
            continue
        m = re.search(r"sensor (\d+): Acc \d+\.([XYZ]) \[g\]", c)
        if m:
            acc.setdefault(int(m.group(1)), {})[m.group(2)] = df[c].dropna().to_numpy(float)
    # Delsys pads shorter channels with trailing zeros: common length = last non-zero EMG sample
    n_emg = max((len(_trim_padding(v)) for v in rec.emg_uv.values()), default=0)
    for s in rec.emg_uv:
        rec.emg_uv[s] = rec.emg_uv[s][:n_emg]
    n_acc = int(np.floor(n_emg / rec.fs_emg * rec.fs_acc))
    for s, p in acc.items():
        if set(p) == {"X", "Y", "Z"}:
            n = min(n_acc, *(len(v) for v in p.values()))
            rec.acc_g[s] = np.column_stack([p[k][:n] for k in "XYZ"])
    return rec


@dataclass
class Trial:
    session: str
    folder: str
    file: str
    stem: str
    kind: str              # locomotion | calibration | scale | mvc
    terrain: str | None
    condition: str | None
    rep: int
    run_index: float

    @property
    def trial_id(self) -> str:
        if self.kind == "locomotion":
            from config import COND_SHORT
            return f"{self.terrain}_{COND_SHORT[self.condition]}_R{self.rep}"
        return f"{self.stem}_R{self.rep}"


def discover(p: Participant) -> list[Trial]:
    """Every CSV export in the session folders, classified from its file name."""
    out = []
    for folder, date in p.sessions.items():
        d = p.data_dir / folder
        if not d.is_dir():
            raise FileNotFoundError(f"session folder missing: {d}")
        for f in sorted(d.glob("*.csv")):
            m = re.match(rf"{p.name}_(.+?)_Plot_and_Store_Rep_(\d+)\.csv$", f.name)
            if m:
                stem, rep = m.group(1), int(m.group(2))
                kind, terrain, cond = classify(stem)
            else:
                m = re.search(r"(\d+)", f.stem)
                stem, rep, kind, terrain, cond = f.stem, int(m.group(1)) if m else 1, "mvc", None, None
                if "summary" in f.stem.lower():
                    kind = "other"
            out.append(Trial(date, folder, f.name, stem, kind, terrain, cond, rep,
                             p.run_order.get((date, stem, rep), np.nan)))
    return out


def read_workbook_scale(p: Participant) -> pd.DataFrame:
    """Section 3 of the test-day workbook: pole tips pushed onto a board on the scale (kg)."""
    import openpyxl
    if not p.workbook.is_file():
        return pd.DataFrame()
    wb = openpyxl.load_workbook(p.workbook, data_only=True)
    # one participant tab per workbook; the tab is chosen by position so no name is needed here
    ws = wb.worksheets[0] if len(wb.worksheets) == 1 else wb[p.pid]
    rows = []
    for r in ws.iter_rows(min_row=50, max_row=70):
        lvl, tgt, rep, reading = r[0].value, r[1].value, r[2].value, r[4].value
        if isinstance(reading, (int, float)) and isinstance(rep, (int, float)) and lvl:
            rows.append(dict(level=str(lvl).split(" (")[0], target_frac_bw=float(tgt or 0),
                             rep=int(rep), reading_kg=float(reading)))
    return pd.DataFrame(rows)
