"""The two floor-standing concept structures, checked once.  OPEN-QUESTIONS 71.

The hoist jib and the fan stand are concept geometry (SPRINT-PLAN rule 9) that
no element file sizes. Both carry a real load, so each gets one short check on
the section the model already has, so a reviewer's question has a number behind
it. Neither is optimised and no dimension is changed by this file.

HOIST JIB. The mast is a cantilever from its base plate. The external load is
the rope's STARTING impact load, hoist.starting_impact_load_N, on the drop line
below the head sheave. The rope's run back to the drum is internal to the jib
(the drum rides on the boom), so it adds no moment at the mast base. Weights
AHEAD of the mast (sheave, the boom's forward length) add to the moment; the
drum and the boom's back length are counterweight and are left out, which is the
conservative side. Cantilever deflection formulas.

FAN STAND. Four solid 50 mm square legs under a rigid plate carry the flat
belt's bearing load, drives.flat_belt.bearing_load_N, applied horizontally at
the fan shaft height, the worst direction for sway. Each leg is taken as a
cantilever from the floor with an equal share of the shear and of the moment of
the load above the plate. The criterion is DECLARED, not from a course table:
the pulley must not move more than 0.1 percent of the 800 mm centre distance, so
the belt's initial tension holds.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/concept_stands.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
CAD = ROOT / "05-CAD" / "scripts"
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402
sys.path.insert(0, str(CAD))
import _feed_layout as FL                                        # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


def literals(path, names):
    """FREE CONCEPT VALUES read from the part script that owns them, so this file cannot drift.
    names is the left-hand side exactly as the script writes it, e.g. 'MAST, MAST_WALL'."""
    pattern = rf"^{re.escape(names)}\s*=\s*([0-9., ]+?)\s*(#.*)?$"
    m = re.search(pattern, (CAD / path).read_text(), re.M)
    if not m:
        raise KeyError(f"'{names} = ...' not found in {path}")
    return [float(v) for v in m.group(1).split(",")]


E, RHO, G, SIGMA_Y = 200_000.0, 7.85e-6, 9.81, 250.0
checks = []
print("CONCEPT STANDS, OPEN-QUESTIONS 71")
print("=" * 78)

# ── hoist jib ──────────────────────────────────────────────────────────────
MAST, WALL = literals("hoist.py", "MAST, MAST_WALL")
(BOOM,) = literals("hoist.py", "BOOM")
(MAST_CLEAR,) = literals("hoist.py", "MAST_CLEAR")
R_S = spec("hoist.sheave_diameter_mm") / 2
Y_MAST = 710.0 + spec("frame.main_member.outer_mm") / 2 + MAST_CLEAR + MAST / 2   # hoist.py Y_MAST
Y_DROP = FL.Y_ROLL
Y_SHEAVE = Y_DROP + R_S
F_HOOK = spec("hoist.starting_impact_load_N")
arm_hook = Y_MAST - Y_DROP
y_boom0 = Y_SHEAVE - 40.0
boom_fwd = (Y_MAST - MAST / 2) - y_boom0
w_boom = BOOM ** 2 * boom_fwd * RHO * G
arm_boom = Y_MAST - (y_boom0 + boom_fwd / 2)
w_sheave = 5.1 * G                                      # hoist_sheave mass, BOM item 34
M_base = F_HOOK * arm_hook + w_boom * arm_boom + w_sheave * (Y_MAST - Y_SHEAVE)
I = (MAST ** 4 - (MAST - 2 * WALL) ** 4) / 12
Z = I / (MAST / 2)
H = 3680.0 - BOOM                                        # mast height to the boom, hoist_jib bbox
sigma = M_base / Z
sway = M_base * H ** 2 / (2 * E * I)
drop = M_base * H / (E * I) * arm_hook
print(f"  HOIST JIB, mast {MAST:.0f} x {MAST:.0f} x {WALL:.0f} SHS, cantilever from the base plate")
print(f"    starting load {F_HOOK:.0f} N on the drop line, {arm_hook:.0f} mm ahead of the mast axis")
print(f"    boom forward of the mast {boom_fwd:.0f} mm, {w_boom:.0f} N at {arm_boom:.0f} mm; sheave {w_sheave:.0f} N")
print(f"    M at the mast base = {M_base / 1000:.1f} N.m; Z = {Z:,.0f} mm3; sigma = {sigma:.2f} MPa, "
      f"{SIGMA_Y / sigma:.0f}x below yield")
print(f"    mast top sway {sway:.2f} mm; hook line drops {drop:.2f} mm from mast rotation")
checks.append(("hoist jib mast stress below yield", SIGMA_Y / sigma >= 1.0))
print()

# ── fan stand ──────────────────────────────────────────────────────────────
FX, FZ = FL.STATIONS["fan"]
SCROLL_R, _, _ = literals("fan_envelope.py", "SCROLL_R, SCROLL_W, SCROLL_WALL")
PLATE_T, LEG = literals("fan_envelope.py", "PLATE_T, LEG")
z_base = FZ - SCROLL_R - 10.0                            # fan_envelope.py z_base
L_LEG = z_base - PLATE_T
F_BELT = spec("drives.flat_belt.bearing_load_N")
h_above = FZ - z_base
V = F_BELT / 4
m_top = F_BELT * h_above / 4
I_leg = LEG ** 4 / 12
M_leg = V * L_LEG + m_top
sigma_leg = M_leg / (LEG ** 3 / 6)
delta_top = V * L_LEG ** 3 / (3 * E * I_leg) + m_top * L_LEG ** 2 / (2 * E * I_leg)
theta = V * L_LEG ** 2 / (2 * E * I_leg) + m_top * L_LEG / (E * I_leg)
delta_pulley = delta_top + theta * h_above
limit = 0.001 * spec("drives.flat_belt.centre_distance_mm")
print(f"  FAN STAND, four {LEG:.0f} mm solid square legs under a rigid plate")
print(f"    belt load {F_BELT:.1f} N horizontal at the shaft, Z {FZ:.0f} mm; legs {L_LEG:.0f} mm long")
print(f"    per leg: shear {V:.1f} N, top moment {m_top / 1000:.2f} N.m; base moment {M_leg / 1000:.2f} N.m, "
      f"sigma {sigma_leg:.2f} MPa")
print(f"    pulley moves {delta_pulley:.3f} mm against the DECLARED 0.1 percent of the centre distance, "
      f"{limit:.2f} mm, {limit / delta_pulley:.1f}x")
checks.append(("fan stand keeps the flat belt centre distance within 0.1 percent", delta_pulley <= limit))
checks.append(("fan stand legs below yield", SIGMA_Y / sigma_leg >= 1.0))
print()
print("  CLOSES OPEN-QUESTIONS 71. Neither structure is in S4: both stand on the floor.")
print()
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
_MARGINS = {
    "hoist jib mast stress below yield": (sigma, SIGMA_Y, False, "MPa"),
    "fan stand keeps the flat belt centre distance within 0.1 percent":
        (delta_pulley, limit, False, "mm", "0.1 percent is DECLARED"),
    "fan stand legs below yield": (sigma_leg, SIGMA_Y, False, "MPa"),
}
# Recorded silently, so the transcript above is unchanged. Only the labels in
# _MARGINS stand against an allowable; every other line is a fact.
for label, ok in checks:
    if label in _MARGINS:
        margin(label, *_MARGINS[label])
    else:
        fact(label, ok)
gate("concept_stands", section="R", title="Hoist mast and fan stand")
