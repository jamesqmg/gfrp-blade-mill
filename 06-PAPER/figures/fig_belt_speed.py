"""Figure slot 9: belt speed, and why there is a best one rather than a fastest one.

THE NON-OBVIOUS PART OF A BELT DRIVE. Power transmitted is (F1 - F2) v, so the
instinct is that faster is better. It is not, and the reason is centrifugal
tension. The belt has mass, so running it round a sheave costs tension F_C = m
v^2 that does no work and eats directly into the tight side, F1 = F_T1 - F_C.
Multiply out:

    P(v) = (F_T1 - m v^2) (1 - 1/e^{mu theta / sin beta}) v

which rises with v at first and then falls, and peaks where the centrifugal
tension has taken exactly a third of the allowable:

    dP/dv = 0   ->   F_T1 = 3 m v^2   ->   v_max = sqrt(F_T1 / 3m)

That is line B.27 of v_belt.py, and this figure is that curve.

WHERE THIS DRIVE SITS, AND IT IS NOT BY DESIGN. The drive runs at 23.04 m/s
against an optimum of 22.78, which is 1.1 percent above the peak. That is a
coincidence worth being honest about: the belt speed was NOT chosen to hit the
optimum. It fell out of a 125 mm motor sheave, itself the smallest standard
pitch diameter the section B row permits, driven at 1,760 rev/min. The drive
landing within about one percent of its own maximum-power speed is a result of
the selection, checked afterwards, not an objective pursued. The check exists so
that if a future sheave change moves the speed off the peak, the run says so.

THE PEAK IS FLAT, WHICH IS THE USEFUL ENGINEERING POINT. Power stays within one
percent of maximum from about 21 to 25 m/s, so hitting the exact optimum is
worth very little and the standard sheave sizes are free to govern. What the
curve rules out is the two ENDS, and lecture 3 slide 10 draws the same
conclusion as a band, 5 to 50 m/s: below it the belt is too slow to carry the
power without excessive tension, above it centrifugal tension is eating the
capacity faster than speed is adding to it.

THE FLAT BELT IS NOT ON THESE AXES, AND AN EARLIER DRAFT HAD IT WRONG. The flat
belt to the classifier fan runs at 20.64 m/s, and it was briefly plotted as a
point on this curve. That is a category error. The curve is P(v) for a SECTION B
V-BELT: its height is set by that section's area through F_T1, its fall by that
section's mass per metre, and its tension ratio by the 34 degree groove through
e^{mu theta / sin beta}, which is the wedging term a flat belt does not have at
all. A flat belt at 20.64 m/s does not sit on this curve; it sits on its own,
lower one. Putting the two on shared axes would have implied a comparison that
does not hold, and would have read as though the fan drive were carrying 4 kW.
The flat belt has its own element file and its own figures.

Every constant is v_belt.py's own, read from the same places, and the run gates
itself on the recorded 5 percent margin.

Width: designed for 6.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_belt_speed.py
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
REC = json.loads(
    (ROOT / "03-CALCULATIONS" / "checks" / "v_belt.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# v_belt.py lines 37 to 43, verbatim. Section B of lecture 3.
B_TOP, T_BELT, W_BELT = 17.0, 11.0, 1.89
GROOVE_DEG = 34.0
V_BAND = (5.0, 50.0)                 # lecture 3 slide 10, efficient band
SIGMA_ALLOW, F_FRICTION, G = 2.0, 0.30, 9.81

D1 = spec("vbelt.driver_sheave_pd_mm")
D2 = spec("vbelt.driven_sheave_pd_mm")
C = spec("vbelt.centre_distance_mm")
N_MOTOR = spec("power.motor.speed_rpm")

beta = math.radians(GROOVE_DEG / 2)
b_bot = B_TOP - 2 * T_BELT * math.tan(beta)
AREA = 0.5 * (B_TOP + b_bot) * T_BELT
M_LIN = W_BELT / G                                   # kg/m
F_T1 = SIGMA_ALLOW * AREA                            # N, allowable tight side
alpha = math.asin((D1 - D2) / (2 * C))
theta = math.pi - 2 * alpha
RATIO = math.exp(F_FRICTION * theta / math.sin(beta))
V_DRIVE = math.pi * D1 / 1000 * N_MOTOR / 60
V_MAXP = math.sqrt(F_T1 / (3 * M_LIN))


def power_per_belt(v):
    """Watts one belt carries at speed v. v_belt.py B.10, B.12, B.20, B.21."""
    f1 = F_T1 - M_LIN * v ** 2
    return np.maximum(f1, 0.0) * (1 - 1 / RATIO) * v


# GATE against the recorded margin on the max-power speed.
want = next(c for c in REC["checks"] if "max-power belt speed" in c["label"])
got = abs(V_DRIVE / V_MAXP - 1)
if abs(got - want["value"]) > 1e-4:
    raise SystemExit(f"  figure deviation {got:.5f} disagrees with the recorded "
                     f"{want['value']:.5f}")

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig, ax = plt.subplots(figsize=(6.5, 3.9))

v = np.linspace(0.1, math.sqrt(F_T1 / M_LIN) * 1.02, 500)
p = power_per_belt(v) / 1000.0
P_PEAK = power_per_belt(V_MAXP) / 1000.0

# The band lecture 3 recommends, and inside it the region where power is within
# one percent of its maximum. The second is the figure's own finding: the peak
# is so flat that the optimum is not worth chasing.
ax.axvspan(*V_BAND, color=ps.STEEL["200"], zorder=0)
near = v[p >= 0.99 * P_PEAK]
ax.axvspan(near[0], near[-1], color=ps.WARM["pale"], alpha=0.55, zorder=1)

ax.plot(v, p, color=ps.STEEL["700"], lw=1.6, zorder=4)
ax.axvline(V_MAXP, color=ps.SUB, lw=0.9, ls=(0, (4, 3)), zorder=3)
ax.plot(V_MAXP, P_PEAK, "o", ms=4.6, mfc="white", mec=ps.SUB, mew=1.0, zorder=6)
ax.plot(V_DRIVE, power_per_belt(V_DRIVE) / 1000, "o", ms=6.0, mfc=ps.ACCENT,
        mec=ps.INK, mew=0.6, zorder=7)
ps.callout(ax, (V_DRIVE, power_per_belt(V_DRIVE) / 1000), (26.6, P_PEAK * 1.075),
           f"V-belt drive, {V_DRIVE:.2f} m/s, {got:.1%} off the peak",
           fontsize=6.4)

ax.set_xlim(0, v[-1])
ax.set_ylim(0, P_PEAK * 1.16)
ax.set_xlabel("Belt speed, m/s", fontsize=7.6)
ax.set_ylabel("Power one belt can carry, kW", fontsize=7.4)
ax.tick_params(labelsize=6.8)

handles = [
    plt.Line2D([], [], color=ps.STEEL["700"], lw=1.6),
    plt.Line2D([], [], ls="none", marker="o", ms=6.0, mfc=ps.ACCENT,
               mec=ps.INK, mew=0.6),
    plt.Line2D([], [], color=ps.SUB, lw=0.9, ls=(0, (4, 3))),
    plt.Rectangle((0, 0), 1, 1, fc=ps.WARM["pale"], ec="none", alpha=0.55),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["200"], ec="none"),
]
labels = [
    "one section B belt",
    "V-belt drive, motor to rotor",
    f"maximum power, {V_MAXP:.2f} m/s",
    f"within 1 percent of maximum, {near[0]:.0f} to {near[-1]:.0f} m/s",
    f"lecture 3 band, {V_BAND[0]:.0f} to {V_BAND[1]:.0f} m/s",
]
ax.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.19),
          ncol=3, fontsize=6.2, frameon=True, framealpha=1.0,
          edgecolor=ps.RULE, borderpad=0.55, columnspacing=1.5,
          handlelength=1.9)
fig.subplots_adjust(top=0.965, bottom=0.31)

ps.save(fig, "fig_belt_speed", dpi=600)

print(f"  allowable tight side F_T1 = {F_T1:,.1f} N, belt mass "
      f"{M_LIN:.4f} kg/m, tension ratio {RATIO:.3f}")
print(f"  maximum-power speed {V_MAXP:.4f} m/s, peak {P_PEAK:.3f} kW per belt")
print(f"  V-belt drive at {V_DRIVE:.4f} m/s, {got:.2%} above the peak, "
      f"carrying {power_per_belt(V_DRIVE) / 1000:.3f} kW per belt")
print(f"  within 1 percent of peak from {near[0]:.1f} to {near[-1]:.1f} m/s")
print()
print("  CAPTION MUST CARRY:")
print("    - HEADLINE: faster is not better; centrifugal tension eats the tight "
      "side as v^2, so power peaks and then falls")
print(f"    - the peak is where centrifugal tension has taken a THIRD of the "
      f"allowable, v = sqrt(F_T1/3m) = {V_MAXP:.2f} m/s")
print(f"    - the drive runs at {V_DRIVE:.2f} m/s, {got:.1%} off that peak, and "
      "that is a COINCIDENCE checked afterwards, not an objective: the speed "
      "fell out of the smallest standard section B sheave at motor speed")
print(f"    - the peak is FLAT, within 1 percent from {near[0]:.0f} to "
      f"{near[-1]:.0f} m/s, so standard sheave sizes are free to govern and "
      "only the two ends are ruled out")
print("    - this curve is a SECTION B V-belt's: its tension ratio carries the "
      "34 degree groove wedging term, so the flat belt drive does NOT lie on "
      "it and is not plotted here")
