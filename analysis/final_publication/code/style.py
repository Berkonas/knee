"""Shared IEEE-style Matplotlib configuration for every figure and table image.

Times New Roman for all text (STIX for mathematics, which matches Times),
white background, 600 dpi PNG only. ``apply()`` fails loudly if Times New
Roman is not installed, so a silent fallback to DejaVu Sans cannot happen.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.legend

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

SINGLE = 3.5        # in, IEEE single column
DOUBLE = 7.16       # in, IEEE double column
DPI = 600
FONT = "Times New Roman"

COLORS = {"No poles": "#4D4D4D", "Standard poles": "#0072B2", "Tall poles": "#E69F00",
          "Short poles": "#009E73"}
MARKERS = {"No poles": "o", "Standard poles": "s", "Tall poles": "^", "Short poles": "v"}
LINESTYLES = {"No poles": "-", "Standard poles": "-", "Tall poles": "--", "Short poles": ":"}
TERRAIN_MARKERS = {"Flat": "o", "Stairs": "s", "Ramp": "D"}
EFFORT_COLORS = {"No force": "#BBBBBB", "Medium force": "#CC79A7", "High force": "#882255"}
GREY = "#7F7F7F"
LIGHT = "#D9D9D9"


def apply() -> None:
    names = {f.name for f in font_manager.fontManager.ttflist}
    if FONT not in names:
        raise RuntimeError(f"{FONT} is not installed; install it before making figures "
                           "(macOS and Windows ship it; on Linux install the Microsoft core fonts).")
    plt.rcParams.update({
        "font.family": "serif", "font.serif": [FONT], "mathtext.fontset": "stix",
        "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9.5, "xtick.labelsize": 8,
        "ytick.labelsize": 8, "legend.fontsize": 8, "legend.title_fontsize": 8,
        "axes.titleweight": "normal", "axes.labelweight": "normal",
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "axes.edgecolor": "black", "axes.labelcolor": "black", "xtick.color": "black",
        "ytick.color": "black", "text.color": "black",
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.minor.width": 0.4, "ytick.minor.width": 0.4, "xtick.major.size": 3,
        "ytick.major.size": 3, "xtick.minor.size": 1.8, "ytick.minor.size": 1.8,
        "xtick.direction": "out", "ytick.direction": "out",
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
        "lines.linewidth": 1.0, "lines.markersize": 3.5, "errorbar.capsize": 0,
        "legend.frameon": False, "legend.handlelength": 1.6, "legend.borderaxespad": 0.3,
        "legend.handletextpad": 0.4, "legend.columnspacing": 1.0,
        "axes.titlepad": 4, "axes.labelpad": 2.5,
        "savefig.dpi": DPI, "figure.dpi": 150, "pdf.fonttype": 42,
        "axes.unicode_minus": True,
    })


def label_panels(axes, letters="ABCDEFGHIJKLMNOP", dx=-0.13, dy=1.02):
    for ax, l in zip(axes, letters):
        ax.text(dx, dy, l, transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom", ha="left")


def check_fonts(fig) -> None:
    """Fail if any visible text would be rendered in a font other than Times New Roman (or STIX maths)."""
    bad = set()
    for t in fig.findobj(matplotlib.text.Text):
        if not t.get_text().strip() or not t.get_visible():
            continue
        f = font_manager.findfont(t.get_fontproperties(), fallback_to_default=False)
        name = font_manager.FontProperties(fname=f).get_name()
        if name != FONT and not name.upper().startswith("STIX"):
            bad.add(name)
    if bad:
        raise RuntimeError(f"non-Times fonts in figure: {sorted(bad)}")


def text_overlaps(fig) -> list[tuple[str, str]]:
    """Pairs of visible texts (and legends) whose drawn boxes intersect. Used as a layout check."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    items = []
    tick_labels, drawn = set(), set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            for tk in axis.get_major_ticks() + axis.get_minor_ticks():
                tick_labels |= {id(tk.label1), id(tk.label2)}
            for tk in axis._update_ticks():
                drawn |= {id(tk.label1), id(tk.label2)}
    for t in fig.findobj(matplotlib.text.Text):
        if id(t) in tick_labels and (id(t) not in drawn or (t.axes is not None and not t.axes.axison)):
            continue
        if not t.get_visible() or not t.get_text().strip() or t.axes is None and t.figure is None:
            continue
        if any(isinstance(a, matplotlib.legend.Legend) for a in _parents(t)):
            continue
        try:
            items.append((t.get_text().replace("\n", " ")[:30], t.get_window_extent(r).shrunk(0.94, 0.85)))
        except Exception:
            continue
    for lg in fig.findobj(matplotlib.legend.Legend):
        items.append(("<legend>", lg.get_window_extent(r)))
    out = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][1], items[j][1]
            if a.width and b.width and a.overlaps(b):
                out.append((items[i][0], items[j][0]))
    return out


def _parents(artist):
    seen = []
    a = getattr(artist, "_parent_legend", None)
    if a is not None:
        seen.append(a)
    for lg in artist.figure.findobj(matplotlib.legend.Legend) if artist.figure else []:
        if artist in lg.get_texts() or artist is lg.get_title():
            seen.append(lg)
    return seen


def save(fig, path: Path) -> Path:
    check_fonts(fig)
    ov = text_overlaps(fig)
    if ov:
        print(f"  layout warning {Path(path).name}: {ov[:6]}")
    path = Path(path).with_suffix(".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, format="png", facecolor="white", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    return path


def used_fonts(fig) -> set:
    """File names of the fonts actually resolved for every visible text artist."""
    return {Path(font_manager.findfont(t.get_fontproperties(), fallback_to_default=False)).name
            for t in fig.findobj(matplotlib.text.Text) if t.get_text().strip()}
