"""House look for Section T, the materials, uncertainty and risk layer.

REVISION 2, 2026-09-28 (James): the first version was a dark "trading desk"
panel with neon series and a headline in the image. It strayed too far from the
paper. This version is the paper's own style, _assets/plotstyle.py applied as
is (STIX serif, boxed frame, inward ticks, white ground, hairline rules), with
ONE change that signals the layer: its colourway.

  Sections A to S draw in STEEL (a cool blue ramp) with a RUST accent.
  Section T draws in VERDIGRIS (a muted blue-green ramp, same lightness steps,
  so it sits in the same tonal register) with an OCHRE accent. Limit lines and
  allowables keep the paper's rust, because an allowable means the same thing
  in both halves of the paper.

Rules carried from the paper (the rule book, 2026-09-17): no headline or caption in
the image, the caption lives in the document; keys go in one legend off the
data; every figure is drawn at the width it is placed at, 6.5 in, so its text
prints at its true size. Surfaces and heatmaps are their OWN figures, full
width, never a small panel beside line plots (James, 2026-09-28).

Every figure is written by a script in this folder and saves its numbers to
04-MATERIALS/mse/out/<stem>.json so the paper can be drift-checked.
"""
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "_assets"))
import plotstyle as ps  # noqa: E402

FIG = PROJECT / "06-PAPER" / "figures" / "mse"
OUT = HERE / "out"
FIG.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

WIDTH = 6.5                      # inches, the placed width in the paper
INK, SUB, RULE, GRID = ps.INK, ps.SUB, ps.RULE, ps.GRID
V = {"900": "#12302D", "800": "#1C4B46", "700": "#2B6B63", "600": "#4A8A80",
     "500": "#79AA9F", "400": "#A7C8C0", "300": "#CDE1DB", "200": "#E6EFEC"}
OCHRE = "#A8741F"                # the layer's one accent
OCHRE_PALE = "#E9D6B4"
PLUM = "#6E5A7E"                 # a third series, muted, used sparingly
LIMIT = ps.WARM["mid"]           # allowables and limits, as in sections A to S
SERIES = [V["800"], OCHRE, V["500"], PLUM, V["600"]]
CMAP = LinearSegmentedColormap.from_list(
    "verdigris", ["#FFFFFF", V["200"], V["400"], V["600"], V["800"], V["900"]])
CMAP_R = CMAP.reversed()


def use(grid=False):
    ps.apply(box=True, grid=grid)
    plt.rcParams["axes.prop_cycle"] = plt.cycler(color=SERIES)


def figure(h, **kw):
    return plt.subplots(figsize=(WIDTH, h), **kw)


def note(ax, text, loc=(0.97, 0.95), ha="right"):
    """A boxed value, as the paper's figures box a key number: white, ruled, ink."""
    ax.text(*loc, text, transform=ax.transAxes, ha=ha, va="top", fontsize=9.5, color=INK,
            bbox=dict(boxstyle="square,pad=0.35", facecolor="white", edgecolor=RULE, linewidth=0.6))


def pane(ax3d):
    """3D axes in the paper's register: white panes, ruled edges, light grid."""
    for a in (ax3d.xaxis, ax3d.yaxis, ax3d.zaxis):
        a.set_pane_color((1, 1, 1, 1))
        a.pane.set_edgecolor(RULE)
        a._axinfo["grid"]["color"] = GRID
        a._axinfo["grid"]["linewidth"] = 0.5


def save(fig, stem, **numbers):
    fig.savefig(FIG / f"{stem}.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    if numbers:
        clean = {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v)
                 for k, v in numbers.items()}
        (OUT / f"{stem}.json").write_text(json.dumps(clean, indent=1))
    print(f"  -> {FIG / stem}.png")


def spec(key):
    d = json.loads((PROJECT / "02-SPEC" / "params.json").read_text())
    for k in key.split("."):
        d = d[k]
    return d["value"] if isinstance(d, dict) and "value" in d else d


def legend_below(ax, ncol=2, dy=-0.2, **kw):
    """The house key: one legend, off the data, under the panel."""
    return ax.legend(loc="upper center", bbox_to_anchor=(0.5, dy), ncol=ncol, fontsize=8.5,
                     frameon=False, handlelength=1.8, columnspacing=1.2, **kw)
