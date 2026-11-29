"""Rotor disc stack, hammer mill.  Generated from params.json.

EVERY DIMENSION HERE IS status=assumed AND THAT IS DELIBERATE.

Two element files own the real numbers and both are OUT WITH GROUPMATES:

  - flywheel.md owns the rotor as a flywheel. params.json already records the
    configuration decision that the flywheel IS the rotor disc stack rather than
    a separate wheel, but the disc sizing that satisfies Cs is theirs.
  - journal-bearing.md owns the hammer pivot bushings, and therefore the hammer
    count and mass (SPEC 42 and 43).

So this is geometry to build an assembly on, not a result, and the paper may not
quote any of it. That is exactly the case the rule book's unfrozen-spec rule covers:
the script reads spec KEYS, so when a groupmate returns a real number the model
costs a re-run instead of a remodel.

WHAT IS NOT MODELLED: the hammers themselves. Their count, mass and profile all
follow journal-bearing.md. The pivot pin HOLES are cut, because the assembly
needs to show where they go and because their position follows from the swing
circle, which is fixed.

Note the 500 mm in rotor.diameter_mm is the hammer SWING circle, not the disc
diameter. Modelling a 500 mm disc would be wrong and would roughly triple the
rotor inertia.

Run:  .venv/bin/python 05-CAD/scripts/rotor_disc_stack.py
"""
import math

from build123d import (Align, Box, BuildPart, Cylinder, Locations, Mode, Unit,
                       export_step)

from _spec import EXPORTS, banner, spec

SWING_D = spec("rotor.diameter_mm")
DISC_D = spec("rotor.disc_diameter_mm")
DISC_T = spec("rotor.disc_thickness_mm")
DISC_N = int(spec("rotor.disc_count"))
SPACING = spec("rotor.disc_spacing_mm")
PIN_R = spec("rotor.pin_circle_radius_mm")
PIN_D = spec("rotor.pin_diameter_mm")
PIN_N = int(spec("rotor.pin_count"))
BORE = spec("rotor_shaft.diameter_mm")
KEY_W = spec("keys.section_w_mm")
KEY_DEPTH = spec("keys.section_t_mm") / 2

banner("rotor_disc_stack")

pack_width = (DISC_N - 1) * SPACING + DISC_T
if DISC_D >= SWING_D:
    raise ValueError(f"disc {DISC_D} mm is not smaller than the {SWING_D} mm swing circle")
if PIN_R + PIN_D / 2 > DISC_D / 2:
    raise ValueError(f"pin circle {PIN_R} mm falls outside the {DISC_D / 2} mm disc radius")

# Disc centres, symmetric about z = 0 so the stack can be placed on its centre.
z0 = -(pack_width - DISC_T) / 2
centres = [z0 + i * SPACING for i in range(DISC_N)]

with BuildPart() as stack:
    for zc in centres:
        with Locations((0, 0, zc)):
            Cylinder(radius=DISC_D / 2, height=DISC_T)
    # Shaft bore straight through the pack.
    Cylinder(radius=BORE / 2, height=pack_width * 2, mode=Mode.SUBTRACT)
    # Keyway. Extended through the bore void rather than stopped on its surface:
    # a face tangent to the bore is a non-manifold edge that passes a render and
    # fails the validity gate. Learned on the sheave.
    key_top = BORE / 2 + KEY_DEPTH
    with Locations((0, key_top / 2, 0)):
        Box(KEY_W, key_top, pack_width * 2, mode=Mode.SUBTRACT)
    # Hammer pivot pin holes, through every disc.
    for i in range(PIN_N):
        ang = 2 * math.pi * i / PIN_N
        with Locations((PIN_R * math.cos(ang), PIN_R * math.sin(ang), 0)):
            Cylinder(radius=PIN_D / 2, height=pack_width * 2, mode=Mode.SUBTRACT)

part = stack.part
V_SOLID = DISC_N * math.pi * (DISC_D / 2) ** 2 * DISC_T
if part.volume >= V_SOLID:
    raise RuntimeError("bore, keyway and pin holes removed nothing")

out = EXPORTS / "rotor_disc_stack.step"
export_step(part, str(out), unit=Unit.MM)

# Mass properties, which is what flywheel.md actually wants back from the model.
RHO = 7.85e-6                       # kg/mm3, steel
mass = part.volume * RHO
inertia_zz = part.matrix_of_inertia[2][2] * RHO   # kg.mm2
omega = 2 * math.pi * spec("rotor.speed_rpm") / 60

print(f"  {DISC_N} discs, {DISC_D:.0f} mm dia x {DISC_T:.0f} mm thick, "
      f"{SPACING:.0f} mm pitch")
print(f"  pack width {pack_width:.0f} mm, swing circle {SWING_D:.0f} mm")
print(f"  {PIN_N} pivot pin holes, {PIN_D:.0f} mm dia on a {PIN_R:.0f} mm radius")
print(f"  bore {BORE:.0f} mm with a {KEY_W:.0f} x {KEY_DEPTH:.0f} keyway")
print(f"  volume {part.volume / 1000:,.1f} cm3")
print(f"  mass   {mass:,.2f} kg   (discs only, NO hammers)")
print(f"  I_zz   {inertia_zz / 1e6:,.4f} kg.m2  (discs only)")
print(f"  KE at {spec('rotor.speed_rpm'):,} rev/min = "
      f"{0.5 * (inertia_zz / 1e6) * omega ** 2 / 1000:,.1f} kJ")
print(f"  -> {out}")
print()
print("  HANDS TO flywheel.md: the modelled disc stack alone gives the I above.")
print("  Hammers add to it at large radius and are not included, so treat this")
print("  as a LOWER BOUND on rotor inertia, not as the answer.")
