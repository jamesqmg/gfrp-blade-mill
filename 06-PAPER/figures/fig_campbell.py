"""Interference (Campbell) diagram: frame modes against rotor excitation.

WHY THIS FIGURE. Section R proves one number, that the first frame mode clears
1.3 times the running line. That is the right acceptance rule and it answers
only the STEADY state. A hammer mill does not start at 3,520 rev/min; it runs up
to it, and on the way every excitation order sweeps the whole speed range. This
figure is where that becomes visible: excitation orders are straight lines
through the origin, frame modes are horizontal, and every CROSSING is a speed at
which something lines up.

WHY THE MODES ARE HORIZONTAL. A true Campbell diagram for a rotor bends its
natural frequencies with speed, through gyroscopic stiffening. These are FRAME
modes, and the frame does not rotate, so its frequencies do not depend on rotor
speed. Drawing them horizontal is the honest thing rather than a simplification:
this is an interference diagram in the Campbell form, and the crossings mean what
crossings mean.

WHAT IT IS NOT. It says nothing about how much energy an order carries, so a
crossing is a question, not a verdict. The 1x order is the one the machine is
designed against, because a rotating unbalance is a real and quantified force
(ISO 21940-11 G 6.3, in S4). Higher orders are drawn because they are where a
run-up crossing would be found, and a crossing swept THROUGH on the way to speed
is not the same hazard as one sat on continuously.

WHAT THE ROTOR BAND ADDED, 2026-09-18. Until this revision the figure drew
FRAME modes only, and its headline claim was about those. M1 sweeps the rotor's
own first bending mode across the whole plausible bearing stiffness, 1e7 to 1e10
N/m, and gets 84.5 to 127.7 Hz: a BAND, not a line, because the bearing
stiffness is the one input this project cannot yet cite. Drawing that band put
something on the figure that the frame modes alone had hidden. The 2x order at
running speed is 117.3 Hz, and that falls INSIDE the band. It is not a run-up
crossing swept through on the way to speed, it is a coincidence the machine
would sit on continuously if the bearings turn out stiff.

This is drawn and labelled rather than left off, and it is raised as
OPEN-QUESTIONS 76. Three things bound how much it means, and none of them is a
reason to hide it: M1's own acceptance check is against 1x and it passes at
1.11x; a 2x order needs a source, misalignment being the usual one, and nothing
here quantifies that force the way ISO 21940-11 quantifies the 1x unbalance; and
the coincidence only exists at the stiff end of a band whose soft end clears 2x
by 39 percent. A crossing is a question, not a verdict, and so is this.

Data: 05-CAD/exports/studies/S4_frame.json, written by S4_frame.py.
      05-CAD/exports/studies/M1_rotor_modal.json, written by modal_M1.py.
Width: designed for 6.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_campbell.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import numpy as np
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
STUDIES = ROOT / "05-CAD" / "exports" / "studies"
S4 = json.loads((STUDIES / "S4_frame.json").read_text())
M1 = json.loads((STUDIES / "M1_rotor_modal.json").read_text())
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


N_RUN = float(spec("rotor.speed_rpm"))
MODES = [float(m) for m in S4["modes_Hz"]]
F_1X = float(S4["f_1x_Hz"])
GUARD = 1.3
N_MAX = N_RUN * 1.35
ORDERS = [(1, "1x", "-"), (2, "2x", "--"), (3, "3x", ":")]
ROTOR_LO, ROTOR_HI = M1["f1_min_Hz"], M1["f1_max_Hz"]

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig, ax = plt.subplots(figsize=(6.5, 4.5))

n = np.linspace(0, N_MAX, 200)

# HOUSE RULE, James 2026-09-17: nothing that names a line sits ON the line.
# Every key is compiled into one legend off to the side, and the plot area
# carries only data points and the two datum values.
ax.axhspan(0, GUARD * F_1X, color=ps.STEEL["200"], alpha=0.55, lw=0)

# The ROTOR's own first bending mode, as a band across the bearing stiffness
# sweep. Drawn behind the frame modes and the orders because it is a region of
# uncertainty, not a result: its width IS the uncited bearing stiffness.
ax.axhspan(ROTOR_LO, ROTOR_HI, facecolor=ps.WARM["pale"], alpha=0.28, lw=0,
           zorder=0)
for edge in (ROTOR_LO, ROTOR_HI):
    ax.axhline(edge, color=ps.WARM["soft"], lw=0.7, ls=(0, (2, 2)), zorder=1)

# Frame modes, horizontal because the frame does not rotate.
for i, f in enumerate(MODES):
    ax.axhline(f, color=ps.STEEL["700"] if i == 0 else ps.STEEL["400"],
               lw=1.3 if i == 0 else 0.8)

# Excitation orders, straight lines through the origin.
for k, label, style in ORDERS:
    ax.plot(n, k * n / 60.0, style, color=ps.ACCENT if k == 1 else ps.SUB,
            lw=1.3 if k == 1 else 0.8)

# The operating speed, and every crossing that happens at or below it.
ax.axvline(N_RUN, color=ps.INK, lw=1.0, ls=(0, (5, 3)))
ax.text(N_RUN, max(MODES[-1], ROTOR_HI) * 1.14, f" {N_RUN:.0f} rev/min",
        fontsize=6.2, color=ps.INK, va="top", ha="left")
ax.plot([N_RUN], [F_1X], "o", ms=5.0, mfc=ps.ACCENT, mec=ps.INK, mew=0.6, zorder=5)
ps.callout(ax, (N_RUN, F_1X), (N_RUN * 0.82, F_1X * 0.51), f"{F_1X:.1f} Hz",
           ha="right", fontsize=6.4)

crossings = []
for k, label, _ in ORDERS:
    for i, f in enumerate(MODES):
        n_cross = f * 60.0 / k
        if n_cross <= N_RUN:
            crossings.append((n_cross, f, k, i + 1))
            ax.plot([n_cross], [f], "o", ms=3.4, mfc="white", mec=ps.ACCENT,
                    mew=0.9, zorder=6)
crossings.sort()

# The 2x order at running speed, marked because it lands inside the rotor band.
# OPEN-QUESTIONS 76. It is a hollow marker like the run-up crossings, because it
# is the same kind of object: a coincidence to be asked about, not a failure.
F_2X_RUN = 2 * F_1X
if ROTOR_LO <= F_2X_RUN <= ROTOR_HI:
    ax.plot([N_RUN], [F_2X_RUN], "D", ms=4.6, mfc="white", mec=ps.WARM["dark"],
            mew=1.0, zorder=7)
    ps.callout(ax, (N_RUN, F_2X_RUN), (N_RUN * 0.68, ROTOR_HI * 1.065),
               f"{F_2X_RUN:.1f} Hz", ha="right", fontsize=6.4)

ax.set_xlim(0, N_MAX)
ax.set_ylim(0, max(MODES[-1], ROTOR_HI) * 1.16)
ax.set_xlabel("Rotor speed, rev/min", fontsize=7.4)
ax.set_ylabel("Frequency, Hz", fontsize=7.4)
ax.tick_params(labelsize=6.6)

# One compiled key, in the empty lower-right quadrant under the 1x order.
handles = [
    plt.Line2D([], [], color=ps.ACCENT, lw=1.3, ls="-"),
    plt.Line2D([], [], color=ps.SUB, lw=0.8, ls="--"),
    plt.Line2D([], [], color=ps.SUB, lw=0.8, ls=":"),
    plt.Line2D([], [], color=ps.STEEL["700"], lw=1.3),
    plt.Line2D([], [], color=ps.STEEL["400"], lw=0.8),
    plt.Line2D([], [], color="white", mfc="white", mec=ps.ACCENT, mew=0.9,
               marker="o", ms=3.4, ls="none"),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["200"], ec="none", alpha=0.55),
    plt.Rectangle((0, 0), 1, 1, fc=ps.WARM["pale"], ec=ps.WARM["soft"], lw=0.7,
                  alpha=0.9),
    plt.Line2D([], [], color="white", mfc="white", mec=ps.WARM["dark"], mew=1.0,
               marker="D", ms=4.6, ls="none"),
]
labels = [
    "1x, rotating unbalance",
    "2x", "3x",
    f"mode 1, {MODES[0]:.1f} Hz",
    "modes 2 to 6",
    "run-up crossing",
    f"below {GUARD:.1f}x the running line",
    f"rotor bending, M1 band {ROTOR_LO:.0f} to {ROTOR_HI:.0f} Hz",
    "2x inside that band at speed",
]
ax.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.135),
          ncol=3, fontsize=6.0, frameon=True, framealpha=1.0,
          edgecolor=ps.RULE, borderpad=0.6, labelspacing=0.5,
          columnspacing=1.6, handlelength=2.2)

fig.subplots_adjust(top=0.985, bottom=0.25)

ps.save(fig, "fig_campbell", dpi=600)
print(f"  modes {', '.join(f'{m:.1f}' for m in MODES)} Hz")
print(f"  {len(crossings)} run-up crossing(s) at or below {N_RUN:.0f} rev/min")
for n_c, f, k, i in crossings:
    print(f"    {k}x meets mode {i} ({f:.1f} Hz) at {n_c:.0f} rev/min")
print(f"  rotor first bending, M1 band {ROTOR_LO:.1f} to {ROTOR_HI:.1f} Hz")
print(f"  2x at running speed = {F_2X_RUN:.1f} Hz, "
      f"{'INSIDE' if ROTOR_LO <= F_2X_RUN <= ROTOR_HI else 'clear of'} that band")
print()
print("  CAPTION MUST CARRY:")
print("    - HEADLINE: no order meets a FRAME mode at running speed, but 2x "
      "lands inside the ROTOR band")
print(f"    - frame modes {MODES[0]:.1f} to {MODES[-1]:.1f} Hz, all horizontal "
      "because the frame does not rotate")
print(f"    - 1x at running speed is {F_1X:.1f} Hz, clear of mode 1 by "
      f"{MODES[0] / F_1X:.2f}x against the {GUARD:.1f}x rule")
print(f"    - {len(crossings)} run-up crossings, all swept THROUGH, none sat on")
print(f"    - the rotor band is M1 swept over bearing stiffness 1e7 to 1e10 N/m; "
      "its width is the one input the project cannot cite")
print(f"    - 2x at speed, {F_2X_RUN:.1f} Hz, sits inside that band at the stiff "
      f"end; OPEN-QUESTIONS 76. The soft end, {ROTOR_LO:.1f} Hz, clears it by "
      f"{F_2X_RUN / ROTOR_LO - 1:.0%}")
