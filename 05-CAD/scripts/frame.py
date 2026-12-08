"""Welded base frame.  Generated from params.json.

THE FIRST PART BUILT IN MACHINE COORDINATES rather than on its own datum.

Every part so far was built on a convenient local datum and placed by the
assembly. The frame cannot be: it is what everything else is positioned
against, so it defines the machine frame of reference and the other parts move
into it.

    X   across the machine, positive toward the motor
    Y   along the rotor shaft, matching rotor_shaft.stations_mm exactly, so the
        shaft datum carries straight through with no offset arithmetic
    Z   vertical, 0 at ground level

WHY THE FRAME IS WIDE AND ASYMMETRIC, which is the interesting thing about it.

It is the physical consequence of closing open question 6. The motor sits 485 mm
to one side at the V-belt centre distance, because mounting it underneath makes
the belt pull collinear with rotor weight and walks bearing B toward the
near-zero load band where its rolling elements skid instead of rolling. A
narrower, squarer frame was available and it would have cost a bearing. The
frame pays for the bearing, and that trade is worth stating in the paper: it is
a machine-level layout decision falling directly out of a component-level
calculation.

WHAT IS NOT DESIGNED HERE. The member section is a STARTING POINT for study S4,
not a result. S4 loads this frame with machine dead weight plus rotor unbalance
and checks the worst-loaded member against a hand calculation. Until S4 runs,
this is geometry rather than structure, and params.json says so.

The motor is a labelled ENVELOPE, not designed geometry. A 7.5 kW 4-pole TEFC
motor is roughly an IEC 132M frame and its foot centres and shaft height are a
catalogue fact we have not cited. SIMULATION.md's rule is that catalogue parts
never enter as meshed geometry we claim to have designed.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python frame.py
"""
import json
import math

from build123d import (Box, BuildPart, Locations, Mode, Plane, Unit,
                       Vector, export_step)

import _feed_layout as FL
from _spec import EXPORTS, banner, envelope, revision, spec, spec_block

FOOT = spec("frame.footprint_mm")
FX, FY = float(FOOT["x"]), float(FOOT["y"])
CL = spec("frame.rotor_centreline_height_mm")
MAIN_LABEL = spec("frame.main_member")
BRACE_LABEL = spec("frame.brace_member")
M_O = float(spec("frame.main_member.outer_mm"))
M_W = float(spec("frame.main_member.wall_mm"))
B_O = float(spec("frame.brace_member.outer_mm"))
B_W = float(spec("frame.brace_member.wall_mm"))

STATIONS = spec("rotor_shaft.stations_mm")
SHAFT_L = spec("rotor_shaft.length_mm")
SWING_R = spec("rotor.diameter_mm") / 2
CENTRES = spec("vbelt.centre_distance_mm")
BRG = spec("bearings.envelopes")
RHO = 7.85e-6

banner("frame")

# Vertical layout, from the stack that set the centreline height.
GROUND_CLEAR = 120.0        # feet or castors
BOTTOM_RAIL_Z = GROUND_CLEAR + M_O / 2
PEDESTAL_TOP = CL - BRG["station_A_6409"]["OD_mm"] / 2   # bearing seat underside
TOP_RAIL_Z = PEDESTAL_TOP - M_O / 2

# Footprint corners. X is deliberately asymmetric: the chamber reaches 286 mm
# to -X and the motor sits at +485, so the frame is not centred on the rotor.
X_MIN = -350.0
X_MAX = X_MIN + FX
# Y ANCHORS AT THE ROTOR END, not at the motor end, and which end is the anchor
# is the whole content of this change (2026-09-10, OPEN-QUESTIONS 52). Until
# today Y_MIN was hard-coded at -90 and Y_MAX followed from the footprint, which
# meant growing the frame to fit the motor would have walked the ROTOR end of
# the frame away from the shaft it exists to carry. Y_MAX is the end with a
# reason: the rotor shaft runs to 611.5 mm and its bearing pedestals and working
# clearance set 710 mm. So Y_MAX is fixed and the footprint grows backwards from
# it, which puts every millimetre of the growth where the motor needs it.
Y_MAX = 710.0
Y_MIN = Y_MAX - FY

if X_MAX < CENTRES + 120:
    raise ValueError(
        f"frame stops at X = {X_MAX:.0f} mm but the motor shaft is at "
        f"{CENTRES:.0f} mm and needs a foot each side of it")
if Y_MAX < SHAFT_L:
    raise ValueError(
        f"frame is {FY:.0f} mm deep but the shaft is {SHAFT_L:.1f} mm long")
if TOP_RAIL_Z <= BOTTOM_RAIL_Z:
    raise ValueError("top rail is not above the bottom rail")


def tube(p0, p1, outer: float, wall: float):
    """A square hollow section running from p0 to p1, mitred square at both ends."""
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    length = math.dist(p0, p1)
    if length <= 0:
        raise ValueError("zero length member")
    # DIAGONALS, added 2026-09-10 with study S4's bracing. Everything else in
    # this frame is axis aligned, which keeps the section square to the frame
    # and is what a fabricator cuts and welds. A brace is not: it runs corner
    # to corner. Sending one through the axis-aligned branch below silently
    # builds it along whichever axis happens to dominate, which is how the
    # first braced frame came out as three separate bodies with a bounding
    # box larger than its own footprint.
    off = sum(1 for v in (dx, dy, dz) if abs(v) > 1e-6)
    if off > 1:
        inner_sz = outer - 2 * wall
        with BuildPart() as t:
            Box(outer, outer, length)
            Box(inner_sz, inner_sz, length * 2, mode=Mode.SUBTRACT)
        mid = Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        return t.part.moved(
            Plane(origin=mid, z_dir=Vector(dx, dy, dz)).location)

    axis = max(((abs(dx), "x"), (abs(dy), "y"), (abs(dz), "z")))[1]
    size = {"x": (length, outer, outer),
            "y": (outer, length, outer),
            "z": (outer, outer, length)}[axis]
    mid = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    inner = tuple(s - 2 * wall if s != length else length * 2 for s in size)
    with BuildPart() as t:
        with Locations(mid):
            Box(*size)
            Box(*inner, mode=Mode.SUBTRACT)
    return t.part


members: list = []


# The STRUCTURAL model, exported alongside the solid. A welded space frame is
# a beam-element structure, not a solid-mesh one: its members are 5 mm walls
# on a 1.3 m frame, so a tetrahedral mesh either fails to resolve the wall or
# runs to millions of elements. Study S4 reads this list and solves the frame
# as 3D beams, which is both the right idealisation and the one that gives
# MEMBER end forces directly, which is what "the worst-loaded member" means.
skeleton: list = []


# HEAVIER WALLS ABOVE THE BASE, 2026-12-03, study S4. The 160M motor moved the
# feed train 118 mm away from the bearing-line columns and mode 1 fell to 68.65 Hz,
# 1.17x running. Cross braces would pass through the feed rolls, so the upper
# structure keeps its outer sizes and takes thicker walls: 9 mm on the 75 mm
# sections, 6 mm on the 50 mm ones. With four side diagonals: 1.31x.
HEAVY_TAGS = ("hopper_bracket", "super_post", "super_brace", "super_knee", "super_arm", "super_stringer")
HEAVY_MAIN_W, HEAVY_BRACE_W = 9.0, 6.0


def add(p0, p1, outer=M_O, wall=M_W, tag="main"):
    if tag in HEAVY_TAGS:
        wall = HEAVY_MAIN_W if outer >= M_O else HEAVY_BRACE_W
    members.append((tag, tube(p0, p1, outer, wall)))
    skeleton.append({"tag": tag, "p0": list(p0), "p1": list(p1),
                     "outer_mm": outer, "wall_mm": wall})


# CAP PLATES, added 2026-09-15. A bearing housing cannot sit on the open end of
# a square tube, and the model said so as soon as anything asked: the contact
# probe in machine_assembly.py found rotor bearing B and every feed train post
# touching nothing, because the ring's lowest line falls in the hollow of the
# section. The ring was touching a HOLE. Each post now stops CAP_T short of the
# seat and a solid plate closes it. The plate is welded geometry, not a beam:
# it goes into the solid and not into the skeleton S4 solves. Thickness FREE.
CAP_T = 10.0


def cap(x, y, z_top, size=B_O):
    with BuildPart() as c:
        with Locations((x, y, z_top - CAP_T / 2)):
            Box(size, size, CAP_T)
    members.append(("cap", c.part))


# ── two horizontal rectangles, bottom and top ───────────────────────────────
for z in (BOTTOM_RAIL_Z, TOP_RAIL_Z):
    add((X_MIN, Y_MIN, z), (X_MAX, Y_MIN, z))
    add((X_MIN, Y_MAX, z), (X_MAX, Y_MAX, z))
    add((X_MIN, Y_MIN, z), (X_MIN, Y_MAX, z))
    add((X_MAX, Y_MIN, z), (X_MAX, Y_MAX, z))

# ── corner legs ─────────────────────────────────────────────────────────────
for x in (X_MIN, X_MAX):
    for y in (Y_MIN, Y_MAX):
        add((x, y, GROUND_CLEAR), (x, y, TOP_RAIL_Z))

# ── intermediate legs under the rotor, which carries the most mass ──────────
X_ROTOR_LEG = 0.0
for y in (Y_MIN, Y_MAX):
    add((X_ROTOR_LEG, y, GROUND_CLEAR), (X_ROTOR_LEG, y, TOP_RAIL_Z))

# ── bearing cross rails, one under each bearing station ─────────────────────
# These run across the machine at the two stations the shaft is supported at,
# so the bearing loads go straight into a member rather than into a span.
for name in ("bearing_A", "bearing_B"):
    y = STATIONS[name]
    add((X_MIN, y, TOP_RAIL_Z), (X_MAX, y, TOP_RAIL_Z), tag="bearing_rail")

# ── legs directly under the bearing pedestals ──────────────────────────────
# ADDED 2026-09-10, and it is study S4's finding rather than a fitting call.
# The bearing cross rails span the full 1200 mm frame width and carried the
# whole rotor train between their two ends, so the rotor's own support bounced
# vertically at 62.6 Hz against a 58.67 Hz running line, 1.07x. That is the
# mount frequency SIMULATION.md asks S4 to report, and chamber-mounting.md's
# lumped estimate of 590 Hz missed it by an order of magnitude, exactly as
# SIMULATION.md warned its exclusions would.
#
# These legs put the rotor load straight into the ground instead of through a
# 1200 mm rail. They stand at the bearing stations, which are OUTSIDE the
# chamber in Y (chamber 240.5 to 502.5, chute 237.5 to 505.5, stations 171.5
# and 571.5), so they are clear of everything hanging below the rotor.
for name in ("bearing_A", "bearing_B"):
    y = STATIONS[name]
    add((0.0, y, GROUND_CLEAR), (0.0, y, TOP_RAIL_Z), tag="bearing_leg")

# ── bearing pedestals, up from the cross rails to the bearing seat ──────────
ROTOR_PEDESTAL_NODE_Z = {}
for name, key in (("bearing_A", "station_A_6409"), ("bearing_B", "station_B_6209")):
    y = STATIONS[name]
    seat = CL - envelope(key)["OD_mm"] / 2
    if seat - CAP_T > TOP_RAIL_Z + M_O / 2 + 1e-6:
        # stands clear of the rail's top face, so it needs a plate to bear on
        add((0.0, y, TOP_RAIL_Z), (0.0, y, seat - CAP_T), outer=B_O, wall=B_W, tag="pedestal")
        cap(0.0, y, seat)
        ROTOR_PEDESTAL_NODE_Z[name] = seat - CAP_T
    else:
        # bearing A's seat IS the rail's top face, which is solid
        add((0.0, y, TOP_RAIL_Z), (0.0, y, seat), outer=B_O, wall=B_W, tag="pedestal")
        ROTOR_PEDESTAL_NODE_Z[name] = seat

# ── motor mount, a sub-frame at the belt centre distance ────────────────────
# FIXED 2026-09-10, integration finding from machine_assembly.py's drivetrain
# addition. This rail used to sit at TOP_RAIL_Z, the same height as the main
# and bearing rails, with no reference to the motor that actually sits on it.
# An IEC 132M motor's shaft centre is 132 mm above its own feet (definitional,
# same number motor_envelope.py and machine_assembly.py use), and the belt
# pull decision fixes the shaft at the rotor centreline CL. So the rail's TOP
# surface, not its centreline, has to sit at CL - 132 mm for the motor's feet
# to land there and its shaft to reach CL. At the old TOP_RAIL_Z the rail's
# own thickness put material through the driver sheave's swept envelope,
# which the interference sweep in machine_assembly.py caught.
#
# MOVED IN Y 2026-09-10, second integration finding, OPEN-QUESTIONS 52. The rail
# height fix above put the rail at the right HEIGHT under a motor that was not
# there. These rails ran from Y = -78.5 to 181.5 mm, bracketing the SHEAVE
# station, because when they were written the motor was imagined sitting under
# its own sheave. It does not: the sheave, its hub, a clearance gap and the
# chain sprocket all stack outboard on the same motor shaft first, so the motor
# body sits 250 mm further out again, at Y = -465 to -171 mm. The rails were
# under empty air and the motor was cantilevered on nothing.
#
# The station comes from params.json rather than being recomputed here. That is
# the same rule rotor_shaft.stations_mm follows, and for the same reason: two
# files each deriving the motor's Y separately is a disagreement that neither
# file can see. machine_assembly.py asserts the declared station against the
# built sheave and sprocket STEPs, so this number is checked, not assumed.
MOTOR_STATION = spec("frame.motor_axial_station_mm")
MOTOR_RAIL_HALF = 130.0   # rail overhang each side of the station, a fitting call
MOTOR_Y0, MOTOR_Y1 = MOTOR_STATION - MOTOR_RAIL_HALF, MOTOR_STATION + MOTOR_RAIL_HALF
# Dimension A, the foot centres across the motor. This was the literal 108.0
# with "IEC 132M dimension A is 216 mm" in a comment, and the catalogue read on
# 2026-09-16 CONFIRMS it at 216: the one motor dimension the project had right
# by proportion. It reads the block now anyway, so a different frame moves it.
MOTOR_CAT = spec_block("power.motor.catalogue_reference")
MOTOR_FOOT_HALF = float(MOTOR_CAT["dimensions_mm"]["A"]) / 2
MOTOR_SHAFT_HEIGHT_MM = float(MOTOR_CAT["dimensions_mm"]["H"])   # frame 160M
MOTOR_BODY_HALF_MM = FL.MOTOR_BODY_HALF   # CATALOGUE 2026-09-16, WEG W22 132M
# body 410 mm, so 205 about its own origin. It was the literal 132.0, a rough
# multiple of the shaft height, and _feed_layout owns the number now so this
# file and that one cannot disagree about how long the motor is. OQ 74.
MOTOR_RAIL_TOP = CL - MOTOR_SHAFT_HEIGHT_MM
MOTOR_Z = MOTOR_RAIL_TOP - B_O / 2
if MOTOR_Z < BOTTOM_RAIL_Z + M_O:
    raise ValueError(
        f"motor mount rail at Z={MOTOR_Z:.0f} mm would sit at or below the "
        f"bottom rail (Z={BOTTOM_RAIL_Z:.0f} mm); the motor needs its own "
        f"pedestal legs down to the bottom rail, not a rail at TOP_RAIL_Z")
if not (Y_MIN < MOTOR_Y0 and MOTOR_Y1 < Y_MAX):
    raise ValueError(
        f"motor mount rails run Y {MOTOR_Y0:.0f} to {MOTOR_Y1:.0f} mm but the "
        f"frame spans Y {Y_MIN:.0f} to {Y_MAX:.0f} mm; the rails carrying the "
        f"motor must be inside the frame that carries them")
# THE CHECK THAT OPEN-QUESTIONS 52 EXISTED FOR. The frame has to be deep enough
# that the motor's own far face lands inside the end rail, not past it. This is
# the assertion the 800 mm footprint failed silently for four days because
# nothing made it.
MOTOR_FAR_FACE = MOTOR_STATION - MOTOR_BODY_HALF_MM
if MOTOR_FAR_FACE < Y_MIN + M_O / 2:
    raise ValueError(
        f"motor far face at Y={MOTOR_FAR_FACE:.0f} mm is outside the frame's "
        f"end rail, whose inner face is at Y={Y_MIN + M_O / 2:.0f} mm; "
        f"frame.footprint_mm.value.y ({FY:.0f} mm) is too short for the motor")
# THE RAILS SIT UNDER THE MOTOR'S FEET NOW, not under its shaft. They used to
# run at X = CENTRES and CENTRES - 90, which is the shaft line and 90 mm to one
# side of it, and a motor has no foot on its shaft centreline. IEC 132M's
# dimension A is 216 mm across the feet, so they belong at CENTRES +/- 108.
add((CENTRES - MOTOR_FOOT_HALF, MOTOR_Y0, MOTOR_Z),
    (CENTRES - MOTOR_FOOT_HALF, MOTOR_Y1, MOTOR_Z),
    outer=B_O, wall=B_W, tag="motor_mount")
add((CENTRES + MOTOR_FOOT_HALF, MOTOR_Y0, MOTOR_Z),
    (CENTRES + MOTOR_FOOT_HALF, MOTOR_Y1, MOTOR_Z),
    outer=B_O, wall=B_W, tag="motor_mount")

# ── the motor bedplate, OPEN-QUESTIONS 56 ───────────────────────────────────
# The two rails above carried a 43.6 kg motor on nothing at all until today.
# The file said so in a comment from 2026-09-06 and the geometry disagreed,
# because the rails happened to touch the old Y_MIN cross rail and welded into
# it. Move them under the actual motor and they float free, which is what they
# always were.
#
# WHAT MAKES THIS AWKWARD, and it is why it was left open rather than guessed:
# the obvious legs, straight down from the rails at the shaft line, run through
# the countershaft, the 250 mm driven sprocket, the chain guard and the line
# shaft's 224 mm flat belt pulley, all of which occupy X = 335 to 635 mm. The
# bedplate has to step around that whole band, so the pedestals go OUTSIDE it.
BED_X0, BED_X1 = 300.0, 700.0      # clear of the drivetrain band, 335 to 635
BED_Z = MOTOR_Z - B_O              # cross members sit directly under the rails
for y in (MOTOR_Y0, MOTOR_Y1):
    # cross members carrying the two rails, stepping over the drivetrain
    add((BED_X0, y, BED_Z), (BED_X1, y, BED_Z),
        outer=B_O, wall=B_W, tag="motor_mount")
    # and a bottom cross member, which is what actually ties this into the
    # frame: it runs the full width and lands on the two long bottom rails.
    add((X_MIN, y, BOTTOM_RAIL_Z), (X_MAX, y, BOTTOM_RAIL_Z), tag="motor_mount")
    # MAIN SECTION, NOT BRACE SECTION. Changed 2026-09-10 on study S4's
    # evidence. These four posts stand 585 mm tall on a 400 x 260 mm plan and
    # carry a 43.6 kg motor, which is a COLUMN's job, and they were 50 x 50 x 4
    # brace section. With the frame otherwise braced, the motor bedplate
    # swaying in Y was the ONLY mode left inside the guard band, at 56.4 Hz
    # against a 58.67 Hz running line: 0.96x, which is the worst place a mode
    # can sit. 75 x 75 x 5 has 4.4x the second moment of area.
    for x in (BED_X0, BED_X1):
        add((x, y, BOTTOM_RAIL_Z), (x, y, BED_Z), tag="motor_mount")
        # FEET UNDER THE MOTOR, added 2026-09-10, S4 again and it took three
        # attempts to find the real flexibility. Upsizing these posts moved
        # the bedplate's sway mode by less than one hertz, which said the
        # posts were never the soft part. They stand on the two bottom cross
        # members, which span the FULL 1200 mm frame width and are held only
        # at their ends on the main frame's long rails, so the motor was
        # sitting on a pair of long simply supported beams. These stubs put
        # its load straight into the ground instead.
        add((x, y, GROUND_CLEAR), (x, y, BOTTOM_RAIL_Z), tag="motor_mount")

# The two rails above are unsupported in the model, floating at MOTOR_Z with
# no leg to the ground or to the main frame. That predates this fix and is a
# separate gap: S4 (frame.SIMULATION.md) is what decides real bracing, and
# guessing legs now would be geometry pretending to be structure, the same
# reason the diagonal bracing below is left undone. Recorded rather than
# silently filled in.
#
# THAT WAS TRUE UNTIL 2026-09-10 AND IS NOT ANY MORE, OPEN-QUESTIONS 56. The
# bedplate below now carries the rails to the ground. The history is worth
# keeping because of how the gap stayed invisible: this file used to weld into
# ONE solid, which looked like a connected structure and was not. The rails
# started at Y = -78.5 mm, inside the band swept by the old Y_MIN cross rail,
# so they fused to a member they had no design relationship with. Moving them
# under the actual motor separated them and the solid count went to three,
# which is what exposed it. A model can hide a missing load path by touching
# the wrong thing, and solid count is the cheapest test that catches it.

# ── diagonal bracing, PLACED BY STUDY S4 ───────────────────────────────────
# This block used to read "S4 decides whether this frame needs real bracing
# and where, and guessing a diagonal now would be geometry pretending to be
# structure." S4 has now run, and this is its answer.
#
# WHAT S4 FOUND. Strength was never the question: the worst member ran at
# 4.1 MPa, 61x below yield. STIFFNESS was, and it was not close. The unbraced
# frame's first five modes were 47.7, 48.6, 54.0, 62.5 and 65.1 Hz against a
# 58.67 Hz running line, so three sat BELOW running speed and the machine
# would have passed through them on every run-up.
#
# THREE CHANGES, AND THE ORDER MATTERS BECAUSE THE FIRST TWO GUESSES WERE
# WRONG:
#   1. ten diagonals in the vertical sway panels of BOTH structures, the main
#      frame and the motor bedplate. 47.7 -> 56.4 Hz. Bracing only the main
#      frame moved the lowest mode by 0.02 Hz, because the mode was in the
#      bedplate, and that is what the mode SHAPES said rather than a guess.
#   2. legs directly under the two bearing pedestals, which removed a 62.6 Hz
#      vertical bounce of the rotor's own support. See the note at those legs.
#   3. feet under the motor bedplate posts. Upsizing those posts from brace to
#      main section first moved the sway mode by less than 1 Hz, which proved
#      the posts were never the soft part: the bedplate was standing on two
#      1200 mm cross members held only at their ends. 57.4 -> 93.6 Hz.
#
# RESULT: first mode 93.6 Hz, 1.60x the running line, clear of the 1.3x guard
# band M1 already holds the rotor to. Frame mass 222.9 -> 303.3 kg, 36 percent
# more steel for 1.96x the first natural frequency. That is the honest
# figure: an earlier draft of this note said 12 percent, which was the
# mass BEFORE the ten braces were added to the geometry rather than after.
from _bracing import bracing_members

for b in bracing_members(skeleton, B_O, B_W):
    add(tuple(b["p0"]), tuple(b["p1"]), outer=B_O, wall=B_W, tag="brace")


# ── THE FEED TRAIN SUPERSTRUCTURE, SPRINT-PLAN A1, 2026-09-15 ──────────────
# OPEN-QUESTIONS 62 solved WHERE the feed shafts go and put all four above the
# steel: line shaft axis at Z 1,575, countershaft and auger at 1,366, feed rolls
# at 1,553, against a base frame whose top face is 890 mm. This is the steel
# that carries them. It was UNSPECIFIED DESIGN until today, so the topology is
# written down here as a decision, with what forced each part of it.
#
# WHAT RULED OUT THE OBVIOUS ANSWERS.
#   * Posts straight up from the base frame under each bearing: the chamber,
#     its mount brackets and the chute own X -289 to 289 between Y 134 and 609,
#     and the main V-belt, both sheaves and the motor own the band under the
#     countershaft and line shaft. No vertical line reaches most seats.
#   * A deck under the feed train: the auger's trough floor is at 1,253 and the
#     chamber crown at 1,236, so over the throat there is 17 mm between them.
#   * Cross beams spanning the machine at each bearing station: the 528 mm
#     helical wheel stands from Z 1,096 to 1,636 and the chain guard runs
#     diagonally through the countershaft band, so a full width beam at most
#     bearing stations cuts one or the other.
#
# WHAT WAS BUILT. Two SIDE TOWERS outside everything that rotates, at the base
# frame's own X extremes, and every bearing is reached FROM THE SIDE:
#   * 8 columns, main section, on the base frame's top rail nodes at X_MIN and
#     X_MAX, at the four Y stations where a base frame member already crosses
#     (both end rails and both bearing cross rails), so each lands on a joint.
#   * 2 stringers per side along Y, main section, at a LOW and a HIGH level.
#   * 2 top ties along X at the two end rails, main section, closing the towers
#     into one portal. Nothing rotates past Y -463 or Y 575, so they are clear.
#   * An ARM per bearing, brace section, from the nearer side's stringer in
#     along X to the shaft, and a POST, brace section, from the arm to the seat
#     where the arm cannot BE the seat. The auger comes from -X because the
#     chain guard owns the countershaft band on +X; the countershaft and line
#     shaft come from +X; each feed roll from its own side.
#
# THE TWO LEVELS. HIGH is fixed, not chosen: its arms' TOP FACE is the feed roll
# bearing seat, so the four roll bearings sit on the arms directly. The line
# shaft's two posts rise from it. LOW is the one FREE value in this block, and
# it is bounded both ways, which is asserted below: its arm tops must leave a
# post under the auger and countershaft seats, and its undersides must clear
# the V-belt sheaves at the rotor centreline plus their radius.
#
# STIFFNESS IS NOT DESIGNED HERE. The member sections are the frame's existing
# two, and study S4 decides whether the towers need bracing and where, the
# same rule that placed the base frame's diagonals. OPEN-QUESTIONS 63 expects
# the first run to fail.
# ITERATION 2, the same day, ON S4's MODE SHAPES. The first superstructure
# reached every bearing with a brace-section ARM cantilevered in from the side
# towers, and S4 put its first mode at 12.55 Hz against a 58.67 Hz running line.
# The shapes said exactly where: modes 1 to 4 peaked at the tips of the four
# feed roll arms (the idler's was a 742 mm cantilever carrying 43 kg), and modes
# 5 and 6 at the auger posts. So, rather than guessing:
#   * the roll bearings at Y 77 sit on ONE CROSS BEAM spanning both towers,
#     which is clear at that station and also closes the nip force on itself;
#   * the roll bearings at Y 407 cannot have one, because a beam there crosses
#     the auger flight 18 mm deep, so they sit on short arms from two INNER
#     TOWERS at X = +/-INNER_X, standing on the base frame's bearing cross rails
#     just outside the chamber mount brackets and tied back at Y 571.5;
#   * every arm that carries a heavy shaft is MAIN section. The line shaft's
#     two stay brace section: at 75 mm one cuts the chain guard and the other
#     reaches into the feed V-belt's plane.
X_SIDE = {"-": X_MIN, "+": X_MAX}
INNER_X = 326.0         # FREE: clears the mount brackets (260) and the chute (295); 320 until the 12 mm shell
Y_COLUMNS = (Y_MIN, STATIONS["bearing_A"], STATIONS["bearing_B"], Y_MAX)
Y_ROLL_A, Y_ROLL_B = FL.BEARING_Y["feed_roll_driven"]


def seat(shaft: str, env: str) -> float:
    return FL.STATIONS[shaft][1] - envelope(env)["OD_mm"] / 2


# One centreline per level, so every member at a level meets every other on a
# shared node. HIGH is fixed by the roll seats sitting on main section tops.
Z_HIGH = seat("feed_roll_driven", "feed_roll_6212") - M_O / 2
Z_LOW = 1200.0          # FREE, bounded both ways below
MIN_POST = 50.0
_low_ceiling = min(seat("auger_shaft", "auger_shaft_6209"),
                   seat("countershaft", "countershaft_6206")) - MIN_POST - M_O / 2
_low_floor = CL + spec("vbelt.driven_sheave_od_mm") / 2 + M_O / 2
if not _low_floor < Z_LOW < _low_ceiling:
    raise ValueError(
        f"superstructure LOW level {Z_LOW:.0f} mm must lie between {_low_floor:.0f} "
        f"(arm underside clear of the V-belt sheaves) and {_low_ceiling:.0f} "
        f"(a {MIN_POST:.0f} mm post left under the lowest feed bearing seat)")
if INNER_X - M_O / 2 <= spec("chamber_mount.bracket_x_offset_mm") + 1.0:
    raise ValueError("inner tower columns would stand in the chamber mount brackets")

for side in "-+":
    x = X_SIDE[side]
    for y in Y_COLUMNS:
        add((x, y, TOP_RAIL_Z), (x, y, Z_HIGH), tag="super_column")
    for z in (Z_LOW, Z_HIGH):
        add((x, Y_MIN, z), (x, Y_MAX, z), tag="super_stringer")
    xi = -INNER_X if side == "-" else INNER_X
    for y in (STATIONS["bearing_A"], STATIONS["bearing_B"]):
        add((xi, y, TOP_RAIL_Z), (xi, y, Z_HIGH), tag="super_column")
    add((xi, Y_ROLL_A, Z_HIGH), (xi, STATIONS["bearing_B"], Z_HIGH), tag="super_stringer")
for y in (Y_MIN, STATIONS["bearing_B"], Y_MAX):
    add((X_MIN, y, Z_HIGH), (X_MAX, y, Z_HIGH), tag="super_stringer")
# The roll cross beam is built in pieces broken at both roll axes, so the beam
# model has a node under each bearing that sits on it.
_xr = sorted({X_MIN, FL.STATIONS["feed_roll_driven"][0], FL.STATIONS["feed_roll_idler"][0], X_MAX})
for x0, x1 in zip(_xr[:-1], _xr[1:]):
    add((x0, Y_ROLL_A, Z_HIGH), (x1, Y_ROLL_A, Z_HIGH), tag="super_stringer")

# (shaft, envelope, bearing index, where the arm starts, level, section, post Y offset)
# "beam" means the bearing sits on a cross beam already built above, no arm.
# ONE POST IS OFFSET, and only one. The countershaft's bearing B sits 60 mm from
# the helical pinion's centre, whose 75 mm face leaves 22.5 mm to the bearing
# edge while the pinion hangs 60 mm below the axis, so a 50 mm post centred on
# the bearing would run 2.5 mm into the pinion. It is set 5 mm outboard, which
# still carries the whole 16 mm bearing width on its 50 mm top.
X_START = {"-": X_MIN, "+": X_MAX, "-i": -INNER_X, "+i": INNER_X}
SUPPORTS = [
    ("lineshaft", "lineshaft_6206", 0, "+", Z_HIGH, "brace", 0.0),
    ("lineshaft", "lineshaft_6206", 1, "+", Z_HIGH, "brace", 0.0),
    ("countershaft", "countershaft_6206", 0, "+", Z_LOW, "main", 0.0),
    ("countershaft", "countershaft_6206", 1, "+", Z_LOW, "main", 5.0),
    ("auger_shaft", "auger_shaft_6209", 0, "beam", Z_LOW, "main", 0.0),
    ("auger_shaft", "auger_shaft_6209", 1, "beam", Z_LOW, "main", 0.0),
    ("auger_tail", "auger_tail_6209", None, "beam", Z_LOW, "main", 0.0),
    ("feed_roll_driven", "feed_roll_6212", 0, "beam", Z_HIGH, "main", 0.0),
    ("feed_roll_driven", "feed_roll_6212", 1, "-i", Z_HIGH, "main", 0.0),
    ("feed_roll_idler", "feed_roll_6212", 0, "beam", Z_HIGH, "main", 0.0),
    ("feed_roll_idler", "feed_roll_6212", 1, "+i", Z_HIGH, "main", 0.0),
]

# ITERATION 3, S4 again. Iteration 2 reached 23.5 Hz and every one of the six
# lowest modes was an arm tip or a post: the auger arms and the countershaft
# arms bouncing on the SIDE STRINGERS, which carried them mid-span between
# columns 711 mm apart. Three changes, each aimed at one of those shapes:
#   * a COLUMN under the root of every arm, on the base frame's side rail, so an
#     arm is a cantilever off a column and not off a span;
#   * the auger's bearing B and the tail bearing sit on FULL-WIDTH LOW BEAMS,
#     supported both ends, which is possible at Y 102 and at the rotor's bearing
#     B line and nowhere else on the auger (the chain guard owns +X at Y -198);
#   * the one auger arm that has to stay a cantilever, at Y -198, gets a KNEE
#     STRUT down to its column's foot, triangulating it.
_y_low_beams = (FL.BEARING_Y["auger_shaft"][1], FL.Y_TAIL_BEARING)
for y in _y_low_beams:
    xs = sorted({X_MIN, -INNER_X, 0.0, INNER_X, X_MAX})
    for x0, x1 in zip(xs[:-1], xs[1:]):
        add((x0, y, Z_LOW), (x1, y, Z_LOW), tag="super_stringer")
for shaft, env, idx, start, level, section, dy in SUPPORTS:
    if start in ("-", "+"):
        y_root = (FL.Y_TAIL_BEARING if idx is None else FL.BEARING_Y[shaft][idx]) + dy
        if all(abs(y_root - yc) > 1e-6 for yc in Y_COLUMNS):
            add((X_START[start], y_root, TOP_RAIL_Z), (X_START[start], y_root, Z_HIGH),
                tag="super_column")
# ITERATION 4. At 41.6 Hz the three lowest modes were all the auger's bearing A
# swinging in X and Y on its Y -198 cantilever, knee strut or not. It gets a
# two-ended beam as well, ending on a LEG OF ITS OWN at X = AUGER_LEG_X standing
# on the ground, the same way the motor bedplate's feet do. That leg is clear of
# the chain guard (whose lower edge is above Z 1,280 at that X), of the motor
# band (X 353 and up) and of the rotor train (Y 0 and up).
AUGER_LEG_X = 150.0     # FREE: inside the guard's lower edge, outside the rotor sheave's 132 mm radius
_y_a = FL.BEARING_Y["auger_shaft"][0]
add((AUGER_LEG_X, _y_a, GROUND_CLEAR), (AUGER_LEG_X, _y_a, Z_LOW), tag="super_leg")
for x0, x1 in ((X_MIN, -INNER_X), (-INNER_X, 0.0), (0.0, AUGER_LEG_X)):
    add((x0, _y_a, Z_LOW), (x1, _y_a, Z_LOW), tag="super_stringer")
# ITERATION 5. At 42.5 Hz the modes had turned ALONG the shafts: the auger
# bearings and the new leg swaying in Y, because every LOW beam runs along X
# and is soft sideways. Two LOW stringers along Y, on the inner tower lines,
# make the LOW level a grid in plan and tie the inner columns in at mid height.
# The +X one starts at Y 102 because at Y -198 the chain guard's lower edge
# reaches down through Z 1,170 at that X.
add((-INNER_X, _y_a, Z_LOW), (-INNER_X, FL.BEARING_Y["auger_shaft"][1], Z_LOW), tag="super_stringer")
for xi in (-INNER_X, INNER_X):
    add((xi, FL.BEARING_Y["auger_shaft"][1], Z_LOW), (xi, STATIONS["bearing_A"], Z_LOW),
        tag="super_stringer")
    add((xi, STATIONS["bearing_A"], Z_LOW), (xi, FL.Y_TAIL_BEARING, Z_LOW), tag="super_stringer")
# The countershaft arms are the longest cantilevers left, 532 mm. Each gets a
# KNEE, brace section, from its root column at KNEE_Z out to the post. KNEE_Z is
# set high enough that the strut passes over the motor, whose body top is
# CL + 132 mm, where it crosses the motor's shaft line.
KNEE_Z = 1050.0         # FREE, bounded below by the motor top check that follows (1000 until the 160M motor)
_cs_x = FL.STATIONS["countershaft"][0]
# THE CHECK COMPARED A HEIGHT AGAINST A HEIGHT AND THE MOTOR IS ROUND,
# corrected 2026-09-16. It measured the knee where it crosses the motor's SHAFT
# LINE and compared it against CL + 132, a height nothing in the model had.
# Both halves were wrong for the same reason: the motor runs along machine Y,
# so in this X-Z plane it is a CIRCLE of the barrel radius about the shaft
# axis, and a sloping strut clears a circle by PERPENDICULAR DISTANCE, not by
# its height at any one station. The binding point is neither the shaft line
# nor the shoulder, it is wherever the strut runs closest to the axis.
_motor_r = float(MOTOR_CAT["dimensions_mm"]["HC"]) - MOTOR_SHAFT_HEIGHT_MM
_knee_dx, _knee_dz = _cs_x - X_MAX, Z_LOW - KNEE_Z
_knee_len = math.hypot(_knee_dx, _knee_dz)
# perpendicular distance from the barrel axis (CENTRES, CL) to the knee's line
_gap = abs((CENTRES - X_MAX) * _knee_dz - (CL - KNEE_Z) * _knee_dx) / _knee_len
if _gap <= _motor_r + B_O / 2:
    raise ValueError(
        f"countershaft knee passes {_gap:.0f} mm from the motor axis, and the "
        f"barrel is {_motor_r:.0f} mm plus {B_O / 2:.0f} mm of strut. "
        f"Raise KNEE_Z ({KNEE_Z:.0f})")
for _i, _dy in ((0, 0.0), (1, 5.0)):
    _y = FL.BEARING_Y["countershaft"][_i] + _dy
    add((X_MAX, _y, KNEE_Z), (_cs_x, _y, Z_LOW), outer=B_O, wall=B_W, tag="super_knee")

# ITERATION 6, THE TOWERS RACK. At 43.5 Hz the two lowest modes were the whole
# superstructure swaying, 93 percent of its motion in X and 98 percent in Y:
# twelve unbraced columns carrying 380 kg at 1.2 to 1.5 m, which is the base
# frame's own S4 finding over again one storey up. So the fix is the same one,
# diagonals in the vertical SWAY panels, and only where a diagonal is clear:
#   * Y sway: the lower and upper panels of the side towers and inner towers
#     between the bearing cross rail columns, Y 171.5 to 571.5.
#   * X sway: the two end planes, Y_MIN and Y_MAX, with a centre column added
#     at X = 0 on the base frame's own rotor legs so each bay is 350 to 850 mm
#     rather than 1,200.
for y in (Y_MIN, Y_MAX):
    add((0.0, y, TOP_RAIL_Z), (0.0, y, Z_HIGH), tag="super_column")
    add((X_MIN, y, TOP_RAIL_Z), (0.0, y, Z_HIGH), tag="super_brace")
    add((X_MAX, y, TOP_RAIL_Z), (0.0, y, Z_HIGH), tag="super_brace")
_ya, _yb = STATIONS["bearing_A"], STATIONS["bearing_B"]
for x in (X_MIN, -INNER_X, INNER_X, X_MAX):
    o_, w_ = (M_O, M_W) if abs(x) > INNER_X else (B_O, B_W)
    add((x, _ya, TOP_RAIL_Z), (x, _yb, Z_LOW), outer=o_, wall=w_, tag="super_brace")
    add((x, _yb, Z_LOW), (x, _ya, Z_HIGH), outer=o_, wall=w_, tag="super_brace")

# ITERATION 7. With the towers braced the two lowest modes turned LOCAL: the
# auger drive section swinging along Y on its own leg and beams (97 percent Y),
# and the countershaft arm tips swinging along Y. Each gets a Y restraint:
#   * the auger leg, a diagonal in its own YZ plane down to the base frame's
#     Y_MIN bottom rail. Toward -Y because +Y crosses the main V-belt;
#   * the countershaft arms, a tie between them at CS_TIE_X and a plan diagonal
#     back to the X_MAX tower, which is clear of the chain guard at that X
#     (its lower edge is above Z 1,280 there) and of everything below it.
add((AUGER_LEG_X, _y_a, Z_LOW), (AUGER_LEG_X, Y_MIN, BOTTOM_RAIL_Z),
    outer=B_O, wall=B_W, tag="super_brace")
CS_TIE_X = 450.0        # FREE, inside the guard's clear band, outside the post
_ycs = (FL.BEARING_Y["countershaft"][0], FL.BEARING_Y["countershaft"][1] + 5.0)
add((CS_TIE_X, _ycs[0], Z_LOW), (CS_TIE_X, _ycs[1], Z_LOW), outer=B_O, wall=B_W, tag="super_brace")
add((X_MAX, _ycs[0], Z_LOW), (CS_TIE_X, _ycs[1], Z_LOW), outer=B_O, wall=B_W, tag="super_brace")

# ITERATION 8, THE TOWERS STOOD ON SPANS. At 49.7 Hz the lowest modes were
# shared across the whole upper level, and following them down showed why:
# every tower column except the corners lands MID-SPAN on a base frame top rail
# whose only legs are at its ends, 1,250 mm apart along the side rails. The
# tower was as stiff as the rail bending under it. So every tower column that
# has no leg below it gets one, main section, straight to the ground, which is
# what the bearing legs and the motor feet already do in the base frame.
_legged = {(round(m["p0"][0], 1), round(m["p0"][1], 1)) for m in skeleton
           if m["p0"][2] <= GROUND_CLEAR + 1e-6 and m["p1"][2] >= TOP_RAIL_Z - 1e-6
           and abs(m["p0"][0] - m["p1"][0]) < 1e-6 and abs(m["p0"][1] - m["p1"][1]) < 1e-6}
_towers = {(round(m["p0"][0], 1), round(m["p0"][1], 1)) for m in skeleton
           if m["tag"] == "super_column"}
for (x, y) in sorted(_towers - _legged):
    add((x, y, GROUND_CLEAR), (x, y, TOP_RAIL_Z), tag="super_leg")

# ITERATION 9, READ OFF THE MODE SHAPE NODE BY NODE rather than from the
# family ranking. At 55.3 Hz mode 1 moved the auger bearing 1.00 along Y, the
# LOW level 0.40, and the BASE FRAME's own top rail 0.30. The base frame had
# one diagonal per side in Y, 1,250 mm long, designed when nothing stood on it.
# The legs added in iteration 8 made shorter bays possible, so:
#   * base level, Y sway: diagonals in the 171.5 to 571.5 bay of every leg line;
#   * base level, X sway: diagonals in the bearing cross rail planes between the
#     legs at X = -INNER_X, 0, INNER_X and X_MAX, which is clear below the top
#     rail (the chute starts at Y 237.5 and the motor band at Y -344 to -84);
#   * upper level, X sway: the +X bay between inner and side towers, lower panel;
#   * the auger leg's top, a plan diagonal at LOW to the Y_MIN centre column,
#     mostly along Y where the ground brace from iteration 7 was mostly along Z.
for x in (X_MIN, -INNER_X, INNER_X, X_MAX):
    o_, w_ = (M_O, M_W) if abs(x) > INNER_X else (B_O, B_W)
    add((x, _ya, GROUND_CLEAR), (x, _yb, TOP_RAIL_Z), outer=o_, wall=w_, tag="super_brace")
for y in (_ya, _yb):
    for x0, x1 in ((-INNER_X, 0.0), (0.0, INNER_X), (INNER_X, X_MAX)):
        add((x0, y, GROUND_CLEAR), (x1, y, TOP_RAIL_Z), tag="super_brace")
    add((INNER_X, y, TOP_RAIL_Z), (X_MAX, y, Z_LOW), tag="super_brace")
add((AUGER_LEG_X, _y_a, Z_LOW), (0.0, Y_MIN, Z_LOW), outer=B_O, wall=B_W, tag="super_brace")

# ITERATION 10. At 64.1 Hz the last two modes in the band were still racking,
# Y and X, and the base top rail moved 0.35 to 0.5 of the peak in both: the
# braces themselves were the soft path. 50 x 50 x 4 has half the area of the
# main section, and an axial member's stiffness is its area. So every sway
# diagonal that has the room is now MAIN section (the four beside the chute
# at X = +/-INNER_X keep brace section, which is what clears it), and the side
# tower planes, braced in one bay each until now, get the rest of their bays
# where a bay is wide enough to take a useful diagonal.
_side_bays = {X_MIN: ((Y_MIN, _y_a), (_y_a, _ya), (_yb, Y_MAX)),
              X_MAX: ((_ycs[1], _ya), (_yb, Y_MAX))}
for x, bays in _side_bays.items():
    for y0, y1 in bays:
        add((x, y0, GROUND_CLEAR), (x, y1, TOP_RAIL_Z), tag="super_brace")
        add((x, y1, TOP_RAIL_Z), (x, y0, Z_LOW), tag="super_brace")

# ITERATION 11. 74.96 Hz, 1.28x, one mode left in the band: the auger's
# bearing B beam at Y 102 sliding and rolling along Y under the drive section.
# Two plan diagonals at LOW from the post's node back to the inner towers'
# columns at the bearing A line restrain it. They pass over the chamber mount
# brackets (Z 1,067 top) and under the trough floor (Z 1,253 underside).
_yb_aug = FL.BEARING_Y["auger_shaft"][1]
for xi in (-INNER_X, INNER_X):
    add((0.0, _yb_aug, Z_LOW), (xi, _ya, Z_LOW), tag="super_brace")
# ITERATION 12. 75.85 Hz, 0.4 Hz short, and the mode moved to the drive
# section's OTHER bearing, at Y -198, doing the same thing. Its mirror
# diagonals would pass through the 528 mm wheel, so it takes one plan diagonal
# back to the -X corner column instead, which is clear of everything.
add((0.0, _y_a, Z_LOW), (X_MIN, Y_MIN, Z_LOW), tag="super_brace")

# ── HOPPER BRACKETS, OPEN-QUESTIONS 66, 2026-09-15 ─────────────────────────
# The hopper sat over the roll nip touching nothing. It now rests on arms from
# both inner towers that end where each arm's TOP edge meets the sloping wall,
# so the wall bears on them. The rolls are below; the spur and 1:1 gears (Y 7
# and 477) are clear either side.
# ITERATION 1 of these, same day, on S4's shapes: ONE brace-section post per
# side at the roll station, landing mid-span on the inner stringer, put the
# frame's first mode at 27.5 Hz, both bracket tips swaying in Y and then X. So:
#   * TWO posts per side, on joints that already exist: the inner tower column
#     top at the bearing A line, and the roll bearing arm joint at Y 407;
#   * main section, posts and arms;
#   * a tie between the post tops and a diagonal from the column's foot of the
#     post to the other post's top, triangulating the pair in Y.
# ITERATION 2 of these: 27.5 to 53.8 Hz, and the shapes turned to the post tops
# swinging in X, the posts bending off their bases. A knee outboard is not
# possible on -X, where the outer tower is 30 mm away, and a tie across above
# the hopper would block the sacks. So each post gets a KNEE INBOARD in its own
# XZ plane, landing on a HIGH level member that already runs there: the roll
# cross beam at Y 77 (so the first post moves from the bearing A line to Y 77)
# and the roll bearing arm at Y 407. At KNEE_X the knee clears the roll
# bearing housings (X 163 at most), the roll bodies and the spur gear's face.
# ITERATION 4: 67.3 Hz, and the remaining modes were still the post tops, so the
# arms come DOWN. Nothing needed them at the hopper's mid height; a cantilever's
# stiffness goes as 1/L^3, and the lowest level whose arm underside stays over
# the roll bearing housings (top at the roll axis + OD/2) shortens every post
# by 160 mm. Asserted, so a larger bearing cannot slide under the arms unseen.
HOPPER_BRACKET_Z = FL.Z_HOPPER + 40.0                        # FREE, bounded below
_roll_housing_top = FL.STATIONS["feed_roll_driven"][1] + envelope("feed_roll_6212")["OD_mm"] / 2
if HOPPER_BRACKET_Z - M_O / 2 <= _roll_housing_top:
    raise ValueError(f"hopper bracket arms at Z {HOPPER_BRACKET_Z:.0f} run into the roll bearing "
                     f"housings, whose top is Z {_roll_housing_top:.0f}")
HOPPER_POST_Y = (Y_ROLL_A, Y_ROLL_B)
HOPPER_KNEE_X = 230.0      # FREE, see above
HOPPER_KNEE_TOP = Z_HIGH + (HOPPER_BRACKET_Z - Z_HIGH) * 0.7   # FREE
_hb_x = FL.hopper_half_x(HOPPER_BRACKET_Z + M_O / 2)
hopper_supports = []
for xi in (-INNER_X, INNER_X):
    x_end = _hb_x if xi > 0 else -_hb_x
    for y in HOPPER_POST_Y:
        add((xi, y, Z_HIGH), (xi, y, HOPPER_BRACKET_Z), tag="hopper_bracket")
        add((xi, y, HOPPER_BRACKET_Z), (x_end, y, HOPPER_BRACKET_Z), tag="hopper_bracket")
        hopper_supports.append([x_end, y, HOPPER_BRACKET_Z])
        xk = HOPPER_KNEE_X if xi > 0 else -HOPPER_KNEE_X
        add((xk, y, Z_HIGH), (xi, y, HOPPER_KNEE_TOP), outer=B_O, wall=B_W, tag="hopper_bracket")
    add((xi, HOPPER_POST_Y[0], HOPPER_BRACKET_Z), (xi, HOPPER_POST_Y[1], HOPPER_BRACKET_Z),
        tag="hopper_bracket")
    add((xi, HOPPER_POST_Y[0], Z_HIGH), (xi, HOPPER_POST_Y[1], HOPPER_BRACKET_Z),
        outer=B_O, wall=B_W, tag="hopper_bracket")
    # ITERATION 3: 53.8 to 62.2 Hz with the knees, and all three modes left in
    # the band were the Y 407 post, whose base is the roll bearing arm landing
    # mid-span on the inner stringer. It gets a COLUMN under it down to the LOW
    # stringer, and a STRUT from the bearing B column top to its own top, so it
    # is braced from both sides in Y. Both clear the 1:1 gears (X 216 at most).
    add((xi, HOPPER_POST_Y[1], Z_LOW), (xi, HOPPER_POST_Y[1], Z_HIGH), tag="hopper_bracket")
    add((xi, STATIONS["bearing_B"], Z_HIGH), (xi, HOPPER_POST_Y[1], HOPPER_BRACKET_Z),
        outer=B_O, wall=B_W, tag="hopper_bracket")
# FOUR SIDE DIAGONALS in the inner column planes, 2026-12-03, study S4 (see HEAVY_TAGS).
for xi in (-INNER_X, INNER_X):
    add((xi, Y_ROLL_B, Z_LOW), (xi, STATIONS["bearing_A"], Z_HIGH), tag="super_brace")
    add((xi, FL.BEARING_Y["auger_shaft"][1], Z_LOW), (xi, Y_ROLL_B, Z_HIGH), tag="super_brace")
# ITERATIONS 5 AND 6, BOTH WRONG, AND BOTH TAKEN BACK OUT. At 70.9 Hz a strut to
# the Y 77 post top and then a plan diagonal under it changed the mode by 0.2 Hz
# between them, because they were aimed at what the family ranking named. A
# node-by-node probe of the mode shape (the method SPRINT-PLAN records for
# exactly this) showed the Y sway starting AT THE GROUND: the inner tower legs at
# X = +/-INNER_X had already moved 0.43 of the mode's peak at top rail height.
# The hopper's 67 kg, high up, had pulled down a GLOBAL mode of the base.
# ITERATION 7 first DUPLICATED iteration 9's own brace in that bay, member for
# member, which S4 then counted twice; frame_members.json showed the pair. That
# bay already has one brace-section diagonal, kept brace section because main
# section at INNER_X runs into the chute. So it gets the COUNTER-DIAGONAL, making
# an X in the same plane and inside the same clearance.
for xi in (-INNER_X, INNER_X):
    add((xi, STATIONS["bearing_B"], GROUND_CLEAR), (xi, STATIONS["bearing_A"], TOP_RAIL_Z),
        outer=B_O, wall=B_W, tag="super_brace")
# ITERATION 8, and the one that closed it. At 73.4 Hz extra bracing aimed at the
# brackets changed the mode by under 1 Hz in five variants, tested on the beam
# skeleton rather than by rebuilding (a trial is 15 s against 10 min). The probe
# then showed a WHOLE-MACHINE X sway, every column drifting almost linearly from
# the ground, with the hopper's 67 kg as the lever arm. The base's X planes each
# carried ONE diagonal per bay. Each bay gets its COUNTER-DIAGONAL, main section:
# the two end planes and the bearing A and B lines, clear of the motor (Y -465),
# the chute (Y 237.5 to 505.5) and every belt plane. Skeleton trial 76.69 Hz.
for y, bays in ((Y_MIN, ((X_MIN, 0.0), (0.0, X_MAX))), (Y_MAX, ((X_MIN, 0.0), (0.0, X_MAX))),
                (STATIONS["bearing_A"], ((-INNER_X, 0.0), (0.0, INNER_X), (INNER_X, X_MAX))),
                (STATIONS["bearing_B"], ((-INNER_X, 0.0), (0.0, INNER_X), (INNER_X, X_MAX)))):
    for x0, x1 in bays:
        add((x1, y, GROUND_CLEAR), (x0, y, TOP_RAIL_Z), tag="super_brace")

# ── ITERATIONS 13 TO 15, 2026-09-16, after the real motor ──────────────────
# The catalogue motor (OPEN-QUESTIONS 74) cost 8.9 Hz: the frame grew 180 mm at
# -Y to carry a line shaft that followed the motor's real body length, and the
# motor itself went 43.6 to 78 kg. First mode fell 76.86 to 67.94 Hz, 1.16x the
# 58.67 Hz running line, well inside the 1.3x guard band.
#
# THE PROBE SAID THE OPPOSITE OF WHAT THE FAMILY RANKING SAID, which is the
# whole reason S4 now prints it. The ranking named hopper_bracket and super_post
# as the movers, and four separate braces aimed at the hopper posts (to the arm
# tip, knee carried to the post top, both, in main section) changed the answer
# by less than half a hertz EACH WAY. The height-band probe showed why: the base
# reached only 16 percent of the peak, so the base was not swaying, but the
# motion accumulated steadily from Z 950 upward, so neither was the top whipping
# on its own. THE TOWERS BETWEEN THEM WERE SHEARING, and nothing braced them:
# there was not one diagonal in any constant-Y plane above Z 900 in the whole
# superstructure.
#
# WHAT THE MACHINE LEAVES AVAILABLE, and the first attempt ignored it. The
# obvious answer was diagonals across all three X bays in the two bearing
# planes, and on the beam skeleton it was the best result of the whole sweep,
# 75.28 Hz. It is also impossible: the CHAMBER is a 286 mm radius cylinder on
# the rotor axis and the bearing planes are where the rotor is, so those
# diagonals ran through the chamber, the screen, the chute, the mount brackets
# and the auger. The assembly sweep caught all of it, ten clashing pairs and
# 450 cm3 in the feed auger alone. A skeleton that is not placed in the machine
# will happily brace through it, which is why the skeleton is a trial tool and
# machine_assembly.py is the check.
#
# So every member below sits in a bay the machine actually leaves empty.
#
# ITERATION 13. In the two ROTOR BEARING planes the only free X bay is the +X
# one, outboard of the chamber's 286 mm radius, between the INNER_X and X_MAX
# tower lines. Both directions, main section. 67.94 -> 74.21 Hz on its own, and
# mode 1 turns from 85 percent X to 97 percent Y, which is the signature of an
# X problem being fixed rather than moved.
for _y in (STATIONS["bearing_A"], STATIONS["bearing_B"]):
    for _x0, _x1 in ((INNER_X, X_MAX), (X_MAX, INNER_X)):
        add((_x0, _y, TOP_RAIL_Z), (_x1, _y, Z_HIGH), tag="super_brace")
# ITERATION 14. The Y direction, in the constant-X planes. All four tower lines
# stand outboard of the chamber in X, so all four are free for their full
# height; two of them already carry a shorter diagonal across the LOW level
# only. Main section, because in brace section the whole set landed 0.2 Hz
# INSIDE the guard band, which is the kind of margin that is not a margin.
#
# EXCEPT AT INNER_X, AND THIS IS THE BAY-SIZING MISTAKE AGAIN (2026-09-17). The
# claim above that all four lines are free for their full height is true of the
# CENTRELINES and false of the members. At X = +/-320 a main section is 75 mm
# wide, so its inner face is at 282.5 and the chamber's outer radius is 286: the
# member cuts 3.5 mm into the chamber, and into the screen and the chute behind
# it, as it passes Y 246 to 497. Brace section puts the inner face at 295, which
# is 9.0 mm clear of the chamber and 5.5 mm clear of the chute at 289.5. This is
# the same reason the pre-existing diagonal in that bay is brace section, which
# should have been the warning. X_MIN and X_MAX are genuinely free and stay main.
for _x in (X_MIN, -INNER_X, INNER_X, X_MAX):
    _o, _w = (B_O, B_W) if abs(_x) == INNER_X else (M_O, M_W)
    add((_x, STATIONS["bearing_A"], TOP_RAIL_Z),
        (_x, STATIONS["bearing_B"], Z_HIGH), outer=_o, wall=_w, tag="super_brace")
# ITERATION 15. Above the chamber CROWN the centre of the machine opens up
# again, and that is where the hopper and auger mass sits, so bracing there is
# worth more per member than anywhere else. What still occupies the centre is
# the auger trough, which wraps the flight about X = 0, so the bays run from
# the tower lines inward to a limit outboard of the trough. 74.21 -> 76.51 Hz
# with iteration 16.
_CROWN_Z = (CL + SWING_R + spec("chamber.tip_clearance_mm")
            + spec("chamber.wall_thickness_mm") + 4.0)
# AND THE CHECK BELOW TESTED THE CENTRELINE, WHICH IS THE ONE THING THAT CANNOT
# CLASH (2026-09-17). It read _TROUGH_HALF against the trough half width and
# passed at 150 against 113, while the member that centreline carries is 75 mm
# wide, so its inner face stood at 112.5 and cut 0.5 mm into the trough. The
# limit has to be the centreline PLUS the member's own half width, and the check
# now says so. At 170 the inner face is 132.5, which is 19.5 mm clear of the
# trough and, at the upper end, 34.6 mm clear of the feed roll above it.
_TROUGH_HALF = 175.0    # FREE, bounded below by the trough plus half a member; 170 until the 12 mm shell
_trough_half_real = FL.FLIGHT_R + FL.FLIGHT_CLEAR + FL.TROUGH_WALL
if _TROUGH_HALF - M_O / 2 <= _trough_half_real:
    raise ValueError(
        f"over-crown diagonals reach X {_TROUGH_HALF:.0f} on their centreline, so "
        f"a {M_O:.0f} mm member has its inner face at {_TROUGH_HALF - M_O / 2:.1f}, "
        f"and the auger trough is {_trough_half_real:.0f} mm half width; they "
        f"would run through it")
for _y in (STATIONS["bearing_A"], STATIONS["bearing_B"]):
    for _x0, _x1 in ((-INNER_X, -_TROUGH_HALF), (-_TROUGH_HALF, -INNER_X),
                     (_TROUGH_HALF, INNER_X), (INNER_X, _TROUGH_HALF)):
        add((_x0, _y, _CROWN_Z), (_x1, _y, Z_HIGH), tag="super_brace")
# ITERATION 17. The base grew 180 mm at -Y with the motor, and iteration 8's
# X-plane counter-diagonals stop at Y_MIN and the two bearing lines, leaving an
# 891 mm run with nothing in it. The two LINE SHAFT bearing stations fall inside
# that run and already carry legs, and the whole band is below the machine, so
# it infills cleanly. 76.51 -> 77.36 Hz. (Iteration 16 is the post struts, added
# after the SUPPORTS loop below, because it needs the post tops that loop sets.)
for _y in FL.BEARING_Y["lineshaft"]:
    for _x0, _x1 in ((X_MIN, 0.0), (0.0, X_MIN), (0.0, X_MAX), (X_MAX, 0.0)):
        add((_x0, _y, GROUND_CLEAR), (_x1, _y, TOP_RAIL_Z), tag="super_brace")

post_top: dict = {}
supports: list = []
for shaft, env, idx, start, level, section, dy in SUPPORTS:
    axis = "auger_shaft" if shaft == "auger_tail" else shaft
    x = FL.STATIONS[axis][0]
    y_brg = FL.Y_TAIL_BEARING if idx is None else FL.BEARING_Y[shaft][idx]
    y = y_brg + dy
    z_seat = seat(axis, env)
    o, w = (M_O, M_W) if section == "main" else (B_O, B_W)
    top = level + o / 2
    if start != "beam":
        x0 = X_START[start]
        # Past the shaft an arm overhangs by half a POST where a post stands on
        # it, and only by a quarter of one where the bearing sits on the arm
        # directly: at Y 407 a full main section overhang reached 12 mm into the
        # auger flight, found by the interference sweep on 2026-09-15.
        needs_post = z_seat - top > CAP_T + 1e-6
        over = B_O / 2 if needs_post else B_O / 4
        reach = x + (over if x0 < x else -over)
        # Two members, broken AT the shaft, so the beam model has a node exactly
        # under the bearing even where no post lands there to split it.
        add((x0, y, level), (x, y, level), outer=o, wall=w, tag="super_arm")
        add((x, y, level), (reach, y, level), outer=o, wall=w, tag="super_arm")
    if z_seat - top > CAP_T + 1e-6:
        add((x, y, level), (x, y, z_seat - CAP_T),
            outer=B_O, wall=B_W, tag="super_post")
        cap(x, y, z_seat)
        node_z = z_seat - CAP_T
    elif abs(z_seat - top) < 1e-6:
        node_z = level          # the member's own top wall is the seat
    else:
        raise ValueError(f"{shaft} bearing seat {z_seat:.1f} is neither on its member top "
                         f"{top:.1f} nor a full cap plate above it")
    supports.append({"shaft": shaft, "envelope": env, "x": x, "y": y_brg,
                     "seat_z": z_seat, "node": [x, y, node_z]})
    post_top[(round(x, 1), round(y, 1))] = node_z

# ITERATION 16, 2026-09-16, two members. With 13 to 15 in, mode 1 is 97 percent
# Y and peaks on the SHORT POSTS at X = 0 that
# stand on the LOW stringer and carry a feed bearing 114 mm above it. A short
# post on a long stringer is a mass on a beam's mid span, and it waves along Y
# because nothing in its own YZ plane ties it to anything: the X = 0 line
# carries tall columns only at the two frame ENDS. Each of the two posts
# nearest an end gets a strut to that end column's top. Chosen against the
# alternative of thickening the stringer, which is more steel for less: a
# stringer stiff enough to stop a mid-span post waving has to carry the whole
# span, where a strut only has to reach the nearest hard point.
#
# AND THE STRUT STARTS AT THE POST BASE, NOT THE POST TOP (2026-09-17). Taking
# it off the top put the member where the BEARING is: a post top sits CAP_T
# below its seat, so a main section starting there has its top face 37.5 mm
# higher again, at 1351 for the tail post, and the tail bearing occupies Z 1324
# to 1409 on that exact line. Both struts did it, one into the auger tail
# bearing and one into bearing A and the auger shaft itself. Starting at the
# stringer the post stands on clears all three, because the strut then rises
# AWAY from the shaft toward the end column rather than out of the bearing it
# is trying to steady. It is a shallower triangle and therefore worth less, so
# the frequency is re-checked against the 1.3x guard band rather than assumed.
for _y_post, _y_col in ((STATIONS["bearing_B"], Y_MAX), (_y_a, Y_MIN)):
    if post_top.get((0.0, round(_y_post, 1))) is None:
        raise ValueError(
            f"no X = 0 post at Y {_y_post:.0f} to strut; the feed bearing "
            f"stations moved and iteration 16 is aimed at nothing")
    # main section: in brace section the same two struts left the frame 0.3 Hz
    # short of the guard band.
    add((0.0, _y_post, Z_LOW), (0.0, _y_col, Z_HIGH), tag="super_brace")

frame = members[0][1]
for _, m in members[1:]:
    frame = frame + m

# THE FUSED FRAME AND OCCT's VALIDITY CHECK, 2026-09-16. Fusing 161 welded
# tubes leaves 2 of 7,368 faces failing BRepCheck as UNORIENTABLE: the base top
# face, which carries dozens of inner wires where members land on it, and one
# face at Z 1,237.5. ShapeFix repairs the solid in memory without moving material
# (the volume check below), BUT THE REPAIR DOES NOT SURVIVE A STEP ROUND TRIP:
# frame.step re-imports with the same 2 faces flagged, and so do both assemblies
# built from it. clean() was also tried and does not help. The file opens and
# measures correctly; the flag is recorded in OPEN-QUESTIONS 73, not hidden.
_v_raw = frame.volume
if not frame.is_valid:
    frame = frame.fix()
if not frame.is_valid or abs(frame.volume - _v_raw) > 1e-6 * _v_raw:
    raise RuntimeError(f"frame solid invalid after ShapeFix, or the fix moved volume "
                       f"({_v_raw:.0f} -> {frame.volume:.0f} mm3)")

out = EXPORTS / "frame.step"
export_step(frame, str(out), unit=Unit.MM)

skeleton_path = EXPORTS / "frame_members.json"
skeleton_path.write_text(json.dumps(
    {"revision": revision(), "members": skeleton, "supports": supports,
     "hopper_supports": hopper_supports,
     "rotor_pedestal_node_z": ROTOR_PEDESTAL_NODE_Z},
    indent=1) + "\n")

bb = frame.bounding_box()
mass = frame.volume * RHO
print(f"  footprint {FX:.0f} x {FY:.0f} mm, X from {X_MIN:.0f} to {X_MAX:.0f}, "
      f"Y from {Y_MIN:.0f} to {Y_MAX:.0f}")
print(f"  motor station Y {MOTOR_STATION:.0f} mm, far face {MOTOR_FAR_FACE:.0f} mm, "
      f"end rail inner face {Y_MIN + M_O / 2:.0f} mm, "
      f"{MOTOR_FAR_FACE - (Y_MIN + M_O / 2):.1f} mm clear")
print(f"  rotor centreline {CL:.0f} mm, bearing seat underside {PEDESTAL_TOP:.0f} mm")
print(f"  bottom rail {BOTTOM_RAIL_Z:.0f} mm, top rail {TOP_RAIL_Z:.0f} mm")
print(f"  main {MAIN_LABEL}, bracing {BRACE_LABEL}")
print()
counts: dict[str, int] = {}
for tag, _ in members:
    counts[tag] = counts.get(tag, 0) + 1
for tag, n in counts.items():
    print(f"    {n:>2} x {tag}")
print()
print(f"  superstructure: LOW level {Z_LOW:.0f} mm (free, {_low_floor:.0f} to "
      f"{_low_ceiling:.0f}), HIGH level {Z_HIGH:.1f} mm (feed roll seat less half a brace)")
print(f"  {len(supports)} feed bearings carried, highest seat "
      f"{max(sp['seat_z'] for sp in supports):.1f} mm")
print(f"  {len(members)} members, bbox "
      f"{bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm")
print(f"  volume {frame.volume / 1000:,.0f} cm3, mass {mass:,.1f} kg")
n_solids = len(frame.solids())
print(f"  {n_solids} solid(s) after welding")
if n_solids > 1:
    raise ValueError(
        f"the frame welded into {n_solids} bodies. Every member must reach the "
        f"structure: OPEN-QUESTIONS 56 closed on the motor mount floating, and "
        f"a solid count above one is how that came back")
print("    one body, so every member reaches the structure. This is a REAL")
print("    check as of 2026-09-10: it used to pass by accident, with the")
print("    motor rails fused to a cross rail they had no relationship with.")
print()
print(f"  motor shaft at X = {CENTRES:.0f} mm, the V-belt centre distance.")
print(f"  Frame reaches X = {X_MAX:.0f} mm, so it carries a foot each side.")
print(f"  clearance check: chamber reaches X = {-(SWING_R + 36):.0f} mm, "
      f"frame edge {X_MIN:.0f} mm  -> "
      f"{'OK' if X_MIN < -(SWING_R + 36) else 'TIGHT'}")
print()
print("  BRACING IS PLACED BY STUDY S4, not by eye. The base frame alone reached")
print("  93.6 Hz on 2026-09-10. With the feed train superstructure and its")
print("  seventeen S4 iterations (twelve to 2026-09-15, five more on 2026-09-16")
print("  after the real motor took it to 67.94, then the 2026-09-17 interference")
print("  corrections, which cost 0.61) the frame reaches 76.75 Hz, 1.31x the")
print("  58.67 Hz running line. Strength was never the question. See")
print("  05-CAD/SIMULATION.md and 05-CAD/studies/S4_frame.py.")
print(f"  -> {out}")
print(f"  -> {skeleton_path}  ({len(skeleton)} members, the structural model")
print(f"     study S4 solves as 3D beams)")
