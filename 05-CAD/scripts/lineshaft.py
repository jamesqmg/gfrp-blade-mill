"""Line shaft, plain 30 mm.  Generated from params.json.

The shaft OPEN-QUESTIONS 55 found was missing. Three drives leave the motor
and an IEC 132M has one 38 x 80 mm shaft extension, which is one hub; the
driver sheave's hub is 60 mm of it. This shaft takes two of the three off the
motor and carries them itself, driven 1:1 from a second motor shaft extension.
See 03-CALCULATIONS/lineshaft.md.

Station datum z=0 at bearing A, matching lineshaft.md:

    z=0    bearing A
    55     feed sheave, 125 mm PD, 2 B-section grooves, driven 1:1 by the motor
    145    flat belt pulley, 224 mm, drives the classifier fan
    225    chain driver sprocket, 31 T, drives the countershaft
    280    bearing B

PLAIN 30 mm THROUGHOUT, sized on the ASME code at the worst corner of the
Km/Kt band (Khurmi Table 14.2), the same method rotor_shaft.py and
countershaft.py use. BENDING governs it, not torsion: the 1,009 N V-belt pull
that feeds this shaft is 4.5 times the chain pull it delivers.

NOTHING IS FUSED TO THIS SHAFT, as of 2026-09-15. The feed sheave and the flat
belt pulley used to be rim blanks fused on here. `flat_pulleys.py` has built
the real 224 mm arm pulley since 2026-09-10, so placing it would have put the
pulley in the model twice, the same duplicate SPRINT-PLAN A2 removes from the
countershaft. The sheave on this shaft is now the same `feed_sheave.step` that
sits on the motor, one part number used twice, and the sprocket was already
`sprockets.py`'s. The assembly places all three.

NO KEYWAY IS CUT. lineshaft.md sizes the key at 12 x 8 mm from Khurmi Table
13.1's 30 to 35 mm band and finds every hub clears by at least 11x, but the
same rule countershaft.py follows applies: the bores stay plain until a
fastening detail is owned. The key section is published in params.json.

BEARING ENVELOPES are `bearings.py`'s `lineshaft_6206`, placed by the assembly.

Run:  .venv/bin/python 05-CAD/scripts/lineshaft.py
"""
import math

from build123d import (Align, BuildPart, Cylinder, Mode, Unit,
                       export_step)

from _spec import spec_block, EXPORTS, banner, spec

D = spec("lineshaft.diameter_mm")
SPAN = spec("lineshaft.bearing_span_mm")
Z_SHEAVE = spec("lineshaft.sheave_station_mm")
Z_FLAT = spec("lineshaft.flat_pulley_station_mm")
Z_SPROCKET = spec("lineshaft.sprocket_station_mm")
SHEAVE_PD = spec("lineshaft.feed_vbelt_pd_mm")
SHEAVE_FACE = spec("lineshaft.feed_vbelt_face_mm")

banner("lineshaft")

# End allowances past each bearing, for a retaining nut or circlip. Geometry,
# not load-bearing, the same standing and the same 15 mm countershaft.py uses.
END = 15.0
length = SPAN + 2 * END
z_brg_a = END
z_brg_b = END + SPAN
z_sheave = END + Z_SHEAVE
z_flat = END + Z_FLAT
z_sprocket = END + Z_SPROCKET

with BuildPart() as shaft:
    Cylinder(radius=D / 2, height=length,
             align=(Align.CENTER, Align.CENTER, Align.MIN))

part = shaft.part
V_SHAFT_ONLY = math.pi * (D / 2) ** 2 * length
if len(part.solids()) != 1 or abs(part.volume - V_SHAFT_ONLY) > 1.0:
    raise RuntimeError(
        f"line shaft should be a plain {D} mm bar now its sheave and pulley are "
        f"separate parts: {part.volume:,.0f} mm3 against {V_SHAFT_ONLY:,.0f} mm3")
# The stations must land in the order lineshaft.md solved the beam in, and
# inside the bearings. A station that drifts outside the span turns a simply
# supported beam into an overhung one and every reaction in that file is wrong.
for label, z in (("sheave", z_sheave), ("flat pulley", z_flat),
                 ("sprocket", z_sprocket)):
    if not z_brg_a < z < z_brg_b:
        raise RuntimeError(
            f"{label} at z={z:.1f} mm is outside the bearing span "
            f"{z_brg_a:.1f} to {z_brg_b:.1f} mm; lineshaft.md solved this as a "
            f"simply supported beam with every element between the supports")
if not z_sheave < z_flat < z_sprocket:
    raise RuntimeError("stations are out of order against lineshaft.md")

out = EXPORTS / "lineshaft.step"
export_step(part, str(out), unit=Unit.MM)

# THE SHEAVE IS ONE PART USED TWICE, and it is exported from this file
# rather than getting its own script for that reason: at 1:1 the two sheaves
# of the feed drive are identical, so they are one part number used twice.
# sprockets.py already sets the precedent of one script owning a matched pair.
# Exported on its OWN datum, centred on its bore axis, so machine_assembly.py
# does not have to correct for a layout offset the way it had to for
# sprockets.step. That bug cost a session; not repeating its shape here.
#
# BORED, 2026-09-15. It was a solid disc, which was harmless while it sat on a
# motor extension nobody modelled and became a 31.10 cm3 clash the moment it
# was placed on this shaft. So it is TWO part numbers after all, identical but
# for the bore: this shaft's 30 mm, and the motor's NON-DRIVE-END extension.
# That was a 38 mm literal copied from the drive end until 2026-09-16, when the
# WEG W22 catalogue was read: the 132M NDE extension is 28j6 x 60, not 38.
# Grooves still not cut.
MOTOR_SHAFT_D = float(spec_block("power.motor.catalogue_reference")["shaft_nde_mm"]["diameter"])
# OUTSIDE DIAMETER, 2026-09-15. The blank stood at the 125 mm PITCH diameter
# while driver_sheave.py and driven_sheave.py stand at PD + 2a, so the first
# modelled feed V-belt sat 4.2 mm off both rims. Same rule as the main sheaves.
SHEAVE_OD = SHEAVE_PD + 2 * spec("vbelt.pitch_to_groove_top_a_mm")
sheaves = {}
for name, bore in (("feed_sheave", D), ("feed_sheave_motor", MOTOR_SHAFT_D)):
    with BuildPart() as sh:
        Cylinder(radius=SHEAVE_OD / 2, height=SHEAVE_FACE,
                 align=(Align.CENTER, Align.CENTER, Align.CENTER))
        solid_v = sh.part.volume
        Cylinder(radius=bore / 2, height=SHEAVE_FACE * 3,
                 align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
    if sh.part.volume >= solid_v - 1.0:
        raise RuntimeError(f"{name}: the {bore} mm bore removed nothing")
    export_step(sh.part, str(EXPORTS / f"{name}.step"), unit=Unit.MM)
    sheaves[name] = sh.part
sheave_part = sheaves["feed_sheave"]
out_sheave = EXPORTS / "feed_sheave.step"

bb = part.bounding_box()
print(f"  diameter {D:.0f} mm, length {length:.1f} mm, bearing span {SPAN:.0f} mm")
print("  stations along the shaft:")
for label, z in (("bearing A", z_brg_a), ("feed sheave (125 PD, 2 groove)", z_sheave),
                 ("flat belt pulley (224)", z_flat),
                 ("chain sprocket (31 T, in sprockets.py)", z_sprocket),
                 ("bearing B", z_brg_b)):
    print(f"    {label:<40} z = {z:6.1f} mm")
print(f"  check: A to B = {z_brg_b - z_brg_a:.1f} mm against span {SPAN} mm")
print("  plain bar: feed sheave, flat pulley and sprocket are separate parts")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel 7.85 g/cm3")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
print(f"  feed sheave, bored {D:.0f} mm here and {MOTOR_SHAFT_D:.0f} mm for the motor NDE, exported")
print(f"  separately and centred on its own bore axis: {SHEAVE_PD:.0f} mm PD, "
      f"{SHEAVE_FACE:.0f} mm face,")
print(f"  {sheave_part.volume * 7.2e-6:,.2f} kg at cast iron 7.2 g/cm3")
print(f"  -> {out_sheave}")
