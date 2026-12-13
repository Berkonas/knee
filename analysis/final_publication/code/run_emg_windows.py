"""EMG window-sensitivity and cumulative-activity analysis for every locomotion trial -> data/emg_windows.csv."""
from __future__ import annotations

import json
import pickle

import numpy as np
import pandas as pd

import emg_windows as ew
from config import DATA_DIR, P01

CACHE = DATA_DIR / ".cache"


def stride_times(st: pd.DataFrame) -> pd.Series:
    """Median right-foot stride time per trial (video), from consecutive right contacts within a traverse."""
    g = st[(st.side == "right") & (st.assumption == "nominal")].drop_duplicates(["trial_id", "traverse", "stance"])
    out = {}
    for tid, h in g.groupby("trial_id"):
        d = []
        for _, k in h.groupby("traverse"):
            t = np.sort(k.t_start_s.to_numpy())
            d += list(np.diff(t))
        out[tid] = float(np.median(d)) if d else np.nan
    return pd.Series(out)


def video_windows() -> dict:
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv")
    sync = pd.read_csv(DATA_DIR / "synchronization.csv")
    sync = sync[sync.kind.str.contains("EMG")].set_index("trial_id")
    st = pd.read_csv(DATA_DIR / "stances.csv")
    strides = stride_times(st)
    tv = pd.read_csv(DATA_DIR / "traverses.csv")
    flat = json.loads((CACHE / "sync_level_walking.json").read_text())
    out = {}
    for _, r in man[man.status == "analysed"].iterrows():
        tid = r.trial_id
        if r.terrain == "Flat":
            s = flat[tid]
            off, unc = s["offset"], s["unc"]
            keep = tv[(tv.trial_id == tid) & (tv.status == "analysed")]
            if r.condition != "No poles":
                keep = keep[keep.poles_in_use.astype(bool)]
            ok = set(keep.traverse)
            task = [(t["start_s"] - off, t["end_s"] - off) for t in s["traverses"] if t["traverse"] in ok]
            stance = ([(a - off, b - off) for t in s["traverses"] if t["traverse"] in ok for a, b in t["right_stance"]]
                      if s["confidence"] != "low" else None)
            out[r.emg_file] = dict(task=task, unc=unc, stance=stance, task_s=sum(b - a for a, b in task),
                                   stride_s=strides.get(tid, np.nan), confidence=s["confidence"], offset=off,
                                   n_steps=np.nan)
        else:
            sr = sync.loc[tid]
            off = sr.offset_s
            unc = sr.uncertainty_s if sr.confidence != "low" else 0.5
            g = st[(st.trial_id == tid) & (st.side == "right") & (st.assumption == "nominal")].drop_duplicates("stance")
            stance = [(a - off, b - off) for a, b in zip(g.t_start_s, g.t_end_s)] if sr.confidence != "low" else None
            ns = st[(st.trial_id == tid) & (st.assumption == "nominal")].drop_duplicates(["side", "stance"])
            out[r.emg_file] = dict(task=[(r.start_s - off, r.end_s - off)], unc=unc, stance=stance,
                                   task_s=r.end_s - r.start_s, stride_s=strides.get(tid, np.nan),
                                   confidence=sr.confidence, offset=off, n_steps=len(ns) + 1)
    return out


def run():
    with (CACHE / "processed.pkl").open("rb") as fh:
        res = pickle.load(fh)
    vw = video_windows()
    rows = []
    tr = res["trials"]
    for _, t in tr[tr.kind == "locomotion"].iterrows():
        v = vw.get(t.file)
        rr = ew.file_windows(res, t.file, t.session, v)
        for r in rr:
            r.update(trial_id=t.trial_id.replace("P01_", ""), sync_confidence=(v or {}).get("confidence", ""),
                     sync_offset_s=(v or {}).get("offset", np.nan))
        rows += rr
        print(f"  {t.file:<52s} {len(rr):4d} rows", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(DATA_DIR / "emg_windows.csv", index=False, float_format="%.6g")
    return df


if __name__ == "__main__":
    run()
