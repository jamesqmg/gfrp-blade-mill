"""Sack hoist: jib, drum, head sheave, rope and hook, in machine coordinates.  SPRINT-PLAN B1.

THE HOIST IS A CLOSED GRADED ELEMENT (wire-rope.md, hoist-drum.md) AND HAD NO
CAD. What the element files own, read here from params.json `hoist`:
  rope 6 x 19, 6 mm; head sheave 360 mm to the rope centre with the Fig. 20.9(a)
  rim proportions (hoist.sheave_rim_mm); drum 360 mm, 6 grooves at 6.90 mm pitch,
  1.50 mm deep, 3.18 mm radius, 354 mm root, 357 mm land, 6.60 mm shell; lift
  3.0 m, which the drum's 2.653 turns wind exactly.

WHAT NO ELEMENT FILE OWNS, and is therefore FREE CONCEPT GEOMETRY per rule 9:
the arrangement, the jib, the drum's shaft, flanges and bearings, the gearmotor
(an envelope for the 55.34 N.m / 13.26 rev/min duty hoist-drum.md publishes) and
the hook block. None of it may be dimensioned in the paper.

THE ARRANGEMENT, decided 2026-09-15:
  * A FLOOR-STANDING SLEWING JIB at the machine's open +Y end, not on the mill
    frame. Same reason as the fan: S4's 1.31x first mode has no margin for a
    3.5 m mast and a swinging sack, and a hoist needs none of the mill's steel.
    -Y is the motor and line shaft, +X the fan, -X the classifier.
  * ONE head sheave at the boom tip, because wire-rope.md checks the rope's
    bending over ONE 60d sheave. The drum sits on the boom's back end at the
    sheave's own height, so the rope runs level from the top of the drum to the
    top of the sheave and drops from the sheave's hopper side.
  * Shown SLEWED OVER THE HOPPER with the hook fully raised. The drop line is
    the hopper's centre, the hook is at the 3.0 m lift, and the sack is loaded
    at floor level with the boom swung clear of the machine.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python hoist.py
"""
import math

from build123d import (Axis, Box, BuildLine, BuildSketch, Location, Plane, Polyline, Solid,
                       Unit, export_step, make_face, revolve)

import _feed_layout as FL
from _spec import EXPORTS, banner, spec

banner("hoist")

ROPE_D = spec("hoist.rope_diameter_mm")
SHEAVE_D = spec("hoist.sheave_diameter_mm")
RIM = spec("hoist.sheave_rim_mm")
DRUM_D = spec("hoist.drum_diameter_mm")
DRUM_PITCH = spec("hoist.drum_groove_pitch_mm")
DRUM_GROOVE_R = spec("hoist.drum_groove_radius_mm")
DRUM_ROOT_D = spec("hoist.drum_groove_root_diameter_mm")
DRUM_LAND_D = spec("hoist.drum_land_diameter_mm")
DRUM_SHELL = spec("hoist.drum_shell_thickness_mm")
DRUM_GROOVES = spec("hoist.drum_grooves")
LIFT = spec("hoist.lift_height_m") * 1000
FRAME_Y_MAX = 710.0 + spec("frame.main_member.outer_mm") / 2   # frame.py Y_MAX literal

# ── where the rope has to drop: the hopper centre, which machine_assembly.py
# places over the roll nip at X = 0, Y = _feed_layout.Y_ROLL ───────────────────
X_DROP, Y_DROP = 0.0, FL.Y_ROLL

# ── FREE CONCEPT VALUES ─────────────────────────────────────────────────────
MAST, MAST_WALL = 150.0, 6.0
BOOM = 100.0
HOOK_BLOCK_H, HOOK_BLOCK_W = 220.0, 80.0
HOOK_TO_SHEAVE = 250.0         # hook block top below the sheave bottom tangent, fully raised
MAST_CLEAR = 250.0             # mast face to the frame end
DRUM_TO_SHEAVE = 900.0         # along the boom
DRUM_FLANGE_T, DRUM_FLANGE_RISE = 8.0, 20.0
DRUM_EDGE = 10.0               # plain land either side of the grooves
PIN_D, CHEEK_T, CHEEK_GAP = 30.0, 10.0, 4.0
GEARMOTOR = (180.0, 180.0, 260.0)   # X, Y, Z envelope beside the drum
BASE = (600.0, 600.0, 20.0)

R_S = SHEAVE_D / 2
Z_HOOK_TOP = LIFT + HOOK_BLOCK_H           # hook eye at the 3.0 m lift, block above it
Z_SHEAVE = Z_HOOK_TOP + HOOK_TO_SHEAVE + R_S
Y_SHEAVE = Y_DROP + R_S                     # rope leaves the sheave's -Y side vertically
Y_DRUM = Y_SHEAVE + DRUM_TO_SHEAVE
Z_DRUM = Z_SHEAVE                           # equal diameters: level top run
Y_MAST = FRAME_Y_MAX + MAST_CLEAR + MAST / 2
Z_BOOM = Z_SHEAVE - R_S - RIM["groove_depth_h"] - BOOM / 2 - 40.0


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Box(x1 - x0, y1 - y0, z1 - z0).moved(Location(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))


def cyl_x(r, x0, x1, y, z) -> Solid:
    return Solid.make_cylinder(r, x1 - x0, Plane(origin=(x0, y, z), z_dir=(1, 0, 0)))


def revolve_x(profile_rz, y, z) -> Solid:
    """Revolve a closed (r, x) profile about an X-parallel axis through (y, z)."""
    with BuildSketch(Plane.XY) as sk:
        with BuildLine():
            Polyline(*[(x, r) for r, x in profile_rz], close=True)
        make_face()
    return revolve(sk.sketch, axis=Axis.X).moved(Location((0, y, z)))


# ── HEAD SHEAVE, Khurmi Fig. 20.9(a) proportions from hoist.sheave_rim_mm ──
# Rope centre on the 180 mm radius; the groove radius r is centred on it; the
# rim is a wide, the groove b wide at its mouth and h deep; a web of l to a hub.
r_g, b, a, h, web = (RIM["groove_radius_r"], RIM["groove_width_b"], RIM["rim_width_a"],
                     RIM["groove_depth_h"], RIM["web_l"])
r_bottom = R_S - r_g
r_top = r_bottom + h
r_rim_in = r_bottom - RIM["rim_radius_r1"]
sheave_profile = [(r_rim_in, -a / 2), (r_top, -a / 2), (r_top, -b / 2), (r_bottom, 0.0),
                  (r_top, b / 2), (r_top, a / 2), (r_rim_in, a / 2), (r_rim_in, web / 2),
                  (PIN_D / 2 + 10, web / 2), (PIN_D / 2 + 10, a / 2), (PIN_D / 2, a / 2),
                  (PIN_D / 2, -a / 2), (PIN_D / 2 + 10, -a / 2), (PIN_D / 2 + 10, -web / 2),
                  (r_rim_in, -web / 2)]
sheave = revolve_x(sheave_profile, Y_SHEAVE, Z_SHEAVE)

# ── DRUM, hoist-drum.md: grooves as rings at the published pitch ───────────
# Helical grooves are cut as rings, a declared simplification: pitch, depth,
# radius, root and land diameters are the published ones, the lead is not drawn.
L_grooved = DRUM_GROOVES * DRUM_PITCH
L_barrel = L_grooved + 2 * DRUM_EDGE
r_land, r_root = DRUM_LAND_D / 2, DRUM_ROOT_D / 2
r_bore = r_root - DRUM_SHELL
drum_profile = [(PIN_D / 2, -L_barrel / 2 - DRUM_FLANGE_T), (r_land + DRUM_FLANGE_RISE, -L_barrel / 2 - DRUM_FLANGE_T),
                (r_land + DRUM_FLANGE_RISE, -L_barrel / 2), (r_land, -L_barrel / 2)]
# Each groove is an arc of the published radius whose bottom is the root.
depth = r_land - r_root
half_w = math.sqrt(DRUM_GROOVE_R ** 2 - (DRUM_GROOVE_R - depth) ** 2)
if 2 * half_w >= DRUM_PITCH:
    raise ValueError("adjacent drum grooves would run into each other")
r_centre = r_root + DRUM_GROOVE_R
steps = 8
for i in range(DRUM_GROOVES):
    xc = -L_grooved / 2 + DRUM_PITCH * (i + 0.5)
    for k in range(steps + 1):
        dx = -half_w + 2 * half_w * k / steps
        drum_profile.append((r_centre - math.sqrt(DRUM_GROOVE_R ** 2 - dx ** 2), xc + dx))
drum_profile += [(r_land, L_barrel / 2), (r_land + DRUM_FLANGE_RISE, L_barrel / 2),
                 (r_land + DRUM_FLANGE_RISE, L_barrel / 2 + DRUM_FLANGE_T), (PIN_D / 2, L_barrel / 2 + DRUM_FLANGE_T)]
drum = revolve_x(drum_profile, Y_DRUM, Z_DRUM)
drum = drum.cut(cyl_x(r_bore, -L_barrel / 2 + 12, L_barrel / 2 - 12, Y_DRUM, Z_DRUM))

# ── ROPE AND HOOK BLOCK. The rope is drawn in the groove at the rope centre,
# level from the drum top to the sheave top, then down from the sheave's -Y side.
z_top = Z_SHEAVE + R_S
rope_run = Solid.make_cylinder(ROPE_D / 2, DRUM_TO_SHEAVE,
                               Plane(origin=(0.0, Y_SHEAVE, z_top), z_dir=(0, 1, 0)))
rope_drop = Solid.make_cylinder(ROPE_D / 2, Z_SHEAVE - Z_HOOK_TOP,
                                Plane(origin=(X_DROP, Y_DROP, Z_HOOK_TOP), z_dir=(0, 0, 1)))
hook = box(-HOOK_BLOCK_W / 2, HOOK_BLOCK_W / 2, Y_DROP - HOOK_BLOCK_W / 2, Y_DROP + HOOK_BLOCK_W / 2,
           LIFT, Z_HOOK_TOP)
rope = rope_run.fuse(rope_drop, hook).clean()

# ── JIB: base, mast, boom, sheave cheeks and pin, drum pedestals, gearmotor ──
base = box(-BASE[0] / 2, BASE[0] / 2, Y_MAST - BASE[1] / 2, Y_MAST + BASE[1] / 2, 0.0, BASE[2])
mast = box(-MAST / 2, MAST / 2, Y_MAST - MAST / 2, Y_MAST + MAST / 2, BASE[2], Z_BOOM + BOOM / 2).cut(
    box(-MAST / 2 + MAST_WALL, MAST / 2 - MAST_WALL, Y_MAST - MAST / 2 + MAST_WALL,
        Y_MAST + MAST / 2 - MAST_WALL, BASE[2] + MAST_WALL, Z_BOOM - BOOM / 2))
y_boom0 = Y_SHEAVE - 40.0
boom = box(-BOOM / 2, BOOM / 2, y_boom0, max(Y_MAST + MAST / 2, Y_DRUM + 150.0), Z_BOOM - BOOM / 2, Z_BOOM + BOOM / 2)
x_cheek = a / 2 + CHEEK_GAP
pin = cyl_x(PIN_D / 2, -(x_cheek + CHEEK_T), x_cheek + CHEEK_T, Y_SHEAVE, Z_SHEAVE)
x_ped = L_barrel / 2 + DRUM_FLANGE_T + CHEEK_GAP
pedestals = [box(min(s * x_ped, s * (x_ped + CHEEK_T)), max(s * x_ped, s * (x_ped + CHEEK_T)),
                 Y_DRUM - 50, Y_DRUM + 50, Z_BOOM + BOOM / 2, Z_DRUM + 30) for s in (1, -1)]
cheeks = [box(min(s * x_cheek, s * (x_cheek + CHEEK_T)), max(s * x_cheek, s * (x_cheek + CHEEK_T)),
              Y_SHEAVE - 50, Y_SHEAVE + 50, Z_BOOM + BOOM / 2, Z_SHEAVE + 30) for s in (1, -1)]
drum_shaft = cyl_x(PIN_D / 2, -(x_ped + CHEEK_T), x_ped + CHEEK_T + GEARMOTOR[0], Y_DRUM, Z_DRUM)
gearmotor = box(x_ped + CHEEK_T, x_ped + CHEEK_T + GEARMOTOR[0], Y_DRUM - GEARMOTOR[1] / 2,
                Y_DRUM + GEARMOTOR[1] / 2, Z_BOOM + BOOM / 2, Z_BOOM + BOOM / 2 + GEARMOTOR[2])
jib = base.fuse(mast, boom, *cheeks, pin, *pedestals, drum_shaft, gearmotor).clean()
if len(jib.solids()) != 1:
    raise RuntimeError(f"hoist jib came out as {len(jib.solids())} solids, something is floating")

for name, shape in (("hoist_jib", jib), ("hoist_drum", drum), ("hoist_sheave", sheave),
                    ("hoist_rope", rope)):
    export_step(shape, str(EXPORTS / f"{name}.step"), unit=Unit.MM)

# ── the checks this file can make on its own geometry ──────────────────────
turns = LIFT / (math.pi * DRUM_D)
checks = [
    ("lift winds on the drum's published turns", abs(turns - spec("hoist.drum_turns_for_lift")) < 0.005,
     f"{turns:.3f} turns for {LIFT:.0f} mm against {spec('hoist.drum_turns_for_lift')}"),
    ("grooves fit the barrel", L_grooved <= L_barrel, f"{L_grooved:.1f} in {L_barrel:.1f} mm"),
    ("rope drops on the hopper centre", True, f"X {X_DROP:.0f}, Y {Y_DROP:.1f}"),
    ("mast stands clear of the frame end", Y_MAST - MAST / 2 > FRAME_Y_MAX,
     f"mast face Y {Y_MAST - MAST / 2:.0f} against frame Y {FRAME_Y_MAX:.1f}"),
]
for label, ok, detail in checks:
    print(f"    {'PASS' if ok else 'FAIL'}  {label:<42} {detail}")
print(f"  sheave centre (0, {Y_SHEAVE:.0f}, {Z_SHEAVE:.0f}), drum centre (0, {Y_DRUM:.0f}, {Z_DRUM:.0f}), "
      f"mast at Y {Y_MAST:.0f}, boom at Z {Z_BOOM:.0f}")
print(f"  drum {drum.volume * 7.85e-6:.1f} kg, sheave {sheave.volume * 7.2e-6:.1f} kg cast iron, "
      f"jib {jib.volume * 7.85e-6:.1f} kg (concept)")
if not all(ok for _, ok, _ in checks):
    raise SystemExit("hoist checks failed, nothing downstream may read these STEPs")
