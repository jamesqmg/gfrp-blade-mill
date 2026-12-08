"""Chamber mounting brackets.  Generated from params.json.

BUILT IN MACHINE COORDINATES, like frame.py, chamber.py and chute.py.

CLOSES OPEN-QUESTIONS 16. Until this file existed, 59.8 kg of chamber, screen
and chute hung in the frame bay with nothing holding it, and the interference
test could not see the problem because a part that touches nothing clashes with
nothing.

WHAT THE BRACKET IS, three pieces, and every one of them is the size it is for a
reason that is written down in 03-CALCULATIONS/chamber-mounting.md:

    post    an OFFCUT of the frame's own 75 x 75 x 5 rail, standing on that
            rail, footprint matching it exactly so it welds along both edges
    arm     a 12 mm plate across the post top, reaching out in Y to the
            chamber end plate
    cleat   a 12 mm plate standing on the arm, bolted flat to the end plate
            with four M12

THE POST IS A CLOSED SECTION AND THAT IS THE WHOLE POINT. This bracket was first
drawn with a 12 mm flat plate web. It passed every strength check by more than
thirty times and its mount natural frequency was 57.3 Hz against a 58.67 Hz
running speed, which is 0.98x and the worst value that ratio can take. A plate
is stiff in one direction and soft in the other, and the soft one is across the
machine. A square tube has no soft direction. See pass 5 of the calculation.

WHY IT ATTACHES ABOVE THE ROTOR AXIS AND NOT BELOW IT. The chute is a shroud
and its end walls cover the whole lower half of each chamber end plate, from the
knuckle up to the horizontal joint at Z = 950. There is no exposed chamber below
the axis to bolt to. The frame, meanwhile, stops 60 mm BELOW the axis at the
bearing cross rails. So the bracket has to rise and reach at the same time, and
that is why it is a knee rather than a foot. The chute decided the shape of this
part, not preference.

THE BOLT HOLES ARE CUT FROM THE SAME KEYS THE CHAMBER USES. chamber.py bores the
matching clearance holes in its end plates off chamber_mount.bolt_*, so the two
parts line up by construction rather than by coincidence. Same discipline as the
chute's shaft notch, which is bored to the chamber's own penetration key.

TWO JOINT TYPES, ONE EACH, AND IT IS A MAINTENANCE DECISION. The post is WELDED
to the rail and the cleat is BOLTED to the chamber, so the bracket stays with
the frame and the chamber lifts straight out once sixteen bolts come off. That
is the same withdrawal path OPEN-QUESTIONS 17 needs for the screen, which is a
wear part.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python chamber_mount.py
"""
import math

from build123d import (Box, BuildPart, Cylinder, Location, Locations, Mode,
                       Unit, export_step)

from _spec import EXPORTS, banner, spec

CL = spec("frame.rotor_centreline_height_mm")
SWING_R = spec("rotor.diameter_mm") / 2
R_O = SWING_R + spec("chamber.tip_clearance_mm") + spec("chamber.wall_thickness_mm")
W_IN = spec("chamber.internal_width_mm")
C_WALL = spec("chamber.end_plate_thickness_mm")
STATIONS = spec("rotor_shaft.stations_mm")
M_O = float(spec("frame.main_member.outer_mm"))
M_W = float(spec("frame.main_member.wall_mm"))
BRG = spec("bearings.envelopes")
CHUTE_T = spec("chute.wall_thickness_mm")

N_BR = spec("chamber_mount.bracket_count")
X_B = spec("chamber_mount.bracket_x_offset_mm")
POST_H = spec("chamber_mount.post_height_mm")
T_PL = spec("chamber_mount.plate_thickness_mm")
CLEAT_W = spec("chamber_mount.cleat_width_mm")
CLEAT_H = spec("chamber_mount.cleat_height_mm")
GAP = spec("chamber_mount.chute_clearance_mm")
N_BOLT = spec("chamber_mount.bolts_per_bracket")
GAUGE = spec("chamber_mount.bolt_gauge_x_mm")
PITCH = spec("chamber_mount.bolt_pitch_z_mm")
BOLT_D = 12.0
HOLE_D = BOLT_D + 1.0                      # clearance hole
RHO = 7.85e-6

banner("chamber_mount")

# ── the datums this part hangs off, all rebuilt rather than copied ──────────
Y_C = STATIONS["rotor_centre"]
Y_PLATE = (Y_C - W_IN / 2 - C_WALL, Y_C + W_IN / 2 + C_WALL)   # end plate faces
RAILS = (STATIONS["bearing_A"], STATIONS["bearing_B"])
PEDESTAL_TOP = CL - BRG["station_A_6409"]["OD_mm"] / 2
RAIL_TOP = PEDESTAL_TOP - M_O / 2 + M_O / 2                    # rail top face
Y_CHUTE = (Y_PLATE[0] - CHUTE_T, Y_PLATE[1] + CHUTE_T)         # chute end walls

ARM_Z0 = CL + GAP
ARM_Z1 = ARM_Z0 + T_PL
CLEAT_Z0, CLEAT_Z1 = ARM_Z1, ARM_Z1 + CLEAT_H
BOLT_Z = (CLEAT_Z0 + (CLEAT_H - PITCH) / 2, CLEAT_Z0 + (CLEAT_H + PITCH) / 2)

# ── everything that has to close before a solid is built ────────────────────
if abs((ARM_Z0 - RAIL_TOP) - POST_H) > 1e-9:
    raise ValueError(
        f"post_height_mm is {POST_H} but the gap from the rail top face at "
        f"Z {RAIL_TOP:.1f} to the arm underside at Z {ARM_Z0:.1f} is "
        f"{ARM_Z0 - RAIL_TOP:.1f} mm. One of them moved without the other.")
if ARM_Z0 <= CL:
    raise ValueError(
        f"arm underside at Z {ARM_Z0:.1f} is not above the chute's top edge at "
        f"Z {CL:.0f}; the bracket would cut the shroud")
for zb in BOLT_Z:
    for sx in (-1, 1):
        r = math.hypot(X_B + sx * GAUGE / 2, zb - CL)
        if R_O - r < 1.5 * HOLE_D:
            raise ValueError(
                f"bolt at r = {r:.1f} mm leaves {R_O - r:.1f} mm of edge on a "
                f"{R_O:.0f} mm end plate, under the {1.5 * HOLE_D:.1f} mm margin")
if CLEAT_W < GAUGE + 3 * HOLE_D:
    raise ValueError(f"{CLEAT_W} mm cleat cannot carry a {GAUGE} mm gauge with edges")


def bracket(rail_y: float, plate_y: float, x_b: float):
    """One bracket, in machine coordinates.

    plate_y is the chamber end plate face this one bolts to; the sign of
    (plate_y - rail_y) is what mirrors the A-side and B-side brackets, so
    nothing here is written twice.
    """
    s = 1.0 if plate_y > rail_y else -1.0
    post_y0, post_y1 = rail_y - M_O / 2, rail_y + M_O / 2
    arm_near = rail_y - s * M_O / 2                 # arm runs from the far post
    arm_far = plate_y                               # face to the chamber
    cleat_y0, cleat_y1 = plate_y - s * T_PL, plate_y

    with BuildPart() as b:
        # post, a length of the rail's own section, hollow like the rail
        with Locations((x_b, rail_y, RAIL_TOP + POST_H / 2)):
            Box(M_O, M_O, POST_H)
            Box(M_O - 2 * M_W, M_O - 2 * M_W, POST_H * 2, mode=Mode.SUBTRACT)
        # arm across the post top, reaching out to the end plate
        with Locations((x_b, (arm_near + arm_far) / 2, (ARM_Z0 + ARM_Z1) / 2)):
            Box(CLEAT_W, abs(arm_far - arm_near), T_PL)
        # cleat, standing on the arm, its outer face ON the end plate
        with Locations((x_b, (cleat_y0 + cleat_y1) / 2, (CLEAT_Z0 + CLEAT_Z1) / 2)):
            Box(CLEAT_W, T_PL, CLEAT_H)
    part = b.part

    # four M12 clearance holes through the cleat, along Y
    for zb in BOLT_Z:
        for sx in (-1, 1):
            part = part - Cylinder(HOLE_D / 2, 4 * T_PL, rotation=(-90, 0, 0)) \
                .located(Location((x_b + sx * GAUGE / 2, plate_y, zb)))

    if len(part.solids()) != 1:
        raise RuntimeError(
            f"bracket came apart into {len(part.solids())} solids; post, arm "
            f"and cleat are meant to overlap into one weldment")
    return part, (post_y0, post_y1)


brackets = []
spans = []
for rail_y, plate_y in zip(RAILS, Y_PLATE):
    for sx in (-1, 1):
        p, span = bracket(rail_y, plate_y, sx * X_B)
        brackets.append(p)
        spans.append(span)

if len(brackets) != N_BR:
    raise RuntimeError(f"built {len(brackets)} brackets, spec says {N_BR}")

mount = brackets[0]
for p in brackets[1:]:
    mount = mount + p

out = EXPORTS / "chamber_mount.step"
export_step(mount, str(out), unit=Unit.MM)

# TWO EXPORTS, and the second one is what gets drawn. All four brackets are
# identical apart from being mirrored, so a detail sheet of the set would draw
# the same part four times and dimension none of them clearly. The single
# bracket is the drawing; the set is what the assembly imports. Same split as
# the screen's real-and-envelope pair, for a different reason.
one = EXPORTS / "chamber_mount_bracket.step"
export_step(brackets[0], str(one), unit=Unit.MM)

# ── the clearances that are NOT checked by the interference test ────────────
# A part that touches nothing clashes with nothing, so the two gaps that keep
# this bracket out of the chute are printed rather than left to the assembly.
post_to_chute = Y_CHUTE[0] - (RAILS[0] + M_O / 2)
arm_over_chute = ARM_Z0 - CL

mass = mount.volume * RHO
bb = mount.bounding_box()

print(f"  {len(brackets)} brackets, at X = +/-{X_B:.0f} mm on rails Y = "
      f"{RAILS[0]:.1f} and {RAILS[1]:.1f}")
print(f"  post {M_O:.0f} x {M_O:.0f} x {M_W:.0f} SHS, {POST_H:.0f} mm long, "
      f"an offcut of frame.main_member")
print(f"  arm and cleat {T_PL:.0f} mm plate, {CLEAT_W:.0f} mm wide")
print(f"  {N_BOLT} x M{BOLT_D:.0f} per bracket, gauge {GAUGE:.0f} mm, "
      f"pitch {PITCH:.0f} mm")
print()
print("  THE VERTICAL STACK, and it is entirely made of other people's numbers")
print(f"    rail top face      Z = {RAIL_TOP:>7.1f}   frame.py, bearing OD stack")
print(f"    arm underside      Z = {ARM_Z0:>7.1f}   rotor axis + "
      f"{GAP:.0f} mm chute clearance")
print(f"    cleat foot         Z = {CLEAT_Z0:>7.1f}")
print(f"    bolts              Z = {BOLT_Z[0]:>7.1f} and {BOLT_Z[1]:.1f}")
print(f"    cleat crown        Z = {CLEAT_Z1:>7.1f}   the tilting edge in Khurmi 11.20")
print()
print("  BOLT EDGE DISTANCE ON A 286 mm END PLATE")
for zb in BOLT_Z:
    for sx in (-1, 1):
        bx = X_B + sx * GAUGE / 2
        r = math.hypot(bx, zb - CL)
        print(f"    X {bx:>6.1f}, Z {zb:>7.1f}  ->  r {r:6.1f}, edge "
              f"{R_O - r:5.1f} mm against {1.5 * HOLE_D:.1f}   PASS")
print()
print("  CLEARANCES THE INTERFERENCE TEST CANNOT PROVE")
print(f"    post face to chute end wall   {post_to_chute:.1f} mm in Y")
print(f"    arm underside over the chute  {arm_over_chute:.1f} mm in Z")
print(f"    Both are gaps, and a gap and a clash both read as 0.00 cm3 in an")
print(f"    intersection. machine_assembly.py grows the bracket and proves the")
print(f"    cleat face is IN CONTACT with the end plate, which is the one")
print(f"    contact this part is supposed to make.")
print()
print(f"  volume {mount.volume / 1000:,.0f} cm3, mass {mass:,.1f} kg "
      f"({mass / len(brackets):.2f} kg each)")
print(f"  bbox {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm, "
      f"{len(mount.solids())} solids")
print()
print(f"  This carries {spec('chamber_mount.supported_mass_kg'):.1f} kg dead and is sized on "
      f"171.0 kg plugged.")
print(f"  Governing check was the mount frequency, "
      f"{spec('chamber_mount.mount_frequency_Hz'):.0f} Hz against a")
print(f"  {spec('rotor.speed_rpm') / 60:.2f} Hz running speed. Strength never had a vote:")
print(f"  see 03-CALCULATIONS/chamber-mounting.md.")
print(f"  -> {out}")
print(f"  -> {one}    one bracket, 4 off, for the detail sheet")
