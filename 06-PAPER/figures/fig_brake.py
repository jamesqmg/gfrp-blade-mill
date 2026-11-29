"""Figure slot 35: stopping time is bought with torque, and the band runs out of torque before the clock does.

WHAT IT SHOWS. Stopping time against braking torque for the rotor's band brake.
The curve is a hyperbola, t = I omega / T, because the rotor's kinetic energy
has to leave through whatever torque the band can apply. The design point sits
on it at the 10 s target. The shaded region is the part of the curve this band
CANNOT reach.

THE FINDING, AND IT IS A LIMIT RATHER THAN A MARGIN. The brake is not limited by
strength, by lining pressure or by heat. It is limited by pV, the product of
lining pressure and rim velocity, which is the wear criterion the lecture gives
a recommended ceiling for. Because the rim velocity is fixed by the rotor speed
and the lining pressure is proportional to band tension, pV is proportional to
braking torque, so the pV ceiling is a hard ceiling on torque and therefore a
FLOOR on stopping time. With this drum and this band the machine cannot be
stopped faster than that floor, whatever the lever does.

THE HEAT IS NOT THE CONSTRAINT, WHICH IS WORTH SAYING BECAUSE IT IS THE THING A
READER EXPECTS TO BE. The energy dumped into the drum is the rotor's kinetic
energy and nothing else, so it is the SAME at every point on this curve no
matter how long the stop takes. It sets the drum's temperature rise, which
clears the lining's ceiling comfortably. Stopping faster does not make the brake
hotter in total; it makes it wear faster, and that is what pV measures.

WHY A CURVE RATHER THAN THE DESIGN POINT ALONE. A single point says the brake
meets a 10 s target. The curve says what it would cost to want 5 s, which is
that this band cannot do it, and that is the question a reviewer asks about a
brake on a 3,520 rev/min rotor.

Data: 02-SPEC/params.json brake block, written by scripts/brake.py. The braking
torque, the stopping time and the pV are rebuilt here from the braked inertia
and the rotor speed, and gated against what was published.

Width: designed for 5.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_brake.py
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
    (ROOT / "03-CALCULATIONS" / "checks" / "brake.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


I_BRAKED = spec("brake.braked_inertia_kg_m2")
N_ROTOR = spec("rotor.speed_rpm")
OMEGA = N_ROTOR * 2 * math.pi / 60.0
T_TARGET = spec("brake.target_stopping_time_s")
T_BRAKE = spec("brake.braking_torque_Nm")
PV = spec("brake.pv_N_m_per_m2_s")
HEAT_KJ = spec("brake.heat_per_stop_kJ")

# Angular momentum is what has to be removed, so torque and time trade off
# exactly. This is the curve.
H = I_BRAKED * OMEGA                       # N.m.s
KE = 0.5 * I_BRAKED * OMEGA ** 2 / 1000.0  # kJ, the same at every point

# pV is proportional to braking torque: the rim velocity is fixed by the rotor
# speed, and the lining pressure is proportional to band tension.
want_pv = next(c for c in REC["checks"] if "p.v under" in c["label"])
PV_ALLOW = want_pv["allowable"]
T_PV_MAX = T_BRAKE * PV_ALLOW / PV
T_FLOOR = H / T_PV_MAX

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. The curve must pass through the published design point. If it does not,
#    the inertia, the speed or the torque have moved apart.
t_at_design = H / T_BRAKE
if abs(t_at_design - T_TARGET) > 5e-3 * T_TARGET:
    raise SystemExit(
        f"the curve gives {t_at_design:.3f} s at the published "
        f"{T_BRAKE:.2f} N.m, against a {T_TARGET:.1f} s target. Re-run "
        f"03-CALCULATIONS/scripts/brake.py before drawing.")
if abs(KE - HEAT_KJ) > 5e-3 * HEAT_KJ:
    raise SystemExit(
        f"the rotor's kinetic energy is {KE:.2f} kJ here, params.json records "
        f"{HEAT_KJ} kJ per stop.")

# 2. pV MUST STILL BE THE BINDING CONSTRAINT ON TORQUE. That is the figure's
#    whole claim, and it has to be asked of the right checks.
#
#    NOT EVERY CHECK ON THIS BRAKE SCALES WITH BRAKING TORQUE, and the
#    tightest check overall does not. "drum stays inside the driven sheave's
#    radial envelope" is the tightest at 1.042x and it is a PACKAGING
#    constraint: it says the drum fits, and it would say exactly the same
#    thing if the brake were never applied. It cannot put a floor under the
#    stopping time, so it is not what this figure draws.
#
#    The checks that DO scale with torque are the ones driven by band
#    tension, which is proportional to torque at fixed wrap angle and
#    friction coefficient. Each implies its own torque ceiling, and the
#    smallest of those ceilings is the real one.
TORQUE_SCALING = ("lining pressure under", "p.v under", "band tensile stress",
                  "actuating force is a hand force")
ceilings = {}
for c in REC["checks"]:
    if c["ratio"] is None:
        continue
    if any(k in c["label"] for k in TORQUE_SCALING):
        ceilings[c["label"]] = T_BRAKE * c["ratio"]
if not ceilings:
    raise SystemExit(
        "no torque-scaling checks found in brake.json. The label text this "
        "figure matches on has changed; fix the list rather than guessing.")
binding = min(ceilings, key=ceilings.get)
if "p.v" not in binding:
    raise SystemExit(
        f"pV is no longer what limits the braking torque. '{binding}' is, at "
        f"a ceiling of {ceilings[binding]:.2f} N.m against pV's "
        f"{ceilings.get('p.v under the slide 13 row 2 recommendation', float('nan')):.2f}. "
        f"The floor this figure draws would be in the wrong place and the "
        f"caption would name the wrong limit.")
if abs(ceilings[binding] - T_PV_MAX) > 5e-3 * T_PV_MAX:
    raise SystemExit(
        f"the pV torque ceiling rebuilt from the published ratio is "
        f"{ceilings[binding]:.3f} N.m, this figure computes {T_PV_MAX:.3f}.")

# 3. The floor must lie below the target, or the design point is unreachable
#    and the brake does not meet its duty.
if T_FLOOR > T_TARGET:
    raise SystemExit(
        f"the pV ceiling puts the fastest possible stop at {T_FLOOR:.2f} s, "
        f"outside the {T_TARGET:.1f} s target. The brake does not meet duty.")

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, ax = plt.subplots(figsize=(5.5, 4.0))

t_grid = np.linspace(T_BRAKE * 0.42, T_PV_MAX * 1.55, 600)
ax.plot(t_grid, H / t_grid, color=ps.INK, lw=1.9, zorder=5)

# what this band cannot do
ax.axvspan(T_PV_MAX, t_grid[-1], color=ps.WARM["pale"], alpha=0.65, lw=0,
           zorder=1)
ax.axvline(T_PV_MAX, color=ps.ACCENT, lw=1.2, zorder=4)
ax.text(T_PV_MAX + 0.55, T_FLOOR * 0.30,
        "beyond the lecture's\npV recommendation",
        fontsize=6.8, color=ps.ACCENT, ha="left", va="center",
        linespacing=1.3)

ax.axhline(T_TARGET, color=ps.SUB, lw=0.9, ls=(0, (3, 2)), zorder=3)
ax.text(t_grid[0] + 0.2, T_TARGET + 0.45,
        f"{T_TARGET:.0f} s target", fontsize=6.8, color=ps.SUB, ha="left",
        va="bottom")

ax.plot([T_BRAKE], [T_TARGET], "D", ms=5.6, color=ps.ACCENT, zorder=7)
ps.callout(ax, (T_BRAKE, T_TARGET), (T_BRAKE - 5.6, T_TARGET + 7.0),
           f"design point, {T_BRAKE:.1f} N.m", wrap=18, fontsize=6.8)
ax.plot([T_PV_MAX], [T_FLOOR], "o", ms=5.0, color=ps.ACCENT, zorder=7)
ps.callout(ax, (T_PV_MAX, T_FLOOR), (T_PV_MAX + 4.6, T_FLOOR + 4.4),
           f"the fastest stop this band can give, {T_FLOOR:.1f} s", wrap=20,
           fontsize=6.8)

ax.set_xlim(t_grid[0], t_grid[-1])
ax.set_ylim(0, H / t_grid[0] * 1.02)
ax.set_xlabel(r"braking torque  [N$\cdot$m]")
ax.set_ylabel("stopping time from full speed  [s]")
ax.grid(color=ps.GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)
ps.note(ax, f"{KE:.1f} kJ into the drum at every point on this curve",
        loc="upper right")

fig.subplots_adjust(top=0.98, bottom=0.135, left=0.115, right=0.98)
ps.save(fig, "fig_brake", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    Stopping time and braking torque trade off exactly, t = I omega / "
      f"T, because")
print(f"    the rotor's angular momentum has to leave through the band. The "
      f"design")
print(f"    point delivers {T_BRAKE:.1f} N.m and stops the rotor from "
      f"{N_ROTOR:,.0f} rev/min in {T_TARGET:.0f} s.")
print(f"    WHAT LIMITS THIS BRAKE IS NOT STRENGTH, PRESSURE OR HEAT BUT pV, "
      f"the")
print(f"    wear criterion: rim velocity is fixed by the rotor speed and "
      f"lining")
print(f"    pressure is proportional to band tension, so pV is proportional to")
print(f"    torque and the lecture's pV ceiling is a FLOOR on stopping time, "
      f"at")
print(f"    {T_FLOOR:.1f} s. The machine cannot be stopped faster than that "
      f"with this drum and")
print(f"    band, whatever the lever does. The heat is NOT the constraint: the")
print(f"    {KE:.1f} kJ dumped into the drum is the rotor's kinetic energy and "
      f"is the same at")
print(f"    every point on the curve, giving a {spec('brake.drum_temp_rise_C'):.0f} "
      f"degree rise against the lining's")
print(f"    550. Stopping faster does not make the brake hotter in total, it "
      f"makes")
print(f"    it wear faster, and that is what pV measures.")
print()
print(f"  GATED against params.json and brake.json: the curve passes through "
      f"{t_at_design:.2f} s")
print(f"  at {T_BRAKE:.2f} N.m, the energy rebuilds to {KE:.2f} kJ, and of the "
      f"{len(ceilings)} checks")
print(f"  that scale with band tension pV gives the lowest torque ceiling, "
      f"{T_PV_MAX:.2f} N.m.")
print(f"  The tightest check on the brake overall is the drum's radial "
      f"envelope at 1.042x,")
print(f"  which is packaging and cannot put a floor under the stopping time.")
