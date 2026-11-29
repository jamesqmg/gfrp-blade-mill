"""Auger trough and discharge spout.  Built in MACHINE coordinates.

NEW 2026-09-15, SPRINT-PLAN A4. Until today the auger discharged into nothing:
there was a flight over the chamber's inlet throat and no casing between them.

CONCEPT GEOMETRY, labelled per SPRINT-PLAN rule 9. No element file owns a
trough, and nothing here may be dimensioned in the paper. What is NOT free:

    trough axis      _feed_layout.AUGER, the solved auger position
    inner radius     feed_auger.diameter_mm / 2 plus FLIGHT_CLEAR
    trough length    _feed_layout.Y_TROUGH, which clears bearing B's pedestal
                     at one end and covers the whole throat at the other
    outlet           chamber.inlet_throat_width_mm across, chamber internal
                     width along, exactly the hole chamber.py cuts in the crown

What is free: the wall (3 mm sheet), the flight clearance (10 mm), the side
wall height above the axis (half a flight radius), and the shaft clearance hole.

THE SPOUT IS CARRIED BY THE CHAMBER. Its underside is cut to the chamber's own
outer cylinder, so the two touch rather than overlap, and
`machine_assembly.py` proves contact with the same half-millimetre two-sided
probe it uses on the chute. A spout that stops short would clash with nothing
and pass every clearance test, which is SPRINT-PLAN rule 8.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python auger_trough.py
"""
from build123d import (Align, Box, BuildPart, Cylinder, Location, Mode, Unit,
                       export_step)

import _feed_layout as FL
from _spec import EXPORTS, banner, spec

banner("auger_trough")

AX_X, AX_Z = FL.AUGER
R_FLIGHT = spec("feed_auger.diameter_mm") / 2
R_IN = R_FLIGHT + FL.FLIGHT_CLEAR
R_OUT = R_IN + FL.TROUGH_WALL
T = FL.TROUGH_WALL
Y0, Y1 = FL.Y_TROUGH
CL = spec("frame.rotor_centreline_height_mm")
R_CHAMBER = (spec("rotor.diameter_mm") / 2 + spec("chamber.tip_clearance_mm")
             + spec("chamber.wall_thickness_mm"))
THROAT_X = spec("chamber.inlet_throat_width_mm")
TY0, TY1 = FL.Y_THROAT
CORE_D = spec("auger_shaft.diameter_mm")

SIDE_H = R_FLIGHT / 2          # FREE: side walls rise half a flight radius above the axis
SHAFT_HOLE = CORE_D + 20.0     # FREE: clearance in the end plates, not a seal
SPOUT_BASE_Z = CL + R_CHAMBER - 60.0   # below the crown everywhere the spout sits

if not (Y0 < TY0 and TY1 < Y1):
    raise RuntimeError(f"trough Y {Y0:.1f} to {Y1:.1f} does not cover the throat "
                       f"{TY0:.1f} to {TY1:.1f}; the flight would discharge past it")
if AX_Z - R_OUT <= CL + R_CHAMBER:
    raise RuntimeError("trough underside is at or below the chamber crown")


def along_y(radius, y0, y1):
    return Cylinder(radius, y1 - y0, rotation=(-90, 0, 0),
                    align=(Align.CENTER, Align.CENTER, Align.MIN)).located(
        Location((AX_X, y0, AX_Z)))


def box(x0, x1, y0, y1, z0, z1):
    return Box(x1 - x0, y1 - y0, z1 - z0).located(
        Location(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))


top = AX_Z + SIDE_H
# The outer cylinder is a full circle; everything above the side wall top is
# trimmed off, or a 3 mm sliver of its upper arc survives outside the inner box.
outer = (along_y(R_OUT, Y0, Y1) + box(-R_OUT, R_OUT, Y0, Y1, AX_Z, top)
         - box(-R_OUT - 1, R_OUT + 1, Y0 - 1, Y1 + 1, top, AX_Z + R_OUT + 1))
inner = along_y(R_IN, Y0 + T, Y1 - T) + box(-R_IN, R_IN, Y0 + T, Y1 - T, AX_Z, top + 50)
trough = outer - inner
v_shell = trough.volume

# shaft holes through both end plates
trough = trough - along_y(SHAFT_HOLE / 2, Y0 - 1, Y0 + T + 1) \
    - along_y(SHAFT_HOLE / 2, Y1 - T - 1, Y1 + 1)
if trough.volume >= v_shell - 1.0:
    raise RuntimeError("end plate shaft holes removed nothing")

# spout: a rectangular duct from the trough floor down onto the chamber crown
spout_outer = box(-THROAT_X / 2 - T, THROAT_X / 2 + T, TY0 - T, TY1 + T,
                  SPOUT_BASE_Z, AX_Z)
chamber_body = Cylinder(R_CHAMBER, (TY1 - TY0) * 3, rotation=(-90, 0, 0)).located(
    Location((0, (TY0 + TY1) / 2, CL)))
spout = spout_outer - chamber_body - along_y(R_IN, Y0, Y1)
body = trough + spout
v_before = body.volume
# the outlet, straight through trough floor and spout, the throat's own footprint
body = body - box(-THROAT_X / 2, THROAT_X / 2, TY0, TY1, SPOUT_BASE_Z - 10, AX_Z)
if body.volume >= v_before - 1.0:
    raise RuntimeError("the outlet cut removed nothing: the flight has nowhere to discharge")
if abs(body.bounding_box().max.Z - top) > 1e-6:
    raise RuntimeError(f"trough reaches Z {body.bounding_box().max.Z:.1f}, above its "
                       f"side wall top {top:.1f}: part of the outer arc was not trimmed")
if len(body.solids()) != 1:
    raise RuntimeError(f"trough and spout came out as {len(body.solids())} bodies")

out = EXPORTS / "auger_trough.step"
export_step(body, str(out), unit=Unit.MM)
bb = body.bounding_box()
print("  CONCEPT GEOMETRY, rule 9. Nothing here is dimensioned in the paper.")
print(f"  trough axis X {AX_X:.0f}, Z {AX_Z:.1f}; inner R {R_IN:.0f}, wall {T:.0f} mm")
print(f"  Y {Y0:.1f} to {Y1:.1f}, outlet over the throat {TY0:.1f} to {TY1:.1f}, "
      f"{THROAT_X:.0f} mm across")
print(f"  trough floor underside Z {AX_Z - R_OUT:.1f}, chamber crown Z {CL + R_CHAMBER:.1f}")
print(f"  spout seated on the chamber outer cylinder R {R_CHAMBER:.0f}")
print(f"  bbox {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm, "
      f"Z {bb.min.Z:.0f} to {bb.max.Z:.0f}")
print(f"  volume {body.volume / 1000:,.1f} cm3, mass {body.volume * 7.85e-6:.2f} kg")
print(f"  -> {out}")
