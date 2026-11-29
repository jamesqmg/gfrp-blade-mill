"""Figure slot 14: the classifying band, and the inversion that makes it work.

THIS IS THE MACHINE'S WHOLE OBJECTIVE IN ONE PICTURE. The design objective is
LIBERATION, NOT FINENESS: the valuable product is the high-aspect-ratio fibrous
fraction and the failure mode is powder. The air classifier is what separates
them, and it separates them on TERMINAL VELOCITY, not on size and not on weight.

(a) THE INVERSION, and it is genuinely counter-intuitive. E-glass is 2.1 times
    denser than the polyester matrix, so the naive expectation is that the glass
    settles faster and drops out while the resin blows over, which is the wrong
    way round and would make the machine useless. What actually happens is in
    the three bars:

        fibre, treated as its equivalent-volume SPHERE   0.2357 m/s
        powder grain                                     0.2042 m/s
        fibre, corrected for SHAPE                       0.0786 m/s

    Read the first two together and the classifier does not work: the denser
    glass settles FASTER than the resin, exactly as density alone predicts, and
    an air stream fast enough to carry the fibre would carry the powder with it.
    The third bar is what saves it. A 15 by 500 micron sliver has roughly three
    times the drag of the sphere holding the same volume, so correcting for
    shape drops its settling velocity below the powder's and INVERTS the order.
    The fibre now settles 2.6 times SLOWER than the grain it is 2.1 times denser
    than. Its shape drags harder than its weight falls, and that separation is
    the mechanism the whole air classifier rests on.

(b) THE BAND that the inversion opens, and where the design sits in it. Any air
    velocity between the two terminal velocities carries fibre over and lets
    powder fall. The chosen velocity is the GEOMETRIC mean rather than the
    arithmetic one, so the ratio margin is equal on both sides, 1.61x each way.
    An arithmetic mean would sit at 0.1414 m/s, 1.80x above the fibre and only
    1.44x below the powder, which quietly spends margin on the side that matters
    less.

WHAT THE SHAPE FACTOR IS, AND THAT IT IS DECLARED. chi = 3.0, the dynamic shape
factor for a slender particle. It is outside the lecture set and outside Khurmi,
and flat_belt.py declares it as such rather than burying it. It is also the
single most load-bearing number in this element: at chi = 1 the inversion
disappears and there is no band at all, which panel (a) shows by drawing the
uncorrected sphere.

STOKES, AND ITS LIMIT. Every velocity here is Stokes' law, valid for Re below
about 1. The Reynolds numbers come out at 0.29 for the fibre and 1.02 for the
powder, so the powder sits at the edge of validity and that is stated rather
than hidden. Beyond it the drag rises faster than Stokes predicts, which would
lower the powder's terminal velocity and NARROW the band, so the figure's band
is the optimistic bound.

Every constant is flat_belt.py's own, read from the same place it reads them.
The run gates itself against the 60 micron cut size that element publishes.

Width: designed for 6.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_classifier_band.py
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import numpy as np
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

# flat_belt.py lines 80 to 90, verbatim.
RHO_AIR, MU_AIR = 1.2, 1.8e-5
RHO_RESIN, RHO_GLASS = 1200, 2550
FIBRE_D, FIBRE_L = 15e-6, 500e-6     # smallest fragment worth KEEPING
POWDER_D_REF = 75e-6                 # largest grain worth REJECTING
CHI = 3.0                            # dynamic shape factor, DECLARED, slender
G = 9.81


def terminal_velocity(d, rho_p):
    v = G * d * d * (rho_p - RHO_AIR) / (18 * MU_AIR)
    return v, RHO_AIR * v * d / MU_AIR


vol_f = math.pi / 4 * FIBRE_D ** 2 * FIBRE_L
D_VE = (6 * vol_f / math.pi) ** (1 / 3)
V_SPH, RE_SPH = terminal_velocity(D_VE, RHO_GLASS)
V_FIBRE = V_SPH / CHI
RE_FIBRE = RHO_AIR * V_FIBRE * D_VE / MU_AIR
V_POWDER, RE_POWDER = terminal_velocity(POWDER_D_REF, RHO_RESIN)
V_AIR = math.sqrt(V_FIBRE * V_POWDER)                 # geometric mean
V_AIR_ARITH = 0.5 * (V_FIBRE + V_POWDER)
D_CUT = math.sqrt(18 * MU_AIR * V_AIR / (G * (RHO_RESIN - RHO_AIR)))

# GATE. The cut size is what this element publishes, so if the figure's chain of
# arithmetic has drifted from the script's it says so instead of drawing.
CUT_PUBLISHED = 60e-6
if abs(D_CUT - CUT_PUBLISHED) / CUT_PUBLISHED > 0.02:
    raise SystemExit(f"  figure cut size {D_CUT * 1e6:.1f} micron disagrees with "
                     f"the published {CUT_PUBLISHED * 1e6:.0f} micron")

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig, (axa, axb) = plt.subplots(1, 2, figsize=(6.6, 3.7),
                               gridspec_kw={"width_ratios": [1.0, 1.15],
                                            "wspace": 0.34})

# ── (a) the inversion ──────────────────────────────────────────────────────
BARS = [
    (f"fibre as an equal-volume\nsphere, {D_VE * 1e6:.0f} $\\mu$m", V_SPH,
     ps.STEEL["300"]),
    (f"powder grain,\n{POWDER_D_REF * 1e6:.0f} $\\mu$m compact", V_POWDER,
     ps.WARM["mid"]),
    (f"fibre corrected for\nshape, $\\chi$ = {CHI:.0f}", V_FIBRE,
     ps.STEEL["700"]),
]
for i, (label, v, col) in enumerate(BARS):
    axa.barh(i, v, height=0.56, color=col, edgecolor=ps.INK, lw=0.5, zorder=3)
    axa.text(v + 0.006, i, f"{v:.4f}", va="center", ha="left", fontsize=6.3,
             color=ps.INK)
axa.set_yticks(range(len(BARS)))
axa.set_yticklabels([b[0] for b in BARS], fontsize=6.2)
axa.set_ylim(len(BARS) - 0.45, -0.6)
axa.set_xlim(0, V_SPH * 1.32)
axa.set_xlabel("Terminal velocity, m/s", fontsize=7.4)
axa.tick_params(labelsize=6.6)
axa.set_title("(a)  Shape, not density, sets the order", loc="left",
              fontsize=7.0, color=ps.SUB, pad=5)

# ── (b) the band ───────────────────────────────────────────────────────────
axb.axhspan(V_FIBRE, V_POWDER, color=ps.STEEL["200"], zorder=1)
for v, col, lw in ((V_FIBRE, ps.STEEL["700"], 1.4),
                   (V_POWDER, ps.WARM["mid"], 1.4)):
    axb.axhline(v, color=col, lw=lw, zorder=3)
axb.axhline(V_AIR, color=ps.INK, lw=1.2, ls=(0, (5, 3)), zorder=4)
axb.plot(0.5, V_AIR, "o", ms=6.0, mfc=ps.INK, mec="white", mew=0.8, zorder=6)

# The two margins, drawn as what they are: equal ratios above and below.
for target, sign in ((V_FIBRE, -1), (V_POWDER, +1)):
    axb.annotate("", xy=(0.5, target), xytext=(0.5, V_AIR),
                 arrowprops=dict(arrowstyle="-|>", lw=0.8, color=ps.SUB,
                                 shrinkA=4, shrinkB=2, mutation_scale=8),
                 zorder=5)
axb.text(0.545, math.sqrt(V_AIR * V_FIBRE), f"{V_AIR / V_FIBRE:.2f}x",
         fontsize=6.4, color=ps.INK, va="center", ha="left")
axb.text(0.545, math.sqrt(V_AIR * V_POWDER), f"{V_POWDER / V_AIR:.2f}x",
         fontsize=6.4, color=ps.INK, va="center", ha="left")

axb.set_xlim(0, 1)
axb.set_ylim(0, V_POWDER * 1.30)
axb.set_xticks([])
axb.set_ylabel("Air velocity, m/s", fontsize=7.4)
axb.tick_params(axis="y", labelsize=6.6)
axb.set_title("(b)  The band, and where the design sits", loc="left",
              fontsize=7.0, color=ps.SUB, pad=5)

handles = [
    plt.Line2D([], [], color=ps.STEEL["700"], lw=1.4),
    plt.Line2D([], [], color=ps.WARM["mid"], lw=1.4),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["200"], ec="none"),
    plt.Line2D([], [], color=ps.INK, lw=1.2, ls=(0, (5, 3))),
]
labels = [
    f"fibre carried over, {V_FIBRE:.4f} m/s",
    f"powder drops out, {V_POWDER:.4f} m/s",
    "any velocity here classifies",
    f"selected, geometric mean, {V_AIR:.4f} m/s",
]
fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.155),
           ncol=2, fontsize=6.2, frameon=True, framealpha=1.0,
           edgecolor=ps.RULE, borderpad=0.5, columnspacing=1.6,
           handlelength=1.9)
fig.subplots_adjust(top=0.93, bottom=0.255)

ps.save(fig, "fig_classifier_band", dpi=600)

print(f"  fibre {FIBRE_D * 1e6:.0f} x {FIBRE_L * 1e6:.0f} micron E-glass, "
      f"d_ve {D_VE * 1e6:.2f} micron")
print(f"    as a sphere      {V_SPH:.4f} m/s   Re {RE_SPH:.3f}")
print(f"    shape corrected  {V_FIBRE:.4f} m/s   Re {RE_FIBRE:.3f}")
print(f"  powder {POWDER_D_REF * 1e6:.0f} micron  {V_POWDER:.4f} m/s   "
      f"Re {RE_POWDER:.3f}")
print(f"  band {V_FIBRE:.4f} to {V_POWDER:.4f} m/s, selected {V_AIR:.4f} m/s")
print(f"  margins {V_AIR / V_FIBRE:.2f}x over the fibre, "
      f"{V_POWDER / V_AIR:.2f}x under the powder")
print(f"  cut size {D_CUT * 1e6:.1f} micron against the published "
      f"{CUT_PUBLISHED * 1e6:.0f} micron")
print()
print("  CAPTION MUST CARRY:")
print("    - HEADLINE: the fibre is 2.1x DENSER than the powder and still "
      f"settles {V_POWDER / V_FIBRE:.1f}x slower, because its shape drags "
      "harder than its weight falls")
print("    - without the shape correction the order REVERSES and there is no "
      f"band at all: the equal-volume sphere settles at {V_SPH:.4f} m/s, "
      f"FASTER than the powder's {V_POWDER:.4f}")
print(f"    - chi = {CHI:.0f} is a dynamic shape factor for a slender particle, "
      "DECLARED as outside the lecture set and Khurmi, and it is the most "
      "load-bearing number in the element")
print(f"    - the geometric mean gives equal RATIO margin, "
      f"{V_AIR / V_FIBRE:.2f}x each way; the arithmetic mean "
      f"({V_AIR_ARITH:.4f} m/s) would give {V_AIR_ARITH / V_FIBRE:.2f}x and "
      f"{V_POWDER / V_AIR_ARITH:.2f}x")
print(f"    - Stokes holds to Re about 1; the powder is at Re {RE_POWDER:.2f}, "
      "the edge of validity, and beyond it the band would NARROW, so this is "
      "the optimistic bound")
print(f"    - the {D_CUT * 1e6:.0f} micron cut size is an OUTPUT of this band, "
      "not a specification anyone chose")
