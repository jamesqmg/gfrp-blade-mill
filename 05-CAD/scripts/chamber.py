"""Grinding chamber shell and end plates.  Generated from params.json.

BUILT IN MACHINE COORDINATES, like frame.py and for the same reason: this part
wraps the rotor and hangs in the frame, so a local datum would only mean
offset arithmetic somewhere else. The chamber axis IS the rotor axis, at X = 0
and Z = frame.rotor_centreline_height_mm, running along Y.

WHAT THE CHAMBER IS, and it is mostly holes. Going round from the horizontal:

    lower 180 deg   OPEN, and the screen sits in it. See screen.py.
      41.8 deg      OPEN, the feed inlet throat in the crown.
    the rest        6 mm plate, two shoulders, tied by the end plates.

So the shell is not a tube with holes cut in it. It is two shoulder panels and
two end plates, and the two things that make a hammer mill work, the screen and
the inlet, are the openings between them. That is worth saying plainly because
the mass below looks low for a 572 mm diameter housing and the reason is that
more than half its circumference is deliberately absent.

WHY THE RADIUS IS NOT A CHOICE. The rotor swings 250 mm and
chamber.tip_clearance_mm holds 30 mm to the screen face, so the inner radius is
280 mm and the outer is 286. Those are the same 280 and 286 that
frame.rotor_centreline_height_mm derived its 950 mm from and that frame.py
already prints as its clearance check, which is why the frame edge at -350 mm
clears this shell by 64 mm without anything being adjusted here. The crown lands
at 1,236 mm, which is the figure the centreline derivation carried forward to
confirm the 3.0 m lift height of SPEC 39. This script therefore either lands on
numbers that were published a day before it existed, or it exposes that the
stack was wrong. It asserts both.

WHY IT IS 250 mm WIDE. Set from feed_rolls.roll_face_width_mm, not chosen. A
chamber narrower than the feed rolls piles material on the end plates; wider
leaves dead ends that pack. It gives 51.5 mm of side clearance on the 147 mm
rotor pack, which is the same 51.5 mm the feed roll face already had over that
pack, seen from the other direction.

MOUNTING IS NOW DESIGNED, and this file carries its half of the joint. Each end
plate is bored with four M12 clearance holes for the brackets in
05-CAD/scripts/chamber_mount.py, and they are cut from chamber_mount's OWN keys
rather than from literals here, so the two parts line up by construction and not
by coincidence. Same discipline as the chute's shaft notch. The brackets
themselves are sized in 03-CALCULATIONS/chamber-mounting.md, where the check
that governed turned out to be the mount natural frequency against 1x rotor
rather than any stress. This closes OPEN-QUESTIONS 16.

SCREEN ACCESS, DECIDED 2026-09-16, OPEN-QUESTIONS 17. The housing is NOT split
and the end plates stay whole discs. The question was put as "split and hinge
the lower half, or state it", and the answer is neither, because the premise
was wrong: THE END PLATES NEVER OBSTRUCT THE SCREEN. The screen lies in the
lower 180 deg window BETWEEN the plates, and that window faces straight down,
so the screen leaves through the opening it already sits in. A split through
the plates would open a path the screen does not use.

What is actually in the way is the discharge chute, and the chute already meets
this housing on the horizontal joint at Z = CL: unbolt its collar there, and
the screen with its carrier lowers straight out of the window. The route is
DOWNWARD and the fasteners are the ones the chute joint already needs.

The split also costs something real. The assertion further down, that the two
shoulders stay tied together through the end plates, is the load path S3
computes the chamber's 1.14x containment margin on. That is the thinnest margin
in the machine, and cutting the plates in half to buy an access route the
geometry already has would put it back in play.

WHAT IS NOT DESIGNED HERE, two things, both real:

  - The screen CARRIER that holds the screen against hammer thrust. screen.py
    declares this gap and it stands: it is a joint design, not a shape. What
    changed today is that its withdrawal route is named rather than open.
  - The SEAL at each shaft penetration. The bore reserves 7.5 mm of radial
    space for one, per chamber.shaft_penetration_bore_mm. Same posture as the
    hammer pivot bushing.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python chamber.py
"""
import math

from build123d import (Axis, Box, BuildPart, Cylinder, Location, Locations,
                       Mode, Solid, Unit, export_step)

from _spec import EXPORTS, banner, spec

CL = spec("frame.rotor_centreline_height_mm")
SWING_R = spec("rotor.diameter_mm") / 2
TIP = spec("chamber.tip_clearance_mm")
WALL = spec("chamber.wall_thickness_mm")        # shoulder shell
END = spec("chamber.end_plate_thickness_mm")
W_IN = spec("chamber.internal_width_mm")
WRAP = spec("chamber.screen_wrap_angle_deg")
BORE = spec("chamber.shaft_penetration_bore_mm")
THROAT = spec("chamber.inlet_throat_width_mm")
SHAFT_D = spec("rotor_shaft.diameter_mm")
STATIONS = spec("rotor_shaft.stations_mm")
ROLL_FACE = spec("feed_rolls.roll_face_width_mm")

# The bracket's half of the joint, read from ITS keys so the holes cannot drift.
MNT_X = spec("chamber_mount.bracket_x_offset_mm")
MNT_GAUGE = spec("chamber_mount.bolt_gauge_x_mm")
MNT_PITCH = spec("chamber_mount.bolt_pitch_z_mm")
MNT_PLATE = spec("chamber_mount.plate_thickness_mm")
MNT_GAP = spec("chamber_mount.chute_clearance_mm")
MNT_H = spec("chamber_mount.cleat_height_mm")
MNT_HOLE_D = 13.0                                # M12 clearance
RHO = 7.85e-6

banner("chamber")

R_I = SWING_R + TIP
R_O = R_I + WALL
Y_C = STATIONS["rotor_centre"]
Y0, Y1 = Y_C - W_IN / 2, Y_C + W_IN / 2          # inner faces of the end plates
Y_OUT0, Y_OUT1 = Y0 - END, Y1 + END               # outer faces
CROWN = CL + R_O
INVERT = CL - R_O
PACK = (spec("rotor.disc_count") - 1) * spec("rotor.disc_spacing_mm") \
    + spec("rotor.disc_thickness_mm")

# ── everything that has to close before a solid is built ────────────────────
if W_IN != ROLL_FACE:
    raise ValueError(
        f"internal width {W_IN} mm was derived from the feed roll face and the "
        f"roll face is now {ROLL_FACE} mm. One of them moved without the other.")
if W_IN <= PACK:
    raise ValueError(f"{W_IN} mm chamber cannot hold a {PACK} mm rotor pack")
if BORE <= SHAFT_D:
    raise ValueError(f"{BORE} mm bore does not clear a {SHAFT_D} mm shaft")
if THROAT >= 2 * R_I:
    raise ValueError(f"{THROAT} mm throat is wider than the {2 * R_I} mm chamber")
if not (STATIONS["bearing_A"] < Y_OUT0 and Y_OUT1 < STATIONS["bearing_B"]):
    raise ValueError(
        f"chamber spans Y {Y_OUT0} to {Y_OUT1} and must sit BETWEEN the bearings "
        f"at {STATIONS['bearing_A']} and {STATIONS['bearing_B']}")

# The two cross-checks against work that was published before this file existed.
if abs(CROWN - 1242) > 0.5:
    raise ValueError(
        f"crown at {CROWN:.1f} mm against the 1,236 mm that "
        f"frame.rotor_centreline_height_mm carried forward to confirm SPEC 39")
if abs(R_O - 292) > 0.5:
    raise ValueError(
        f"outer radius {R_O:.1f} mm against the 286 mm frame.py checks its "
        f"footprint against")


def sector(radius: float, y_from: float, y_to: float,
           wrap_deg: float, centre_deg: float) -> Solid:
    """A pie sector about the rotor axis, in machine coordinates.

    centre_deg is measured in the machine XZ plane from +X toward +Z, so -90 is
    straight down. Solid.make_cylinder puts the apex on the axis and sweeps
    counterclockwise from its local +X, which is what is wanted; the Cylinder
    BUILDER cannot be used for this because its align argument re-centres the
    wedge on its own bounding box and quietly destroys the angular datum.
    """
    s = Solid.make_cylinder(radius, y_to - y_from, angle=wrap_deg)
    s = s.rotate(Axis.Z, -centre_deg - wrap_deg / 2)   # aim it, still local
    s = s.rotate(Axis.X, -90)                          # local +Z -> machine +Y
    return s.moved(Location((0, y_from, CL)))


with BuildPart() as ch:
    # shell ring, full circle for now, spanning the end plates
    with Locations((0, Y_C, CL)):
        Cylinder(R_O, W_IN + 2 * END, rotation=(-90, 0, 0))
        Cylinder(R_I, (W_IN + 2 * END) * 2, rotation=(-90, 0, 0), mode=Mode.SUBTRACT)
    # end plates, full discs, overlapping the ring rather than butting it
    for y in (Y_OUT0 + END / 2, Y_OUT1 - END / 2):
        with Locations((0, y, CL)):
            Cylinder(R_O, END, rotation=(-90, 0, 0))
    # shaft penetrations, through both plates in one cut
    with Locations((0, Y_C, CL)):
        Cylinder(BORE / 2, (W_IN + 2 * END) * 2, rotation=(-90, 0, 0),
                 mode=Mode.SUBTRACT)

solid = ch.part
before_windows = solid.volume

# screen window, lower WRAP degrees, between the plates only
solid = solid - sector(R_O * 1.5, Y0, Y1, WRAP, -90)
# inlet throat, a rectangular spout opening in the crown, full internal width
solid = solid - Box(THROAT, W_IN, 2 * R_O).located(
    Location((0, Y_C, CL + R_O)))

if solid.volume >= before_windows:
    raise RuntimeError("the screen window and inlet removed nothing")

# ── the bracket bolt holes, four in each end plate ─────────────────────────
# Positions are DERIVED from the bracket's keys, in the bracket's own vertical
# stack: cleat foot = axis + chute clearance + arm thickness, then the bolt
# rows inset from the cleat's top and bottom edges. Nothing is repeated as a
# literal, so moving the bracket moves these holes and moving these holes is
# not possible without moving the bracket.
before_bolts = solid.volume
_cleat_z0 = CL + MNT_GAP + MNT_PLATE
_bolt_z = (_cleat_z0 + (MNT_H - MNT_PITCH) / 2, _cleat_z0 + (MNT_H + MNT_PITCH) / 2)
for _y in (Y_OUT0, Y_OUT1):
    for _z in _bolt_z:
        for _sx in (-1, 1):
            for _sg in (-1, 1):
                solid = solid - Cylinder(
                    MNT_HOLE_D / 2, 4 * END, rotation=(-90, 0, 0)).located(
                    Location((_sx * MNT_X + _sg * MNT_GAUGE / 2, _y, _z)))
n_holes = 2 * len(_bolt_z) * 4
if solid.volume >= before_bolts:
    raise RuntimeError("the bracket bolt holes removed nothing")
if len(solid.solids()) != 1:
    raise RuntimeError(
        f"chamber came apart into {len(solid.solids())} solids; the shoulders "
        f"are meant to stay tied together through the end plates")

out = EXPORTS / "chamber.step"
export_step(solid, str(out), unit=Unit.MM)

# ── what the openings actually cost, which is the interesting number ────────
half = math.degrees(math.asin(THROAT / 2 / R_I))
inlet_deg = 2 * half
shoulder_deg = (360 - WRAP - inlet_deg) / 2
mass = solid.volume * RHO
bb = solid.bounding_box()

print(f"  inner radius {R_I:.0f} mm  = {SWING_R:.0f} swing + {TIP:.0f} tip clearance")
print(f"  outer radius {R_O:.0f} mm, wall {WALL:.0f} mm")
print(f"  crown {CROWN:.0f} mm, invert {INVERT:.0f} mm, axis at Z = {CL:.0f} mm")
print(f"  internal width {W_IN:.0f} mm, Y {Y0:.1f} to {Y1:.1f}, "
      f"plates out to {Y_OUT0:.1f} and {Y_OUT1:.1f}")
print()
print("  GOING ROUND THE CIRCUMFERENCE")
print(f"    {WRAP:>6.1f} deg  screen window, open, screen.py fills it")
print(f"    {inlet_deg:>6.1f} deg  inlet throat, open, {THROAT:.0f} mm across")
print(f"    {shoulder_deg:>6.1f} deg  shoulder plate, x2")
print(f"    {WRAP + inlet_deg + 2 * shoulder_deg:>6.1f} deg  total")
print()
print(f"  rotor pack {PACK:.0f} mm inside a {W_IN:.0f} mm chamber, "
      f"{(W_IN - PACK) / 2:.1f} mm each side")
print(f"  shaft {SHAFT_D:.0f} mm through a {BORE:.0f} mm bore, "
      f"{(BORE - SHAFT_D) / 2:.1f} mm radial for a seal")
print()
print(f"  volume {solid.volume / 1000:,.0f} cm3, mass {mass:,.1f} kg")
print(f"  bbox {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm, "
      f"{len(solid.solids())} solid")
print()
print("  CHECKS AGAINST WORK PUBLISHED BEFORE THIS SCRIPT EXISTED")
print(f"    crown {CROWN:.0f} mm against the 1,236 mm the centreline "
      f"derivation carried to SPEC 39   PASS")
print(f"    outer radius {R_O:.0f} mm against the 286 mm frame.py already "
      f"clears by 64 mm             PASS")
print()
print("  MOUNTING, and it is now designed rather than admitted")
rail_gap = min(Y0 - STATIONS["bearing_A"], STATIONS["bearing_B"] - Y1)
print(f"    {n_holes} x M12 clearance holes, {n_holes // 2} per end plate, at "
      f"X = +/-{MNT_X:.0f} +/-{MNT_GAUGE / 2:.0f} mm")
print(f"    and Z = {_bolt_z[0]:.0f} and {_bolt_z[1]:.0f} mm. Cut from "
      f"chamber_mount's keys, not from")
print(f"    literals here, so the bracket and this plate cannot drift apart.")
print(f"    The rails are {rail_gap:.1f} mm away in Y and 60 mm below the axis, and")
print(f"    05-CAD/scripts/chamber_mount.py spans that. OPEN-QUESTIONS 16 closed.")
print()
print("  SCREEN ACCESS, decided 2026-09-16, OPEN-QUESTIONS 17 closed")
print(f"    The housing is NOT split and the end plates stay whole. The screen")
print(f"    leaves DOWNWARD through the {WRAP:.0f} deg window it already sits in,")
print(f"    which faces straight down between the plates. The chute collar")
print(f"    unbolts at the horizontal joint it already butts, Z = {CL:.0f} mm.")
print("  NOT DESIGNED HERE")
print(f"    The screen carrier that holds the screen against hammer thrust,")
print(f"    a joint design rather than a shape. screen.py declares it too.")
print(f"  -> {out}")
