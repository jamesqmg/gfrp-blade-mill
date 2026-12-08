"""Machine assembly.  Places the rotor train into the frame, in machine coordinates.

This is the integration check. Every part so far has been verified against the
spec on its own, which proves each is built correctly and proves nothing about
whether they fit together. The frame's rotor centreline height, its bearing
cross rails and its pedestal heights were all derived on paper from a vertical
stack, and this is where that arithmetic either lands on the model or does not.

THE TRANSFORM, and it is the only interesting part of this file.

The rotor train was built with z running ALONG the shaft from its free end, on
its own datum. The machine has Y along the shaft and Z vertical. So the rotor
assembly is rotated 90 degrees about X, which maps its +z onto machine +Y, and
then lifted to the rotor centreline height. Nothing is translated along the
shaft: rotor_shaft.stations_mm is shared by both, which is exactly why the frame
script placed its bearing rails at those station values.

If the stations had to be shifted here, that would mean two files disagreed
about where the bearings are, and the disagreement would be invisible in either
one alone.

THE CHAMBER AND SCREEN NEED NO TRANSFORM AT ALL. Both were built in machine
coordinates, so they arrive already placed and the only thing this file does
with them is check them. That is the payoff for chamber.py refusing a local
datum, and it is why the crown lands on 1,236 mm here without any arithmetic
appearing in this file.

THE SCREEN ENTERS AS ITS SOLID ENVELOPE for the interference test, not as the
perforated part. That is deliberate and it is conservative rather than lazy: the
envelope is the perforated screen plus the material the holes removed, so
anything that clears the envelope clears the screen, and nothing that clashes
with the screen can miss the envelope. It also keeps the booleans on a 5-face
solid instead of a 1,674-face one. The mass reported below is the REAL
perforated mass, read from the real part.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python machine_assembly.py
"""
import copy
import json
import math

from build123d import (Axis, Box, Compound, Cylinder, Location, Plane, Solid, Unit, Vector, Wire,
                       Face, export_step,
                       import_step)

import _feed_layout
from _spec import EXPORTS, banner, envelope, spec, spec_block

CL = spec("frame.rotor_centreline_height_mm")
STATIONS = spec("rotor_shaft.stations_mm")
BRG = spec("bearings.envelopes")
SWING_R = spec("rotor.diameter_mm") / 2
R_I = SWING_R + spec("chamber.tip_clearance_mm")
R_CO = R_I + spec("chamber.wall_thickness_mm")
W_IN = spec("chamber.internal_width_mm")
CENTRES = spec("vbelt.centre_distance_mm")
DRIVER_OD = spec("vbelt.driver_sheave_od_mm")
RHO = 7.85e-6

banner("machine_assembly")

parts: dict[str, object] = {}

parts["frame"] = import_step(str(EXPORTS / "frame.step"))

# Rotor train: its local +z becomes machine +Y, then lift to the centreline.
#
# TRANSFORM EACH SOLID, NOT THE COMPOUND. rotate() and moved() on a Compound
# set the COMPOUND's own location and leave the child solids where they were.
# The compound's bounding box then reports the transformed position, so it
# looks right, while every child is still sitting at its build datum. Exporting
# that gives a STEP whose parts are in the wrong place.
#
# This was caught on 2026-09-06 by the interference test and by nothing else:
# the five geometric checks below all passed, because each of them transforms a
# freshly imported single solid, which works. The clash volumes gave it away by
# landing at Z 298 to 445 in 12 mm bands at 45 mm pitch, which is disc
# thickness at disc spacing, appearing in Z where the rotor should be in Y.
#
# Same family as the Box(...).locate(...) trap: an operation that returns a new
# object or moves a wrapper, while the thing being measured is untouched.
_raw = import_step(str(EXPORTS / "rotor_assembly.step"))


def to_machine(shape):
    """Rotor-local (z along shaft) into machine coordinates (Y along shaft)."""
    return shape.rotate(Axis.X, -90).moved(Location((0, 0, CL)))


_placed = [to_machine(s) for s in _raw.solids()]
parts["rotor_train"] = Compound(children=_placed)

# Built in machine coordinates already. No transform, and that is the point.
parts["chamber"] = import_step(str(EXPORTS / "chamber.step"))
parts["screen"] = import_step(str(EXPORTS / "screen_envelope.step"))
parts["chute"] = import_step(str(EXPORTS / "chute.step"))
parts["mount"] = import_step(str(EXPORTS / "chamber_mount.step"))
screen_real = import_step(str(EXPORTS / "screen.step"))

# ── Drivetrain remainder, SPRINT-PLAN.md section 4's CAD execution list ────
# Nine parts, none placed anywhere in this file before today. Two families of
# placement, and they carry different weight:
#
#   DERIVED: the motor and everything on its own shaft, and the countershaft.
#   Their AXIAL positions (belt centre distance, chain centre distance, rotor
#   centreline height) come straight out of vbelt.md and chain.md. What is
#   NOT derived is the DIRECTION the chain drops in: only its 281.5 mm
#   magnitude is a spec key, so "straight down" is a layout call, the
#   conventional one for a reduction stage below a motor, stated as such.
#
#   FREE: the hopper, feed rolls, feed auger and classifier. None of these has
#   an owning element file (feed_auger._note and OPEN-QUESTIONS 48 both say so
#   for the auger), so their positions are chosen to close the layout the way
#   hopper.py and chute.py already do for their own geometry, and none of it
#   may be quoted in the paper. The Z-stack for the feed path (auger, rolls,
#   hopper) LOWER BOUND is real: frame.rotor_centreline_height_mm's own
#   CONFIRMS_SPEC_39 note gives the chamber crown at 1,236 mm and a hopper rim
#   at 2,356 mm from continuing that stack, so the vertical span is spec-
#   derived even though the split between the three parts inside it is not.


def intersect_volume(a, b) -> float:
    """Intersection volume, tolerant of what build123d hands back.

    Intersecting a Compound returns a ShapeList rather than a single Shape, so
    a bare .volume raises AttributeError. That failure mode is worth guarding
    rather than catching, because an exception here would read as "no clash"
    if it were swallowed, which is the wrong default for an interference test.
    """
    # NO try/except, changed 2026-09-15. This docstring always said an
    # exception here must not read as "no clash", and the body caught every
    # exception and returned 0.0, which is exactly that. SPRINT-PLAN section 7
    # lists it as a trap. The contact probes added today would also have read
    # a failed boolean as "the hole is clear".
    res = a.intersect(b)
    if res is None:
        return 0.0
    if hasattr(res, "volume"):
        return float(res.volume)
    return float(sum(s.volume for s in res))


def boxes_overlap(a, b, tol: float = 1e-6) -> bool:
    ba, bc = a.bounding_box(), b.bounding_box()
    return not (ba.max.X < bc.min.X - tol or bc.max.X < ba.min.X - tol
                or ba.max.Y < bc.min.Y - tol or bc.max.Y < ba.min.Y - tol
                or ba.max.Z < bc.min.Z - tol or bc.max.Z < ba.min.Z - tol)


def place_shaft_part(shape, x: float, y: float, z: float):
    """Local Z-along-shaft parts (driver_sheave, countershaft, sprockets,
    feed_auger), same rotate(-90, X) as to_machine() above, to an arbitrary
    (x, y, z) rather than only the rotor's own datum at x=0, y=0."""
    return shape.rotate(Axis.X, -90).moved(Location((x, y, z)))


BELT_CENTRES = spec("vbelt.centre_distance_mm")
CHAIN_CENTRES = spec("drives.roller_chain.centre_distance_mm")
DRIVER_WEB_T = spec("vbelt.driver_sheave_web_thickness_mm")
DRIVER_HUB_L = spec("vbelt.driver_sheave_hub_length_mm")
SHEAVE_FACE = spec("vbelt.sheave_width_mm")
CS_SPROCKET_STATION = spec("countershaft.sprocket_station_mm")
CS_END_ALLOWANCE = 15.0   # matches countershaft.py's own END constant
_chamber_bb = parts["chamber"].bounding_box()
HOPPER_RIM_Z_TARGET = 2356.0   # frame.rotor_centreline_height_mm.CONFIRMS_SPEC_39, prose value
GAP = 50.0   # clearance between adjacent shaft features, a free layout call throughout

# Motor shaft: X and Z are DERIVED (belt centre distance, rotor centreline
# height). Y positions along the one physical shaft are free calls, laid out
# outward from the motor body: motor, chain sprocket, V-belt sheave.
MOTOR_X = BELT_CENTRES
MOTOR_Z = CL
Y_DRIVER_SHEAVE = STATIONS["sheave_centre"] - (DRIVER_WEB_T + SHEAVE_FACE / 2)
SHEAVE_HUB_MIN_Y = Y_DRIVER_SHEAVE - DRIVER_HUB_L   # hub tip, nearest the motor

_sprockets_raw = import_step(str(EXPORTS / "sprockets.step")).solids()
_sprockets_raw.sort(key=lambda s: s.bounding_box().size.X)   # driver (31T) smaller, first
_driver_sprocket_local, _driven_sprocket_local = _sprockets_raw
SPROCKET_THICKNESS = _driver_sprocket_local.bounding_box().size.Z


def _recentre_xy(shape):
    """sprockets.step lays its two solids out side by side along local X for
    a legible standalone picture (see sprockets.py's own docstring: "not a
    placement claim about the machine"). Re-zero each one on its own bore
    axis before this file's transforms, or the driven sprocket's baked-in
    281.5 mm offset rides along into machine coordinates. Caught 2026-09-10
    by the interference sweep: it put the driven sprocket at X=766, not 485."""
    bb = shape.bounding_box()
    cx = (bb.min.X + bb.max.X) / 2
    cy = (bb.min.Y + bb.max.Y) / 2
    return shape.moved(Location((-cx, -cy, 0)))


_driver_sprocket_local = _recentre_xy(_driver_sprocket_local)
_driven_sprocket_local = _recentre_xy(_driven_sprocket_local)

# THE SPROCKET IS NO LONGER ON THE MOTOR SHAFT (2026-09-10, OPEN-QUESTIONS 55).
# It used to sit here, GAP mm outboard of the sheave hub, on a motor shaft
# extension that is 80 mm long and already fully occupied by the sheave's own
# 60 mm hub. Nothing in this file could see that, because a clearance sweep
# asks whether two solids overlap and the failure was that a solid was
# MISSING: the sprocket and the sheave were correctly placed relative to each
# other, in mid air, past the end of the stub. Both auxiliary drives now hang
# on a line shaft (03-CALCULATIONS/lineshaft.md), and the motor's DE carries
# the sheave alone.
parts["driver_sheave"] = place_shaft_part(
    import_step(str(EXPORTS / "driver_sheave.step")), MOTOR_X, Y_DRIVER_SHEAVE, MOTOR_Z)

# Motor envelope: its shaft runs along its OWN long axis (local X), not local
# Z, so it needs a different transform: rotate +90 about Z maps local X onto
# machine Y directly (local Z, vertical, is unchanged by a Z-axis rotation).
_motor_local_bb = import_step(str(EXPORTS / "motor_envelope.step")).bounding_box()
MOTOR_SHAFT_REACH = _motor_local_bb.max.X   # local +X extent: body half plus shaft stub
MOTOR_ENVELOPE_H = float(spec_block("power.motor.catalogue_reference")["dimensions_mm"]["H"])

# THE MOTOR STATION IS A SHARED NUMBER NOW, not a local one (2026-09-10,
# OPEN-QUESTIONS 52). frame.py has to put its motor mount rails under the
# motor, so both files need this station, and both files deriving it
# separately is the disagreement neither of them could see: for four days
# frame.py's rails bracketed the SHEAVE station while the motor sat 380 mm
# further out, and the model showed a motor cantilevered on nothing.
#
# So the station is declared in params.json and CHECKED here against the
# stack that produces it. The stack is still the real derivation; the spec
# key is the published answer. If a sheave hub length or a sprocket
# thickness moves upstream, this assert fires instead of the motor sliding
# quietly off its rails.
#
# THE STACK IS SHORTER NOW, and the motor moved 119 mm INBOARD because of it.
# With the sprocket gone the sheave hub seats directly on the shaft stub, so
# the station is the hub tip less the motor's own shaft reach, with no gap and
# no sprocket in between. The frame did not shrink back: the line shaft now
# reaches further out in -Y than the motor ever did, so the 1250 mm footprint
# is still the number, just earned by a different part.
MOTOR_STATION_TOL = 1.0
Y_MOTOR = spec("frame.motor_axial_station_mm")
_y_motor_derived = SHEAVE_HUB_MIN_Y - MOTOR_SHAFT_REACH
if abs(Y_MOTOR - _y_motor_derived) > MOTOR_STATION_TOL:
    raise ValueError(
        f"frame.motor_axial_station_mm is {Y_MOTOR:.1f} mm but seating the "
        f"sheave hub (tip at {SHEAVE_HUB_MIN_Y:.1f} mm) on the motor's own "
        f"{MOTOR_SHAFT_REACH:.1f} mm shaft reach puts it at "
        f"{_y_motor_derived:.1f} mm. frame.py builds its motor mount rails "
        f"from the spec key, so these must agree: either the spec key is stale "
        f"or an upstream part changed size")
parts["motor"] = import_step(str(EXPORTS / "motor_envelope.step")).rotate(Axis.Z, 90).moved(
    Location((MOTOR_X, Y_MOTOR, MOTOR_Z - MOTOR_ENVELOPE_H)))

# ── THE FEED TRAIN, re-placed 2026-09-15, SPRINT-PLAN A6 ───────────────────
# Every X and Z below is _feed_layout's SOLVE and every Y is _feed_layout's
# plane cascade. Until today this block chose two chain and belt directions by
# convention (OPEN-QUESTIONS 62) and put the line shaft 15 mm off its own
# sheave plane (see _feed_layout's Y note). Nothing here is chosen; what IS
# chosen lives in _feed_layout and is labelled there.
#
# The checks further down do NOT read these variables back. They measure the
# PLACED SOLIDS, because a placement checked against the numbers that produced
# it is the tautology SPRINT-PLAN rule 8 warns about.
LS_X, LS_Z = _feed_layout.STATIONS["lineshaft"]
CS_X, CS_Z = _feed_layout.STATIONS["countershaft"]
AU_X, AU_Z = _feed_layout.STATIONS["auger_shaft"]
RD_X, RD_Z = _feed_layout.STATIONS["feed_roll_driven"]
RI_X, RI_Z = _feed_layout.STATIONS["feed_roll_idler"]
YD = _feed_layout.Y_DATUM


def place_centred(shape, x: float, y_centre: float, z: float, spin: float = 0.0):
    """A part built along local z, placed so its own axial MIDDLE lands on a
    station. Gears, pulleys, sprockets and rolls are exported from z = 0 to
    their face width, and a station is where the middle of the face goes.
    `spin` turns the part about its own axis first, in degrees."""
    if spin:
        shape = shape.rotate(Axis.Z, spin)
    bb = shape.bounding_box()
    return place_shaft_part(shape, x, y_centre - (bb.min.Z + bb.max.Z) / 2, z)


def mesh_phase(driver_xz, driven_xz, driven_teeth: int) -> tuple[float, float]:
    """Spins that put a DRIVER tooth and a DRIVEN space on the line of centres.

    ADDED 2026-09-15. Five gear pairs were placed at their centre distances for
    the first time and every one overlapped, by 7 to 12 cm3, because each gear
    sat at whatever angle _gears.py cuts tooth 0 at (local +x). A pair of
    correct involutes at the correct centre distance still clashes if a tooth
    lands in a tooth. _gears.py centres tooth i at local angle i x 360/z, and
    place_shaft_part maps a local angle theta to machine angle -theta in XZ,
    so the spins follow directly, with the driven gear turned a further half
    pitch so a space, not a tooth, faces the driver.
    """
    beta = math.degrees(math.atan2(driven_xz[1] - driver_xz[1],
                                   driven_xz[0] - driver_xz[0]))
    return -beta, -(beta + 180.0) + 180.0 / driven_teeth


def step(name: str):
    return import_step(str(EXPORTS / f"{name}.step"))


# line shaft and what it carries
parts["lineshaft"] = place_shaft_part(step("lineshaft"), LS_X, YD["lineshaft"], LS_Z)
parts["feed_sheave"] = place_centred(step("feed_sheave_motor"), MOTOR_X,
                                     _feed_layout.Y_FEED_SHEAVE, MOTOR_Z)
parts["feed_sheave_ls"] = place_centred(step("feed_sheave"), LS_X,
                                        _feed_layout.Y_FEED_SHEAVE, LS_Z)
parts["flat_pulley_driver"] = place_centred(step("flat_pulley_driver"), LS_X,
                                            _feed_layout.Y_FLAT_PULLEY, LS_Z)
parts["driver_sprocket"] = place_centred(_driver_sprocket_local, LS_X,
                                         _feed_layout.Y_CHAIN, LS_Z)

# countershaft
parts["countershaft"] = place_shaft_part(step("countershaft"), CS_X, YD["countershaft"], CS_Z)
parts["driven_sprocket"] = place_centred(_driven_sprocket_local, CS_X,
                                         _feed_layout.Y_CHAIN, CS_Z)
# The 124T sprocket is the centre member of the Tsubaki TL500-1L torque limiter
# (OPEN-QUESTIONS 47), whose envelope is built with z = 0 on that member's mid
# plane and its hub running +Y, toward the helical pinion.
parts["torque_limiter"] = place_shaft_part(step("torque_limiter"), CS_X,
                                           _feed_layout.Y_CHAIN, CS_Z)
_sp_hp, _sp_hw = mesh_phase((CS_X, CS_Z), (AU_X, AU_Z), spec("helical_gear.gear_teeth"))
_sp_sp, _sp_sg = mesh_phase((AU_X, AU_Z), (RD_X, RD_Z), spec("spur_gear.reduction_gear_teeth"))
_sp_1d, _sp_1i = mesh_phase((RD_X, RD_Z), (RI_X, RI_Z), spec("spur_gear.oneone_pair_teeth"))
parts["helical_pinion"] = place_centred(step("helical_pinion"), CS_X,
                                        _feed_layout.Y_HELICAL, CS_Z, _sp_hp)

# auger shaft, its two gears, and the flighting that continues from it
parts["auger_shaft"] = place_shaft_part(step("auger_shaft"), AU_X, YD["auger_shaft"], AU_Z)
parts["helical_wheel"] = place_centred(step("helical_wheel"), AU_X,
                                       _feed_layout.Y_HELICAL, AU_Z, _sp_hw)
parts["spur_pinion"] = place_centred(step("spur_pinion"), AU_X, _feed_layout.Y_SPUR, AU_Z,
                                     _sp_sp)
parts["feed_auger"] = place_shaft_part(step("feed_auger"), AU_X,
                                       _feed_layout.Y_AUGER_SHAFT_END, AU_Z)
parts["auger_trough"] = step("auger_trough")          # machine coordinates already

# feed rolls: both shafts share a datum, the reduction gear is on the driven one
parts["feed_roll_shaft_driven"] = place_shaft_part(step("feed_roll_shaft_driven"),
                                                   RD_X, YD["feed_roll_driven"], RD_Z)
parts["feed_roll_shaft_idler"] = place_shaft_part(step("feed_roll_shaft_idler"),
                                                  RI_X, YD["feed_roll_idler"], RI_Z)
parts["feed_roll_driven"] = place_centred(step("feed_roll"), RD_X, _feed_layout.Y_ROLL, RD_Z)
parts["feed_roll_idler"] = place_centred(step("feed_roll"), RI_X, _feed_layout.Y_ROLL, RI_Z)
parts["spur_gear"] = place_centred(step("spur_gear"), RD_X, _feed_layout.Y_SPUR, RD_Z,
                                   _sp_sg)
parts["oneone_gear_driven"] = place_centred(step("oneone_gear"), RD_X,
                                            _feed_layout.Y_ONEONE, RD_Z, _sp_1d)
parts["oneone_gear_idler"] = place_centred(step("oneone_gear"), RI_X,
                                           _feed_layout.Y_ONEONE, RI_Z, _sp_1i)

# every bearing, on the stations its shaft owns. (part, envelope, axis X, Y, Z)
BEARINGS = [
    ("bearing_rotor_A", "station_A_6409", 0.0, STATIONS["bearing_A"], CL, "rotor_shaft"),
    ("bearing_rotor_B", "station_B_6209", 0.0, STATIONS["bearing_B"], CL, "rotor_shaft"),
]
for key, env, (x, z) in (("lineshaft", "lineshaft_6206", (LS_X, LS_Z)),
                         ("countershaft", "countershaft_6206", (CS_X, CS_Z)),
                         ("auger_shaft", "auger_shaft_6209", (AU_X, AU_Z)),
                         ("feed_roll_driven", "feed_roll_6212", (RD_X, RD_Z)),
                         ("feed_roll_idler", "feed_roll_6212", (RI_X, RI_Z))):
    shaft_part = {"feed_roll_driven": "feed_roll_shaft_driven",
                  "feed_roll_idler": "feed_roll_shaft_idler"}.get(key, key)
    for i, y in enumerate(_feed_layout.BEARING_Y[key]):
        BEARINGS.append((f"bearing_{key}_{'AB'[i]}", env, x, y, z, shaft_part))
BEARINGS.append(("bearing_auger_tail", "auger_tail_6209", AU_X,
                 _feed_layout.Y_TAIL_BEARING, AU_Z, "feed_auger"))
# The two ROTOR bearings are already solids inside rotor_assembly.step, so they
# are built here as PROBES for the contact check and never added to `parts`.
# Placing them was tried on 2026-09-15 and put both in the model twice.
probes: dict[str, object] = {}
for name, env, x, y, z, shaft_name in BEARINGS:
    envelope(env)                     # SPRINT-PLAN A0: refuses an uncited envelope
    b_ = place_centred(step(f"bearing_{env}"), x, y, z)
    if shaft_name == "rotor_shaft":
        probes[name] = b_
    else:
        parts[name] = b_

# Chain guard, AT THE CHAIN'S OWN ANGLE. It was rotated a flat -90 about Y while
# the chain ran vertically; the solve tilts the chain to about 48 degrees, so
# the guard's local +X (driver to driven) is turned onto the line joining the
# two shafts. Its centre is offset toward the driven end by the same amount
# guarding.py builds in. The holes are then PROVED concentric further down.
_ux, _uz = (CS_X - LS_X) / CHAIN_CENTRES, (CS_Z - LS_Z) / CHAIN_CENTRES
GUARD_AXIS_OFFSET = (spec("drives.roller_chain.driven_pd_mm")
                     - spec("drives.roller_chain.driver_pd_mm")) / 4
_theta = math.degrees(math.atan2(-_uz, _ux))
_along = CHAIN_CENTRES / 2 + GUARD_AXIS_OFFSET
parts["guarding"] = step("guarding").rotate(Axis.Y, _theta).moved(
    Location((LS_X + _ux * _along, _feed_layout.Y_CHAIN, LS_Z + _uz * _along)))

# Hopper: FREE GEOMETRY (hopper.py). Turned so its 250 mm outlet runs ALONG the
# rolls, which it did not, and set over the nip one GAP above the roll crowns.
_hop = step("hopper").rotate(Axis.Z, 90)
Z_HOPPER = _feed_layout.Z_HOPPER
parts["hopper"] = _hop.moved(Location((0.0, _feed_layout.Y_ROLL, Z_HOPPER)))
HOPPER_RIM_Z = parts["hopper"].bounding_box().max.Z

X_FEED = (_chamber_bb.min.X + _chamber_bb.max.X) / 2
Y_FEED = (_chamber_bb.min.Y + _chamber_bb.max.Y) / 2

# Classifier: downstream of the screen/chute split, on a duct chute.py
# explicitly leaves NOT DESIGNED. Placed well clear of the frame footprint,
# opposite the motor, standing on the ground. Illustrative only; the real
# duct routing is an open item, not a dimension this placement claims to
# answer.
# MOVED 2026-09-15 (SPRINT-PLAN B5): it stood at -X, opposite the fan it feeds,
# with a duct nobody had to route. It now stands on the floor at +X beside the
# fan, its feed inlet turned to face the machine (-X), set out from the MEASURED
# frame and fan so the pickup duct can rise outside the frame and the classifier
# clears the fan stand in Y. Illustrative position; the duct bore is designed.
DUCT_R = spec("classifier.duct_bore_mm") / 2
DUCT_WALL = 2.0          # FREE, sheet
RISER_GAP = 50.0         # FREE, riser to frame and to the classifier inlet
FAN_TO_CLASSIFIER = 480.0   # FREE: room for the clean-air duct to pass between fan and classifier
CLASSIFIER_TO_COLLECTOR = 250.0   # FREE
# THE ZIGZAG, 2026-12-08: classifier.py builds it in its final orientation, feed inlet
# facing -X, and writes the duct connection points to classifier_ports.json.
PORTS = json.loads((EXPORTS / "classifier_ports.json").read_text())
_fbb_all = parts["frame"].bounding_box()
_cls_local = step("classifier")
_cb = _cls_local.bounding_box()
X_RISER = _fbb_all.max.X + RISER_GAP + DUCT_R
X_CLASSIFIER = X_RISER + RISER_GAP - _cb.min.X
Y_CLASSIFIER = step("fan_envelope").bounding_box().max.Y + FAN_TO_CLASSIFIER + _cb.max.Y
parts["classifier"] = _cls_local.moved(Location((X_CLASSIFIER, Y_CLASSIFIER, 0)))
_dc_local = step("dust_collector")
_dcb = _dc_local.bounding_box()
X_COLLECTOR = X_CLASSIFIER + _cb.max.X + CLASSIFIER_TO_COLLECTOR - _dcb.min.X
Y_COLLECTOR = Y_CLASSIFIER - PORTS["dust_collector"]["inlet"][1]
parts["dust_collector"] = _dc_local.moved(Location((X_COLLECTOR, Y_COLLECTOR, 0)))

# ── THE CLASSIFIER FAN, SPRINT-PLAN B2, 2026-09-15 ─────────────────────────
# fan_envelope.py builds it in machine coordinates at _feed_layout's solve, so
# only its pulley is placed here. Where the fan is, and why, is written there.
FAN_X, FAN_Z = _feed_layout.STATIONS["fan"]
parts["fan"] = step("fan_envelope")
parts["flat_pulley_fan"] = place_centred(step("flat_pulley_fan"), FAN_X,
                                         _feed_layout.Y_FLAT_PULLEY, FAN_Z)

# ── THE SACK HOIST, SPRINT-PLAN B1, 2026-09-15 ─────────────────────────────
# hoist.py builds all four parts in machine coordinates; the arrangement and
# why it stands on the floor is written there.
for _h in ("hoist_jib", "hoist_drum", "hoist_sheave", "hoist_rope"):
    parts[_h] = step(_h)


# ── CLASSIFIER DUCTING, SPRINT-PLAN B5, 2026-09-15 ─────────────────────────
# The bore is designed (classifier-duct.md, HSG258); the ROUTE is concept and
# was bounded there at 4.0 m and 2.5 m, which the lengths below are checked
# against. Hollow pipe, straight runs with a ball at each corner.
def pipe(points, r=DUCT_R, wall=DUCT_WALL):
    def run(r_):
        pieces = []
        for (p, q) in zip(points, points[1:]):
            d = Vector(*q) - Vector(*p)
            pieces.append(Solid.make_cylinder(r_, d.length, Plane(origin=p, z_dir=d.normalized())))
        for p in points[1:-1]:
            pieces.append(Solid.make_sphere(r_).moved(Location(p)))
        return pieces[0].fuse(*pieces[1:]).clean() if len(pieces) > 1 else pieces[0]
    return run(r + wall).cut(run(r))


def route_length(points):
    return sum(math.dist(p, q) for p, q in zip(points, points[1:])) / 1000


_chb = parts["chute"].bounding_box()
_outlet = ((_chb.min.X + _chb.max.X) / 2, (_chb.min.Y + _chb.max.Y) / 2, _chb.min.Z)
HOOD_DROP = 150.0        # FREE
Z_UNDER = 55.0           # FREE: under the frame's 120 mm underside, 23 mm off the floor
_slot_x, _slot_y = spec("chute.outlet_slot_width_mm"), _chb.size.Y
from build123d import BuildPart as _BP, BuildSketch as _BS, Rectangle as _Rect, Circle as _Circ, loft as _loft
def _hood(grow):
    with _BP() as hb:
        with _BS(Plane.XY.offset(_outlet[2])):
            _Rect(_slot_x + 2 * grow, _slot_y - 6 + 2 * grow)
        with _BS(Plane.XY.offset(_outlet[2] - HOOD_DROP)):
            _Circ(DUCT_R + grow)
        _loft()
    return hb.part.moved(Location((_outlet[0], _outlet[1], 0)))
parts["duct_hood"] = _hood(DUCT_WALL).cut(_hood(0.0).moved(Location((0, 0, 0.01))))
_ci = parts["classifier"].bounding_box()
_fp = PORTS["classifier"]["feed_inlet"]
_inlet = (X_CLASSIFIER + _fp[0], Y_CLASSIFIER + _fp[1], _fp[2])
PICKUP = [(_outlet[0], _outlet[1], _outlet[2] - HOOD_DROP), (_outlet[0], _outlet[1], Z_UNDER),
          (X_RISER, _outlet[1], Z_UNDER), (X_RISER, _inlet[1], Z_UNDER),
          (X_RISER, _inlet[1], _inlet[2]), _inlet]
parts["duct_pickup"] = pipe(PICKUP)
_fb = parts["fan"].bounding_box()
_fan_inlet = (FAN_X, _fb.max.Y, FAN_Z)
def _at(part_xy, port):
    return (part_xy[0] + port[0], part_xy[1] + port[1], port[2])


_cls_top = _at((X_CLASSIFIER, Y_CLASSIFIER), PORTS["classifier"]["air_outlet"])
_cyc_in = _at((X_COLLECTOR, Y_COLLECTOR), PORTS["dust_collector"]["inlet"])
Z_OVER = _cls_top[2] + 80.0                                  # FREE
FINES = [_cls_top, (_cls_top[0], _cls_top[1], Z_OVER), (_cyc_in[0] - 80.0, _cls_top[1], Z_OVER),
         (_cyc_in[0] - 80.0, _cyc_in[1], _cyc_in[2]), _cyc_in]
parts["duct_fines"] = pipe(FINES)
_clean_out = _at((X_COLLECTOR, Y_COLLECTOR), PORTS["dust_collector"]["clean_outlet"])
Y_RUN = _fb.max.Y + 60.0 + DUCT_R                            # FREE, between fan and classifier
CLEAN = [_clean_out, (_clean_out[0], Y_RUN, _clean_out[2]), (_clean_out[0], Y_RUN, FAN_Z),
         (FAN_X, Y_RUN, FAN_Z), _fan_inlet]
parts["duct_clean"] = pipe(CLEAN)



print(f"  rotor centreline at Z = {CL:.0f} mm")
print(f"  rotor train rotated -90 about X, so its shaft axis runs along machine Y")
print()

# ── does the rotor actually sit on the frame? ───────────────────────────────
print("  INTEGRATION CHECKS")
print("  " + "-" * 62)

fbb = parts["frame"].bounding_box()
rbb = parts["rotor_train"].bounding_box()

checks: list[tuple[str, bool, str]] = []

# 1. The shaft axis must be at the centreline height the frame was built for.
#    Measured off the shaft's own bounding box rather than assumed.
shaft = to_machine(import_step(str(EXPORTS / "rotor_shaft.step")))
sbb = shaft.bounding_box()
axis_z = (sbb.min.Z + sbb.max.Z) / 2
checks.append(("shaft axis at the centreline",
               abs(axis_z - CL) < 1e-6,
               f"model {axis_z:.2f} mm, frame built for {CL:.0f} mm"))

# 2. The shaft must span the two bearing rails the frame put at the stations.
checks.append(("shaft spans both bearing rails",
               sbb.min.Y <= STATIONS["bearing_A"] and sbb.max.Y >= STATIONS["bearing_B"],
               f"shaft Y {sbb.min.Y:.1f} to {sbb.max.Y:.1f}, rails at "
               f"{STATIONS['bearing_A']:.1f} and {STATIONS['bearing_B']:.1f}"))

# 3. Rotor tips must clear the ground with the discharge space intended.
tip_low = CL - SWING_R
checks.append(("rotor tip clears the frame underside",
               tip_low > fbb.min.Z,
               f"lowest tip {tip_low:.0f} mm, frame underside {fbb.min.Z:.0f} mm, "
               f"{tip_low - fbb.min.Z:.0f} mm of discharge space"))

# 4. The rotor must fit inside the frame footprint in X.
checks.append(("rotor swing inside the frame footprint",
               fbb.min.X < -SWING_R and fbb.max.X > SWING_R,
               f"swing +/-{SWING_R:.0f} mm, frame X {fbb.min.X:.0f} to {fbb.max.X:.0f}"))

# 5. The driver sheave hangs at the belt centre distance. Its rim must not
#    foul the rail underneath it, which is the clash this layout invites.
#
#    THIS CHECK USED TO ASSERT NOTHING. It read `driver_low > 0`, which is
#    true for any sheave on any machine whose centreline is above the floor,
#    and it compared against a `top_rail_top` it then never used. It passed
#    on 2026-09-09 while the motor mount rail was running through the sheave,
#    and the interference sweep, not this check, is what caught that. The
#    rail actually under the sheave is the MOTOR mount rail, whose top face
#    frame.py sets at CL - 132 mm so the motor's feet land there, so that is
#    the number to clear. It is a 3 mm margin and it should read as tight,
#    because it is: the sheave rim and the motor's own feet are set by the
#    same two dimensions pulling opposite ways.
driver_low = CL - DRIVER_OD / 2
motor_rail_top = CL - MOTOR_ENVELOPE_H
checks.append(("driver sheave rim clears the motor rail",
               driver_low > motor_rail_top,
               f"driver rim reaches {driver_low:.0f} mm, motor rail top "
               f"{motor_rail_top:.0f} mm, {driver_low - motor_rail_top:.0f} mm clear"))

# 6. The chamber has to WRAP the rotor, measured off both models rather than
#    taken from the spec that built them.
cbb = parts["chamber"].bounding_box()
rot_r = max(abs(rbb.min.X), abs(rbb.max.X))
checks.append(("chamber wraps the rotor swing",
               R_I > rot_r,
               f"rotor reaches {rot_r:.0f} mm, chamber bore {R_I:.0f} mm, "
               f"{R_I - rot_r:.0f} mm clearance"))

# 7. The chamber has to sit BETWEEN the bearings, or the shaft cannot be
#    supported outside it.
checks.append(("chamber sits between the bearings",
               cbb.min.Y > STATIONS["bearing_A"] and cbb.max.Y < STATIONS["bearing_B"],
               f"chamber Y {cbb.min.Y:.1f} to {cbb.max.Y:.1f}, bearings at "
               f"{STATIONS['bearing_A']:.1f} and {STATIONS['bearing_B']:.1f}"))

# 8. The crown has to land where the centreline derivation said it would, which
#    is the number that confirmed the 3.0 m lift height of SPEC 39.
checks.append(("chamber crown confirms the SPEC 39 stack",
               abs(cbb.max.Z - 1242) < 0.5,
               f"crown {cbb.max.Z:.0f} mm against 1,236 plus the 6 mm thicker shell"))

# 9. The chute has to WRAP the chamber in Y, not butt between its end plates.
#    Getting this wrong is not a near miss, it puts the chute's side walls
#    straight through two 572 mm discs, so it is worth an explicit check
#    rather than leaving it to the interference test to discover.
ubb = parts["chute"].bounding_box()
checks.append(("chute wraps the chamber end plates",
               ubb.min.Y <= cbb.min.Y and ubb.max.Y >= cbb.max.Y,
               f"chute Y {ubb.min.Y:.1f} to {ubb.max.Y:.1f}, "
               f"chamber {cbb.min.Y:.1f} to {cbb.max.Y:.1f}"))

# 10. The chute hangs between the same two bearing cross rails the chamber
#     does, and it is wider in Y than the chamber, so it is the part that
#     runs out of room first.
checks.append(("chute clears the bearing cross rails",
               ubb.min.Y > STATIONS["bearing_A"] and ubb.max.Y < STATIONS["bearing_B"],
               f"chute Y {ubb.min.Y:.1f} to {ubb.max.Y:.1f}, nearest rail edge "
               f"{STATIONS['bearing_B'] - ubb.max.Y:.1f} mm away"))

# 11. The machine has to be able to discharge, which means the outlet has to
#     sit above the frame underside with room for a duct beneath it.
checks.append(("chute outlet clears the frame underside",
               ubb.min.Z > fbb.min.Z,
               f"outlet at {ubb.min.Z:.0f} mm, frame underside {fbb.min.Z:.0f} mm, "
               f"{ubb.min.Z - fbb.min.Z:.0f} mm for a duct"))

# 12. The brackets have to REACH BOTH ENDS of the gap they exist to close.
#     This is the check the interference test cannot make, and it is the whole
#     reason OPEN-QUESTIONS 16 stayed open: a bracket that reaches neither the
#     rail nor the chamber sits in mid air, clashes with nothing, and passes
#     every clearance test in this file. So it is asserted from the geometry.
mbb = parts["mount"].bounding_box()
# Rail top face, rebuilt from the same stack frame.py used rather than copied:
# the pedestal underside sits half a bearing OD below the centreline, and the
# top rail's upper face is exactly there.
RAIL_TOP = CL - BRG["station_A_6409"]["OD_mm"] / 2
checks.append(("mount stands ON the bearing rails",
               abs(mbb.min.Z - RAIL_TOP) < 1e-6,
               f"bracket underside {mbb.min.Z:.1f} mm, rail top face "
               f"{RAIL_TOP:.1f} mm"))

# 13. And it has to span the full width of the chamber, both end plates, or
#     only one end is carried.
checks.append(("mount spans both end plates",
               mbb.min.Y <= cbb.min.Y and mbb.max.Y >= cbb.max.Y,
               f"mount Y {mbb.min.Y:.1f} to {mbb.max.Y:.1f}, chamber "
               f"{cbb.min.Y:.1f} to {cbb.max.Y:.1f}"))

# 14. The bracket climbs past the chute. If it did not it would be cutting the
#     shroud, and the pair below proves it clears rather than merely misses.
checks.append(("mount arm clears the chute crown",
               mbb.max.Z > ubb.max.Z,
               f"bracket reaches {mbb.max.Z:.0f} mm, chute crown {ubb.max.Z:.0f} mm"))

# ── DOES EVERY DRIVE ACTUALLY REACH THE THING IT DRIVES? ───────────────────
# ADDED 2026-09-11, OPEN-QUESTIONS 62, and it is the check this file was
# MISSING rather than one it was failing. Fourteen checks above and a
# pair-by-pair interference sweep below, and between them they could not see
# that this file puts the countershaft 901 mm from an auger that a 318 mm gear
# pair has to drive. They could not see it because a clearance test asks
# whether two solids OVERLAP, and two gears that never touch overlap by
# nothing. Same family as items 16 and 55: the failure is a MISSING
# relationship, not a colliding one, and only an assertion finds those.
#
# It survived this long because until 2026-09-10 the auger and the feed rolls
# were concept cylinders with ADDENDUM BLANKS fused to them and their shafts
# did not exist. No gear in this project had ever been required to reach its
# partner. Cutting real gears is what exposed it.
#
# THE POSITIONS BELOW ARE MEASURED OFF THE PLACED SOLIDS, not read from the
# variables that placed them. Checking a solve against itself passes by
# construction and proves nothing (SPRINT-PLAN rule 8).
def axis_xz(shape) -> tuple[float, float]:
    bb = shape.bounding_box()
    return ((bb.min.X + bb.max.X) / 2, (bb.min.Z + bb.max.Z) / 2)


def y_mid(shape) -> float:
    bb = shape.bounding_box()
    return (bb.min.Y + bb.max.Y) / 2


# ── BELTS AND THE CHAIN AS SOLIDS, SPRINT-PLAN B3, 2026-09-15 ──────────────
# Until today no belt existed in the model, so a pulley could be out of its
# partner's plane, or a belt could run through a frame member, and nothing
# could clash. Each is the open-belt envelope of its two wheels in the drive
# plane, built from the PLACED pulleys' axes rather than from the solve.
#
# REPRESENTATIONAL, per rule 9. A V-belt runs with its pitch line inside the
# groove; here each belt is a band of the lecture 3 section B depth sitting ON
# the sheave outside diameter, so it can be seen and swept, not so its radius
# can be quoted. The chain is a band centred on the sprocket pitch circle whose
# 6 x 8 mm section is NOT CITED (ANSI No. 25 plate height and width are outside
# the course material and not in references.bib).
def _hull(c1, r1, c2, r2, y0, width):
    """Convex hull of two circles in machine XZ, from y0 to y0 + width in Y."""
    C = math.dist(c1, c2)
    dx, dz = (c2[0] - c1[0]) / C, (c2[1] - c1[1]) / C
    s_ = (r1 - r2) / C
    k_ = math.sqrt(1 - s_ * s_)
    tangent = []
    for sign in (1, -1):
        nx, nz = s_ * dx - sign * k_ * dz, s_ * dz + sign * k_ * dx
        tangent.append(((c1[0] + r1 * nx, c1[1] + r1 * nz), (c2[0] + r2 * nx, c2[1] + r2 * nz)))
    quad = [tangent[0][0], tangent[0][1], tangent[1][1], tangent[1][0]]
    prism = Solid.extrude(Face(Wire.make_polygon([Vector(x, y0, z) for x, z in quad], close=True)),
                          Vector(0, width, 0))
    cyls = [Solid.make_cylinder(r, width, Plane(origin=(c[0], y0, c[1]), z_dir=(0, 1, 0)))
            for c, r in ((c1, r1), (c2, r2))]
    return cyls[0].fuse(cyls[1], prism).clean()


def belt_band(c1, r1, c2, r2, thickness, y_centre, width):
    y0 = y_centre - width / 2
    return _hull(c1, r1 + thickness, c2, r2 + thickness, y0, width).cut(
        _hull(c1, r1, c2, r2, y0, width))


def belt_set(c1, r1, c2, r2, thickness, y_centre, width, n, pitch):
    bands = [belt_band(c1, r1, c2, r2, thickness, y_centre + (i - (n - 1) / 2) * pitch, width)
             for i in range(n)]
    return bands[0] if n == 1 else Compound(children=bands)


_VB_T, _VB_W, _VB_E = spec("vbelt.belt_thickness_mm"), spec("vbelt.belt_top_width_mm"), \
    spec("vbelt.groove_pitch_e_mm")
parts["belt_main_vbelt"] = belt_set(
    axis_xz(parts["driver_sheave"]), spec("vbelt.driver_sheave_od_mm") / 2,
    (0.0, CL), spec("vbelt.driven_sheave_od_mm") / 2,
    _VB_T, STATIONS["sheave_centre"], _VB_W, spec("vbelt.n_belts"), _VB_E)
_FEED_OD = spec("lineshaft.feed_vbelt_pd_mm") + 2 * spec("vbelt.pitch_to_groove_top_a_mm")
parts["belt_feed_vbelt"] = belt_set(
    axis_xz(parts["feed_sheave"]), _FEED_OD / 2, axis_xz(parts["feed_sheave_ls"]), _FEED_OD / 2,
    _VB_T, _feed_layout.Y_FEED_SHEAVE, _VB_W, spec("lineshaft.feed_vbelt_n_belts"), _VB_E)
parts["belt_flat"] = belt_band(
    axis_xz(parts["flat_pulley_driver"]), spec("drives.flat_belt.driver_pulley_mm") / 2,
    axis_xz(parts["flat_pulley_fan"]), spec("drives.flat_belt.driven_pulley_mm") / 2,
    spec("drives.flat_belt.belt_thickness_mm"), _feed_layout.Y_FLAT_PULLEY,
    spec("drives.flat_belt.belt_width_mm"))
CHAIN_BAND_T, CHAIN_BAND_W = 6.0, 8.0          # NOT CITED, see above
parts["belt_chain"] = belt_band(
    axis_xz(parts["driver_sprocket"]), spec("drives.roller_chain.driver_pd_mm") / 2 - CHAIN_BAND_T / 2,
    axis_xz(parts["driven_sprocket"]), spec("drives.roller_chain.driven_pd_mm") / 2 - CHAIN_BAND_T / 2,
    CHAIN_BAND_T, _feed_layout.Y_CHAIN, CHAIN_BAND_W)

# A belt TOUCHES its two wheels and does not clash with them, so those pairs
# leave the sweep and are asserted here instead (rule 8). A band on the rim
# must sit at zero distance; the chain band must overlap the sprocket teeth.
BELT_WHEELS = {
    "belt_main_vbelt": ("driver_sheave", "rotor_train"),
    "belt_feed_vbelt": ("feed_sheave", "feed_sheave_ls"),
    "belt_flat": ("flat_pulley_driver", "flat_pulley_fan"),
    "belt_chain": ("driver_sprocket", "driven_sprocket"),
}
EXPECTED_CONTACT = {frozenset((b, w)) for b, ws in BELT_WHEELS.items() for w in ws}
EXPECTED_CONTACT.add(frozenset(("fan", "flat_pulley_fan")))     # pulley bore on the fan shaft
EXPECTED_CONTACT.add(frozenset(("torque_limiter", "countershaft")))      # limiter bore on the shaft
EXPECTED_CONTACT |= {frozenset(p) for p in (("duct_hood", "chute"), ("duct_hood", "duct_pickup"),
                                            ("duct_pickup", "classifier"), ("duct_fines", "classifier"),
                                            ("duct_fines", "dust_collector"), ("duct_clean", "dust_collector"),
                                            ("duct_clean", "fan"))}
EXPECTED_CONTACT |= {frozenset(p) for p in (("hoist_rope", "hoist_drum"), ("hoist_rope", "hoist_sheave"),
                                            ("hoist_drum", "hoist_jib"), ("hoist_sheave", "hoist_jib"))}
EXPECTED_CONTACT.add(frozenset(("torque_limiter", "driven_sprocket")))   # facings clamp the sprocket


PLACED = {
    "motor": axis_xz(parts["driver_sheave"]),
    "lineshaft": axis_xz(parts["lineshaft"]),
    "countershaft": axis_xz(parts["countershaft"]),
    "auger_shaft": axis_xz(parts["auger_shaft"]),
    "feed_roll_driven": axis_xz(parts["feed_roll_shaft_driven"]),
    "feed_roll_idler": axis_xz(parts["feed_roll_shaft_idler"]),
    "fan": axis_xz(parts["flat_pulley_fan"]),
}
checks.extend(_feed_layout.check_meshes(PLACED))

# EVERY DRIVE PAIR SHARES A PLANE. A V-belt, chain or gear pair that is out of
# plane clashes with nothing, because the belt and chain are not modelled and
# the gears simply miss. The line shaft sat 15 mm out of its sheave plane until
# today and this is the check that would have said so.
for label, a_, b_ in (("feed V-belt sheaves", "feed_sheave", "feed_sheave_ls"),
                      ("chain sprockets", "driver_sprocket", "driven_sprocket"),
                      ("helical pair", "helical_pinion", "helical_wheel"),
                      ("spur reduction pair", "spur_pinion", "spur_gear"),
                      ("1:1 timing pair", "oneone_gear_driven", "oneone_gear_idler")):
    d = y_mid(parts[a_]) - y_mid(parts[b_])
    checks.append((f"{label} in one plane", abs(d) < 0.5,
                   f"Y {y_mid(parts[a_]):.1f} and {y_mid(parts[b_]):.1f}, {d:+.1f} mm"))

# EVERY MOUNTED PART IS ON ITS SHAFT: concentric, and inside the shaft's length.
MOUNTED = [("feed_sheave_ls", "lineshaft"), ("flat_pulley_driver", "lineshaft"),
           ("torque_limiter", "countershaft"),
           ("driver_sprocket", "lineshaft"), ("driven_sprocket", "countershaft"),
           ("helical_pinion", "countershaft"), ("helical_wheel", "auger_shaft"),
           ("spur_pinion", "auger_shaft"), ("feed_roll_driven", "feed_roll_shaft_driven"),
           ("feed_roll_idler", "feed_roll_shaft_idler"), ("spur_gear", "feed_roll_shaft_driven"),
           ("oneone_gear_driven", "feed_roll_shaft_driven"),
           ("oneone_gear_idler", "feed_roll_shaft_idler")]
MOUNTED += [(name, shaft) for name, _, _, _, _, shaft in BEARINGS if shaft != "rotor_shaft"]
_off_shaft = []
for part_name, shaft_name in MOUNTED:
    px, pz = axis_xz(parts[part_name])
    sx, sz = axis_xz(parts[shaft_name])
    sbb_ = parts[shaft_name].bounding_box()
    if not (math.hypot(px - sx, pz - sz) < 0.5
            and sbb_.min.Y - 1e-6 <= y_mid(parts[part_name]) <= sbb_.max.Y + 1e-6):
        _off_shaft.append(f"{part_name} at ({px:.1f}, {y_mid(parts[part_name]):.1f}, "
                          f"{pz:.1f}) not on {shaft_name}")
checks.append(("every mounted part is on its shaft", not _off_shaft,
               f"{len(MOUNTED)} parts, concentric to 0.5 mm and inside the shaft length"
               + ("; " + "; ".join(_off_shaft) if _off_shaft else "")))

# EVERY GEAR PAIR ENGAGES, by the two-sided argument. At rest the sweep below
# must read zero; turned a twentieth of a tooth pitch EITHER way, the driven
# gear must hit its driver. Zero overlap alone is also what two gears that miss
# each other entirely would give, which is OPEN-QUESTIONS 62 in one line.
for label, drv, dvn, drv_xz, dvn_xz, y_, spin_, teeth in (
        ("helical pair", "helical_pinion", "helical_wheel", (CS_X, CS_Z), (AU_X, AU_Z),
         _feed_layout.Y_HELICAL, _sp_hw, spec("helical_gear.gear_teeth")),
        ("spur reduction pair", "spur_pinion", "spur_gear", (AU_X, AU_Z), (RD_X, RD_Z),
         _feed_layout.Y_SPUR, _sp_sg, spec("spur_gear.reduction_gear_teeth")),
        ("1:1 timing pair", "oneone_gear_driven", "oneone_gear_idler", (RD_X, RD_Z),
         (RI_X, RI_Z), _feed_layout.Y_ONEONE, _sp_1i, spec("spur_gear.oneone_pair_teeth"))):
    nudge = 360.0 / teeth / 20.0
    src = step(dvn.replace("_driven", "").replace("_idler", ""))
    hits = [intersect_volume(parts[drv], place_centred(src, dvn_xz[0], y_, dvn_xz[1],
                                                       spin_ + d)) for d in (-nudge, nudge)]
    checks.append((f"{label} teeth engage", min(hits) > 1e-6,
                   f"turned {nudge:.3f} deg each way: {hits[0] / 1000:.2f} and "
                   f"{hits[1] / 1000:.2f} cm3 of contact"))

# The flighting BUTTS the drive section: its core starts at the shaft's end face.
_gap = parts["feed_auger"].bounding_box().min.Y - parts["auger_shaft"].bounding_box().max.Y
checks.append(("flight core butts the auger drive section", abs(_gap) < 1e-6,
               f"{_gap:+.3f} mm between them"))

# Shaft lengths against _feed_layout.END, so a script that changes its own END
# allowance without the shared table fails here rather than shifting a plane.
for key, span_key in (("lineshaft", "lineshaft.bearing_span_mm"),
                      ("countershaft", "countershaft.bearing_span_mm"),
                      ("auger_shaft", "auger_shaft.bearing_span_mm")):
    L = parts[key].bounding_box().size.Y
    want = spec(span_key) + 2 * _feed_layout.END[key]
    checks.append((f"{key} length matches the shared END table", abs(L - want) < 1e-6,
                   f"STEP {L:.1f} mm, span + 2 END = {want:.1f} mm"))

# EVERY BEARING STANDS ON STEEL. Grown half a millimetre downward it must hit
# the frame, and the sweep below proves it does not overlap it at rest. The
# same two-sided argument as the chute seal and the bolted joint.
_unsupported = []
for name, *_ in BEARINGS:
    b_ = probes.get(name) or parts[name]
    if intersect_volume(b_.moved(Location((0, 0, -0.5))), parts["frame"]) <= 1e-6:
        _unsupported.append(name)
checks.append(("every bearing bears on the frame", not _unsupported,
               f"{len(BEARINGS)} bearings probed 0.5 mm down"
               + (f", NOT TOUCHING: {', '.join(_unsupported)}" if _unsupported else "")))
_seat_below = {k: envelope(e)["OD_mm"] / 2 for k, e in
               (("lineshaft", "lineshaft_6206"), ("countershaft", "countershaft_6206"),
                ("auger_shaft", "auger_shaft_6209"), ("feed_roll_driven", "feed_roll_6212"))}
checks.append(_feed_layout.check_supported(fbb.max.Z, _seat_below))

# THE HOPPER RESTS ON ITS BRACKETS (OPEN-QUESTIONS 66): half a millimetre down
# its sloping walls must hit the frame, and the sweep proves they do not at rest.
_hop_bear = intersect_volume(parts["hopper"].moved(Location((0, 0, -0.5))), parts["frame"])
checks.append(("hopper bears on its frame brackets", _hop_bear > 1e-6,
               f"{_hop_bear / 1000:.3f} cm3 when probed 0.5 mm down"))

# The spout is carried by the chamber: half a millimetre down it must hit.
_spout = intersect_volume(parts["auger_trough"].moved(Location((0, 0, -0.5))), parts["chamber"])
checks.append(("auger spout seats on the chamber crown", _spout > 1e-6,
               f"{_spout / 1000:.3f} cm3 when probed 0.5 mm down"))

# The chain guard's holes are CONCENTRIC with both shafts. A cylinder just
# inside each hole must miss the guard and one just outside must hit it.
for shaft_name, hole_d in (("lineshaft", spec("lineshaft.diameter_mm") + 20.0),
                           ("countershaft", spec_block("countershaft.torque_limiter")["DH_mm"] + 20.0)):
    sx, sz = axis_xz(parts[shaft_name])
    def _probe(r):
        return Cylinder(r, 200, rotation=(-90, 0, 0)).located(
            Location((sx, _feed_layout.Y_CHAIN, sz)))
    inside = intersect_volume(_probe(hole_d / 2 - 0.5), parts["guarding"])
    outside = intersect_volume(_probe(hole_d / 2 + 0.5), parts["guarding"])
    checks.append((f"guard hole concentric on the {shaft_name}",
                   inside <= 1e-6 and outside > 1e-6,
                   f"{inside / 1000:.3f} cm3 just inside, {outside / 1000:.3f} cm3 just outside"))

# EVERY BELT AND THE CHAIN REACH BOTH THEIR WHEELS, SPRINT-PLAN B3.
for belt, wheels in BELT_WHEELS.items():
    for wheel in wheels:
        if belt == "belt_chain":
            v = intersect_volume(parts[belt], parts[wheel])
            checks.append((f"{belt} engages {wheel}", v > 1e-6, f"{v / 1000:.2f} cm3 into the teeth"))
        else:
            d = parts[belt].distance_to(parts[wheel])
            checks.append((f"{belt} sits on {wheel}", d < 0.5, f"{d:.3f} mm from the rim"))
_fan_bore = parts["flat_pulley_fan"].distance_to(parts["fan"])
checks.append(("fan pulley is on the fan shaft", _fan_bore < 0.01, f"{_fan_bore:.3f} mm"))
# THE DUCTS REACH WHAT THEY CONNECT, and stay inside the routes their pressure
# drop was bounded on (classifier-duct.md).
for a_, b_, label in (("duct_hood", "chute", "pickup hood seats on the chute outlet"),
                      ("duct_hood", "duct_pickup", "pickup duct leaves the hood"),
                      ("duct_pickup", "classifier", "pickup duct reaches the classifier inlet"),
                      ("duct_fines", "classifier", "fines duct leaves the classifier top"),
                      ("duct_fines", "dust_collector", "fines duct reaches the cyclone inlet"),
                      ("duct_clean", "dust_collector", "clean-air duct leaves the filter"),
                      ("duct_clean", "fan", "clean-air duct reaches the fan inlet")):
    d = parts[a_].distance_to(parts[b_])
    checks.append((label, d < 0.5, f"{d:.3f} mm"))
for label, pts, bound in (("pickup duct route", PICKUP, 4.0), ("fines duct route", FINES, 2.5),
                          ("clean-air duct route", CLEAN, 6.0)):
    Lr = route_length(pts)
    checks.append((f"{label} inside its pressure drop bound", Lr <= bound, f"{Lr:.2f} m against {bound} m"))

# THE HOIST IS CONNECTED, and its hook, fully raised, hangs over the hopper.
for a_, b_, tol, label in (("hoist_rope", "hoist_drum", 0.5, "hoist rope lies in the drum grooves"),
                           ("hoist_rope", "hoist_sheave", 0.5, "hoist rope lies in the sheave groove"),
                           ("hoist_drum", "hoist_jib", 0.01, "hoist drum is on its shaft"),
                           ("hoist_sheave", "hoist_jib", 0.01, "hoist sheave is on its pin")):
    d = parts[a_].distance_to(parts[b_])
    checks.append((label, d < tol, f"{d:.3f} mm"))
_hbb = parts["hopper"].bounding_box()
_hook = parts["hoist_rope"].bounding_box()
_hook_slice = parts["hoist_rope"].intersect(Box(4000, 4000, 1).moved(Location((0, 0, _hook.min.Z + 1))))
_hs = Compound(children=[copy.copy(x) for x in _hook_slice]).bounding_box()   # intersect returns a ShapeList
_hx, _hy = (_hs.min.X + _hs.max.X) / 2, (_hs.min.Y + _hs.max.Y) / 2
checks.append(("raised hook hangs over the hopper mouth",
               _hbb.min.X < _hx < _hbb.max.X and _hbb.min.Y < _hy < _hbb.max.Y and _hook.min.Z > _hbb.max.Z,
               f"hook at X {_hx:.0f}, Y {_hy:.0f}, Z {_hook.min.Z:.0f} over a rim at Z {_hbb.max.Z:.0f}"))
for a_, b_, label in (("torque_limiter", "countershaft", "torque limiter bore is on the countershaft"),
                      ("torque_limiter", "driven_sprocket", "torque limiter clamps the 124T sprocket")):
    d = parts[a_].distance_to(parts[b_])
    checks.append((label, d < 0.01, f"{d:.3f} mm"))

for label, ok, detail in checks:
    print(f"    {'PASS' if ok else 'FAIL'}  {label:<38} {detail}")
failed = [c for c in checks if not c[1]]

# ── real interference, every pair ───────────────────────────────────────────
print()
print("  INTERFERENCE, every pair (want 0 everywhere)")
print("  " + "-" * 62)
names = list(parts)
clashes = 0
_clash_pairs: list[str] = []
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        na, nb = names[i], names[j]
        if frozenset((na, nb)) in EXPECTED_CONTACT:
            print(f"    {'contact':<6} {na} x {nb:<14} asserted above, not a clash")
            continue
        if not boxes_overlap(parts[na], parts[nb]):
            print(f"    {'skip':<6} {na} x {nb:<14} boxes do not overlap")
            continue
        v = intersect_volume(parts[na], parts[nb])
        hit = v > 1e-6
        clashes += hit
        if hit:
            _clash_pairs.append(f"{na} x {nb}")
        print(f"    {'CLASH' if hit else 'clear':<6} {na} x {nb:<14} "
              f"{v / 1000:,.2f} cm3")
# THE SWEEP NOW GATES THE EXPORT, 2026-09-15. It printed CLASH and the file
# exported anyway, which is how an 8 cm3 clash between the frame and the auger
# flighting reached a STEP on disk before anyone read the log.
checks.append(("zero interference across every pair", clashes == 0,
               f"{clashes} clashing pair(s)" + (": " + ", ".join(_clash_pairs) if clashes else "")))
if clashes:
    print("    Something is cutting something. The frame pedestals, a rail")
    print("    under the swing circle, or the chamber hung at the wrong height.")
else:
    print()
    print(f"    ZERO CLASHES ACROSS ALL {len(parts)} PARTS, first reached 2026-09-10.")
    print("    Four findings got it here, and they were four different kinds of")
    print("    wrong, which is the argument for running this sweep at all:")
    print("      1. frame.py's motor mount rail sat at TOP_RAIL_Z with no")
    print("         reference to the motor's own shaft height, and ran through")
    print("         the driver sheave. A BUG. Fixed at the source, CL - 132 mm.")
    print("      2. The driven sprocket carried sprockets.step's own side-by-")
    print("         side layout offset of 281.5 mm into machine coordinates,")
    print("         landing at X = 766 instead of 485. A BUG, and no placement")
    print("         would have fixed it. Re-centred on its own bore axis.")
    print("      3. frame.footprint_mm.value.y was 800 mm, set 2026-09-06")
    print("         against the rotor shaft alone because no drivetrain part")
    print("         existed yet to check it against. NOT a bug: a design input")
    print("         that was right for everything it had been tested against")
    print("         and wrong for the machine. The motor's far face is at")
    print("         Y = -465 mm and the frame ended at -127.5 mm. Grown to")
    print("         1250 mm, all of it at -Y, params.json revision 28.")
    print("      4. guarding.py's shell had NO SHAFT HOLES, so the countershaft")
    print("         cut through both 2 mm walls. Read as part of finding 3 at")
    print("         first and it is not: growing the frame left it untouched.")
    print("         The giveaway was the shape of the clash, two slivers at")
    print("         exactly the wall thickness. Both shafts are bored now.")
    print()
    print("    STILL OPEN and NOT closed by any of the above, OPEN-QUESTIONS 55:")
    print("    the driver sheave and the chain sprocket stack 254 mm outboard")
    print("    of a 60 mm IEC 132M shaft stub, and drives.flat_belt puts a")
    print("    224 mm motor pulley on the same shaft that is not modelled at")
    print("    all. Three drives on one motor shaft extension is not something")
    print("    a clearance sweep can catch, because nothing is touching.")

# ── the tip clearance, proved in BOTH directions ────────────────────────────
# A clearance check that only asks "is it clear" passes just as happily when
# the screen is 200 mm too far out as when it is exactly right. So the swept
# rotor envelope is tested twice: grown to the clearance it is entitled to,
# where it must be clear, and then grown half a millimetre PAST it, where it
# must hit. The second is the one that proves the screen is where it is
# claimed to be rather than merely out of the way.
def swept(radius: float):
    """The volume the rotor claims, as a cylinder on the rotor axis."""
    return Cylinder(radius, W_IN, rotation=(-90, 0, 0)).located(
        Location((0, STATIONS["rotor_centre"], CL)))


entitled = intersect_volume(swept(R_I - 0.01), parts["screen"])
probe = intersect_volume(swept(R_I + 0.5), parts["screen"])
print()
print("  TIP CLEARANCE, checked from both sides")
print(f"    envelope at {R_I - 0.01:.2f} mm, the clearance the rotor is owed:  "
      f"{entitled / 1000:,.3f} cm3  {'FAIL' if entitled > 1e-6 else 'clear'}")
print(f"    envelope at {R_I + 0.5:.2f} mm, half a mm past it:               "
      f"{probe / 1000:,.3f} cm3  "
      f"{'screen is there' if probe > 1e-6 else 'FAIL, screen is not there'}")
# ── the chute seal, by the same two-sided argument ─────────────────────────
# The chute is a SHROUD: its inner face is exactly the chamber's outer envelope,
# so the two touch rather than overlap. Contact and a gap both read as 0.00 cm3
# in the interference test, and they are opposite outcomes: contact is a sealed
# joint, a gap leaks conductive combustible dust out of the bottom of the mill.
# So the chamber envelope is grown half a millimetre and MUST hit.
def chamber_envelope(radius: float):
    """The chamber's outer envelope, over its own axial length."""
    return Cylinder(radius, cbb.size.Y, rotation=(-90, 0, 0)).located(
        Location((0, (cbb.min.Y + cbb.max.Y) / 2, CL)))


slides_in = intersect_volume(chamber_envelope(R_CO - 0.5), parts["chute"])
seals = intersect_volume(chamber_envelope(R_CO + 0.5), parts["chute"])
print()
print("  CHUTE SEAL, the same two-sided argument")
print(f"    chamber at {R_CO - 0.5:.1f} mm, half a mm under:  "
      f"{slides_in / 1000:,.3f} cm3  "
      f"{'FAIL, chute is inside the chamber' if slides_in > 1e-6 else 'slides in'}")
print(f"    chamber at {R_CO + 0.5:.1f} mm, half a mm over:   "
      f"{seals / 1000:,.3f} cm3  "
      f"{'chute is in contact' if seals > 1e-6 else 'FAIL, there is a GAP'}")
if seals <= 1e-6:
    print("    A gap here is not a clearance, it is a dust leak at the one")
    print("    joint that is below the grinding chamber. See hazards.")

# ── the bolted joint, by the same two-sided argument ───────────────────────
# The cleat's outer face IS the chamber end plate's outer face, so the two
# touch rather than overlap and the interference test reads 0.00 cm3 for a
# bolted joint and 0.00 cm3 for a bracket dangling 20 mm short of the chamber.
# Those are opposite outcomes and this is the part where telling them apart
# matters most: a bracket that misses is exactly the failure OPEN-QUESTIONS 16
# was about. So the bracket is grown half a millimetre along Y and MUST hit.
mount_probe = parts["mount"].moved(Location((0, 0.5, 0)))
mount_back = parts["mount"].moved(Location((0, -0.5, 0)))
hit_a = intersect_volume(mount_probe, parts["chamber"])
hit_b = intersect_volume(mount_back, parts["chamber"])
print()
print("  BOLTED JOINT, the same two-sided argument")
print(f"    bracket set shifted +0.5 mm in Y:  {hit_a / 1000:,.3f} cm3  "
      f"{'B-side cleat is in contact' if hit_a > 1e-6 else 'FAIL, a GAP on the B side'}")
print(f"    bracket set shifted -0.5 mm in Y:  {hit_b / 1000:,.3f} cm3  "
      f"{'A-side cleat is in contact' if hit_b > 1e-6 else 'FAIL, a GAP on the A side'}")
print("    A shift toward +Y presses the B-side cleats into their end plate and")
print("    pulls the A-side ones away, and a shift toward -Y does the reverse.")
print("    Both must hit. One hit alone would mean only one end is carried,")
print("    which is the failure this whole part exists to prevent.")
# And the volume is checkable by hand, which is the point of a probe whose
# answer is a number rather than a yes: two cleats and two arms bearing on one
# end plate, swept half a millimetre.
_cw = spec("chamber_mount.cleat_width_mm")
_ch = spec("chamber_mount.cleat_height_mm")
_tp = spec("chamber_mount.plate_thickness_mm")
_nb = spec("chamber_mount.bolts_per_bracket")
_by_hand = 2 * 0.5 * (_cw * _ch - _nb * math.pi * 13.0 ** 2 / 4 + _cw * _tp)
print(f"    by hand, 2 cleats of {_cw:.0f} x {_ch:.0f} less {_nb} holes, plus 2 arm ends")
print(f"    of {_cw:.0f} x {_tp:.0f}, swept 0.5 mm:  {_by_hand / 1000:,.3f} cm3 against "
      f"{hit_a / 1000:,.3f} measured")
if hit_a <= 1e-6 or hit_b <= 1e-6:
    checks.append(("both cleats bear on their end plate", False,
                   "a bracket is not touching the chamber it is meant to hold"))
    failed = [c for c in checks if not c[1]]

if entitled > 1e-6 or probe <= 1e-6:
    checks.append(("tip clearance is exactly the spec", False,
                   "the screen face is not at swing + tip clearance"))
if slides_in > 1e-6 or seals <= 1e-6:
    checks.append(("chute seals against the chamber", False,
                   "the shroud is not in contact with the chamber envelope"))
    failed = [c for c in checks if not c[1]]

# TWO EXPORTS, and the difference matters.
#
# The DELIVERABLE carries the real perforated screen, because it is the machine
# and the screen has 1,668 holes in it. The RENDER copy carries the envelope
# instead, because the 1,674 faces those holes create defeat the render and
# drawing pipelines: they do not fail fast, they run for two minutes and then
# fail, which is worse. Anything measured or dimensioned must come from the
# deliverable. Anything looked at may come from the render copy.
#
# Writing the envelope into the deliverable to make the pictures easy would be
# the wrong way round, and it is what this file did until the screen existed.
# NOTHING IS EXPORTED IF A CHECK FAILED, and this gate is new on 2026-09-11.
# The export used to run first and raise afterwards, so a failing run still
# left a STEP on disk for drawings.py, exploded.py and every render to read.
# With OPEN-QUESTIONS 62 open that is not a cosmetic ordering problem: it
# would be a model of a machine that cannot be assembled, and the whole
# downstream pipeline would be drawn from it.
_failed_now = [c for c in checks if not c[1]]
if _failed_now:
    print()
    print(f"  {len(_failed_now)} CHECK(S) FAILED. NOTHING IS EXPORTED.")
    for label, _, detail in _failed_now:
        print(f"    FAIL  {label:<38} {detail}")
    print()
    print("  Nothing downstream (drawings, exploded, renders, S4 masses) may read a")
    print("  model that failed an integration check. Fix the cause, not the check.")
    raise SystemExit(f"\n  export suppressed, {len(_failed_now)} check(s) failed")

for name, shape in parts.items():
    shape.label = name
screen_real.label = "screen"
deliverable = {**parts, "screen": screen_real}
asm = Compound(children=list(deliverable.values()))
asm.label = "machine_assembly"
out = EXPORTS / "machine_assembly.step"
export_step(asm, str(out), unit=Unit.MM)

# COPIES, NOT THE SAME SHAPES. A build123d Shape has ONE parent, and
# Compound(children=...) sets it. Building a second compound over the same
# shapes therefore does not share them, it STEALS them: the first compound is
# silently emptied and every number read from it afterwards is wrong. It was
# caught here by the machine envelope printing 572 x 262 x 572 mm, which is the
# chamber's bounding box, for an assembly that is 1,275 mm across. Nothing
# raised. Same family as the Compound transform trap above, and both bite for
# the same reason: the wrapper moves or empties while the geometry does not.
# THE RENDER COPY CARRIES THE FRAME ENVELOPE, 2026-09-16, for the screen's
# reason: the fused 7,368-face frame stalled MD2-010 and MD2-101 in drawings.py.
# frame_envelope.py builds it from the same frame_members.json frame.py writes.
_frame_env = import_step(str(EXPORTS / "frame_envelope.step"))
_frame_env.label = "frame"
render_copy = Compound(children=[_frame_env] + [copy.copy(s) for n, s in parts.items() if n != "frame"])
render_copy.label = "machine_assembly_render"
out_render = EXPORTS / "machine_assembly_render.step"
export_step(render_copy, str(out_render), unit=Unit.MM)

# Bought-out parts whose mass is a catalogue fact rather than a measurement of
# the envelope standing in for them. See the manifest block below for why the
# motor is the only entry and why its old 43.6 kg was wrong in the same way its
# 192.9 kg would be. Declared here because the running total and the manifest
# must not disagree; exploded.py asserts that they do not.
CATALOGUE_MASS_KG = {
    "motor": float(spec_block("power.motor.catalogue_reference")
                   ["performance_50Hz_4pole"]["approx_mass_kg"]),
}

abb = asm.bounding_box()
print()
print(f"  {'part':<16} {'mass kg':>9}")
total = 0.0
for name, shape in parts.items():
    # The screen is carried as its solid envelope for the booleans above, so
    # its mass is read from the real perforated part instead. Reporting the
    # envelope would overstate the screen by 37.5 percent, which is the open
    # area, and machine mass is what study S4 loads the frame with.
    m = CATALOGUE_MASS_KG.get(
        name, (screen_real if name == "screen" else shape).volume * RHO)
    total += m
    note = ("  perforated part, not the envelope" if name == "screen"
            else "  CATALOGUE, not the envelope volume" if name in CATALOGUE_MASS_KG
            else "")
    print(f"    {name:<14} {m:>9.1f}{note}")
print(f"    {'':<14} {total:>9.1f}  total so far")

# THE MANIFEST exploded.py builds the bill of materials from, D1 2026-09-16.
# One row per placed part, measured here, so the BOM cannot count a part the
# machine does not carry or miss one it does. Written only after every check
# passed, behind the same export gate as the STEP files.
#
# ONE PART'S MASS IS NOT ITS VOLUME, added 2026-09-16 with the catalogue motor.
# Every other row here is a part THIS PROJECT DESIGNED, so weighing the solid
# is the honest number and is the whole point of measuring rather than
# estimating. The motor is bought: the envelope is solid where a motor is a
# frame, a stator, a rotor and air, and weighed as steel it reads 192.9 kg
# against a catalogue 78. It read 43.6 kg until today, which was not more
# correct, only more plausible, because the old block happened to be small
# enough to look like a motor. A bought-out part's mass is a catalogue fact,
# and reading it from the same block that gives the body its dimensions keeps
# the BOM, this manifest and S4_frame.py on one number.
_manifest = {}
for name, shape in parts.items():
    real_ = screen_real if name == "screen" else shape
    bb_ = real_.bounding_box()
    _mass = CATALOGUE_MASS_KG.get(name, real_.volume * RHO)
    _manifest[name] = {"mass_kg": round(_mass, 4), "solids": len(real_.solids()),
                       "bbox_mm": [round(bb_.size.X), round(bb_.size.Y), round(bb_.size.Z)]}
(EXPORTS / "machine_manifest.json").write_text(json.dumps(
    {"revision": spec("meta.revision"), "total_kg": round(total, 4), "parts": _manifest}, indent=1))
print(f"  -> {EXPORTS / 'machine_manifest.json'}")
print()
print(f"  machine envelope {abb.size.X:.0f} x {abb.size.Y:.0f} x "
      f"{abb.size.Z:.0f} mm, standing {abb.max.Z:.0f} mm tall")
print(f"  {len(asm.solids())} solids, {len(asm.faces()):,} faces "
      f"({len(render_copy.faces()):,} in the render copy)")
print()
print("  DRIVETRAIN REMAINDER ADDED 2026-09-10: driver_sheave, driver_sprocket,")
print("  motor, countershaft, driven_sprocket, guarding, feed_auger, feed_rolls,")
print("  hopper, classifier. Nine placements are FREE LAYOUT CALLS (see the")
print("  comment above the drivetrain block); only the motor and countershaft")
print("  AXIAL positions are spec-derived. ADDED 2026-09-15, SPRINT-PLAN B1 to B5 and")
print("  OQ66: the sack hoist, the classifier fan, belts and chain as bands, the")
print("  torque limiter, the classifier ducts, and the hopper's brackets.")
print()
print("  THE CHAMBER IS NOW HELD. Until revision 18 this file ended by saying")
print("  that nothing in the model attached the chamber to the frame and that")
print("  the interference test could not catch it, because a part that touches")
print("  nothing clashes with nothing. Four brackets now carry it, checks 12 to")
print("  14 assert that they reach both ends of the gap, and the two-sided")
print("  probe above proves both cleats BEAR rather than merely miss. The")
print("  brackets were sized before they were drawn, in")
print("  03-CALCULATIONS/chamber-mounting.md, and the check that governed them")
print("  was the mount natural frequency rather than any stress.")
print(f"  -> {out}                 the machine, perforated screen and all")
print(f"  -> {out_render}   envelope screen, for renders and drawings only")

if failed:
    raise SystemExit(f"\n  {len(failed)} integration check(s) FAILED")
