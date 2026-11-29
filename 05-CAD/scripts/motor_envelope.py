"""Motor envelope.  A block, not a model, per SPRINT-PLAN.md section 4 row 7.

REBUILT 2026-09-16 from the catalogue, closing OPEN-QUESTIONS 74. Every
dimension below now comes from `power.motor.catalogue_reference.dimensions_mm`,
which is the WEG W22 section 16 row for frame 132M, read off the PDF. What was
here before were rough multiples of the shaft height, and all three were wrong
in the same direction: the body is 410 mm long not 264, 271 mm across not 158,
and 266 mm tall not 132. The old block stopped at the shaft centreline, so it
modelled the bottom half of the motor and the clash sweep never saw the top.

The second shaft extension is modelled too. It carries the feed V-belt
(lineshaft.md), it is 28j6 x 60 and not the 38 the sheave was once bored to,
and a drive that is not modelled cannot clash.

THIS IS STILL AN ENVELOPE. It is a solid barrel on a solid foot block where a
real motor is a frame, a stator, a rotor and a great deal of air, so ITS VOLUME
IS NOT ITS MASS: solid it comes to about 193 kg where the catalogue motor is
78. Every consumer takes the mass from `performance_50Hz_4pole.approx_mass_kg`
instead, and S4_frame.py says so where it loads it.

Run:  .venv/bin/python 05-CAD/scripts/motor_envelope.py
"""
from build123d import (Align, Box, BuildPart, Cylinder, Locations, Mode, Unit,
                       export_step)

from _spec import EXPORTS, banner, spec_block

# spec_block, not spec: the catalogue block publishes many dimensions under one
# key and carries its own citation_status, the same way lineshaft.py reads it.
CAT = spec_block("power.motor.catalogue_reference")
DIM = CAT["dimensions_mm"]
DE, NDE = CAT["shaft_de_mm"], CAT["shaft_nde_mm"]
MASS_KG = float(CAT["performance_50Hz_4pole"]["approx_mass_kg"])

H = float(DIM["H"])                 # shaft centre height, and the frame designation
LENGTH = float(DIM["body_length_mm"])   # L - E, see BODY_LENGTH_IS_DERIVED
WIDTH = float(DIM["AC"])            # frame outside diameter, across the body
HEIGHT = float(DIM["HC"])           # foot underside to the top of the frame
RHO = 7.85e-6                       # kg/mm3, only to show what the brick would weigh

banner("motor_envelope")

# THE SHAFT ALIGNMENT WAS WRONG AND HAD BEEN SINCE THE FILE WAS WRITTEN, found
# 2026-09-16 when machine_assembly.py's motor station assert came out 40 mm off
# the hand figure. The old line paired align=(Align.MIN, CENTER, CENTER) with
# rotation=(0, 90, 0) on the belief that MIN would seat the stub's root on the
# body face. It does not: align is applied in the cylinder's OWN frame, where
# the axis is local Z and X is a radial direction, so Align.MIN on X pushed the
# stub sideways by one radius and left the AXIS centred on its location. The
# rotation then turned that into a stub straddling the body face, projecting
# only half its length and sitting two radii BELOW the shaft centreline.
#
# So the model carried a 38 mm drive shaft reaching 30 mm out of a motor
# instead of 80, at Z = CL - 38. Nothing could catch it: the sheave is placed
# from the sheave's own station, not from the shaft it sits on, so the two were
# never required to meet. It is the same family as OPEN-QUESTIONS 55, a part
# correctly placed against a feature that was not where the model said.
#
# Aligned along the axis instead: (CENTER, CENTER, MIN) makes the cylinder run
# from its location along +Z for its full length, radially centred, and the
# rotation then lays that on +X or -X.
# THE BODY IS A CYLINDER, NOT A BRICK, and the difference is not cosmetic. A
# W22 frame is a ribbed cylinder of diameter AC sitting on two feet, and the
# catalogue says so twice over: HC, the height over the frame, is 266, which is
# H + 134, so the frame reaches 134 mm above the shaft axis and AC/2 = 135.5
# across it. A BOX of those dimensions puts steel in the four top corners where
# a real motor has air, and those corners are not idle space here: frame.py's
# countershaft knee passes diagonally over this motor, and a boxed envelope
# CLASHED with it by 34 cm3 at the +X upper corner while the real machine has
# 27 mm of clearance. The fix is to model the motor, not to raise the knee.
#
# Radius is taken as HC - H = 134 rather than AC / 2 = 135.5, because AC/2 is
# larger than the shaft height and a true cylinder of it would pass 3.5 mm
# BELOW the foot plane. HC is the catalogue's own height over the frame and the
# two disagree by the flats the feet are cast onto.
BODY_R = HEIGHT - H
with BuildPart() as motor:
    # frame barrel, axis along local X at the shaft height
    with Locations((0, 0, H)):
        Cylinder(radius=BODY_R, height=LENGTH, rotation=(0, 90, 0))
    # everything below the foot plane belongs to the feet, not the barrel
    Box(LENGTH * 2, WIDTH * 2, 2 * BODY_R, align=(Align.CENTER, Align.CENTER, Align.MAX),
        mode=Mode.SUBTRACT)
    # the feet and their brackets, as one block under the shaft line. Dimension
    # B is the foot centres along the motor and A is across, so the block spans
    # BB (the overall foot length) by A plus a pad each side.
    Box(float(DIM["BB"]), float(DIM["A"]) + 2 * float(DIM["HA"]), H,
        align=(Align.CENTER, Align.CENTER, Align.MIN))
    # Drive end, +X: the sheave that drives the rotor seats here.
    with Locations((LENGTH / 2, 0, H)):
        Cylinder(radius=float(DE["diameter"]) / 2, height=float(DE["length"]),
                 rotation=(0, 90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))
    # Non-drive end, -X: the feed V-belt sheave seats here.
    with Locations((-LENGTH / 2, 0, H)):
        Cylinder(radius=float(NDE["diameter"]) / 2, height=float(NDE["length"]),
                 rotation=(0, -90, 0), align=(Align.CENTER, Align.CENTER, Align.MIN))

part = motor.part
out = EXPORTS / "motor_envelope.step"
export_step(part, str(out), unit=Unit.MM)

bb = part.bounding_box()
print(f"  WEG W22 frame 132M, catalogue dimensions (bib wegW22, section 16)")
print(f"  body {LENGTH:.0f} long, {2 * BODY_R:.0f} dia barrel to {HEIGHT:.0f} tall (L-E, AC {WIDTH:.0f}, HC)")
print(f"  shaft centre height {H:.0f} mm, foot centres {DIM['A']:.0f} across "
      f"x {DIM['B']:.0f} along")
print(f"  drive end {DE['diameter']:.0f}{DE['fit']} x {DE['length']:.0f} mm, "
      f"non-drive end {NDE['diameter']:.0f}{NDE['fit']} x {NDE['length']:.0f} mm")
print(f"  overall length over both shafts {bb.size.X:.0f} mm "
      f"(catalogue L {DIM['L']:.0f} over the drive end alone)")
print(f"  NOT MODELLED: the terminal box, HD {DIM['HD']:.0f} mm overall, "
      f"{DIM['HD'] - HEIGHT:.0f} mm above this body")
print(f"  mass: {MASS_KG:.0f} kg from the catalogue. The solid brick would be "
      f"{part.volume * RHO:,.0f} kg and that number is never used")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
