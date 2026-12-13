"""Methodology figures (figures/methodology/). They show how numbers were obtained, not results.

M01  side and front video frames of the same instant: pose landmarks, knee and elbow angles, poles (faces blurred)
M02  EMG processing on one stair descent: raw -> band-pass -> rectified + envelope, task window and excluded parts
M03  knee free-body diagram on measured geometry (solid = measured, dashed = assumed)
M04  upper-limb free-body diagram: pole force vs segment weights, moment arms
M05  trial-level agreement between EMG and video/model quantities (consistency check, not validation)
M06  synchronised video and EMG (the two moderately synchronised descents with the most informative signals)
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch

import emg_processing as pr
import emg_quality as qc
import knee_model as km
import style
import video_analysis as va
from config import CONDITIONS, DATA_DIR, FIG_DIR, P01, TERRAIN_LABEL, TERRAINS, VIDEO_DIR
from emg_io import read_delsys_csv
from emg_windows import SESSION_DIR

warnings.filterwarnings("ignore")
plt = style.plt
OUT = FIG_DIR / "methodology"
C, MK = style.COLORS, style.MARKERS
G = 9.81
MASS = P01.body_mass_workbook_kg
POLE_C = "#56B4E9"
ASSUMED = "#D55E00"
MP = dict(nose=0, l_sh=11, r_sh=12, l_el=13, r_el=14, l_wr=15, r_wr=16, l_hip=23, r_hip=24, l_kn=25, r_kn=26,
          l_an=27, r_an=28, l_he=29, r_he=30, l_to=31, r_to=32)
BONES = [("l_sh", "r_sh"), ("l_hip", "r_hip"), ("l_sh", "l_hip"), ("r_sh", "r_hip"),
         ("l_sh", "l_el"), ("l_el", "l_wr"), ("r_sh", "r_el"), ("r_el", "r_wr"),
         ("l_hip", "l_kn"), ("l_kn", "l_an"), ("r_hip", "r_kn"), ("r_kn", "r_an"),
         ("l_an", "l_he"), ("l_he", "l_to"), ("l_an", "l_to"), ("r_an", "r_he"), ("r_he", "r_to"), ("r_an", "r_to")]
BOX = dict(boxstyle="round,pad=0.15", fc="black", ec="none", alpha=0.6)

# The example instant used in M01, M03 and M04: stair descent with standard poles (IMG_1980), left (near-side,
# analysed) leg in single support with the left pole planted and tracked.
EX_TRIAL, EX_VIDEO, EX_FRONT, EX_FRAME = "Stairs_STD_R1", "IMG_1980", "IMG_7991", 165


def _manifest():
    return pd.read_csv(DATA_DIR / "trial_manifest.csv").set_index("trial_id")


def _emg_sync():
    s = pd.read_csv(DATA_DIR / "synchronization.csv")
    return s[s.kind.str.contains("EMG", na=False)].drop_duplicates("trial_id", keep="last").set_index("trial_id")


def _frame(video: str, t: float):
    import cv2
    cap = cv2.VideoCapture(str(VIDEO_DIR / f"{video}.mov"))
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError(f"cannot read {video} at {t} s")
    return cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)


def _blur(img, centres, radius):
    import cv2
    out = img.copy()
    blur = cv2.GaussianBlur(img, (0, 0), radius * 0.6)
    mask = np.zeros(img.shape[:2], np.uint8)
    for (x, y) in centres:
        if np.isfinite(x):
            cv2.circle(mask, (int(x), int(y)), int(radius), 255, -1)
    out[mask > 0] = blur[mask > 0]
    return out


def _angle(a, b, c):
    v1, v2 = a - b, c - b
    return float(np.degrees(np.arccos(np.clip(v1 @ v2 / (np.linalg.norm(v1) * np.linalg.norm(v2)), -1, 1))))


def _example_window():
    m = _manifest().loc[EX_TRIAL]
    ps, poles = va.load_pose(EX_VIDEO)
    return km.Window(ps, poles, m.start_s, m.end_s, P01), ps, poles


# --------------------------------------------------------------------------- M01

def _pose_panel(ax, img, xy, tips, hl, title, angles=True, half_w=0.75):
    P = {n: xy[j] for n, j in MP.items()}
    body = np.linalg.norm(np.nanmean([P["l_sh"], P["r_sh"]], 0) - np.nanmean([P["l_an"], P["r_an"]], 0))
    img = _blur(img, [P["nose"]], 0.17 * body)
    cx, cy = np.nanmean([P["l_hip"], P["r_hip"]], 0)
    half = half_w * body   # front view: narrower crop keeps bystanders in the background out of the figure
    x0, x1 = int(max(0, cx - half)), int(min(img.shape[1], cx + half))
    y0, y1 = int(max(0, cy - 1.05 * body)), int(min(img.shape[0], cy + 1.0 * body))
    ax.imshow(img[y0:y1, x0:x1], extent=(x0, x1, y1, y0))
    h = hl[0]
    for a, b in BONES:
        pa, pb = P[a], P[b]
        if np.isfinite(pa).all() and np.isfinite(pb).all():
            on = a.startswith(h) and b.startswith(h)
            ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color=ASSUMED if on else "white", lw=1.2 if on else 0.7)
    for n in ("hip", "kn", "an", "sh", "el", "wr"):
        ax.plot(*P[f"{h}_{n}"], "o", ms=2.6, color=ASSUMED, mec="black", mew=0.3)
    for side, tp in tips.items():
        hand = P[f"{side[0]}_wr"]
        if np.isfinite(tp).all() and np.isfinite(hand).all():
            ax.plot([hand[0], tp[0]], [hand[1], tp[1]], color=POLE_C, lw=1.3)
            ax.plot(*tp, "v", color=POLE_C, ms=4.5, mec="black", mew=0.4)
    if angles:
        kn = 180 - _angle(P[f"{h}_hip"], P[f"{h}_kn"], P[f"{h}_an"])
        el = 180 - _angle(P[f"{h}_sh"], P[f"{h}_el"], P[f"{h}_wr"])
        ax.annotate(f"knee flexion {kn:.0f}°", P[f"{h}_kn"], xytext=(10, 0), textcoords="offset points",
                    fontsize=6.5, color="white", va="center", bbox=BOX)
        ax.annotate(f"elbow flexion {el:.0f}°", P[f"{h}_el"], xytext=(10, -4), textcoords="offset points",
                    fontsize=6.5, color="white", va="center", bbox=BOX)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, y0)
    ax.axis("off")
    ax.set_title(title, fontsize=8.5)


def m01_video():
    vm = pd.read_csv(DATA_DIR / "video_manifest.csv").set_index("video")
    ps, poles = va.load_pose(EX_VIDEO)
    m = _manifest().loc[EX_TRIAL]
    sub, _ = va.sub_pose(ps, poles, m.start_s, m.end_s)
    t = float(sub.t[EX_FRAME])
    i = int(np.argmin(np.abs(ps.t - t)))
    off = float(vm.loc[EX_VIDEO, "front_offset_s"])
    psf, polesf = va.load_pose(EX_FRONT, "front")
    tf = t - off
    j = int(np.argmin(np.abs(psf.t - tf)))
    fig, axs = plt.subplots(1, 2, figsize=(style.DOUBLE, 3.9), gridspec_kw=dict(wspace=0.04))
    _pose_panel(axs[0], _frame(EX_VIDEO, float(ps.t[i])), ps.xy[i],
                {s: p["tip"][i] for s, p in poles.items()}, "left", "Side camera (sagittal, 30 fps)")
    _pose_panel(axs[1], _frame(EX_FRONT, float(psf.t[j])), psf.xy[j],
                {s: p["tip"][j] for s, p in polesf.items()}, "left", "Front camera (frontal, 60 fps)", angles=False, half_w=0.58)
    style.label_panels(axs, dx=0.0)
    return style.save(fig, OUT / "M01_video_measurement.png"), dict(t_side=float(ps.t[i]), t_front=float(psf.t[j]),
                                                                    offset=off)


# --------------------------------------------------------------------------- M02

def m02_emg_pipeline():
    man, sync = _manifest(), _emg_sync()
    m = man.loc[EX_TRIAL]
    s = sync.loc[EX_TRIAL]
    rec = read_delsys_csv(P01.data_dir / SESSION_DIR["2026-12-04"] / m.emg_file)
    fs = rec.fs_emg
    off, unc = float(s.offset_s), (float(s.uncertainty_s) if s.confidence != "low" else 0.5)
    a, b = m.start_s - off, m.end_s - off
    w, ps, poles = _example_window()
    fig, axs = plt.subplots(4, 2, figsize=(style.DOUBLE, 4.9), sharex=True, gridspec_kw=dict(hspace=0.22, wspace=0.28))
    for col, (sensor, name) in enumerate([(2, "Vastus medialis (sensor 2)"), (6, "Triceps brachii (sensor 6)")]):
        raw = rec.emg_uv[sensor]
        t = np.arange(len(raw)) / fs
        filt = pr.bandpass(raw, fs)
        env = pr.envelope(filt, fs)
        clip = qc.clip_mask(raw, fs)
        nf = qc.noise_floor(filt, fs)
        axs[0, col].plot(t, raw, color="black", lw=0.2)
        axs[1, col].plot(t, filt, color="black", lw=0.2)
        axs[2, col].plot(t, np.abs(filt), color=style.LIGHT, lw=0.2)
        axs[2, col].plot(t, env, color=ASSUMED, lw=0.9)
        axs[2, col].axhline(nf, color="black", ls=":", lw=0.7)
        if clip.any():
            axs[0, col].plot(t[clip], raw[clip], ".", color="red", ms=1)
        axs[0, col].set_title(name, fontsize=8.5)
        tk = w.t - off
        axs[3, col].plot(tk, w.kin.angles["left_knee_flexion"], color="black", lw=0.9)
        axs[3, col].plot(tk, w.kin.angles["right_knee_flexion"], color=style.GREY, lw=0.9, ls="--")
        for ax in axs[:, col]:
            ax.axvspan(a - unc, a + unc, color=POLE_C, alpha=0.15, lw=0)
            ax.axvspan(b - unc, b + unc, color=POLE_C, alpha=0.15, lw=0)
            ax.axvspan(t[0], a - unc, color="#BBBBBB", alpha=0.25, lw=0)
            ax.axvspan(b + unc, t[-1], color="#BBBBBB", alpha=0.25, lw=0)
            ax.axvline(a, color=POLE_C, lw=0.8)
            ax.axvline(b, color=POLE_C, lw=0.8)
        axs[3, col].set_xlabel("EMG time (s)")
        axs[3, col].set_xlim(t[0], t[-1])
        lim = np.nanpercentile(np.abs(filt), 99.9) * 1.3
        for r in (0, 1):
            axs[r, col].set_ylim(-lim, lim)
        axs[2, col].set_ylim(0, lim)
    for r, lab in enumerate(["Raw (µV)", "Band-pass (µV)", "Rectified (µV)",
                             "Knee flexion,\nvideo (deg)"]):
        axs[r, 0].set_ylabel(lab, fontsize=8)
    h = [Line2D([], [], color=POLE_C, lw=0.8, label="Task window (first to last step down), video → EMG time"),
         plt.Rectangle((0, 0), 1, 1, color=POLE_C, alpha=0.3, label=f"± synchronisation uncertainty ({unc:.1f} s)"),
         plt.Rectangle((0, 0), 1, 1, color="#BBBBBB", alpha=0.5, label="Excluded (standing, approach, walk-off)"),
         Line2D([], [], color="black", ls=":", lw=0.7, label="Noise floor"),
         Line2D([], [], color="black", lw=0.9, label="Left (analysed) knee"),
         Line2D([], [], color=style.GREY, ls="--", lw=0.9, label="Right knee")]
    fig.subplots_adjust(bottom=0.17)
    fig.legend(handles=h, loc="lower center", ncol=3, fontsize=7, frameon=False, bbox_to_anchor=(0.5, 0.0))
    style.label_panels(axs.T.flat, dx=-0.17)
    return style.save(fig, OUT / "M02_EMG_pipeline.png")


# --------------------------------------------------------------------------- M03 / M04

def _arrow(ax, p, v, color, ls="-", lw=1.2, label=None):
    ax.add_patch(FancyArrowPatch(p, p + v, arrowstyle="-|>", mutation_scale=8, color=color, lw=lw, ls=ls))


def _fbd_state(pct=10.0):
    w, ps, poles = _example_window()
    i = EX_FRAME
    side = "left"
    P = {n: w.get(side, n)[i] for n in ("hip", "knee", "ankle", "heel", "foot_index", "shoulder", "elbow", "wrist")}
    Pr = {n: w.get("right", n)[i] for n in ("hip", "knee", "ankle", "heel", "foot_index")}
    com = w.com[i]
    cop = km.cop_point(w, side, 0.5)[i]
    st = [s for s in w.stances(side) if s[0] <= i <= s[1]][0]
    status = km.pole_status(w, *st)
    pv = km.pole_vertical(w, st[0], st[1], pct / 100 * MASS * G, "absent", status)[i - st[0]]
    V = MASS * G - pv
    fy = km.load_share(w, side, "com_lever", 0.5)[i] * V
    d = com - cop
    fx = fy * d[0] / d[1]
    F = np.array([fx, fy])
    M = (P["knee"][0] - cop[0]) * fy + (cop[1] - P["knee"][1]) * fx
    planted = {s: bool(w.pole_contact[s][i]) for s in w.pole_contact if w.pole_contact[s] is not None}
    return dict(w=w, i=i, P=P, Pr=Pr, com=com, cop=cop, F=F, M=M, pv=pv, planted=planted, status=status)


def m03_knee_fbd():
    S = _fbd_state()
    w, i, P, Pr, com, cop, F, M = (S[k] for k in ("w", "i", "P", "Pr", "com", "cop", "F", "M"))
    fig, ax = plt.subplots(figsize=(style.SINGLE, 4.3))
    seg = [("shoulder", "hip"), ("hip", "knee"), ("knee", "ankle"), ("ankle", "heel"), ("heel", "foot_index"),
           ("ankle", "foot_index")]
    for a, b in seg:
        ax.plot([P[a][0], P[b][0]], [P[a][1], P[b][1]], color="black", lw=2)
    for a, b in seg[1:]:
        ax.plot([Pr[a][0], Pr[b][0]], [Pr[a][1], Pr[b][1]], color=style.LIGHT, lw=1.5)
    for n in ("hip", "knee", "ankle"):
        ax.plot(*P[n], "o", ms=5, mfc="white", mec="black", mew=1)
    ax.plot(*com, "o", ms=7, mfc="white", mec="black", mew=1.2)
    ax.plot(*com, "+", ms=7, color="black", mew=1)
    sc = 0.6 / (MASS * G)
    _arrow(ax, com, np.array([0, -MASS * G * sc]), "black")
    ax.text(com[0], com[1] - 0.63, "$mg$", fontsize=7, va="top", ha="center")
    for a, b in (("shoulder", "elbow"), ("elbow", "wrist")):
        ax.plot([P[a][0], P[b][0]], [P[a][1], P[b][1]], color="black", lw=1.4)
    _arrow(ax, cop, F * sc, ASSUMED, ls="--")
    ax.plot(*cop, "^", ms=5, color=ASSUMED)
    ax.text(cop[0] - 0.02, cop[1] - 0.05, "COP (assumed,\nmid-foot)", fontsize=6.5, color=ASSUMED, ha="right", va="top")
    tip_txt = []
    for s, u in w.pole_dir.items():
        tp = w.pole_tip[s][i]
        if not (np.isfinite(tp).all() and S["planted"].get(s, False)):
            continue
        uu = u[i]
        grip = km.dyn.grip_point(w.kin, s)[i]
        ax.plot([tp[0], grip[0]], [tp[1], grip[1]], color=POLE_C, lw=1.5)
        _arrow(ax, tp, uu * 0.10 * MASS * G * sc, POLE_C, ls="--")
        tip_txt.append(tp)
    if tip_txt:
        tp = tip_txt[0]
        ax.text(tp[0] + 0.03, tp[1] + 0.12, "$F_{pole}$ along the pole\n(assumed 10 % BW\nwhile planted)",
                fontsize=6.5, color="#0072B2", va="bottom")
    # moment arm: perpendicular from the knee to the GRF line
    u = F / np.linalg.norm(F)
    foot = cop + u * ((P["knee"] - cop) @ u)
    ax.plot([P["knee"][0], foot[0]], [P["knee"][1], foot[1]], color=ASSUMED, ls=":", lw=1)
    dist = np.linalg.norm(P["knee"] - foot)
    xr = max(P["knee"][0], np.nanmax([w.pole_tip[s_][i][0] for s_ in w.pole_tip])) + 0.12
    ax.text(xr, P["knee"][1] + 0.25, f"Knee moment arm\n$d$ = {100 * dist:.1f} cm\n\n$M_{{knee}} = |\\mathbf{{F}}|\\,d$\n= "
            f"{M / MASS:.2f} N·m/kg\n(this frame, 10 % BW\nper planted pole)\n\n$mg$: body weight\n({MASS:.0f} kg, workbook)", fontsize=6.8, va="top", ha="left")
    ax.annotate("$d$", (P["knee"] + foot) / 2, xytext=(0, 4), textcoords="offset points", fontsize=7,
                color=ASSUMED, ha="center")
    ax.text(com[0] - 0.05, com[1] + 0.03, "COM (video,\nsegment model)", fontsize=6.5, ha="right")
    ax.set_aspect("equal")
    ax.set_xlim(ax.get_xlim()[0] - 0.05, xr + 0.55)
    ax.axis("off")
    h = [Line2D([], [], color="black", lw=2, label="Measured geometry (video), analysed leg"),
         Line2D([], [], color=style.LIGHT, lw=1.5, label="Other leg"),
         Line2D([], [], color=ASSUMED, ls="--", lw=1.2, label="Assumed ground force (through COM)"),
         Line2D([], [], color=POLE_C, lw=1.5, label="Pole (video)"),
         Line2D([], [], color=POLE_C, ls="--", lw=1.2, label="Assumed pole force (arrow)")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.0), fontsize=6.5, frameon=False, ncol=1)
    return style.save(fig, OUT / "M03_knee_free_body_diagram.png"), dict(d_cm=100 * dist, M=M / MASS, F=F)


def m04_arm_fbd():
    S = _fbd_state()
    w, i = S["w"], S["i"]
    arm = "left"
    sh, el, wr = (w.get(arm, n)[i] for n in ("shoulder", "elbow", "wrist"))
    grip = km.dyn.grip_point(w.kin, arm)[i]
    u = w.pole_dir[arm][i]
    tp = w.pole_tip[arm][i]
    f = 0.10 * MASS * G
    fig, ax = plt.subplots(figsize=(style.SINGLE, 3.6))
    for a, b in ((sh, el), (el, wr)):
        ax.plot([a[0], b[0]], [a[1], b[1]], color="black", lw=2.2)
    for p in (sh, el, wr):
        ax.plot(*p, "o", ms=5, mfc="white", mec="black", mew=1)
    low = grip - u * 0.45
    ax.plot([low[0], grip[0]], [low[1], grip[1]], color=POLE_C, lw=1.5)
    ax.text(*(low + np.array([0.02, 0.0])), "pole (continues\nto the tip)", color="#0072B2", fontsize=6.5, va="bottom")
    sc = 0.25 / f
    _arrow(ax, grip, u * f * sc, POLE_C, ls="--")
    seg = km.segment_mass
    w_fh, w_ua = seg("forearm_hand", MASS) * G, seg("upper_arm", MASS) * G
    c_fh = el + km.WINTER["forearm_hand"].com_frac * (wr - el)
    c_ua = sh + km.WINTER["upper_arm"].com_frac * (el - sh)
    for c, wt in ((c_fh, w_fh), (c_ua, w_ua)):
        ax.plot(*c, "s", ms=3.5, color=style.GREY)
        _arrow(ax, c, np.array([0, -wt * sc]), style.GREY, ls="--", lw=1)
    lines = []
    for jn, J in (("elbow", el), ("shoulder", sh)):
        foot = grip + u * ((J - grip) @ u)
        ax.plot([J[0], foot[0]], [J[1], foot[1]], color=POLE_C, ls=":", lw=1)
        lev = np.linalg.norm(J - foot)
        lines.append((jn, lev, lev * f))
    cr = km.dyn.cross2
    m_el_w = abs(float(cr(c_fh - el, np.array([0, -w_fh]))))
    m_sh_w = abs(float(cr(c_fh - sh, np.array([0, -w_fh])) + cr(c_ua - sh, np.array([0, -w_ua]))))
    txt = (f"Pole force 10 % BW = {f:.0f} N (assumed)\n"
           f"elbow: lever {100 * lines[0][1]:.1f} cm → {lines[0][2]:.1f} N·m; arm weight {m_el_w:.1f} N·m\n"
           f"shoulder: lever {100 * lines[1][1]:.1f} cm → {lines[1][2]:.1f} N·m; arm weight {m_sh_w:.1f} N·m")
    ax.text(0.0, -0.02, txt, transform=ax.transAxes, fontsize=6.5, va="top")
    ax.text(*(grip + u * f * sc + np.array([0.02, 0])), "$F_{pole}$", color="#0072B2", fontsize=7.5)
    ax.text(*(c_fh + np.array([0.02, -0.06])), "forearm + hand\nweight", color=style.GREY, fontsize=6.5,
            ha="right", va="top")
    ax.text(*(c_ua + np.array([-0.03, 0.0])), "upper-arm\nweight", color=style.GREY, fontsize=6.5, ha="right",
            va="center")
    for J, nm in ((sh, "shoulder"), (el, "elbow")):
        ax.text(*(J + np.array([-0.03, 0.02])), nm, fontsize=6.5, ha="right")
    ax.set_aspect("equal")
    ax.axis("off")
    return style.save(fig, OUT / "M04_upper_limb_free_body_diagram.png"), dict(
        elbow_lever_cm=100 * lines[0][1], elbow_pole_nm=lines[0][2], elbow_weight_nm=m_el_w,
        shoulder_lever_cm=100 * lines[1][1], shoulder_pole_nm=lines[1][2], shoulder_weight_nm=m_sh_w)


# --------------------------------------------------------------------------- M05

def spearman(x, y):
    from scipy.stats import spearmanr
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() <= 3:
        return np.nan, int(m.sum()), np.nan
    r = spearmanr(x[m], y[m])
    return r.statistic, int(m.sum()), r.pvalue


CORR = [("knee_flex_vel_peak_stance", "VM_rms_task", "Peak knee flexion velocity (deg/s)", "VM RMS (µV)"),
        ("stride_s", "VM_iemg_stride", "Stride time (s)", "VM iEMG per stride (µV·s)"),
        ("moment_peak_0", "VM_rms_task", "Peak knee moment, posture only (N·m/kg)", "VM RMS (µV)"),
        ("right_elbow_flexion_mean", "TRI_rms_task", "Right elbow flexion (deg)", "Triceps RMS (µV)")]
RHO_POS = {"knee_flex_vel_peak_stance": (0.03, 0.45, "left"), "stride_s": (0.97, 0.38, "right"),
           "moment_peak_0": (0.97, 0.45, "right"), "right_elbow_flexion_mean": (0.03, 0.85, "left")}


def correlations() -> pd.DataFrame:
    """Within-terrain Spearman correlations between trial-level EMG and video/model outcomes."""
    tr = pd.read_csv(DATA_DIR / "trial_results.csv")
    rows = []
    for xv, yv, xl, yl in CORR:
        for terr in TERRAINS + ["All"]:
            g = tr if terr == "All" else tr[tr.terrain == terr]
            rho, n, pv = spearman(g[xv].to_numpy(float), g[yv].to_numpy(float))
            rp, npp, pp = (np.nan, 0, np.nan)
            gp = g[g.condition != "No poles"]
            if len(gp):
                rp, npp, pp = spearman(gp[xv].to_numpy(float), gp[yv].to_numpy(float))
            rows.append(dict(x=xv, y=yv, terrain=terr, spearman_rho=rho, p_value=pv, n_trials=n,
                             rho_pole_trials_only=rp, p_pole_trials_only=pp, n_pole_trials=npp,
                             note="pooled across terrains: confounded by terrain" if terr == "All" else ""))
    df = pd.DataFrame(rows)
    df.to_csv(DATA_DIR / "emg_video_correlations.csv", index=False, float_format="%.3f")
    return df


def m05_emg_video_agreement():
    """Trial-level EMG vs video/model quantities. Consistency check only: agreement does not validate the model."""
    from figures_final import _tr, style_label
    tr = _tr()
    cor = correlations()
    fig, axs = plt.subplots(1, 4, figsize=(style.DOUBLE, 2.7), gridspec_kw=dict(wspace=0.55))
    for ax, (xv, yv, xl, yl) in zip(axs, CORR):
        for terr in TERRAINS:
            for cond in CONDITIONS:
                g = tr[(tr.terrain == terr) & (tr.condition == cond)]
                ax.plot(g[xv], g[yv], style.TERRAIN_MARKERS[terr], color=C[cond], mfc="white" if terr == "Flat" else C[cond],
                        mew=0.7, ms=3.2, alpha=0.9)
        c = cor[(cor.x == xv) & (cor.y == yv)].set_index("terrain").spearman_rho
        ax.set_xlabel(xl, fontsize=7.5)
        pos = RHO_POS[xv]
        ax.text(pos[0], pos[1], f"Spearman ρ\nwithin terrain\nLevel {c['Flat']:.2f}\nStairs {c['Stairs']:.2f}\n"
                f"Ramp {c['Ramp']:.2f}", transform=ax.transAxes, ha=pos[2], va="top", fontsize=6.5, linespacing=1.1)
        ax.set_ylabel(yl, fontsize=7.5)
    h = [Line2D([], [], color=C[c], marker="s", ls="none", ms=4, label=style_label(c)) for c in CONDITIONS]
    h += [Line2D([], [], color="black", marker=style.TERRAIN_MARKERS[t], mfc="white" if t == "Flat" else "black",
                 ls="none", ms=4, label=TERRAIN_LABEL[t]) for t in TERRAINS]
    style.label_panels(axs, dx=-0.35)
    fig.subplots_adjust(bottom=0.26)
    fig.legend(handles=h, loc="lower center", ncol=7, bbox_to_anchor=(0.5, 0.0), fontsize=7, columnspacing=0.8)
    return style.save(fig, OUT / "M05_emg_video_agreement.png")


# --------------------------------------------------------------------------- M06

def m06_sync():
    man, sync = _manifest(), _emg_sync()
    cases = [("Stairs_NP_R1", [(2, "VM", "Vastus medialis")]),
             ("Ramp_STD_R1", [(2, "VM", "Vastus medialis"), (6, "TRI", "Triceps brachii")])]
    fig, axs = plt.subplots(3, 2, figsize=(style.DOUBLE, 3.9), sharex="col", gridspec_kw=dict(hspace=0.2, wspace=0.3))
    for col, (tid, chans) in enumerate(cases):
        m, s = man.loc[tid], sync.loc[tid]
        off = float(s.offset_s)
        ps, poles = va.load_pose(m.video)
        w = km.Window(ps, poles, m.start_s, m.end_s, P01)
        rec = read_delsys_csv(P01.data_dir / SESSION_DIR[str(m.session)] / m.emg_file)
        fs = rec.fs_emg
        side = "right"
        ax = axs[0, col]
        ax.plot(w.t, w.kin.angles[f"{side}_knee_flexion"], color="black", lw=1)
        ax.set_ylabel("Right knee\nflexion (deg)", fontsize=8)
        ax.set_title(f"{TERRAIN_LABEL[m.terrain]}, {m.condition.lower()} (sync. ± {s.uncertainty_s:.2f} s)",
                     fontsize=8.5)
        for k, (sensor, code, name) in enumerate(chans):
            raw = rec.emg_uv[sensor]
            filt = pr.bandpass(raw, fs)
            env = pr.envelope(filt, fs)
            te = np.arange(len(env)) / fs + off
            sel = (te >= m.start_s - 0.5) & (te <= m.end_s + 0.5)
            ax = axs[1 + k, col]
            ax.plot(te[sel], env[sel], color=ASSUMED if code == "VM" else C["Standard poles"], lw=0.9)
            ax.set_ylabel(f"{name}\nenvelope (µV)", fontsize=8)
        if len(chans) == 1:
            axs[2, col].axis("off")
        for c in w.gait.contacts.get(side, []):
            for ax in axs[:1 + len(chans), col]:
                ax.axvspan(w.t[c.start_i], w.t[c.end_i], color="#DDDDDD", lw=0, zorder=0)
        for ax in axs[:1 + len(chans), col]:
            ax.set_xlim(m.start_s - 0.5, m.end_s + 0.5)
        axs[len(chans), col].set_xlabel("Side-video time (s)")
        axs[len(chans), col].tick_params(labelbottom=True)
    fig.subplots_adjust(bottom=0.14)
    fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, color="#DDDDDD", label="Right-foot stance (video)")],
               loc="lower center", fontsize=7, frameon=False)
    style.label_panels([axs[0, 0], axs[1, 0], axs[0, 1], axs[1, 1], axs[2, 1]], dx=-0.2)
    return style.save(fig, OUT / "M06_synchronised_EMG_video.png")


def make_all():
    style.apply()
    out = {}
    out["M01"] = m01_video()
    out["M02"] = m02_emg_pipeline()
    out["M03"] = m03_knee_fbd()
    out["M04"] = m04_arm_fbd()
    out["M05"] = m05_emg_video_agreement()
    out["M06"] = m06_sync()
    for k, v in out.items():
        print("  ", k, v)
    return out


if __name__ == "__main__":
    make_all()
