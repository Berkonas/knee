"""Presentation visuals (figures/presentation/, 16:9, large type). Simplified versions of the main results: one
message per slide, no panel letters, the takeaway in the title. Numbers are the same as in the results figures."""
from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

import style
from config import CONDITIONS, DATA_DIR, FIG_DIR, P01, TERRAIN_LABEL
from emg_io import read_workbook_scale

plt = style.plt
OUT = FIG_DIR / "presentation"
C, MK = style.COLORS, style.MARKERS
W, H = 10.0, 5.625
FS = 15
SHORTC = {"No poles": "No poles", "Standard poles": "Standard", "Tall poles": "Tall\n(+5 cm)",
          "Short poles": "Short\n(−5 cm)"}
POLES = ["Standard poles", "Tall poles", "Short poles"]


def _setup():
    style.apply()
    plt.rcParams.update({"font.size": FS, "axes.labelsize": FS, "axes.titlesize": FS + 3, "xtick.labelsize": FS - 1,
                         "ytick.labelsize": FS - 1, "legend.fontsize": FS - 2})


def _tr():
    return pd.read_csv(DATA_DIR / "trial_results.csv")


def _bars(ax, tr, value, terrains, scale=1.0, conds=CONDITIONS, ratio_to_np=False, pct_to_np=False):
    n = len(conds)
    width = 0.8 / n
    for gi, terr in enumerate(terrains):
        g = tr[tr.terrain == terr]
        ref = g[g.condition == "No poles"][value].mean()
        for ci, cond in enumerate(conds):
            x = g[g.condition == cond][value].dropna().to_numpy() * scale
            if ratio_to_np:
                x = x / (ref * scale)
            if pct_to_np:
                x = 100 * (x / (ref * scale) - 1)
            if not len(x):
                continue
            xc = gi + (ci - (n - 1) / 2) * width
            ax.bar(xc, x.mean(), width * 0.85, color=C[cond], alpha=0.9)
            ax.plot(xc + np.linspace(-0.05, 0.05, len(x)), x, "o", color="black", ms=3.5, mfc="white", mew=0.8)
    ax.set_xticks(range(len(terrains)), [TERRAIN_LABEL[t] for t in terrains])
    ax.tick_params(axis="x", length=0)


def _legend(fig, conds=CONDITIONS, y=0.0):
    h = [plt.Rectangle((0, 0), 1, 1, color=C[c], label=c.replace("Tall poles", "Tall poles (+5 cm)")
                       .replace("Short poles", "Short poles (−5 cm)")) for c in conds]
    fig.legend(handles=h, loc="lower center", ncol=len(conds), frameon=False, bbox_to_anchor=(0.5, y))


def p1_support():
    d = P01.scale_single_pole_lb
    pushes = np.array(d["pushes"])
    pct_one = 100 * (d["standing"] - pushes) / d["standing"]
    wb = read_workbook_scale(P01)
    rest = wb[wb.level == "Rest"].reading_kg.mean()
    m = P01.body_mass_workbook_kg
    fig, ax = plt.subplots(figsize=(W, H))
    labels = ["One pole,\nnatural push", "Two poles,\n'light'", "Two poles,\n'medium'", "Two poles,\n'strong'"]
    vals = [pct_one] + [100 * (wb[wb.level == l].reading_kg.to_numpy() - rest) / m for l in ("Light", "Medium", "Strong")]
    tgt = [None, 25, 50, 75]
    for k, v in enumerate(vals):
        ax.bar(k, np.mean(v), 0.6, color=C["Standard poles"], alpha=0.9)
        ax.plot(k + np.linspace(-0.08, 0.08, len(v)), v, "o", color="black", mfc="white", ms=6)
        ax.text(k, np.max(v) + 3, f"{np.mean(v):.0f} %", ha="center", fontsize=FS + 1, fontweight="bold")
        if tgt[k]:
            ax.plot([k - 0.35, k + 0.35], [tgt[k]] * 2, color="black", lw=2, ls="--")
    ax.set_xticks(range(4), labels)
    ax.set_ylabel("Body weight taken by the poles (%)")
    ax.set_ylim(0, 85)
    ax.legend(handles=[Line2D([], [], color="black", ls="--", lw=2, label="Cued target")], loc="upper left",
              frameon=False)
    ax.set_title("Poles can carry about 10–35 % of body weight when standing")
    fig.tight_layout()
    return style.save(fig, OUT / "P1_pole_support.png")


def p2_strategy():
    tr = _tr()
    fig, axs = plt.subplots(1, 2, figsize=(W, H), gridspec_kw=dict(wspace=0.3))
    _bars(axs[0], tr, "cadence_steps_min", ["Flat", "Stairs", "Ramp"])
    axs[0].set_ylabel("Steps per minute")
    _bars(axs[1], tr, "knee_flex_vel_peak_stance", ["Flat", "Stairs", "Ramp"])
    axs[1].set_ylabel("Peak knee bending speed (deg/s)")
    axs[0].set_xticks(range(3), ["Level", "Stairs", "Ramp"])
    axs[1].set_xticks(range(3), ["Level", "Stairs", "Ramp"])
    fig.suptitle("With poles she descends more slowly and bends the knee more slowly", fontsize=FS + 3)
    fig.subplots_adjust(bottom=0.2, top=0.88)
    _legend(fig)
    return style.save(fig, OUT / "P2_descent_strategy.png")


def p3_quadriceps():
    tr = _tr()
    fig, axs = plt.subplots(1, 2, figsize=(W, H), sharey=True, gridspec_kw=dict(wspace=0.08))
    _bars(axs[0], tr, "VM_rms_task", ["Stairs", "Ramp"], conds=POLES, pct_to_np=True)
    axs[0].set_title("Intensity (RMS)", fontsize=FS + 1)
    _bars(axs[1], tr, "VM_iemg_task", ["Stairs", "Ramp"], conds=POLES, pct_to_np=True)
    axs[1].set_title("Total activity per descent (iEMG)", fontsize=FS + 1)
    axs[0].set_ylabel("Vastus medialis vs no poles (%)")
    for ax in axs:
        ax.axhline(0, color="black", lw=1)
    fig.suptitle("Quadriceps: less intense on stairs, but working for longer", fontsize=FS + 3)
    fig.subplots_adjust(bottom=0.2, top=0.86)
    _legend(fig, POLES)
    return style.save(fig, OUT / "P3_quadriceps.png")


def p4_arms():
    tr = _tr()
    fig, ax = plt.subplots(figsize=(W, H))
    mus = [("TRI", "Triceps"), ("BBM", "Biceps"), ("DEL", "Deltoid"), ("UT", "Upper trapezius")]
    for k, (code, name) in enumerate(mus):
        v = f"{code}_rms_task"
        ratios = []
        for terr in ("Flat", "Stairs", "Ramp"):
            g = tr[tr.terrain == terr]
            ref = g[g.condition == "No poles"][v].mean()
            ratios += list(g[g.condition != "No poles"][v].dropna() / ref)
        ratios = np.array(ratios)
        ax.bar(k, np.exp(np.mean(np.log(ratios))), 0.6, color=C["Standard poles"], alpha=0.9)
        ax.plot(k + np.linspace(-0.2, 0.2, len(ratios)), ratios, "o", color="black", mfc="white", ms=4)
        ax.text(k, ratios.max() * 1.12, f"×{np.exp(np.mean(np.log(ratios))):.0f}", ha="center", fontsize=FS + 2,
                fontweight="bold")
    ax.set_yscale("log")
    ax.set_yticks([1, 2, 5, 10, 20], ["1×", "2×", "5×", "10×", "20×"])
    ax.minorticks_off()
    ax.set_ylim(0.8, 30)
    ax.axhline(1, color="black", lw=1)
    ax.set_xticks(range(4), [m[1] for m in mus])
    ax.set_ylabel("Arm muscle activity vs no poles")
    ax.set_title("The arms do the extra work: about 2–9× more muscle activity with poles")
    fig.tight_layout()
    return style.save(fig, OUT / "P4_arm_muscles.png")


def p5_knee():
    tr = _tr()
    ms = pd.read_csv(DATA_DIR / "model_scenarios.csv")
    fig, ax = plt.subplots(figsize=(W, H))
    terrs = ["Stairs", "Ramp", "Flat"]
    for gi, terr in enumerate(terrs):
        for ci, cond in enumerate(POLES):
            pcs = []
            for a in ["nominal"] + [x for x in ms.assumption.unique() if x != "nominal"]:
                g = ms[(ms.terrain == terr) & (ms.assumption == a)]
                ref = g[(g.condition == "No poles") & (g.pole_pct_bw == 0)].moment_peak_nm_kg.mean()
                v = g[(g.condition == cond) & (g.pole_pct_bw == 10)].moment_peak_nm_kg.mean()
                pcs.append(100 * (v / ref - 1))
            xc = gi + (ci - 1) * 0.25
            ax.bar(xc, pcs[0], 0.22, color=C[cond], alpha=0.9)
            ax.plot([xc, xc], [np.nanmin(pcs), np.nanmax(pcs)], color="black", lw=1.5)
    ax.axhline(0, color="black", lw=1)
    ax.set_xticks(range(3), ["Stairs", "Ramp", "Level"])
    ax.tick_params(axis="x", length=0)
    ax.set_ylabel("Modelled peak knee moment\nvs no poles (%)")
    ax.set_title("Knee load (model): lower on stairs; no clear change on ramp or level")
    fig.subplots_adjust(bottom=0.2)
    _legend(fig, POLES)
    ax.text(0.99, 0.03, "bars: nominal model, 10 % BW per planted pole\nlines: range over all 10 model assumptions (Fig 10)",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=FS - 3)
    return style.save(fig, OUT / "P5_knee_model.png")


def make_all():
    _setup()
    out = [p1_support(), p2_strategy(), p3_quadriceps(), p4_arms(), p5_knee()]
    for p in out:
        print("  ", p.name)
    return out


if __name__ == "__main__":
    make_all()
