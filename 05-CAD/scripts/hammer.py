"""Swing hammer, one of eighteen.  Generated from params.json.

The hammer is a flat bar with a drilled pivot eye. That is not a simplification,
it is what a hammer mill hammer usually is: rectangular stock, drilled, hung on a
pin, and replaced when it wears. Profiling it buys nothing the calculation can
use, and every gram of profile changes the rotor inertia the brake sizes on.

WHY THE LENGTH IS NOT A FREE CHOICE. Two dimensions upstream fix it. The hammer
hangs from a 130 mm pin circle and its tip has to reach the 250 mm swing radius
in rotor.diameter_mm, so with the pivot hole set 15 mm in from the end the bar is
250 - 130 + 15 = 135 mm long. A 120 mm bar was proposed on 2026-09-05 and reaches
only a 470 mm swing circle, 30 mm short. That error would have cost 6 percent of
tip speed, and tip speed is the controlling variable for both fineness and power
draw, so it is not a rounding matter. The script asserts the swing circle closes.

THE EYE IS NOW BOSSED, AND THAT IS THE RESULT OF THE FIRST GROUPMATE RETURN.
Until 2026-09-06 this script bored the eye at the pin diameter and said, in this
docstring, that the bushing was owed to journal-bearing.md. That file has now
come back, and re-running it on our numbers showed the bare 6 mm plate cannot
carry its own centrifugal load on any bushing at all: 7,662 N through a 16 x 6
mm projected area is 79.8 N/mm2, and Khurmi's lever-pin allowables top out at
25. Thickening the whole hammer does not help, because bearing length and mass
grow together and the pressure is invariant.

Khurmi ch15 p.562 gives the fix in one sentence: "Instead of choosing a thick
lever, the pins are provided with a boss in order to provide sufficient bearing
length." So the plate stays 6 mm and the eye gains a 32 mm boss carrying 25 mm
of bearing, with a 3 mm phosphor bronze bush, which is his prescription for this
joint down to the bush wall. Working now at 19.2 N/mm2. See
03-CALCULATIONS/journal-bearing.md.

WHAT THIS PART STILL DOES NOT MODEL:

  - The BUSH ITSELF. The eye is bored 22 mm for it and the bush is a separate
    part on the BOM, phosphor bronze rather than steel, so it is not part of
    this solid. Its own mass is added to the rotor separately.
  - Any hardfacing or tip treatment. Hammers on GFRP wear at the tip and are
    routinely hardfaced. That is a materials decision, TRACEABILITY G-series.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python hammer.py
"""
import math

from build123d import (Align, Box, BuildPart, Cylinder, Locations, Mode, Unit,
                       export_step)

from _spec import EXPORTS, banner, spec

L = spec("rotor.hammer_length_mm")
W = spec("rotor.hammer_width_mm")
T = spec("rotor.hammer_thickness_mm")
EDGE = spec("rotor.hammer_pivot_edge_distance_mm")
PIN_D = spec("rotor.pin_diameter_mm")
EYE_D = spec("rotor.hammer_eye_bore_mm")
BOSS_OD = spec("rotor.pivot_boss_od_mm")
BOSS_L = spec("rotor.pivot_bearing_length_mm")
FILLET_R = spec("rotor.pivot_boss_fillet_radius_mm")
PIN_R = spec("rotor.pin_circle_radius_mm")
SWING_R = spec("rotor.diameter_mm") / 2
GAP = spec("rotor.disc_spacing_mm") - spec("rotor.disc_thickness_mm")
RHO = 7.85e-6                        # kg/mm3, steel

banner("hammer")

# ── the geometry has to close before anything is built ──────────────────────
tip_r = PIN_R + (L - EDGE)
if abs(tip_r - SWING_R) > 1e-6:
    raise ValueError(
        f"hammer does not reach the swing circle: pin circle {PIN_R} mm plus "
        f"({L} - {EDGE}) mm gives a {tip_r} mm tip radius against {SWING_R} mm. "
        f"Length should be {SWING_R - PIN_R + EDGE} mm.")
if BOSS_L >= GAP:
    raise ValueError(
        f"the {BOSS_L} mm boss does not swing in the {GAP} mm inter-disc gap")
if EDGE <= EYE_D / 2:
    raise ValueError(
        f"eye breaks out of the end: edge {EDGE} mm against a "
        f"{EYE_D / 2} mm bore radius")
if BOSS_OD <= EYE_D:
    raise ValueError(f"a {BOSS_OD} mm boss cannot carry a {EYE_D} mm bore")
# The bosses are the widest thing on the pin circle now, so they are what
# decides whether six pins still fit round it.
PIN_N = int(spec("rotor.pin_count"))
pitch = 2 * math.pi * PIN_R / PIN_N
if pitch <= BOSS_OD:
    raise ValueError(
        f"{PIN_N} bosses of {BOSS_OD} mm do not fit on a {PIN_R} mm pin "
        f"circle: pitch is only {pitch:.1f} mm")

# Built lying in the XY plane, pivot hole at the ORIGIN, bar running out along
# +X. That datum is deliberate: the assembly places hammers by rotating about
# the shaft axis and translating to the pin circle, so a hammer whose origin is
# its pivot needs no offset arithmetic at the assembly.
with BuildPart() as ham:
    with Locations((L / 2 - EDGE, 0, 0)):
        Box(L, W, T)
    # The boss, added BEFORE the bore so the bore goes through both at once and
    # leaves one continuous cylindrical bearing face rather than two stacked
    # ones with a seam in the middle.
    Cylinder(radius=BOSS_OD / 2, height=BOSS_L)
    # Through the plate and the boss together, for the same non-manifold reason
    # the keyways are cut through the bore void.
    Cylinder(radius=EYE_D / 2, height=BOSS_L * 3, mode=Mode.SUBTRACT)

# The boss-to-plate fillet, OPEN-QUESTIONS 69. S2 found the peak stress GROWING
# at this corner while it was sharp; the radius and its Kt are owned by
# rotor.pivot_boss_fillet_radius_mm. The boss overhangs the bar end by 1 mm, so
# each face's junction is two arcs rather than one circle.
junction = [e for e in ham.part.edges()
            if e.geom_type.name == "CIRCLE" and abs(e.radius - BOSS_OD / 2) < 1e-6
            and abs(abs(e.center().Z) - T / 2) < 1e-6]
if len(junction) != 4:
    raise RuntimeError(f"expected 4 boss-to-plate arcs, found {len(junction)}")
v_sharp = ham.part.volume
part = ham.part.fillet(FILLET_R, junction)
if part.volume <= v_sharp:
    raise RuntimeError("the boss fillet added no material")
V_PLATE = L * W * T
if part.volume >= V_PLATE + math.pi / 4 * BOSS_OD ** 2 * BOSS_L:
    raise RuntimeError("the eye bore removed nothing")
if len(part.solids()) != 1:
    raise RuntimeError("the boss did not fuse to the plate")
# The bearing face has to be the full boss length, or the bearing check in
# 03-CALCULATIONS/journal-bearing.md is sizing against a face that is not there.
bearing = max((f.area for f in part.faces()
               if f.geom_type.name == "CYLINDER"), default=0.0)
if bearing < math.pi * EYE_D * BOSS_L * 0.99:
    raise RuntimeError(
        f"bearing face is {bearing:.0f} mm2, short of the "
        f"{math.pi * EYE_D * BOSS_L:.0f} mm2 a {BOSS_L} mm bore should give")

out = EXPORTS / "hammer.step"
export_step(part, str(out), unit=Unit.MM)

# ── mass and inertia, which is what the model is actually for ───────────────
mass = part.volume * RHO
# About the ROTOR axis, not its own. build123d reports the inertia matrix about
# the part centroid, so the parallel axis term is added explicitly against the
# centroid's radius from the shaft centreline.
bb = part.bounding_box()
r_centroid = PIN_R + (bb.min.X + bb.max.X) / 2
i_own = part.matrix_of_inertia[2][2] * RHO           # kg.mm2 about its centroid
i_rotor = i_own + mass * r_centroid ** 2             # kg.mm2 about the shaft
n = int(spec("rotor.hammer_count"))

spec_mass = spec("rotor.hammer_mass_kg")
delta = (mass - spec_mass) / spec_mass * 100

print(f"  {L:.0f} x {W:.0f} x {T:.0f} mm flat bar, eye {EDGE:.0f} mm from the end")
print(f"  bossed eye {BOSS_OD:.0f} mm OD x {BOSS_L:.0f} mm, bored {EYE_D:.0f} mm "
      f"for a {(EYE_D - PIN_D) / 2:.0f} mm bush on a {PIN_D:.0f} mm pin")
print(f"  boss-to-plate fillet R{FILLET_R} mm, {(part.volume - v_sharp):.0f} mm3 added")
print(f"  bearing face {bearing:.0f} mm2, projected {PIN_D * BOSS_L:.0f} mm2")
print(f"  {int(spec('rotor.pin_count'))} bosses at {pitch:.0f} mm pitch on the "
      f"{PIN_R:.0f} mm pin circle, {pitch - BOSS_OD:.0f} mm apart")
print(f"  pin circle {PIN_R:.0f} mm -> tip radius {tip_r:.0f} mm, "
      f"swing circle {2 * tip_r:.0f} mm  PASS")
print(f"  swings in a {GAP:.0f} mm gap on a {BOSS_L:.0f} mm boss, "
      f"{GAP - BOSS_L:.0f} mm of side float")
print(f"  volume {part.volume:,.0f} mm3")
print(f"  mass   {mass:.4f} kg   against SPEC 43 {spec_mass:.4f} kg  "
      f"({delta:+.2f} percent)")
print(f"  centroid at radius {r_centroid:.1f} mm from the shaft axis")
print(f"  I about the rotor axis, one hammer  {i_rotor / 1e6:.5f} kg.m2")
print()
print(f"  {n} hammers: {n * mass:.2f} kg, I = {n * i_rotor / 1e6:.4f} kg.m2")
print(f"  plus the modelled disc stack 0.380 kg.m2 -> "
      f"{0.380 + n * i_rotor / 1e6:.4f} kg.m2")
print(f"  SPEC 47 flywheel.inertia_kg_m2 carries "
      f"{spec('flywheel.inertia_kg_m2'):.4f} kg.m2")
print(f"  -> {out}")
