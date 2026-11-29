"""Spacer sleeve, one of three.  Generated from params.json.

These sit on the shaft between the rotor discs and are what actually sets the
disc pitch: the end nuts clamp discs and sleeves into one column, and the gap the
hammers swing in is the sleeve length. params.json carried a note for two weeks
saying they were trivial once the stack was fixed and belonged on the bill of
materials. Both were true, and neither is a reason to leave a real part unmodelled
once the stack IS fixed.

Nothing here is a free choice except the outside diameter:

    length  = disc_spacing_mm - disc_thickness_mm   the gap the hammers swing in
    count   = disc_count - 1                        one per inter-disc gap
    bore    = rotor_shaft.diameter_mm               it is a sleeve on the shaft
    OD      = rotor.spacer_od_mm                    design input, 70 mm

THE KEYWAY SLOT IS NOT DECORATION. keys.rotor_key_length_mm is 147 mm, one
continuous key running the whole hub, so the key passes UNDER these sleeves.
A plain sleeve would foul it. The slot here is a clearance, not a fit: it takes
the key section width plus a clearance and the full key height, because nothing
is meant to be driven through this joint. The sleeves are clamped, not keyed.

END COLLARS outboard of the first and last disc are NOT modelled. They are part
of the retaining arrangement, which is a fastening decision the shaft script also
defers, and they are dimensioned by whatever nut and washer are selected.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python spacer_sleeve.py
"""
import math

from build123d import (Align, Box, BuildPart, Cylinder, Locations, Mode, Unit,
                       export_step)

from _spec import EXPORTS, banner, spec

OD = spec("rotor.spacer_od_mm")
LEN = spec("rotor.spacer_length_mm")
N = int(spec("rotor.spacer_count"))
BORE = spec("rotor_shaft.diameter_mm")
KEY_W = spec("keys.section_w_mm")
KEY_T = spec("keys.section_t_mm")
DISC_D = spec("rotor.disc_diameter_mm")
RHO = 7.85e-6

banner("spacer_sleeve")

KEY_CLEARANCE = 1.0                  # per side, so the sleeve never drives the key

if OD <= BORE:
    raise ValueError(f"spacer OD {OD} mm is not larger than the {BORE} mm bore")
if OD >= DISC_D:
    raise ValueError(f"spacer OD {OD} mm fouls the {DISC_D} mm disc")

# Built symmetric about z = 0 so the assembly places it on a gap centreline.
with BuildPart() as sleeve:
    Cylinder(radius=OD / 2, height=LEN)
    Cylinder(radius=BORE / 2, height=LEN * 2, mode=Mode.SUBTRACT)
    # Keyway clearance. Cut from the bore surface OUTWARD, and deliberately
    # started inside the bore void rather than tangent to it: a face landing
    # exactly on the bore is a non-manifold edge that renders correctly and
    # fails the validity gate. That failure was found on the sheave and the
    # same mistake is available here.
    slot_w = KEY_W + 2 * KEY_CLEARANCE
    slot_top = BORE / 2 + KEY_T / 2 + KEY_CLEARANCE
    with Locations((0, slot_top / 2, 0)):
        Box(slot_w, slot_top, LEN * 2, mode=Mode.SUBTRACT)

part = sleeve.part
V_ANNULUS = math.pi * ((OD / 2) ** 2 - (BORE / 2) ** 2) * LEN
if part.volume >= V_ANNULUS:
    raise RuntimeError("keyway clearance slot removed nothing")

out = EXPORTS / "spacer_sleeve.step"
export_step(part, str(out), unit=Unit.MM)

mass = part.volume * RHO
i_own = part.matrix_of_inertia[2][2] * RHO           # kg.mm2, on the shaft axis

print(f"  {OD:.0f} mm OD x {BORE:.0f} mm bore x {LEN:.0f} mm long")
print(f"  clamping face {(OD - BORE) / 2:.1f} mm wide on each disc")
print(f"  keyway clearance {KEY_W + 2 * KEY_CLEARANCE:.0f} mm wide, "
      f"{KEY_CLEARANCE:.1f} mm per side on a {KEY_W:.0f} mm key")
print(f"  volume {part.volume:,.0f} mm3   mass {mass:.3f} kg each")
print(f"  {N} sleeves: {N * mass:.2f} kg, I = {N * i_own / 1e6:.5f} kg.m2")
print(f"  I is {N * i_own / 1e6 / spec('flywheel.inertia_kg_m2') * 100:.2f} "
      f"percent of SPEC 47, which is why SPEC 47 excludes them")
print(f"  stack column check: {N} x {LEN:.0f} sleeve + "
      f"{N + 1} x {spec('rotor.disc_thickness_mm'):.0f} disc = "
      f"{N * LEN + (N + 1) * spec('rotor.disc_thickness_mm'):.0f} mm, "
      f"against a {spec('keys.rotor_key_length_mm'):.0f} mm rotor key")
print(f"  -> {out}")
