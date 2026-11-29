"""Chain guard.  Generated from params.json.

Encloses the roller chain, driver to driven sprocket. Lecture 5 slide 33
requires an enclosed chain case regardless of speed or duty, which is a
guarding requirement rather than a sizing one, so this part exists because
hazards.md requires SOMETHING here, not because a calculation dimensions it.

A plain rectangular shell bounding both sprockets and the chain run, with
margin. Not a fitted dog-bone guard: the shape is a placeholder for the
enclosure requirement, and the requirement is what matters, not the profile.

TWO SHAFTS PASS THROUGH IT, and until 2026-09-10 neither had a hole. A chain
guard is a closed box with the chain inside, so both the driving and the driven
shaft have to cross a wall to reach their sprockets. The shell was cut as a
plain box-minus-box, which enclosed the chain and the shafts along with it.
machine_assembly.py's interference sweep is what found it: 2.83 cm3 of
countershaft x guarding, in two 2 mm slivers at exactly the wall thickness,
which is the signature of a shaft passing through sheet rather than a part
being in the wrong place. Read as a footprint problem at first; it is not, and
growing the frame left it untouched.

ORIENTATION CONVENTION, relied on by machine_assembly.py: local -X is the
DRIVER end (the small 31-tooth sprocket) and local +X is the DRIVEN end (the
countershaft, the 124-tooth sprocket). The driver is now the LOWER of the two:
since OPEN-QUESTIONS 55 the chain runs UP from the line shaft to the
countershaft, where it used to run DOWN from the motor. machine_assembly.py
therefore rotates this part -90 about Y, mapping local -X onto machine -Z. It
rotated +90 until 2026-09-10 and that was correct while the driver was on top.
If that rotation changes again these two holes swap and the smaller one lands
on the larger shaft.

THE BOX IS NOT CENTRED ON THE SHAFT MIDPOINT, and machine_assembly.py has to
know it. The two ends wrap sprockets of different size, so the box centre sits
`axis_offset` = (driven_r - driver_r)/2 toward the driven end of the midpoint.

Run:  .venv/bin/python 05-CAD/scripts/guarding.py
"""
from build123d import (Align, Axis, Box, BuildPart, Cylinder, Locations, Mode,
                       Unit, export_step)

from _spec import EXPORTS, banner, spec, spec_block

CENTRES = spec("drives.roller_chain.centre_distance_mm")
DRIVER_PD = spec("drives.roller_chain.driver_pd_mm")
DRIVEN_PD = spec("drives.roller_chain.driven_pd_mm")
PITCH = spec("drives.roller_chain.pitch_mm")
DRIVEN_SHAFT_D = spec("countershaft.diameter_mm")
DRIVER_SHAFT_D = spec("lineshaft.diameter_mm")   # the driver has been on the line shaft since OQ55

banner("guarding")

# Free clearance margins and wall, not spec keys: the enclosure requirement is
# real, the exact margin is a fitting detail no element file owns.
MARGIN = 25.0
WALL_T = 2.0
SHAFT_CLEARANCE = 10.0   # radial, around each shaft where it crosses a wall
SPROCKET_THICKNESS = 3 * PITCH   # matches sprockets.py's own placeholder
# THE SIDE WALLS SIT CLOSER THAN THE ENDS, changed 2026-09-15. The line shaft's
# bearing B stands lineshaft.bearing_span - sprocket_station = 55 mm from the
# chain plane, and its pedestal is 50 mm square, so a wall 25 mm off the sprocket
# face ran 15 mm into the pedestal once the superstructure put one there. 12 mm
# still clears a No. 25 chain's side plates. Free fitting value, stated.
DEPTH_MARGIN = 12.0

# SIZED TO THE TWO SPROCKETS IT ACTUALLY WRAPS, corrected 2026-09-10. This
# used to take max(driver, driven) at BOTH ends, which made a symmetric box
# 582 mm long around a 31-tooth sprocket at one end and a 124-tooth at the
# other. 94 mm of that was air wrapped around nothing, and it was the 94 mm
# that would not fit between the frame's bottom rail and the motor mount
# once OPEN-QUESTIONS 55 moved the chain onto the line shaft. Still a plain
# rectangle rather than a fitted dog-bone: the enclosure requirement is what
# matters, but the box should at least be the size of what it encloses.
driver_r = DRIVER_PD / 2
driven_r = DRIVEN_PD / 2
length = CENTRES + driver_r + driven_r + 2 * MARGIN
# The box is no longer centred on the midpoint between the two shafts, because
# the two ends are no longer the same size. Local -X is the DRIVER end.
axis_offset = (driven_r - driver_r) / 2
height = DRIVEN_PD + 2 * MARGIN
depth = SPROCKET_THICKNESS + 2 * DEPTH_MARGIN

DRIVER_HOLE_D = DRIVER_SHAFT_D + 2 * SHAFT_CLEARANCE
# The countershaft wall is crossed by the TORQUE LIMITER'S HUB, not the bare
# shaft, since the 124T sprocket became its centre member (OPEN-QUESTIONS 47).
# Sized to the 50 mm shaft hole it clashed 2.71 cm3 with the 65 mm hub.
DRIVEN_HOLE_D = spec_block("countershaft.torque_limiter")["DH_mm"] + 2 * SHAFT_CLEARANCE

with BuildPart() as guard:
    Box(length, depth, height, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    Box(length - 2 * WALL_T, depth - 2 * WALL_T, height - 2 * WALL_T,
        align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
    # Shaft pass-throughs, one at each sprocket centre, bored right through
    # both walls. Cut oversize on purpose: this is a clearance hole in sheet,
    # not a bearing seat, and nothing in the guard locates either shaft.
    for x_local, hole_d in ((-CENTRES / 2 - axis_offset, DRIVER_HOLE_D),
                            (CENTRES / 2 - axis_offset, DRIVEN_HOLE_D)):
        with Locations((x_local, 0, 0)):
            Cylinder(radius=hole_d / 2, height=depth,
                     rotation=(-90, 0, 0), mode=Mode.SUBTRACT)

part = guard.part
if part.volume >= length * depth * height:
    raise RuntimeError("guard shell cut removed nothing")
# Each hole must actually reach through BOTH walls, not dimple one of them.
# A hole cut short leaves the shell watertight and the clash still present,
# which is exactly the state this part was in before today.
for face_y in (-depth / 2, depth / 2):
    pierced = [f for f in part.faces().filter_by(Axis.Y)
               if abs(f.center().Y - face_y) < 1e-6]
    open_area = sum(f.area for f in pierced)
    solid_area = length * height
    bored = solid_area - open_area
    expected = 3.14159265 / 4 * (DRIVER_HOLE_D ** 2 + DRIVEN_HOLE_D ** 2)
    if abs(bored - expected) > 1.0:
        raise RuntimeError(
            f"wall at y={face_y:.1f} mm is missing {expected - bored:.0f} mm2 "
            f"of the {expected:.0f} mm2 the two shaft holes should have opened; "
            f"a shaft would still cut through it")

out = EXPORTS / "guarding.step"
export_step(part, str(out), unit=Unit.MM)

bb = part.bounding_box()
print("  chain guard, lecture 5 slide 33 enclosure requirement")
print(f"  encloses centre distance {CENTRES:.0f} mm, driver {driver_r:.1f} mm "
      f"radius and driven {driven_r:.1f} mm")
print(f"  shaft axes sit {axis_offset:.1f} mm off the box centre, because the "
      f"two ends differ")
print(f"  shell {length:.0f} x {depth:.0f} x {height:.0f} mm, wall {WALL_T:.1f} mm, "
      f"margin {MARGIN:.0f} mm (fitting details, not spec keys)")
print(f"  shaft holes, both walls: driver {DRIVER_HOLE_D:.0f} mm dia for a "
      f"{DRIVER_SHAFT_D:.0f} mm line shaft, driven {DRIVEN_HOLE_D:.0f} mm dia "
      f"for the {DRIVEN_SHAFT_D:.0f} mm countershaft")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel 7.85 g/cm3")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
