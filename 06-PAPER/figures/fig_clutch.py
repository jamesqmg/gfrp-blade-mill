"""Figure slot 34: a clutch with no torque at all until three quarters of full speed.

WHAT IT SHOWS. The centrifugal clutch's torque capacity against motor speed. It
is zero everywhere below the engagement speed, because the spring holds the shoe
off the drum until centrifugal force beats it, and it then rises as the SQUARE of
speed, because centrifugal force does. Capacity reaches the design torque exactly
at full motor speed.

WHY THAT SHAPE IS THE POINT. A centrifugal clutch is not a switch. The spring
force sets where it starts to grip and nothing else does, and above that point
the capacity is fixed by geometry the designer no longer controls at run time.
Two consequences follow from the curve and neither is obvious from the numbers:

    THE MOTOR STARTS UNLOADED. Below the engagement speed the clutch transmits
    nothing, so the motor accelerates its own rotor only and reaches most of its
    speed before it ever sees the mill. That is the reason for fitting one on a
    machine with this much inertia on the driven side.

    THE MARGIN IS AT FULL SPEED AND ONLY AT FULL SPEED. Capacity equals the
    design torque at the rated speed, so there is no capacity in hand: the
    clutch is sized exactly, and anything that holds the motor below rated
    speed holds the clutch below its design torque too. That is what the slip
    time and the heat per engagement are about.

WHY IT IS A CURVE AND NOT A PAIR OF NUMBERS. Capacity and demand quoted as two
numbers agree by construction and say nothing about where the machine spends its
time. The curve shows that the whole useful range of this clutch is the narrow
band between engagement and rated speed, which is the fact a reader needs to
judge the slip time.

Data: 02-SPEC/params.json clutch block, written by scripts/clutch.py. The
engagement speed and the capacity are both REBUILT here from the shoe mass, its
centre of gravity radius and the spring force, and gated against what was
published: if the figure's physics were wrong it would not reproduce them.

Width: designed for 5.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_clutch.py
"""
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads(
    (ROOT / "03-CALCULATIONS" / "checks" / "clutch.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


N_SHOES = spec("clutch.shoe_count")
M_SHOE = spec("clutch.shoe_mass_kg")
R_CG = spec("clutch.shoe_cg_radius_mm") / 1000.0
R_DRUM = spec("clutch.drum_inside_radius_mm") / 1000.0
MU = spec("clutch.friction_coefficient")
F_SPRING = spec("clutch.spring_force_per_shoe_N")
N_MOTOR = spec("power.motor.speed_rpm")
T_DESIGN = spec("clutch.design_torque_Nm")

# Engagement is where centrifugal force on one shoe equals its spring force.
OMEGA_ENGAGE = math.sqrt(F_SPRING / (M_SHOE * R_CG))
N_ENGAGE = OMEGA_ENGAGE * 60.0 / (2 * math.pi)


def capacity(n_rpm):
    """Torque capacity, N.m. Zero until the spring is overcome."""
    omega = np.asarray(n_rpm) * 2 * math.pi / 60.0
    net = M_SHOE * omega ** 2 * R_CG - F_SPRING
    return N_SHOES * MU * np.clip(net, 0.0, None) * R_DRUM


T_AT_RATED = float(capacity(N_MOTOR))

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. The physics drawn here must reproduce what clutch.py published. Both the
#    engagement speed and the rated-speed capacity are rebuilt, not read.
for name, got, recorded in (
        ("engagement speed, rev/min", N_ENGAGE,
         spec("clutch.engagement_speed_rpm")),
        ("capacity at rated speed, N.m", T_AT_RATED,
         spec("clutch.torque_capacity_Nm"))):
    if abs(got - recorded) > 5e-3 * abs(recorded):
        raise SystemExit(
            f"{name}: this figure rebuilds {got:.3f} from the shoe mass, cg "
            f"radius and spring force, params.json records {recorded}. Re-run "
            f"03-CALCULATIONS/scripts/clutch.py before drawing.")

# 2. Capacity must still meet the design torque, and the check that says so
#    must still be passing. The curve's headline is that they meet exactly.
if T_AT_RATED < T_DESIGN * (1 - 5e-3):
    raise SystemExit(
        f"capacity at rated speed is {T_AT_RATED:.2f} N.m against a design "
        f"torque of {T_DESIGN:.2f}. The clutch no longer meets its duty.")
want = next(c for c in REC["checks"] if "torque capacity meets" in c["label"])
if not want["ok"]:
    raise SystemExit("clutch.json says the capacity check is failing.")

# 3. ENGAGEMENT MUST STILL BE WELL BELOW RATED SPEED. If the spring were ever
#    set so high that the clutch engaged at or above rated speed, the machine
#    would never drive and the figure would be drawing a curve off its axis.
if not (0.3 < N_ENGAGE / N_MOTOR < 0.95):
    raise SystemExit(
        f"engagement at {N_ENGAGE:.0f} rev/min is {N_ENGAGE/N_MOTOR:.0%} of "
        f"rated speed, outside the range this figure is drawn for.")

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, ax = plt.subplots(figsize=(5.5, 4.0))

n = np.linspace(0, N_MOTOR * 1.08, 700)
t = capacity(n)

ax.axvspan(0, N_ENGAGE, color=ps.STEEL["200"], lw=0, zorder=1)
ax.text(N_ENGAGE / 2, T_DESIGN * 0.66,
        "the motor accelerates\nits own rotor only",
        fontsize=6.8, color=ps.SUB, ha="center", va="center",
        linespacing=1.3)

ax.plot(n, t, color=ps.INK, lw=1.9, zorder=5)
ax.axhline(T_DESIGN, color=ps.ACCENT, lw=1.1, ls=(0, (4, 2)), zorder=4)
ax.text(40, T_DESIGN + 1.1, f"design torque, {T_DESIGN:.2f} N.m",
        fontsize=6.8, color=ps.ACCENT, ha="left", va="bottom")

ax.plot([N_ENGAGE], [0], "o", ms=5.0, color=ps.ACCENT, zorder=7)
ps.callout(ax, (N_ENGAGE, 0), (N_ENGAGE - 175, T_DESIGN * 0.24),
           f"engagement, {N_ENGAGE:.0f} rev/min, "
           f"{N_ENGAGE/N_MOTOR:.0%} of rated", wrap=20, fontsize=6.8)
ax.plot([N_MOTOR], [T_AT_RATED], "D", ms=5.4, color=ps.ACCENT, zorder=7)
ps.callout(ax, (N_MOTOR, T_AT_RATED), (N_MOTOR - 210, T_AT_RATED * 1.12),
           f"rated speed: capacity meets demand exactly", wrap=22,
           fontsize=6.8)

ax.set_xlim(0, N_MOTOR * 1.08)
ax.set_ylim(0, T_AT_RATED * 1.32)
ax.set_xlabel("motor speed  [rev/min]")
ax.set_ylabel(r"clutch torque capacity  [N$\cdot$m]")
ax.grid(color=ps.GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)
ps.note(ax, f"{N_SHOES:.0f} shoes, mu {MU}, "
            f"{spec('clutch.drum_inside_radius_mm'):.0f} mm drum radius",
        loc="upper left")

fig.subplots_adjust(top=0.98, bottom=0.135, left=0.115, right=0.98)
ps.save(fig, "fig_clutch", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    A centrifugal clutch transmits NOTHING until centrifugal force on "
      f"the shoe")
print(f"    beats its spring, here at {N_ENGAGE:.0f} rev/min, "
      f"{N_ENGAGE/N_MOTOR:.0%} of rated speed, and its")
print(f"    capacity then rises as the SQUARE of speed because centrifugal "
      f"force does.")
print(f"    Below engagement the motor accelerates its own rotor only and "
      f"reaches")
print(f"    three quarters of its speed before it sees the mill, which is the")
print(f"    reason for fitting one on a machine with this much driven inertia.")
print(f"    Capacity reaches the {T_DESIGN:.2f} N.m design torque EXACTLY at "
      f"rated speed, so")
print(f"    there is no capacity in hand: anything that holds the motor below")
print(f"    rated speed holds the clutch below its design torque too. Slip "
      f"time")
print(f"    {spec('clutch.slip_time_s'):.2f} s, {spec('clutch.heat_per_engagement_kJ'):.1f} kJ "
      f"per engagement.")
print()
print(f"  GATED against params.json and clutch.json: engagement "
      f"{N_ENGAGE:.1f} rev/min and")
print(f"  capacity {T_AT_RATED:.2f} N.m both rebuilt from the {M_SHOE} kg shoe "
      f"at {R_CG*1000:.1f} mm")
print(f"  against a {F_SPRING:.0f} N spring, and matched to what clutch.py "
      f"published.")
