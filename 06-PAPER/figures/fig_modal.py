"""Figure slot 26: study M1, the rotor's first bending mode against bearing stiffness.

THE POINT OF THE FIGURE IS THE FLATNESS OF THE VERDICT, NOT THE VALUE.

Every other modal result in this project is a number. This one cannot honestly
be a number, because it depends on a bearing radial stiffness that the project
has no citation for: `OPEN-QUESTIONS` 15 is the missing catalogue boundary data
and 64 is the standards gap behind it. A study that picked a stiffness and
reported "the first mode is 122 Hz" would look more precise and be worth less,
because the reader could not tell whether the answer or the guess was doing the
work.

So M1 sweeps it instead, across the entire plausible range for a 45 mm bore deep
groove ball bearing in a housing, 1e7 N/m for a soft mount to 1e10 for
effectively rigid, three decades. What the figure shows is that the curve never
enters the shaded region: the first bending mode clears 1.3 times the running
line at EVERY stiffness in the sweep, so the verdict survives the uncited input.
The worst case is the soft end, and it is the soft end that is quoted in the
paper and recorded as the check, at 1.11x.

WHY TWO CURVES AND NOT THREE. The solver returns the first bending mode as a
DEGENERATE PAIR, identical to twelve figures at every stiffness, because the
rotor is axisymmetric and bends the same way in any plane through its axis. They
are drawn as one curve and named as a pair, rather than as two lines that would
lie exactly on top of each other and invite the reader to look for a difference
that is not there.

DUNKERLEY IS ON THE FIGURE BECAUSE IT DISAGREES. `shaft_sizing.py` estimates the
same mode by Dunkerley at 135.3 Hz and describes it as a lower bound. At the
rigid end of this sweep the model returns 127.7 Hz, BELOW it, so on rigid
supports that description is wrong. The reason is in the model rather than in
the arithmetic: Dunkerley assumes rigid supports and a uniform shaft, and this
model carries the overhung sheave and the real rotor inertia distribution, both
of which lower the mode. Drawing the hand estimate as a line the curve fails to
reach is the honest way to report that, and it is the second verification route
`00-COURSE/prior-art-review.md` says no previous submission attempted.

Data: 05-CAD/exports/studies/M1_rotor_modal.json, written by modal_M1.py.
Width: designed for 6.5 in placement, per the register.

Run:  .venv/bin/python 06-PAPER/figures/fig_modal.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
M1 = json.loads(
    (ROOT / "05-CAD" / "exports" / "studies" / "M1_rotor_modal.json").read_text())

K = [row["k_N_per_m"] for row in M1["sweep"]]
F1 = [row["f1_Hz"] for row in M1["sweep"]]
F2 = [row["f2_Hz"] for row in M1["sweep"]]
F3 = [row["f3_Hz"] for row in M1["sweep"]]
F_OP, RULE = M1["f_op_Hz"], M1["rule"]
GUARD = RULE * F_OP
DUNKERLEY = M1["dunkerley_Hz"]

# The degeneracy is asserted, not assumed. If a future rotor stops being
# axisymmetric these two separate, and the figure must then draw both.
DEGENERATE = all(abs(a - b) < 1e-9 for a, b in zip(F1, F2))

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig, ax = plt.subplots(figsize=(6.5, 3.7))

# The region the mode must never enter. Everything below 1.3x the running line.
ax.axhspan(0, GUARD, color=ps.WARM["pale"], alpha=0.45, lw=0, zorder=0)
# The span starts at 0 and the axis clips it, so the band always reaches
# the bottom of the panel however the limits are set.
ax.axhline(GUARD, color=ps.WARM["soft"], lw=0.8, ls=(0, (4, 3)), zorder=1)
ax.axhline(F_OP, color=ps.ACCENT, lw=1.1, zorder=2)
ax.axhline(DUNKERLEY, color=ps.SUB, lw=0.8, ls=(0, (1, 2)), zorder=2)

ax.plot(K, F3, "-s", color=ps.STEEL["400"], ms=3.6, lw=1.0, mec=ps.INK,
        mew=0.4, zorder=3)
ax.plot(K, F1, "-o", color=ps.STEEL["700"], ms=4.4, lw=1.5, mec=ps.INK,
        mew=0.5, zorder=4)

# The two ends of the sweep are the only data values worth reading off, so they
# are the only ones written in the plot area, and each gets a leader rather than
# sitting on the curve.
ps.callout(ax, (K[0], F1[0]), (K[0] * 2.3, F1[0] + 8.5),
           f"{F1[0]:.1f} Hz   {F1[0] / F_OP:.2f}x running", fontsize=6.4)
ps.callout(ax, (K[-1], F1[-1]), (K[-1] * 0.30, F1[-1] + 11.0),
           f"{F1[-1]:.1f} Hz   {F1[-1] / F_OP:.2f}x running", ha="right",
           fontsize=6.4)

ax.set_xscale("log")
ax.set_xlim(K[0] * 0.55, K[-1] * 1.8)
ax.set_ylim(F_OP * 0.86, max(DUNKERLEY, max(F3)) * 1.10)
ax.set_xlabel("Bearing radial stiffness, N/m", fontsize=7.6)
ax.set_ylabel("Natural frequency, Hz", fontsize=7.6)
ax.tick_params(labelsize=6.8)

handles = [
    plt.Line2D([], [], color=ps.STEEL["700"], lw=1.5, marker="o", ms=4.4,
               mec=ps.INK, mew=0.5),
    plt.Line2D([], [], color=ps.STEEL["400"], lw=1.0, marker="s", ms=3.6,
               mec=ps.INK, mew=0.4),
    plt.Line2D([], [], color=ps.ACCENT, lw=1.1),
    plt.Line2D([], [], color=ps.WARM["soft"], lw=0.8, ls=(0, (4, 3))),
    plt.Line2D([], [], color=ps.SUB, lw=0.8, ls=(0, (1, 2))),
    plt.Rectangle((0, 0), 1, 1, fc=ps.WARM["pale"], ec="none", alpha=0.45),
]
labels = [
    "first bending" + (", degenerate pair" if DEGENERATE else ""),
    "third mode",
    f"1x running line, {F_OP:.1f} Hz",
    f"{RULE:.1f}x the running line, {GUARD:.1f} Hz",
    f"Dunkerley by hand, {DUNKERLEY:.1f} Hz",
    "the mode must not enter here",
]
ax.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.16),
          ncol=3, fontsize=6.2, frameon=True, framealpha=1.0,
          edgecolor=ps.RULE, borderpad=0.6, labelspacing=0.5,
          columnspacing=1.6, handlelength=2.2)

fig.subplots_adjust(top=0.985, bottom=0.26)
ps.save(fig, "fig_modal", dpi=600)

print(f"  swept {K[0]:.0e} to {K[-1]:.0e} N/m, {len(K)} stiffnesses")
print(f"  first bending {min(F1):.1f} to {max(F1):.1f} Hz")
print(f"  worst case {min(F1):.1f} Hz = {min(F1) / F_OP:.2f}x the running line "
      f"= {min(F1) / GUARD:.2f}x on the {RULE:.1f}x rule")
print(f"  degenerate first pair: {DEGENERATE}")
_gap = max(abs(a - b) / a for a, b in zip(F1, F3))
print(f"  third mode is within {_gap:.1%} of the first pair at every stiffness")
print(f"  Dunkerley {DUNKERLEY:.1f} Hz, model at the rigid end {F1[-1]:.1f} Hz, "
      f"{(F1[-1] - DUNKERLEY) / DUNKERLEY:+.1%}")
print()
print("  CAPTION MUST CARRY:")
print("    - HEADLINE: the mode clears the rule at every stiffness, so the "
      "verdict does not rest on the uncited one")
print(f"    - the sweep is bearing stiffness {K[0]:.0e} to {K[-1]:.0e} N/m, "
      "three decades, because that input has no citation")
print(f"    - the first bending mode is a degenerate pair, the rotor being "
      "axisymmetric, so one curve carries two modes")
print(f"    - worst case is the SOFT end, {min(F1):.1f} Hz: "
      f"{min(F1) / F_OP:.2f}x the RUNNING line, {min(F1) / GUARD:.2f}x on the "
      f"{RULE:.1f}x RULE. The check in modal_M1.py records the second")
print(f"    - the verdict is the FLATNESS: no stiffness in the range puts the "
      "mode below the rule")
print(f"    - the third mode tracks the first pair within {_gap:.1%}, so the "
      "rotor has effectively ONE bending frequency across this range, not three")
print(f"    - Dunkerley ({DUNKERLEY:.1f} Hz) is NOT reached at the rigid end "
      f"({F1[-1]:.1f} Hz), so its description as a lower bound is wrong on "
      "rigid supports; the overhung sheave and the real inertia lower the mode")
if min(F1) < GUARD:
    raise SystemExit("  the sweep enters the guard band, the figure's claim is false")
