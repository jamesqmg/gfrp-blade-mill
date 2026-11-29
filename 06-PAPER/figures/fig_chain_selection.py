"""Appendix figure: the roller chain trial selection, Fig. 15-6 redrawn with both readings.

WHAT IT SHOWS. Black and Adams Fig. 15-6 (p.306, courtesy Link-Belt, lecture 5
slide 27), single-strand scale, with this design's operating point and the
groupmate chain return's operating point on the same axes. The two readings used
different design horsepower, so they land on different curves; the figure lets a
reader see both selections off one chart instead of taking either on trust.

HOW THE CURVES WERE DIGITISED. The chart is an image with no text layer,
archived at 00-COURSE/rendered-tables/chain/fig15-6-trial-selection-p306.png
(886 x 1272 px). Axes were calibrated off the grid lines found by scanning pixel
columns and rows for dark runs:
    rev/min  10 at x = 221 px, 205 px per decade (checked at 20, 30, 40, 60, 400, 600, 2000)
    hp       0.1 at y = 793 px, 201 px per decade (checked at 0.2, 0.3, 0.4, 0.6, 0.8, 1.0)
Each rising line is straight on the log-log chart, so it is fixed by two
pixels: its peak, read off a 3x crop, and its crossing of a pixel column clear
of the labels, read from the dark-run scan. Falling segments are the vertices
read off the same crop. All four rising slopes come out at 0.87 px/px, which is
the check that the lines were not confused with each other. RC 60 to RC 100 are
not drawn: neither operating point is near them.

THE GATE. The digitised curves must read back the three values chain.md
transcribed by eye at 1,760 rev/min within 3 percent, and must select RC 25 for
this design and RC 50 for the return. The script exits non-zero otherwise.

Run:  .venv/bin/python 06-PAPER/figures/fig_chain_selection.py
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

X0_PX, X_DECADE_PX = 221.0, 205.0
Y0_PX, Y_DECADE_PX = 793.0, 201.0


def rpm(px: float) -> float:
    return 10 ** (1 + (px - X0_PX) / X_DECADE_PX)


def hp(py: float) -> float:
    return 10 ** (-1 + (Y0_PX - py) / Y_DECADE_PX)


# name: (lower rising point, peak, falling vertices), all in image pixels
PIXELS = {
    "RC 25": ((400.0, 752.0), (771.0, 429.3), [(792.3, 458.3), (836.0, 591.7)]),
    "RC 35": ((300.0, 775.0), (730.0, 400.0), [(756.7, 438.3)]),
    "RC 40": ((300.0, 701.0), (684.3, 367.3), [(716.7, 411.7)]),
    "RC 50": ((300.0, 641.0), (671.0, 318.3), [(730.0, 400.0)]),
}
# chain.md section 3, read by eye at 1,760 rev/min
CHAIN_MD = {"RC 25": 2.61, "RC 35": 5.46, "RC 40": 12.64}


def curve(name: str) -> tuple[np.ndarray, np.ndarray]:
    """The curve in (rev/min, hp), rising line extended back to the chart edge."""
    (x1, y1), (xp, yp), fall = PIXELS[name]
    slope = (yp - y1) / (xp - x1)
    x_start = max(X0_PX, xp - (Y0_PX - yp) / -slope)      # 10 rev/min or 0.1 hp, whichever first
    y_start = yp + slope * (x_start - xp)
    px = [x_start, xp] + [v[0] for v in fall]
    py = [y_start, yp] + [v[1] for v in fall]
    return np.array([rpm(p) for p in px]), np.array([hp(p) for p in py])


def capacity(name: str, n: float) -> float:
    """Single-strand hp limit at n rev/min, log-log interpolation along the polyline."""
    r, h = curve(name)
    if not r[0] <= n <= r[-1]:
        return 0.0
    return float(10 ** np.interp(np.log10(n), np.log10(r), np.log10(h)))


def slope_of(name: str) -> float:
    (x1, y1), (xp, yp), _ = PIXELS[name]
    return (y1 - yp) / (xp - x1)


params = json.loads((ROOT / "02-SPEC/params.json").read_text())
chain = params["drives"]["roller_chain"]
OURS = {"label": "This design", "hp": chain["design_hp"], "rpm": chain["input_rpm"],
        "expect": chain["chain_number"].replace("No.", "RC")}
# INBOX/chain-return-template.docx, Velasco: "Design Hp = 10 hp x 1.4 = 14 hp", motor 1760 rpm,
# "Using the Fig 15.6, Single Strand, RC50". Read as returned, not corrected here.
RETURN = {"label": "Chain return (Velasco)", "hp": 14.0, "rpm": 1760.0, "expect": "RC 50"}


def selects(point: dict) -> str:
    for name in PIXELS:                       # listed smallest pitch first
        if capacity(name, point["rpm"]) >= point["hp"]:
            return name
    return "none drawn"


checks = []
print("  digitised rising slopes, px/px:", ", ".join(f"{n} {slope_of(n):.3f}" for n in PIXELS))
checks.append(("rising lines parallel within 0.02 px/px",
               max(map(slope_of, PIXELS)) - min(map(slope_of, PIXELS)) <= 0.02))
for name, read in CHAIN_MD.items():
    got = capacity(name, 1760.0)
    print(f"  {name} at 1,760 rev/min: digitised {got:.2f} hp, chain.md {read:.2f} hp, {got / read:.3f}x")
    checks.append((f"{name} reads back chain.md within 3 percent", abs(got / read - 1) <= 0.03))
for point in (OURS, RETURN):
    got = selects(point)
    print(f"  {point['label']}: {point['hp']} hp at {point['rpm']:.0f} rev/min selects {got}")
    checks.append((f"{point['label']} selects {point['expect']}", got == point["expect"]))

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig, ax = plt.subplots(figsize=(7.0, 5.2))
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(10, 10_000)
ax.set_ylim(0.1, 100)
colours = {"RC 25": ps.STEEL["800"], "RC 35": ps.STEEL["700"], "RC 40": ps.STEEL["600"],
           "RC 50": ps.STEEL["500"]}
for name in PIXELS:
    r, h = curve(name)
    ax.plot(r, h, color=colours[name], lw=1.3)
    at = 150.0                                 # label on the rising line, clear of both points
    ax.annotate(name, (at, capacity(name, at)), xytext=(-2, 6), textcoords="offset points",
                ha="right", fontsize=9, color=colours[name])
ax.axvline(1760, color=ps.RULE, lw=0.7, ls=(0, (4, 3)), zorder=0)
for point, marker, colour, off, ha in ((OURS, "o", ps.ACCENT, (10, -4), "left"),
                                       (RETURN, "s", ps.INK, (-12, 14), "right")):
    ax.plot(point["rpm"], point["hp"], marker=marker, ms=7, color=colour, mfc=colour, zorder=5)
    ax.annotate(f"{point['label']}\n{point['hp']:g} hp, {selects(point)}", (point["rpm"], point["hp"]),
                xytext=off, textcoords="offset points", fontsize=9, color=colour, va="top", ha=ha)
ax.set_xlabel("Rev/min of small sprocket")
ax.set_ylabel("Equivalent horsepower, single strand")
ps.note(ax, "Digitised from Black and Adams Fig. 15-6; RC 60 to RC 100 not drawn")
fig.tight_layout()
ps.save(fig, "fig_chain_selection")

for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
