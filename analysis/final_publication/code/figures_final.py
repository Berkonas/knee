"""Main results figures (Fig01-Fig10). One scientific message per figure; captions in figures/figure_captions.md.

All values are read from data/trial_results.csv, data/condition_summary.csv, data/emg_windows.csv,
data/model_scenarios.csv and data/calibration_results.csv, so every plotted number is in the workbook.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, NullLocator

import curves as cv
import style
from config import CONDITIONS, DATA_DIR, FIG_DIR, P01, TERRAIN_LABEL, TERRAINS
from emg_io import read_workbook_scale

warnings.filterwarnings("ignore")
plt = style.plt
OUT = FIG_DIR / "results"
C, MK = style.COLORS, style.MARKERS
SHORTLAB = {"No poles": "No\npoles", "Standard poles": "Standard", "Tall poles": "Tall\n(+5 cm)",
            "Short poles": "Short\n(−5 cm)"}
POLES = ["Short poles", "Standard poles", "Tall poles"]
LB_N = 4.4482216
G = 9.81


def _tr():
    return pd.read_csv(DATA_DIR / "trial_results.csv")


def legend_conditions(fig, conds=CONDITIONS, y=0.0, ncol=4, extra=()):
    h = [Line2D([], [], color=C[c], marker=MK[c], ls="none", ms=5, label=style_label(c)) for c in conds]
    h += list(extra)
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, y), ncol=ncol + len(extra), frameon=False)


def style_label(c):
    return {"Tall poles": "Tall poles (+5 cm)", "Short poles": "Short poles (−5 cm)"}.get(c, c)


SHORT_T = {"Flat": "Level", "Stairs": "Stairs", "Ramp": "Ramp"}


def dotplot(ax, df, value, terrains=TERRAINS, conds=CONDITIONS, scale=1.0, width=0.8, show_mean=True, ms=3.6,
            short=False):
    """Terrain groups on x; within each group one column per condition: trial dots + mean (bar) +- SD (line)."""
    n = len(conds)
    offs = (np.arange(n) - (n - 1) / 2) * width / n
    for gi, terr in enumerate(terrains):
        for ci, cond in enumerate(conds):
            x = df[(df.terrain == terr) & (df.condition == cond)][value].dropna().to_numpy() * scale
            if not len(x):
                continue
            xc = gi + offs[ci]
            jit = np.linspace(-0.035, 0.035, len(x)) if len(x) > 1 else np.zeros(1)
            ax.plot(xc + jit, x, MK[cond], color=C[cond], mfc="white", mew=0.8, ms=ms, zorder=3)
            if show_mean:
                m, s = x.mean(), (x.std(ddof=1) if len(x) > 1 else 0)
                ax.plot([xc - 0.07, xc + 0.07], [m, m], color=C[cond], lw=1.8, zorder=4, solid_capstyle="butt")
                if len(x) > 1:
                    ax.plot([xc, xc], [m - s, m + s], color=C[cond], lw=0.8, zorder=2)
    ax.set_xticks(range(len(terrains)))
    ax.set_xticklabels([(SHORT_T if short else TERRAIN_LABEL)[t] for t in terrains])
    ax.set_xlim(-0.55, len(terrains) - 0.45)
    ax.tick_params(axis="x", length=0)


def pct_vs_np(df, value):
    """Percentage difference of each pole trial from the same-terrain no-pole mean."""
    out = []
    for terr, g in df.groupby("terrain"):
        ref = g[g.condition == "No poles"][value].mean()
        for _, r in g[g.condition != "No poles"].iterrows():
            out.append(dict(terrain=terr, condition=r.condition, trial_id=r.trial_id,
                            pct=100 * (r[value] / ref - 1)))
    return pd.DataFrame(out)


# --------------------------------------------------------------------------- Fig 1

def fig01_calibration():
    """Measured static pole support (bathroom scale): single pole and two poles against cued targets."""
    d = P01.scale_single_pole_lb
    w_lb = d["standing"]
    pushes = np.array(d["pushes"])
    pole_n = (w_lb - pushes) * LB_N
    wb = read_workbook_scale(P01)
    rest = wb[wb.level == "Rest"].reading_kg.mean()
    m_wb, m_sc = P01.body_mass_workbook_kg, w_lb * LB_N / G
    fig, axs = plt.subplots(1, 2, figsize=(style.DOUBLE, 2.7), gridspec_kw=dict(width_ratios=[0.8, 1.6], wspace=0.45))
    ax = axs[0]
    x = np.arange(3)
    ax.bar(x, pole_n, width=0.55, color=C["Standard poles"], alpha=0.85)
    ax.axhline(pole_n.mean(), color="black", lw=0.8, ls="--")
    ax.text(-0.3, pole_n.mean() + 1.5, f"mean {pole_n.mean():.0f} N", va="bottom", ha="left", fontsize=7.5)
    ax.set_xticks(x, [f"Push {i}" for i in (1, 2, 3)])
    ax.set_ylabel("Scale-weight reduction (N)")
    ax.set_ylim(0, 110)
    ax.set_title("One pole, one hand", fontsize=8.5)
    sec = ax.secondary_yaxis("right", functions=(lambda n: 100 * n / (m_sc * G), lambda p: p * m_sc * G / 100))
    sec.set_ylabel("% of scale body weight (63.0 kg)")
    ax = axs[1]
    lv = ["Light", "Medium", "Strong"]
    tgt = {"Light": 25, "Medium": 50, "Strong": 75}
    for k, l in enumerate(lv):
        g = wb[wb.level == l]
        gross = 100 * g.reading_kg / m_wb
        net = 100 * (g.reading_kg - rest) / m_wb
        xs = k + np.array([-0.12, 0, 0.12])
        ax.plot(xs - 0.12, gross, "o", mfc="white", color=style.GREY, ms=4, mew=0.8)
        ax.plot(xs + 0.12, net, "s", color=C["Standard poles"], ms=4)
        ax.plot([k - 0.35, k + 0.35], [tgt[l], tgt[l]], color="black", lw=1.2)
    ax.set_xticks(range(3), [f"{l}\n(target {tgt[l]} % BW)" for l in lv])
    ax.set_ylabel("Force on the scale (% BW, 57 kg)")
    ax.set_ylim(0, 85)
    ax.set_title("Two poles pressed onto the scale (cued targets)", fontsize=8.5)
    h = [Line2D([], [], color="black", lw=1.2, label="Cued target"),
         Line2D([], [], marker="o", mfc="white", color=style.GREY, ls="none", label="Gross scale reading"),
         Line2D([], [], marker="s", color=C["Standard poles"], ls="none", label="Net push (gross − resting 2.47 kg)")]
    ax.legend(handles=h, loc="upper left", fontsize=7)
    style.label_panels([axs[0]], dx=-0.3)
    style.label_panels([axs[1]], letters="B", dx=-0.12)
    return style.save(fig, OUT / "Fig01_pole_force_calibration.png")


# --------------------------------------------------------------------------- Fig 2

def fig02_movement():
    tr = _tr()
    fig, axs = plt.subplots(2, 2, figsize=(style.DOUBLE, 4.6), gridspec_kw=dict(hspace=0.45, wspace=0.28))
    spec = [("cadence_steps_min", "Cadence (steps/min)", TERRAINS),
            ("task_s", "Time to descend (s)", ["Stairs", "Ramp"]),
            ("knee_flex_vel_peak_stance", "Peak knee flexion velocity\nin stance (deg/s)", TERRAINS),
            ("double_support_s", "Double-support time\nper stance (s)", TERRAINS)]
    for ax, (v, lab, terrs) in zip(axs.flat, spec):
        dotplot(ax, tr, v, terrains=terrs)
        ax.set_ylabel(lab)
        ax.set_ylim(bottom=0)
    style.label_panels(axs.flat, dx=-0.2)
    fig.subplots_adjust(bottom=0.12)
    legend_conditions(fig, y=0.0)
    return style.save(fig, OUT / "Fig02_movement_strategy.png")


# --------------------------------------------------------------------------- Fig 3

def fig03_knee_kinematics():
    tr = _tr()
    cu = cv.load()
    fig = plt.figure(figsize=(style.DOUBLE, 4.9))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.15, 1], hspace=0.55, wspace=0.32)
    top = [fig.add_subplot(gs[0, i]) for i in range(3)]
    for ax, terr in zip(top, TERRAINS):
        for cond in CONDITIONS:
            ks = [k for k, v in cu.items() if v["terrain"] == terr and v["condition"] == cond]
            if not ks:
                continue
            tm = np.array([np.mean(cu[k]["strides"], axis=0) for k in ks])        # trial means
            to = np.mean([np.mean(cu[k]["toe_off"]) for k in ks])
            m, s = tm.mean(axis=0), tm.std(axis=0, ddof=1) if len(tm) > 1 else 0 * tm[0]
            if cond == "No poles":
                ax.fill_between(cv.X, m - s, m + s, color=C[cond], alpha=0.18, lw=0)
            ax.plot(cv.X, m, color=C[cond], ls=style.LINESTYLES[cond], lw=1.2)
            ax.plot([to], [np.interp(to, cv.X, m)], "|", color=C[cond], ms=8, mew=1.2)
        ax.set_title(f"{TERRAIN_LABEL[terr]} ({ 'left' if terr == 'Stairs' else 'right'} leg)")
        ax.set_xlabel("Stride (% from foot contact)")
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 115)
    top[0].set_ylabel("Knee flexion (deg)")
    bot = fig.add_subplot(gs[1, :])
    vals = [("knee_loading_peak", "Loading\nresponse"), ("knee_stance_peak", "Peak in\nstance"),
            ("knee_swing_peak", "Peak in\nswing")]
    xt, xl = [], []
    pos = 0
    for terr in TERRAINS:
        for v, lab in vals:
            for ci, cond in enumerate(CONDITIONS):
                x = tr[(tr.terrain == terr) & (tr.condition == cond)][v].dropna().to_numpy()
                xc = pos + (ci - 1.5) * 0.17
                bot.plot(xc + np.linspace(-0.03, 0.03, len(x)), x, MK[cond], color=C[cond], mfc="white", mew=0.8, ms=3.2)
                if len(x):
                    bot.plot([xc - 0.06, xc + 0.06], [x.mean()] * 2, color=C[cond], lw=1.6)
            xt.append(pos)
            xl.append(lab)
            pos += 1
        pos += 0.6
    bot.set_xticks(xt, xl, fontsize=7.5)
    bot.tick_params(axis="x", length=0)
    for k, terr in enumerate(TERRAINS):
        bot.text(1 + k * 3.6, 1.0, TERRAIN_LABEL[terr], transform=bot.get_xaxis_transform(), ha="center",
                 va="bottom", fontsize=8.5)
    bot.set_ylabel("Knee flexion (deg)")
    bot.set_ylim(0, 115)
    style.label_panels(top + [bot], dx=-0.12)
    fig.subplots_adjust(bottom=0.12)
    legend_conditions(fig, y=0.0)
    return style.save(fig, OUT / "Fig03_knee_kinematics.png")


# --------------------------------------------------------------------------- Fig 4

WIN_ORDER = [("task", "Video task window (primary)"), ("cycles", "Regular cycles"), ("movement", "Movement window"),
             ("mid50", "Middle 50 %"), ("whole", "Whole recording"), ("task_hp10", "Task, 10 Hz high-pass"),
             ("task_hp30", "Task, 30 Hz high-pass")]


def fig04_quadriceps():
    tr = _tr()
    ew = pd.read_csv(DATA_DIR / "emg_windows.csv")
    ew = ew[ew.muscle == "VM"]
    fig, axs = plt.subplots(1, 2, figsize=(style.DOUBLE, 3.25), gridspec_kw=dict(width_ratios=[1, 1.35], wspace=0.3))
    ax = axs[0]
    dotplot(ax, tr, "VM_rms_task")
    ax.set_ylabel("Vastus medialis RMS (µV)")
    ax.set_ylim(0, 24)
    ax = axs[1]
    ys = []
    y = 0
    for terr in TERRAINS:
        for cond in POLES:
            for wi, (w, lab) in enumerate(WIN_ORDER):
                g = ew[(ew.window == w)]
                if w == "task":
                    vals = []
                    for sh in sorted(g.shift_s.unique()):
                        gg = g[g.shift_s == sh]
                        ref = gg[(gg.terrain == terr) & (gg.condition == "No poles")].rms_uv.mean()
                        vals.append(100 * (gg[(gg.terrain == terr) & (gg.condition == cond)].rms_uv.mean() / ref - 1))
                    ax.plot([min(vals), max(vals)], [y] * 2, color=C[cond], lw=0.8)
                    v0 = vals[len(vals) // 2]
                    ax.plot(v0, y, MK[cond], color=C[cond], ms=4.5, zorder=4)
                else:
                    ref = g[(g.terrain == terr) & (g.condition == "No poles")].rms_uv.mean()
                    v0 = 100 * (g[(g.terrain == terr) & (g.condition == cond)].rms_uv.mean() / ref - 1)
                    ax.plot(v0, y, MK[cond], color=C[cond], mfc="white", mew=0.7, ms=3.4, zorder=3)
            ys.append((y, terr, cond))
            y += 1
        y += 0.8
    ax.axvline(0, color="black", lw=0.6)
    ax.set_yticks([v[0] for v in ys], [style_label(v[2]).replace(" poles", "") for v in ys], fontsize=7)
    ax.invert_yaxis()
    for terr in TERRAINS:
        yy = [v[0] for v in ys if v[1] == terr]
        ax.text(1.02, np.mean(yy), SHORT_T[terr], transform=ax.get_yaxis_transform(), rotation=270,
                va="center", ha="left", fontsize=8)
    ax.set_xlabel("Change in vastus medialis RMS vs no poles (%)")
    ax.set_xlim(-32, 12)
    h = [Line2D([], [], marker="o", color="black", ls="-", lw=0.8, ms=4.5,
                label="Task window (line: ± sync. uncertainty)"),
         Line2D([], [], marker="o", color="black", mfc="white", ls="none", ms=3.4,
                label="Six alternative windows / filters")]
    style.label_panels(axs, dx=-0.15)
    fig.subplots_adjust(bottom=0.29)
    legend_conditions(fig, y=0.0)
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.5, 0.06), ncol=2, frameon=False, fontsize=7.5)
    return style.save(fig, OUT / "Fig04_quadriceps_activity.png")


# --------------------------------------------------------------------------- Fig 5

def fig05_average_vs_cumulative():
    tr = _tr()
    tr["inv_cad"] = 120 / tr.cadence_steps_min
    fig, axs = plt.subplots(1, 3, figsize=(style.DOUBLE, 2.9), sharey=True, gridspec_kw=dict(wspace=0.08))
    mets = [("VM_rms_task", "RMS"), ("stride_s", "Stride\ntime"), ("VM_iemg_stride", "iEMG/\nstride"),
            ("task_s", "Descent\ntime"), ("VM_iemg_task", "iEMG/\ndescent")]
    for ax, terr in zip(axs, ["Stairs", "Ramp", "Flat"]):
        g = tr[tr.terrain == terr]
        ms = [m for m in mets if g[m[0]].notna().any()]
        for k, (v, lab) in enumerate(ms):
            p = pct_vs_np(g, v)
            for ci, cond in enumerate(POLES):
                x = p[p.condition == cond].pct.to_numpy()
                xc = k + (ci - 1) * 0.22
                ax.plot(xc + np.linspace(-0.04, 0.04, len(x)), x, MK[cond], color=C[cond], mfc="white", mew=0.8, ms=3.2)
                ax.plot([xc - 0.08, xc + 0.08], [x.mean()] * 2, color=C[cond], lw=1.8)
        ax.axhline(0, color="black", lw=0.6)
        ax.set_xticks(range(len(ms)), [m[1] for m in ms], fontsize=7)
        ax.tick_params(axis="x", length=0)
        for k in range(len(ms) - 1):
            ax.axvline(k + 0.5, color=style.LIGHT, lw=0.5)
        ax.set_title(TERRAIN_LABEL[terr])
        ax.set_xlim(-0.5, len(ms) - 0.5)
    axs[0].set_ylabel("Change vs no poles (%)")
    axs[0].set_ylim(-40, 80)
    style.label_panels(axs, dx=-0.08)
    fig.subplots_adjust(bottom=0.22)
    legend_conditions(fig, conds=POLES, y=0.0, ncol=3)
    return style.save(fig, OUT / "Fig05_average_vs_cumulative_quadriceps.png")


# --------------------------------------------------------------------------- Fig 6

ARM = [("TRI", "Triceps brachii"), ("BBM", "Biceps brachii (medial)"), ("DEL", "Deltoid"), ("UT", "Upper trapezius")]


def fig06_upper_extremity():
    tr = _tr()
    fig, axs = plt.subplots(2, 4, figsize=(style.DOUBLE, 4.6), gridspec_kw=dict(hspace=0.5, wspace=0.42))
    for k, (code, name) in enumerate(ARM):
        ax = axs[0, k]
        dotplot(ax, tr, f"{code}_rms_task", ms=3)
        nf = tr[f"{code}_noise_floor"].median()
        ax.axhline(nf, color="black", lw=0.6, ls=":")
        ax.set_title(name, fontsize=8.5)
        ax.set_xticks(range(3), ["Level", "Stairs", "Ramp"], fontsize=7.5)
        ax.set_ylim(0, 45)
        if k == 0:
            ax.set_ylabel("RMS amplitude (µV)")
        ax = axs[1, k]
        for gi, terr in enumerate(TERRAINS):
            g = tr[tr.terrain == terr]
            ref = g[g.condition == "No poles"][f"{code}_rms_task"].mean()
            for ci, cond in enumerate(POLES):
                x = (g[g.condition == cond][f"{code}_rms_task"] / ref).dropna().to_numpy()
                xc = gi + (ci - 1) * 0.24
                ax.plot(xc + np.linspace(-0.04, 0.04, len(x)), x, MK[cond], color=C[cond], mfc="white", mew=0.8, ms=3)
                ax.plot([xc - 0.08, xc + 0.08], [x.mean()] * 2, color=C[cond], lw=1.6)
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20]))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.set_yticklabels(["1×", "2×", "5×", "10×", "20×"])
        ax.set_ylim(0.8, 25)
        ax.axhline(1, color="black", lw=0.6)
        ax.set_xticks(range(3), ["Level", "Stairs", "Ramp"], fontsize=7.5)
        ax.tick_params(axis="x", length=0)
        if k == 0:
            ax.set_ylabel("Ratio to no-pole mean")
    style.label_panels(list(axs[0]) + list(axs[1]), dx=-0.3)
    fig.subplots_adjust(bottom=0.12)
    legend_conditions(fig, y=0.0, extra=[Line2D([], [], color="black", ls=":", lw=0.6, label="Noise floor")])
    return style.save(fig, OUT / "Fig06_upper_extremity_activity.png")


# --------------------------------------------------------------------------- Fig 7

def fig07_knee_demand():
    """Nominal model only (equilibrium load share, 10 % BW per planted pole). Assumption ranges are in Fig10."""
    tr = _tr()
    fig, axs = plt.subplots(1, 3, figsize=(style.DOUBLE, 2.75), gridspec_kw=dict(wspace=1.0))
    ax = axs[0]
    dotplot(ax, tr, "moment_peak_10", short=True, ms=3)
    ax.set_ylabel("Peak knee extensor moment\nper stance (N·m/kg)", fontsize=8)
    ax.set_ylim(0, 2.0)
    sec = ax.secondary_yaxis("right", functions=(lambda m: m / 0.045 / G, lambda f: f * 0.045 * G))
    sec.set_ylabel("Patellar-tendon force (× BW)", fontsize=7.5)
    ax = axs[1]
    dotplot(ax, tr, "neg_work_10", short=True, ms=3)
    ax.set_ylabel("Energy absorbed at the knee\nper stance (J/kg)", fontsize=8)
    ax.set_ylim(bottom=0)
    ax = axs[2]
    dotplot(ax, tr, "impulse_10", short=True, ms=3)
    ax.set_ylabel("Knee extensor angular impulse\nper stance (N·m·s/kg)", fontsize=8)
    ax.set_ylim(0, 0.65)
    style.label_panels(axs, dx=-0.42)
    fig.subplots_adjust(bottom=0.2)
    legend_conditions(fig, y=0.0)
    return style.save(fig, OUT / "Fig07_knee_mechanical_demand.png")


# --------------------------------------------------------------------------- Fig 8

def fig08_pole_length_upper_limb():
    tr = _tr()
    tr["pole_side_elbow"] = tr.right_elbow_flexion_mean
    tr["pole_incl"] = tr.pole_right_incl_deg
    fig, axs = plt.subplots(1, 4, figsize=(style.DOUBLE, 2.7), gridspec_kw=dict(wspace=0.55))
    spec = [("right_elbow_flexion_mean", "Right elbow flexion,\nmean in stance (deg)", (0, 120), CONDITIONS),
            ("right_shoulder_flexion_mean", "Right shoulder flexion,\nmean in stance (deg)", (-30, 40), CONDITIONS),
            ("arm_elbow_moment_pole_nm_right", "Right elbow moment from\n10 % BW pole force (N·m)", (0, 14), POLES),
            ("arm_shoulder_moment_pole_nm_right", "Right shoulder moment from\n10 % BW pole force (N·m)", (0, 25), POLES)]
    for ax, (v, lab, yl, conds) in zip(axs, spec):
        dotplot(ax, tr, v, conds=conds, ms=3)
        ax.set_ylabel(lab, fontsize=8)
        ax.set_ylim(*yl)
        ax.set_xticks(range(3), ["Level", "Stairs", "Ramp"], fontsize=7.5)
    style.label_panels(axs, dx=-0.38)
    fig.subplots_adjust(bottom=0.2)
    legend_conditions(fig, y=0.0)
    return style.save(fig, OUT / "Fig08_pole_length_upper_limb.png")


# --------------------------------------------------------------------------- Fig 9

def fig09_tradeoff():
    tr = _tr()
    ms = pd.read_csv(DATA_DIR / "model_scenarios.csv")
    fig, axs = plt.subplots(3, 2, figsize=(style.DOUBLE - 0.45, 4.8), sharex="col",
                            gridspec_kw=dict(hspace=0.25, wspace=0.08, width_ratios=[1.4, 1]))
    for row, terr in enumerate(TERRAINS):
        g = tr[tr.terrain == terr]
        axl, axr = axs[row]
        items = [("VM_rms_task", "VM RMS"), ("VM_iemg_stride", "VM iEMG/stride"), ("moment_peak_10", "Knee moment (model)")]
        for k, (v, lab) in enumerate(items):
            p = pct_vs_np(g, v)
            for ci, cond in enumerate(POLES):
                x = p[p.condition == cond].pct
                yy = k + (ci - 1) * 0.22
                if v == "moment_peak_10":
                    pcs = []
                    for a in ("nominal", "share=linear", "share=smooth", "share=full"):
                        h = ms[(ms.assumption == a) & (ms.terrain == terr)]
                        ref = h[(h.condition == "No poles") & (h.pole_pct_bw == 0)].moment_peak_nm_kg.mean()
                        pcs.append(100 * (h[(h.condition == cond) & (h.pole_pct_bw == 10)].moment_peak_nm_kg.mean() / ref - 1))
                    axl.plot([min(pcs), max(pcs)], [yy] * 2, color=C[cond], lw=0.9)
                elif len(x) > 1:
                    axl.plot([x.min(), x.max()], [yy] * 2, color=C[cond], lw=0.9)
                axl.plot(x.mean(), yy, MK[cond], color=C[cond], ms=4.2)
        axl.set_yticks(range(3), [i[1] for i in items], fontsize=7.5)
        axl.axvline(0, color="black", lw=0.6)
        axl.set_ylim(2.6, -0.6)
        axl.set_ylabel(TERRAIN_LABEL[terr], fontsize=8.5)
        arm = [("TRI_rms_task", "Triceps"), ("DEL_rms_task", "Deltoid"), ("BBM_rms_task", "Biceps (med.)")]
        for k, (v, lab) in enumerate(arm):
            ref = g[g.condition == "No poles"][v].mean()
            for ci, cond in enumerate(POLES):
                x = g[g.condition == cond][v] / ref
                yy = k + (ci - 1) * 0.22
                axr.plot([x.min(), x.max()], [yy] * 2, color=C[cond], lw=0.9)
                axr.plot(x.mean(), yy, MK[cond], color=C[cond], ms=4.2)
        axr.set_xscale("log")
        axr.xaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20]))
        axr.xaxis.set_minor_locator(NullLocator())
        axr.set_xticklabels(["1×", "2×", "5×", "10×", "20×"])
        axr.set_xlim(0.8, 25)
        axr.axvline(1, color="black", lw=0.6)
        axr.set_yticks(range(3), [a[1] for a in arm], fontsize=7.5)
        axr.yaxis.tick_right()
        axr.set_ylim(2.6, -0.6)
        axr.spines["right"].set_visible(True)
        axr.spines["left"].set_visible(False)
    axs[-1, 0].set_xlabel("Knee side: change vs no poles (%)")
    axs[-1, 1].set_xlabel("Arm side: EMG ratio to no poles")
    axs[0, 0].set_xlim(-70, 80)
    style.label_panels(axs[:, 0], dx=-0.32)
    fig.subplots_adjust(bottom=0.14)
    legend_conditions(fig, conds=POLES, y=0.0, ncol=3)
    return style.save(fig, OUT / "Fig09_knee_benefit_vs_arm_cost.png")


# --------------------------------------------------------------------------- Fig 10

ASSUMPTIONS = [("nominal", "Nominal: equilibrium share, 57 kg"),
               ("share=linear", "Load share: linear hand-over"), ("share=smooth", "Load share: cosine hand-over"),
               ("share=full", "Load share: full stance on one leg"), ("grf=vertical", "GRF direction: vertical"),
               ("cop=0.3", "COP 30 % of foot length"), ("cop=0.7", "COP 70 % of foot length"),
               ("support=dynamic", "Body support m(g + a_COM)"), ("body_mass=63.05", "Body mass 63 kg (scale)"),
               ("unknown=planted", "Untracked pole timing → planted")]


def sensitivity_table() -> pd.DataFrame:
    """Percentage change in mean peak knee moment vs the no-pole mean (same assumption, 0 % BW), per condition."""
    ms = pd.read_csv(DATA_DIR / "model_scenarios.csv")
    rows = []
    for terr in TERRAINS:
        for a, _ in ASSUMPTIONS:
            g = ms[(ms.terrain == terr) & (ms.assumption == a)]
            gn = g if a != "unknown=planted" else ms[(ms.terrain == terr) & (ms.assumption == "nominal")]
            ref = gn[(gn.condition == "No poles") & (gn.pole_pct_bw == 0)].moment_peak_nm_kg.mean()
            for cond in POLES:
                for pct in (0.0, 10.0):
                    v = g[(g.condition == cond) & (g.pole_pct_bw == pct)].moment_peak_nm_kg.mean()
                    if np.isfinite(v):
                        rows.append(dict(terrain=terr, assumption=a, condition=cond, pole_pct_bw=pct,
                                         pct_vs_np=100 * (v / ref - 1)))
    df = pd.DataFrame(rows)
    df.to_csv(DATA_DIR / "model_sensitivity.csv", index=False, float_format="%.2f")
    return df


def fig10_model_sensitivity():
    df = sensitivity_table()
    fig, axs = plt.subplots(1, 3, figsize=(style.DOUBLE, 3.3), sharey=True, gridspec_kw=dict(wspace=0.08))
    for ax, terr in zip(axs, TERRAINS):
        for k, (a, lab) in enumerate(ASSUMPTIONS):
            for ci, cond in enumerate(POLES):
                for pct, fill in ((0.0, "white"), (10.0, None)):
                    r = df[(df.terrain == terr) & (df.assumption == a) & (df.condition == cond) & (df.pole_pct_bw == pct)]
                    if len(r):
                        ax.plot(r.pct_vs_np.iloc[0], k + (ci - 1) * 0.2, MK[cond], color=C[cond], mfc=fill or C[cond],
                                ms=3.4, mew=0.7)
        ax.axvline(0, color="black", lw=0.6)
        ax.axhspan(-0.5, 0.5, color="#EEEEEE", zorder=0)
        ax.set_title(TERRAIN_LABEL[terr], fontsize=8.5)
        ax.set_xlabel("Peak knee moment vs no poles (%)", fontsize=7.5)
    axs[0].set_yticks(range(len(ASSUMPTIONS)), [a[1] for a in ASSUMPTIONS], fontsize=6.8)
    axs[0].set_ylim(len(ASSUMPTIONS) - 0.5, -0.5)
    h = [Line2D([], [], color=C[c], marker=MK[c], ls="none", ms=4, label=style_label(c)) for c in POLES]
    h += [Line2D([], [], color="black", marker="o", mfc="white", ls="none", ms=4, label="Posture only (0 % BW)"),
          Line2D([], [], color="black", marker="o", ls="none", ms=4, label="+10 % BW per planted pole")]
    fig.subplots_adjust(bottom=0.24)
    fig.legend(handles=h, loc="lower center", ncol=5, fontsize=7, frameon=False, bbox_to_anchor=(0.6, 0.0))
    style.label_panels(axs, dx=-0.02)
    return style.save(fig, OUT / "Fig10_model_sensitivity.png")


def make_all():
    style.apply()
    out = [fig01_calibration(), fig02_movement(), fig03_knee_kinematics(), fig04_quadriceps(),
           fig05_average_vs_cumulative(), fig06_upper_extremity(), fig07_knee_demand(),
           fig08_pole_length_upper_limb(), fig09_tradeoff(), fig10_model_sensitivity()]
    for p in out:
        print("  ", p.name)
    return out


if __name__ == "__main__":
    make_all()
