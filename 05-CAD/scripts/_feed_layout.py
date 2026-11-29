"""Where the feed drivetrain has to sit, solved rather than chosen.

WRITTEN 2026-09-11 BECAUSE THE FEED DRIVETRAIN DOES NOT REACH ITS FEED INLET.
OPEN-QUESTIONS 62. Until 2026-09-10 the auger and the feed rolls were concept
cylinders with ADDENDUM BLANKS fused to them, and the auger and feed roll
shafts did not exist at all. Nothing in the model had ever required a gear to
reach its partner, and an interference sweep cannot ask that question: it asks
whether two solids overlap, and two gears that never touch overlap by nothing.
`machine_assembly.py` therefore placed a countershaft 901 mm from an auger that
a 318 mm gear pair has to drive, and every check in the file passed.

THE CASCADE IS FOUR LINKS LONG AND EVERY LENGTH IN IT IS PUBLISHED:

    motor  --V-belt 625--> line shaft --chain 281.5--> countershaft
           --helical 318--> auger shaft --spur 216--> driven feed roll

Only the DIRECTIONS are free, and the file chose two of them by convention
("straight down", "straight up") before there was anything downstream to check
them against. Those two calls put the countershaft at Z = 606.5 mm with 534 mm
of gearing left to reach a feed inlet 1,117 mm away. SHORT BY 583 mm.

WHAT FIXES IT IS ARITHMETIC, NOT A NEW PART. The motor is 846 mm from the
driven feed roll and the four links total 1,440.5 mm, so the cascade reaches
comfortably once the directions are solved together instead of picked one at a
time. This module does that solve, so that a changed centre distance moves the
whole feed train on the next run rather than silently breaking the mesh again.

THE ONE DIRECTION THIS FILE CHOOSES RATHER THAN SOLVES is the helical mesh's,
and it is set HORIZONTAL. A horizontal mesh puts the countershaft and the auger
shaft on the same bearing rail level, which is materially less steel than any
other angle, and the solve has a free parameter to spend somewhere.

WHAT THIS COSTS, AND IT IS NOT SMALL: the line shaft moves from Z = 325 to
Z = 1,574 and the countershaft from 606.5 to 1,366. The frame today tops out at
the chamber mount brackets, 1,067 mm, so ALL FOUR of these shafts land on steel
that does not exist. See `check_supported()` below, which fails until it does.

Run:  .venv/bin/python 05-CAD/scripts/_feed_layout.py     (prints the solve)
"""
import math

from _spec import envelope, spec, spec_block

# ── the published lengths. Every one of these is a closed element's output ──
C_VBELT = spec("lineshaft.feed_vbelt_centre_distance_mm")
C_CHAIN = spec("drives.roller_chain.centre_distance_mm")
C_HELICAL = (spec("helical_gear.pinion_pitch_dia_mm")
             + spec("helical_gear.gear_pitch_dia_mm")) / 2
C_SPUR = spec("spur_gear.module_mm") * (spec("spur_gear.reduction_pinion_teeth")
                                        + spec("spur_gear.reduction_gear_teeth")) / 2
C_ROLLS = spec("feed_rolls.centre_distance_mm")

# ── the two fixed points the cascade runs between ──────────────────────────
CL = spec("frame.rotor_centreline_height_mm")
MOTOR = (spec("vbelt.centre_distance_mm"), CL)     # both derived, neither free
CROWN = CL + (spec("rotor.diameter_mm") / 2
              + spec("chamber.tip_clearance_mm")
              + spec("chamber.wall_thickness_mm"))
FLIGHT_R = spec("feed_auger.diameter_mm") / 2
ROLL_R = spec("feed_rolls.roll_diameter_mm") / 2

# FREE LAYOUT CALL, and the only one in this file: how far the auger's flight
# envelope clears the chamber crown. It is the depth left for the trough floor
# and the spout that enters the 200 mm inlet throat.
AUGER_THROAT_CLEARANCE = 30.0

# The auger sits ON the throat, so its X is the throat's, which is the chamber
# axis. Nothing here is chosen: chamber.py cuts the inlet at X = 0.
AUGER = (0.0, CROWN + FLIGHT_R + AUGER_THROAT_CLEARANCE)

# The two rolls straddle the throat at their own published centre distance, so
# their X positions are set, and the spur mesh then fixes their height. The
# DRIVEN roll is put on the far side from the drivetrain column, so the 336 mm
# reduction gear and the 251 mm chain sprocket are not crowded onto one side.
_dz = math.sqrt(C_SPUR ** 2 - (C_ROLLS / 2) ** 2)
ROLL_DRIVEN = (-C_ROLLS / 2, AUGER[1] + _dz)
ROLL_IDLER = (+C_ROLLS / 2, AUGER[1] + _dz)

# The helical mesh is horizontal, on the +X side, toward the motor.
COUNTERSHAFT = (AUGER[0] + C_HELICAL, AUGER[1])


def _circle_intersections(p, r1, q, r2):
    """The two points at r1 from p and r2 from q. Empty if the circles miss."""
    d = math.dist(p, q)
    if d > r1 + r2 or d < abs(r1 - r2) or d == 0.0:
        return []
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 0.0))
    ux, uz = (q[0] - p[0]) / d, (q[1] - p[1]) / d
    mx, mz = p[0] + a * ux, p[1] + a * uz
    return [(mx - h * uz, mz + h * ux), (mx + h * uz, mz - h * ux)]


# The line shaft is the one position that is SOLVED rather than placed: it has
# to be exactly one V-belt from the motor and exactly one chain from the
# countershaft, and those two circles meet in at most two points. One of them
# lands on top of the auger; the other is the answer. Picking by "further from
# the feed train" rather than by sign, because the sign flips if a centre
# distance moves and the reason would not.
_candidates = _circle_intersections(MOTOR, C_VBELT, COUNTERSHAFT, C_CHAIN)
if not _candidates:
    raise RuntimeError(
        f"no line shaft position exists: the motor is {math.dist(MOTOR, COUNTERSHAFT):.1f} mm "
        f"from the countershaft, and a {C_VBELT:.1f} mm V-belt plus a {C_CHAIN:.1f} mm chain "
        f"can only span {abs(C_VBELT - C_CHAIN):.1f} to {C_VBELT + C_CHAIN:.1f} mm. "
        f"One of the two centre distances has to move.")
LINESHAFT = max(_candidates, key=lambda p: min(math.dist(p, AUGER),
                                               math.dist(p, ROLL_DRIVEN)))

STATIONS = {
    "motor": MOTOR,
    "lineshaft": LINESHAFT,
    "countershaft": COUNTERSHAFT,
    "auger_shaft": AUGER,
    "feed_roll_driven": ROLL_DRIVEN,
    "feed_roll_idler": ROLL_IDLER,
}

# ── ALONG THE SHAFTS (machine Y), added 2026-09-15 ─────────────────────────
# The XZ solve above says where each shaft AXIS is. Where each part sits ALONG
# its shaft was derived inside machine_assembly.py alone, so frame.py could not
# put a pedestal under a bearing without deriving it a second time. Two files
# deriving one station is the disagreement neither can see (OPEN-QUESTIONS 52),
# so it lives here and both read it.
#
# THE CASCADE IN Y. Each drive pair must share a plane, so each shaft's datum
# follows from its partner's, starting at the motor's non-drive end:
#   feed sheave -> line shaft -> chain plane -> countershaft -> helical plane
#   -> auger shaft -> spur plane -> driven feed roll -> 1:1 plane -> idler
#
# FIXED 2026-09-15: machine_assembly.py placed the line shaft without its 15 mm
# END allowance, so the sheave on it sat 15 mm out of line with its twin on the
# motor and the driver sprocket 15 mm off its own station. Nothing caught it,
# because a V-belt that is not modelled cannot clash. Same family as 62.
MOTOR_Y = spec("frame.motor_axial_station_mm")
# CATALOGUE, from 2026-09-16. This was the literal 132.0 in three files, a rough
# multiple of the shaft height standing in for a body length nobody had. The WEG
# W22 132M body is 410 mm, so the half-length is 205 and the motor's non-drive
# end face moves 73 mm further out than the old block put it. OPEN-QUESTIONS 74.
_MOTOR_CAT = spec_block("power.motor.catalogue_reference")
MOTOR_BODY_HALF = float(_MOTOR_CAT["dimensions_mm"]["body_length_mm"]) / 2
MOTOR_NDE_LEN = float(_MOTOR_CAT["shaft_nde_mm"]["length"])
# FREE: motor NDE face to the near rim of the feed sheave. REVISED 2026-09-16,
# 50 to 12, and the constant now means what its name says: it was written as 50
# and used as SHEAVE_GAP / 2, so the real standoff was 25 mm. At 25 mm a 44 mm
# sheave needs 69 mm of shaft and the catalogue extension is 60, which is what
# the gate below caught. 12 mm puts the sheave 56 mm along a 60 mm extension.
# Moving it INBOARD is the right direction twice over: motor_shaft_loads.py
# checks the non-drive end pull at the shaft TIP, so a sheave seated nearer the
# housing keeps that check conservative rather than making it optimistic.
SHEAVE_GAP = 12.0
# Retaining allowance past each bearing, the literal each shaft script uses.
# machine_assembly.py measures every placed STEP's length against span + 2 END,
# so a script that changes its END without this table fails loudly.
END = {"lineshaft": 15.0, "countershaft": 15.0, "auger_shaft": 15.0}

Y_FEED_SHEAVE = (MOTOR_Y - MOTOR_BODY_HALF - SHEAVE_GAP
                 - spec("lineshaft.feed_vbelt_face_mm") / 2)
# THE SHEAVE HAS TO FIT ON THE SHAFT IT SITS ON, gated 2026-09-16. Until the
# catalogue was read there was no second extension to overrun: the envelope
# stopped at the body and the sheave hung in free air 25 mm past it, which no
# check could object to because nothing said how far the shaft reached. It
# reaches 60 mm (28j6 x 60, shaft_nde_mm), and the motor is ordered with this
# extension rather than supplied with one, so overrunning it is a purchase
# requirement that cannot be met, not a clearance that can be opened up.
_sheave_out = (MOTOR_Y - MOTOR_BODY_HALF) - (Y_FEED_SHEAVE
                                             - spec("lineshaft.feed_vbelt_face_mm") / 2)
if _sheave_out > MOTOR_NDE_LEN:
    raise ValueError(
        f"the feed V-belt sheave reaches {_sheave_out:.1f} mm past the motor's "
        f"non-drive end face, but the catalogue extension is only "
        f"{MOTOR_NDE_LEN:.0f} mm long (shaft_nde_mm). Close SHEAVE_GAP "
        f"({SHEAVE_GAP:.0f} mm) or narrow lineshaft.feed_vbelt_face_mm")
_ls0 = Y_FEED_SHEAVE - END["lineshaft"] - spec("lineshaft.sheave_station_mm")
Y_CHAIN = _ls0 + END["lineshaft"] + spec("lineshaft.sprocket_station_mm")
_cs0 = Y_CHAIN - END["countershaft"] - spec("countershaft.sprocket_station_mm")
Y_HELICAL = _cs0 + END["countershaft"] + spec("countershaft.pinion_station_mm")
_au0 = Y_HELICAL - END["auger_shaft"] - spec("auger_shaft.gear_station_mm")
Y_SPUR = _au0 + END["auger_shaft"] + spec("auger_shaft.spur_pinion_station_mm")
_fr0 = Y_SPUR - spec("feed_roll_shaft.reduction_gear_station_mm")

# Y of each shaft's LOCAL z = 0, which is what place_shaft_part() needs.
Y_DATUM = {"lineshaft": _ls0, "countershaft": _cs0, "auger_shaft": _au0,
           "feed_roll_driven": _fr0, "feed_roll_idler": _fr0}

_roll_a = _fr0 + spec("feed_roll_shaft.reduction_gear_station_mm") \
    + spec("feed_roll_shaft.reduction_gear_overhang_mm")
BEARING_Y = {
    "lineshaft": (_ls0 + END["lineshaft"],
                  _ls0 + END["lineshaft"] + spec("lineshaft.bearing_span_mm")),
    "countershaft": (_cs0 + END["countershaft"],
                     _cs0 + END["countershaft"] + spec("countershaft.bearing_span_mm")),
    "auger_shaft": (_au0 + END["auger_shaft"],
                    _au0 + END["auger_shaft"] + spec("auger_shaft.bearing_span_mm")),
    "feed_roll_driven": (_roll_a, _roll_a + spec("feed_roll_shaft.bearing_span_mm")),
    "feed_roll_idler": (_roll_a, _roll_a + spec("feed_roll_shaft.bearing_span_mm")),
}
Y_FLAT_PULLEY = _ls0 + END["lineshaft"] + spec("lineshaft.flat_pulley_station_mm")
Y_ROLL = _fr0 + spec("feed_roll_shaft.roll_station_mm")
Y_ONEONE = _fr0 + spec("feed_roll_shaft.oneone_gear_station_mm")
Y_AUGER_SHAFT_END = _au0 + spec("auger_shaft.bearing_span_mm") + 2 * END["auger_shaft"]

# ── THE FLIGHT, and the one bearing no calculation owns ────────────────────
# auger-shaft.md section 4: "the flighting continues past bearing B into the
# trough and is carried by its own tail bearing at the chamber end." The flight
# has to deliver over the inlet throat, which chamber.py cuts full internal
# width at the rotor centre, so its far end is DERIVED from the throat and only
# the clearances below are free.
Y_THROAT = (spec("rotor_shaft.stations_mm")["rotor_centre"]
            - spec("chamber.internal_width_mm") / 2,
            spec("rotor_shaft.stations_mm")["rotor_centre"]
            + spec("chamber.internal_width_mm") / 2)
TROUGH_WALL = 3.0           # FREE, sheet
FLIGHT_CLEAR = 10.0         # FREE, flight tip to trough, and flight end to end plate
PEDESTAL = spec("frame.brace_member.outer_mm")
# The trough's near end plate has to clear bearing B's pedestal, which stands
# centred on the bearing; the tail bearing's pedestal has to clear the far plate.
Y_TROUGH = (BEARING_Y["auger_shaft"][1] + PEDESTAL / 2 + 5.0,
            Y_THROAT[1] + 2 * FLIGHT_CLEAR + TROUGH_WALL)
Y_FLIGHT = (Y_TROUGH[0] + TROUGH_WALL + FLIGHT_CLEAR, Y_THROAT[1] + FLIGHT_CLEAR)
# THE TAIL BEARING STANDS ON THE ROTOR'S BEARING B LINE, set 2026-09-15 by
# study S4. It sat at the closest station its pedestal cleared the trough end
# plate (Y 549.5), where the only steel that could reach it was a 350 mm arm
# from one side, and S4 found that arm bouncing. At Y 571.5 the base frame
# already has a cross rail, the inner towers already have a column and a
# full-width beam can span both sides. The flight core is 22 mm longer.
Y_TAIL_BEARING = spec("rotor_shaft.stations_mm")["bearing_B"]
if Y_TAIL_BEARING < Y_TROUGH[1] + 5.0 + PEDESTAL / 2:
    raise ValueError(
        f"tail bearing at Y {Y_TAIL_BEARING:.1f} would put its pedestal inside the "
        f"trough end plate at {Y_TROUGH[1]:.1f}")

# ── THE CLASSIFIER FAN, SPRINT-PLAN B2, 2026-09-15 ─────────────────────────
# flat-belt.md publishes the 800 mm centre distance and both pulleys; only the
# DIRECTION from the line shaft is free, which is rule 10's case exactly, so it
# is solved against the one thing that bounds it rather than picked.
#
# WHY HORIZONTAL FIRST. Khurmi Art. 18.12, Fig. 18.4, draws the open belt drive
# horizontal with the tight side below. A vertical drive puts the SMALL fan
# pulley at one end with gravity pulling the belt off it, and lecture 1 slide
# 35 already says the small pulley's grip is what governs.
# WHY NOT EXACTLY HORIZONTAL. Out in +X the lower strand crosses the side
# tower's HIGH stringer, whose top face IS the feed roll bearing seat (frame.py
# Z_HIGH). -X is the feed train. So the belt is tipped up by the smallest whole
# degree that clears that stringer by FLAT_BELT_CLEAR, and no further.
C_FLAT = spec("drives.flat_belt.centre_distance_mm")
R_FLAT_DRIVER = spec("drives.flat_belt.driver_pulley_mm") / 2
R_FLAT_FAN = spec("drives.flat_belt.driven_pulley_mm") / 2
T_FLAT = spec("drives.flat_belt.belt_thickness_mm")
FRAME_X_MAX = -350.0 + float(spec("frame.footprint_mm")["x"])   # frame.py X_MIN literal
MAIN_O = spec("frame.main_member.outer_mm")
Z_STRINGER_TOP = ROLL_DRIVEN[1] - envelope("feed_roll_6212")["OD_mm"] / 2
FLAT_BELT_CLEAR = 25.0      # FREE
FLAT_BELT_MAX_TILT = 30.0   # FREE: past this it is no longer the horizontal drive argued above


def lower_strand_z(c1, r1, c2, r2, x):
    """Z of the lower external tangent between two circles in XZ, at X = x."""
    C = math.dist(c1, c2)
    dx, dz = (c2[0] - c1[0]) / C, (c2[1] - c1[1]) / C
    s = (r1 - r2) / C
    k = math.sqrt(1 - s * s)
    nx, nz = s * dx + k * dz, s * dz - k * dx          # normal pointing down
    return (nx * c1[0] + nz * c1[1] + r1 - nx * x) / nz


def _flat_belt_clearance(tilt_deg):
    fan = (LINESHAFT[0] + C_FLAT * math.cos(math.radians(tilt_deg)),
           LINESHAFT[1] + C_FLAT * math.sin(math.radians(tilt_deg)))
    zs = [lower_strand_z(LINESHAFT, R_FLAT_DRIVER + T_FLAT, fan, R_FLAT_FAN + T_FLAT, x)
          for x in (FRAME_X_MAX - MAIN_O / 2, FRAME_X_MAX + MAIN_O / 2)]
    return fan, min(zs) - Z_STRINGER_TOP


FAN_TILT_DEG = 0
while _flat_belt_clearance(FAN_TILT_DEG)[1] < FLAT_BELT_CLEAR:
    FAN_TILT_DEG += 1
    if FAN_TILT_DEG > FLAT_BELT_MAX_TILT:
        raise ValueError("the flat belt cannot clear the side tower stringer within "
                         f"{FLAT_BELT_MAX_TILT:.0f} degrees of horizontal")
FAN, FAN_BELT_CLEARANCE = _flat_belt_clearance(FAN_TILT_DEG)
STATIONS["fan"] = FAN

# ── THE HOPPER, shared 2026-09-15 for OPEN-QUESTIONS 66 ─────────────────────
# hopper.py builds it, machine_assembly.py places it, and frame.py now puts
# brackets under it, so its height and taper live here rather than in three
# files. FREE CONCEPT GEOMETRY (rule 9) except the outlet, which is the roll
# pair's face by its roll diameter. Turned 90 degrees in place so the 250 mm
# outlet runs along the rolls (machine Y); the 200 mm side runs along X.
HOPPER_GAP = 50.0           # FREE: roll crowns to the hopper outlet
HOPPER_HEIGHT = 400.0       # FREE
HOPPER_TOP_SCALE = 2.2      # FREE
HOPPER_WALL = 3.0           # FREE
Z_HOPPER = ROLL_DRIVEN[1] + ROLL_R + HOPPER_GAP


def hopper_half_x(z):
    """Outer half-width of the hopper wall in machine X at height z."""
    bottom = spec("feed_rolls.roll_diameter_mm") / 2 + HOPPER_WALL
    top = spec("feed_rolls.roll_diameter_mm") * HOPPER_TOP_SCALE / 2 + HOPPER_WALL
    return bottom + (top - bottom) * (z - Z_HOPPER) / HOPPER_HEIGHT


MESHES = [
    ("feed V-belt", "motor", "lineshaft", C_VBELT),
    ("roller chain", "lineshaft", "countershaft", C_CHAIN),
    ("helical pair", "countershaft", "auger_shaft", C_HELICAL),
    ("spur reduction", "auger_shaft", "feed_roll_driven", C_SPUR),
    ("1:1 timing pair", "feed_roll_driven", "feed_roll_idler", C_ROLLS),
    ("flat belt", "lineshaft", "fan", C_FLAT),
]


def check_meshes(placed: dict[str, tuple[float, float]] | None = None,
                 tol: float = 1.0) -> list[tuple[str, bool, str]]:
    """Every drive in the cascade spans exactly its published centre distance.

    THIS IS THE CHECK THAT DID NOT EXIST, and its absence is the whole of
    OPEN-QUESTIONS 62. A clearance sweep proves parts do not collide; only
    this proves they TOUCH the ones they are supposed to drive.

    `placed` is where the caller ACTUALLY put the shafts, as (X, Z) in machine
    coordinates. It defaults to this module's own solve, and that default is
    the one thing this function must never be used for on its own: checking a
    solution against itself is a tautology that passes by construction and
    proves nothing. `machine_assembly.py` passes its own placements.
    """
    stations = STATIONS if placed is None else placed
    out = []
    for label, a, b, published in MESHES:
        if a not in stations or b not in stations:
            out.append((f"{label} spans its centre distance", False,
                        f"{a if a not in stations else b} is not placed at all"))
            continue
        actual = math.dist(stations[a], stations[b])
        out.append((f"{label} spans its centre distance",
                    abs(actual - published) < tol,
                    f"{actual:.1f} mm against the published {published:.1f} mm"
                    + ("" if abs(actual - published) < tol
                       else f", OUT BY {actual - published:+.0f}")))
    return out


def check_supported(frame_top_z: float, seat_below: dict[str, float]) -> tuple[str, bool, str]:
    """Is there steel as high as the highest bearing SEAT in the feed train?

    A shaft in mid air clashes with nothing and passes every clearance test in
    the project, which is exactly how OPEN-QUESTIONS 16 and 55 both survived
    for days. So it is asserted rather than looked at.

    CORRECTED 2026-09-15. This compared the frame top against the highest shaft
    CENTRE, which no frame can ever reach: a bearing sits on its seat half an
    outside diameter below the axis. `seat_below` is that half OD per shaft.
    It is a necessary check, not a sufficient one; machine_assembly.py also
    probes every bearing against the frame individually.
    """
    seats = {k: STATIONS[k][1] - seat_below[k] for k in seat_below}
    worst = max(seats, key=seats.get)
    return ("feed train has structure under it",
            frame_top_z >= seats[worst] - 1e-6,
            f"highest feed bearing seat {worst} at Z = {seats[worst]:.1f} mm, "
            f"frame reaches {frame_top_z:.1f} mm")


if __name__ == "__main__":
    from _spec import banner
    banner("_feed_layout")
    print(f"  chamber crown {CROWN:.0f} mm, inlet throat "
          f"{spec('chamber.inlet_throat_width_mm'):.0f} mm wide at X = 0")
    print()
    print(f"  {'shaft':<20}{'X':>10}{'Z':>10}")
    for name, (x, z) in STATIONS.items():
        print(f"  {name:<20}{x:>10.1f}{z:>10.1f}")
    print()
    for label, ok, detail in check_meshes(STATIONS):
        print(f"    {'PASS' if ok else 'FAIL':<5} {label:<38} {detail}")
    print(f"  fan: flat belt tipped {FAN_TILT_DEG} deg above horizontal, lower strand clears the "
          f"side tower stringer by {FAN_BELT_CLEARANCE:.1f} mm")
    print()
    print("  along the shafts (Y):")
    for k, v in Y_DATUM.items():
        print(f"    {k:<18} datum {v:8.1f}   bearings {BEARING_Y[k][0]:8.1f} {BEARING_Y[k][1]:8.1f}")
    print(f"    planes: feed sheave {Y_FEED_SHEAVE:.1f}, chain {Y_CHAIN:.1f}, helical {Y_HELICAL:.1f}, "
          f"spur {Y_SPUR:.1f}, 1:1 {Y_ONEONE:.1f}")
    print(f"    throat {Y_THROAT[0]:.1f} to {Y_THROAT[1]:.1f}, trough {Y_TROUGH[0]:.1f} to {Y_TROUGH[1]:.1f}, "
          f"flight {Y_FLIGHT[0]:.1f} to {Y_FLIGHT[1]:.1f}, tail bearing {Y_TAIL_BEARING:.1f}")
    print()
    print("  WHAT THE OLD LAYOUT DID, for the record and for the paper:")
    old_ls = (MOTOR[0], MOTOR[1] - C_VBELT)
    old_cs = (old_ls[0], old_ls[1] + C_CHAIN)
    short = math.dist(old_cs, AUGER) - C_HELICAL
    print(f"    line shaft straight down at ({old_ls[0]:.0f}, {old_ls[1]:.0f}), "
          f"countershaft straight up at ({old_cs[0]:.0f}, {old_cs[1]:.0f})")
    print(f"    that leaves the helical pair {math.dist(old_cs, AUGER):.0f} mm to span "
          f"on a {C_HELICAL:.0f} mm centre distance, SHORT BY {short:.0f} mm")
