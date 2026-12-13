"""Publication tables (tables/, 600 dpi PNG + CSV, captions in tables/table_captions.md) and the Excel workbook
TrailBuddy_Final_Results.xlsx (every table and every dataset behind the figures).

    T1  key findings: pole vs no-pole change per outcome and terrain, with how consistent it is
    T2  data inventory: which analyses each trial supports
    T3  pole-force calibration (bathroom scale), gross and net, both body masses
    T4  verification: manual gait-event check, front vs side step counts, pole timing agreement
    T5  video-EMG synchronisation per trial
    T6  EMG channel quality and MVC reliability
    T7  knee model: measured inputs vs assumed inputs
"""
from __future__ import annotations

import textwrap

import numpy as np
import pandas as pd

import style
from config import DATA_DIR, FINAL, P01, TABLE_DIR, TERRAIN_LABEL
from emg_io import read_workbook_scale

plt = style.plt
CAPTIONS: dict[str, str] = {}
TABLES: dict[str, pd.DataFrame] = {}
POLES = ["Standard poles", "Tall poles", "Short poles"]
LB_N, G = 4.4482216, 9.81

# Manual frame-by-frame check of the automatic foot-contact times (side video, 30 fps; error = automatic minus
# visually identified initial contact, in frames; "<=-4" = the detector marked heel lowering after a forefoot
# landing, i.e. the merge rule chose the later of two contact events). Recorded 6 Dec 2026 by stepping through
# the frames around every contact of these windows.
MANUAL_EVENTS = [
    ("Stairs_NP_R1", "left", [0, 0, 0, 0]),
    ("Stairs_STD_R1", "left", [-1, -4, 0, -1]),
    ("Stairs_NP_R2", "right", [-1, 0, -1, 0]),
    ("Ramp_NP_R1", "right", [-4, -2, -2]),
    ("Ramp_STD_R1", "right", [-4, -2, -1]),
]


def render(df: pd.DataFrame, name: str, caption: str, width=style.DOUBLE, fontsize=6.5, wrap=18,
           first_col_wrap=26):
    """Table image (Times New Roman, 600 dpi) + CSV; the caption is kept outside the image."""
    style.apply()
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLE_DIR / f"{name}.csv", index=False)
    TABLES[name] = df
    CAPTIONS[name] = caption
    cells = [[textwrap.fill(str(v), first_col_wrap if j == 0 else wrap) for j, v in enumerate(r)]
             for r in df.astype(str).values]
    cols = [textwrap.fill(str(c), wrap) for c in df.columns]
    nlines = [max(c.count("\n") + 1 for c in r) for r in cells]
    hlines = max(c.count("\n") + 1 for c in cols)
    h = (sum(nlines) + hlines) * fontsize * 1.55 / 72 + 0.1
    fig, ax = plt.subplots(figsize=(width, h))
    ax.axis("off")
    t = ax.table(cellText=cells, colLabels=cols, loc="upper left", cellLoc="left", colLoc="left",
                 edges="horizontal")
    t.auto_set_font_size(False)
    t.set_fontsize(fontsize)
    total = sum(nlines) + hlines
    for (r, _c), cell in t.get_celld().items():
        lines = hlines if r == 0 else nlines[r - 1]
        cell.set_height(lines / total * 0.98)
        cell.set_linewidth(0.0)
        cell.PAD = 0.02
        if r == 0:
            cell.set_text_props(fontweight="bold")
            cell.visible_edges = "TB"
            cell.set_linewidth(0.6)
        elif r == len(cells):
            cell.visible_edges = "B"
            cell.set_linewidth(0.6)

    def longest(txt):
        return max(len(x) for x in str(txt).split("\n"))
    w = np.array([max([longest(cols[j])] + [longest(r[j]) for r in cells]) + 2.5 for j in range(len(cols))], float)
    w = w / w.sum()
    for (_r, c), cell in t.get_celld().items():
        cell.set_width(w[c])
    return style.save(fig, TABLE_DIR / name)


# --------------------------------------------------------------------------- T1 key findings

KEY = [  # (outcome, short label, evidence, kind)  kind: pct = % change, ratio = x no-pole
    ("cadence_steps_min", "Cadence", "Video (measured)", "pct"),
    ("task_s", "Time to descend", "Video (measured)", "pct"),
    ("double_support_s", "Double support per stance", "Video (measured)", "pct"),
    ("knee_flex_vel_peak_stance", "Peak knee flexion velocity", "Video (measured)", "pct"),
    ("knee_stance_peak", "Peak knee flexion in stance", "Video (measured)", "pct"),
    ("VM_rms_task", "Vastus medialis RMS (intensity)", "EMG (measured)", "pct"),
    ("VM_iemg_task", "Vastus medialis iEMG per descent", "EMG × video time", "pct"),
    ("TRI_rms_task", "Triceps RMS", "EMG (measured)", "ratio"),
    ("DEL_rms_task", "Deltoid RMS", "EMG (measured)", "ratio"),
    ("moment_peak_10", "Peak knee extensor moment", "Model (assumed forces)", "pct"),
    ("neg_work_10", "Energy absorbed at the knee per stance", "Model (assumed forces)", "pct"),
    ("impulse_10", "Knee extensor impulse per stance", "Model (assumed forces)", "pct"),
]


def _cell(cs: pd.DataFrame, tr: pd.DataFrame, outcome: str, terr: str, kind: str):
    g = cs[(cs.outcome == outcome) & (cs.terrain == terr) & (cs.condition.isin(POLES))]
    if g.empty or g["diff_pct"].isna().all():
        return "–", None
    if kind == "ratio":
        t = tr[tr.terrain == terr]
        ref = t[t.condition == "No poles"][outcome].mean()
        r = t[t.condition.isin(POLES)][outcome].dropna() / ref
        sep = g.separation.astype(str).str.split("/").apply(lambda x: (int(x[0]), int(x[1])))
        k, n = sum(s[0] for s in sep), sum(s[1] for s in sep)
        return f"×{r.min():.0f}–{r.max():.0f} ({k}/{n})", ("clear" if k == n else "consistent")
    d = g.diff_pct.to_numpy()
    sep = g.separation.astype(str).str.split("/").apply(lambda x: (int(x[0]), int(x[1])))
    k, n = sum(s[0] for s in sep), sum(s[1] for s in sep)
    same = (np.sign(d) == np.sign(d[0])).all()
    lo, hi = np.round(d.min()), np.round(d.max())
    txt = f"{lo:+.0f} %" if lo == hi else f"{lo:+.0f} to {hi:+.0f} %"
    if same and k == n and np.all(np.abs(d) >= 5):
        cls = "clear"
    elif same and np.all(g.noise_ratio.to_numpy() >= 1) and np.all(np.abs(d) >= 5):
        cls = "consistent"
    elif np.all(np.abs(d) < 5):
        cls = "no change"
    else:
        cls = "mixed"
    return f"{txt.replace('-', '−')} ({k}/{n})", cls


def t1_key_findings():
    cs = pd.read_csv(DATA_DIR / "condition_summary.csv")
    tr = pd.read_csv(DATA_DIR / "trial_results.csv")
    rows = []
    for outcome, lab, ev, kind in KEY:
        r = dict(Outcome=lab, Evidence=ev)
        classes = []
        for terr in ("Flat", "Stairs", "Ramp"):
            txt, cls = _cell(cs, tr, outcome, terr, kind)
            r[TERRAIN_LABEL[terr]] = txt if cls is None else f"{txt} {cls}"
            classes.append(cls)
        rows.append(r)
    df = pd.DataFrame(rows)
    cap = ("Key findings: change with poles relative to the no-pole mean of the same terrain, as the range over "
           "the three pole conditions (standard, tall +5 cm, short −5 cm). In brackets: pole trials outside the "
           "range of the no-pole trials, on the side of the change / all pole trials. Arm muscles as a ratio to no poles. Classes: clear = "
           "all pole conditions change in the same direction by ≥ 5 % and every pole trial lies outside the "
           "no-pole range; consistent = same direction by ≥ 5 % and each difference exceeds the trial-to-trial "
           "SD; no change = all changes < 5 %; mixed = otherwise. One participant, 3 trials per condition: "
           "descriptive, not inferential. Model rows depend on assumed forces (Fig 10). Level walking has "
           "no descent time; its pole timing was tracked in under 17 % of stances, so its model is in effect "
           "posture-only.")
    render(df, "T1_key_findings", cap, wrap=24, first_col_wrap=24, fontsize=6.3)
    return df


# --------------------------------------------------------------------------- T2 inventory

def t2_inventory():
    man = pd.read_csv(DATA_DIR / "trial_manifest.csv")
    sync = pd.read_csv(DATA_DIR / "synchronization.csv")
    sync = sync[sync.kind.str.contains("EMG", na=False)].drop_duplicates("trial_id", keep="last").set_index("trial_id")
    tr = pd.read_csv(DATA_DIR / "trial_results.csv").set_index("trial_id")
    fv = pd.read_csv(DATA_DIR / "front_view.csv").set_index("trial_id")
    rows = []
    for _, r in man.sort_values(["terrain", "condition", "rep"]).iterrows():
        tid = r.trial_id
        ok = r.status == "analysed"
        s = sync.loc[tid] if tid in sync.index else None
        conf = "" if s is None else s.confidence
        rows.append({"Trial": tid, "Side video": r.video, "Front video": r.front_video if pd.notna(r.front_video) else "–",
                     "Status": r.status,
                     "Kinematics": "yes" if ok else "no",
                     "EMG task window": ("yes" if ok and isinstance(r.emg_file, str) else "no"),
                     "EMG stance phases": "yes" if conf in ("moderate", "high") else "no (sync ±0.5 s)",
                     "Knee model": "yes" if ok and tid in tr.index else "no",
                     "Pole timing known (%)": ("–" if r.condition == "No poles" or tid not in tr.index
                                               else f"{tr.loc[tid, 'pole_timing_known_pct']:.0f}"),
                     "Front view": "yes" if tid in fv.index else "–"})
    df = pd.DataFrame(rows)
    render(df, "T2_data_inventory", "Data inventory and the analyses each trial supports. EMG stance-phase "
           "analysis needs video-EMG synchronisation better than about ±0.1 s (moderate), which only four "
           "trials reach; all other EMG results use whole task windows, which tolerate ±0.5 s. Pole timing "
           "known = share of the analysed leg's stances in which the timing of both poles was detected (side "
           "view, or front view where the side view lost the far pole). Level-walking pole timing could not be "
           "tracked (the poles move across a cluttered background).", fontsize=5.6, wrap=14, first_col_wrap=16)
    return df


# --------------------------------------------------------------------------- T3 calibration

def t3_calibration():
    d = P01.scale_single_pole_lb
    wb = read_workbook_scale(P01)
    rest = wb[wb.level == "Rest"].reading_kg.mean()
    m57, m63 = P01.body_mass_workbook_kg, d["standing"] * LB_N / G
    rows = []
    for k, p in enumerate(d["pushes"], 1):
        f = (d["standing"] - p) * LB_N
        rows.append({"Test": f"One pole, push {k}", "Reading": f"{p} lb (standing {d['standing']} lb)",
                     "Gross force (N)": f"{f:.0f}", "Net force (N)": f"{f:.0f}",
                     "% BW, 57 kg (net)": f"{100 * f / (m57 * G):.1f}", "% BW, 63 kg (net)": f"{100 * f / (m63 * G):.1f}",
                     "Target": "–"})
    for lvl, tgt in (("Light", 25), ("Medium", 50), ("Strong", 75)):
        g = wb[wb.level == lvl]
        for k, v in enumerate(g.reading_kg, 1):
            rows.append({"Test": f"Two poles, {lvl.lower()} {k}", "Reading": f"{v:.2f} kg",
                         "Gross force (N)": f"{v * G:.0f}", "Net force (N)": f"{(v - rest) * G:.0f}",
                         "% BW, 57 kg (net)": f"{100 * (v - rest) / m57:.1f}",
                         "% BW, 63 kg (net)": f"{100 * (v - rest) / m63:.1f}", "Target": f"{tgt} % BW"})
    df = pd.DataFrame(rows)
    render(df, "T3_calibration", f"Bathroom-scale pole-force calibration. One pole: the participant stood on the "
           f"scale and pushed one pole on the floor; force = drop in the scale reading. Two poles: the poles were "
           f"pressed onto the scale at three cued levels; net = reading minus the resting reading of the poles "
           f"({rest:.2f} kg). Body weight 57 kg (workbook) or {m63:.1f} kg (the same scale, standing reading); the "
           f"difference is unresolved, so both are given. Static pushes, not forces during walking.",
           fontsize=6.2)
    return df


# --------------------------------------------------------------------------- T4 verification

def t4_verification():
    rows = []
    errs = []
    for tid, foot, e in MANUAL_EVENTS:
        errs += e
        rows.append({"Check": f"Foot contacts, {tid} ({foot})", "n": len(e),
                     "Result": "errors (frames): " + ", ".join((f"{x:+d}" if x else "0").replace("-", "−") if x > -4 else "≤−4"
                                                           for x in e)})
    a = np.abs(errs)
    rows.append({"Check": "Foot contacts, all checked", "n": len(a),
                 "Result": f"median |error| {np.median(a):.0f} frame ({1000 * np.median(a) / 30:.0f} ms); "
                           f"≤ 1 frame {np.sum(a <= 1)}/{len(a)}; ≤ 2 frames {np.sum(a <= 2)}/{len(a)}; "
                           f"≥ 4 frames {np.sum(a >= 4)}/{len(a)} (forefoot landing then heel, or foot flat on the ramp)"})
    fv = pd.read_csv(DATA_DIR / "front_view.csv")
    d = (fv.front_contacts_left + fv.front_contacts_right) - (fv.side_contacts_left + fv.side_contacts_right)
    rows.append({"Check": "Steps per descent, front vs side camera", "n": len(fv),
                 "Result": f"difference (front − side) median {d.median():+.0f}, range {d.min():+.0f} to {d.max():+.0f}; "
                           f"equal in {int((d == 0).sum())}, within ±1 in {int((d.abs() <= 1).sum())} of {len(fv)} "
                           "(the side view counts only complete stances inside the window)"})
    pt = pd.read_csv(DATA_DIR / "pole_timing_front.csv")
    pt = pt[pt.condition != "No poles"]
    both = pt[pt.side_status.str.startswith("detected") & pt.front_status.str.startswith("front")]
    agree = ((both.side_status.str.startswith("detected contact")) == (both.front_status == "front contact")).mean()
    filled = pt[(pt.side_status == "unknown") & pt.front_status.str.startswith("front")]
    rows.append({"Check": "Pole contact per stance, side vs front camera", "n": len(both),
                 "Result": f"agreement {100 * agree:.0f} % where both views tracked the tip; the front view "
                           f"resolved {len(filled)} of {int((pt.side_status == 'unknown').sum())} pole-stances "
                           "that were unknown in the side view"})
    rows.append({"Check": "Stair and ramp task windows (visual)", "n": 26,
                 "Result": "all 13 stair windows run from the top landing to the floor; all 13 ramp windows from the "
                           "top of the ramp to the same exit point; all stairs step-over-step"})
    rows.append({"Check": "Scale check: stair step height from video", "n": 13,
                 "Result": "≈ 16 cm per step, consistent with the staircase (validates the thigh + shank scaling)"})
    df = pd.DataFrame(rows)
    render(df, "T4_verification", "Verification of the automatic video measures: manual frame-by-frame check of "
           "foot-contact times (side camera, 30 fps; error = automatic − visual), front-camera step counts and "
           "pole-contact timing compared with the side camera, and visual checks of the task windows.",
           wrap=70, first_col_wrap=34, fontsize=6.2)
    return df


# --------------------------------------------------------------------------- T5 sync

def t5_sync():
    s = pd.read_csv(DATA_DIR / "synchronization.csv")
    s = s[s.kind.str.contains("EMG", na=False)].drop_duplicates("trial_id", keep="last")
    df = pd.DataFrame({"Trial": s.trial_id, "Offset (s)": s.offset_s.round(2),
                       "Uncertainty (± s)": s.uncertainty_s.round(2), "Confidence": s.confidence,
                       "Method": s.method.fillna("").str.slice(0, 60)})
    df = df.sort_values("Trial")
    render(df, "T5_synchronisation", "Video-EMG synchronisation (t_video = t_EMG + offset). Stairs and ramp: EMG "
           "movement onset, thigh rotation and foot impacts; level walking: whole-repetition cross-correlation of "
           "foot impacts and thigh rotation over all traverses. 'Low' = the methods disagree or the correlation "
           "peak is ambiguous (step-period aliasing); ±0.5 s is then assumed, which whole-task windows tolerate "
           "(Fig 4B) but stance-phase analysis does not.", fontsize=5.8, wrap=40, first_col_wrap=18)
    return df


# --------------------------------------------------------------------------- T6 EMG quality / MVC

def t6_emg_quality(T: dict):
    q = T["channel_quality"]
    m = T["mvc_reliability"].set_index("muscle")
    rows = []
    for _, r in q.iterrows():
        mv = m.loc[r.muscle] if r.muscle in m.index else None
        rows.append({"Muscle": r.muscle, "Session": r.session, "Usable files": f"{r.usable}/{r.recorded}",
                     "Noise floor (µV)": f"{r.median_noise_uv:.1f}", "Excluded because": r.exclusion_reason or "–",
                     "MVC (µV)": "–" if mv is None else f"{mv.mvc_uv:.0f} ({mv.mvc_session})",
                     "MVC usable for %MVC": "–" if mv is None else ("yes" if mv.reliable else "no: " + str(mv.issues))})
    df = pd.DataFrame(rows)
    render(df, "T6_EMG_quality_MVC", "EMG channel quality per session and MVC reliability. %MVC is not used for "
           "any result: no MVC meets all criteria (same session as the locomotion data, two trials within 10 %, "
           "locomotion envelope below the MVC). The 129 % case is the vastus medialis on the stairs (4 Dec) "
           "compared with a 2 Dec MVC of only 25 µV; different days and electrode placements. Results therefore "
           "use within-session amplitudes (µV) and ratios to the no-pole trials of the same session. CP = neck "
           "(sensor 12), MK = medial knee (sensor 13).", fontsize=5.6, wrap=26, first_col_wrap=8)
    return df


# --------------------------------------------------------------------------- T7 model inputs

def t7_model_inputs():
    rows = [
        ("Knee, hip, ankle, heel, toe positions", "measured", "side video, RTMPose, scaled by thigh + shank length"),
        ("Knee flexion angle and velocity", "measured", "side video"),
        ("Foot contact timing (stance, double support)", "measured", "side video; checked manually (T4)"),
        ("Whole-body centre of mass (COM)", "estimated", "video landmarks + Winter segment masses"),
        ("Pole direction", "measured", "pole tip to hand, side video"),
        ("Pole contact timing", "measured / unknown", "side video, front video for the far pole; level walking unknown"),
        ("Body mass", "measured, conflicting", "57 kg workbook (nominal) vs 63 kg scale reading (variant)"),
        ("Pole force magnitude", "assumed", "0, 5, 10 (nominal), 15 % BW per planted pole; static scale tests "
                                            "gave 9–35 % BW (T3)"),
        ("Load share between the legs in double support", "assumed", "equilibrium/COM lever rule (nominal); "
                                                                     "linear, cosine, full stance (variants)"),
        ("Ground-force direction", "assumed", "through the COM (nominal) or vertical"),
        ("Centre of pressure on the foot", "assumed", "mid-foot on stairs; heel-to-toe roll-over on level/ramp; "
                                                      "30 % and 70 % of foot length (variants)"),
        ("Body acceleration", "assumed zero", "quasi-static; m(g + a_COM) as variant"),
        ("Patellar-tendon moment arm", "assumed", "4.5 cm (3.5–5.5 cm); converts moment to an equivalent force"),
        ("Segment weights and inertia of the leg", "neglected", "small next to the body-weight term in stance"),
    ]
    df = pd.DataFrame(rows, columns=["Input", "Status", "Source / values"])
    render(df, "T7_model_inputs", "Knee model inputs: what is measured, estimated or assumed. Every model "
           "output depends on the assumed inputs; their effect is shown in Fig 10.", wrap=60,
           first_col_wrap=40, fontsize=6.3)
    return df


def write_captions():
    lines = ["# Table captions", ""]
    for k, v in CAPTIONS.items():
        lines += [f"**{k}**", "", v, ""]
    (TABLE_DIR / "table_captions.md").write_text("\n".join(lines))


DATA_SHEETS = {
    "trial_results": "one row per trial: every outcome used in the figures",
    "condition_summary": "per terrain and condition: n, mean, SD, CV, difference vs no poles, separation",
    "emg_windows": "EMG RMS/ARV/iEMG per file, muscle and analysis window",
    "model_scenarios": "knee model outputs per trial under every assumption and pole force",
    "model_sensitivity": "percentage change vs no poles under each model assumption (Fig 10)",
    "stances": "every analysed stance (both legs, all assumptions): kinematics and model outputs",
    "traverses": "every level-walking traverse: direction, near side, poles in use, tracking quality",
    "front_view": "front-camera measures per stair/ramp trial",
    "pole_timing_front": "pole timing per stance, side vs front view",
    "pole_tracking": "pole timing classification per trial and pole",
    "emg_video_correlations": "Spearman correlations between EMG and video/model outcomes (M05; consistency check only)",
    "verification_checks": "force-balance residuals, dynamic support, COM position, assumption subsets, protocol vs all trials, body mass, speed",
    "sync_level_walking": "level-walking video-EMG synchronisation per repetition",
    "trial_order_check": "drift check: outcome vs chronological order of the pole trials",
    "leave_one_out": "% change vs no poles with each no-pole trial left out",
    "synchronization": "camera-camera and video-EMG synchronisation",
    "trial_manifest": "one row per trial: files, task window, status",
    "video_manifest": "every video file: camera, condition, pairing, camera sync (no location data)",
    "calibration_results": "scale tests and body-mass reconciliation",
    "mvc": "MVC trials and reliability",
}


def workbook(T: dict) -> None:
    path = FINAL / "TrailBuddy_Final_Results.xlsx"
    readme = pd.DataFrame({"Sheet": ["README"] + list(TABLES) + ["data_" + k for k in DATA_SHEETS],
                           "Content": ["index of sheets"] + [CAPTIONS[k] for k in TABLES] + list(DATA_SHEETS.values())})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        readme.to_excel(xw, sheet_name="README", index=False)
        for name, df in TABLES.items():
            df.to_excel(xw, sheet_name=name[:31], index=False)
        for k in DATA_SHEETS:
            if k == "mvc":
                df = T["mvc_reliability"]
            else:
                f = DATA_DIR / f"{k}.csv"
                if not f.is_file():
                    continue
                df = pd.read_csv(f, low_memory=False)
            df.to_excel(xw, sheet_name=("data_" + k)[:31], index=False)
    print(f"    {path.name}")


def make_all(T: dict) -> None:
    for f in (t1_key_findings, t2_inventory, t3_calibration, t4_verification, t5_sync, t7_model_inputs):
        f()
    t6_emg_quality(T)
    TABLES["T6_EMG_quality_MVC"] = TABLES.pop("T6_EMG_quality_MVC")
    write_captions()
    workbook(T)


if __name__ == "__main__":
    import pickle
    with open("/tmp/T.pkl", "rb") as fh:
        make_all(pickle.load(fh))
