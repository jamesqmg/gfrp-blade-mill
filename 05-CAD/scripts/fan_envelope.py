"""Classifier fan and its stand, as an ENVELOPE, in machine coordinates.  SPRINT-PLAN B2.

A PURCHASED PART, so an envelope and not a model (SIMULATION.md: catalogue parts
enter as loads or restraints, never as meshes). flat-belt.md derives a 332 W fan
duty inside the 1.1 kW allocation (SPEC 37) at 2760 rev/min, and flat-pulleys.md
sets the fan shaft at 28 mm as an INTERFACE REQUIREMENT on whatever fan is
bought (classifier.fan_shaft_dia_mm). Those two are the only spec keys here.

WHERE IT IS, and that part is not free: _feed_layout.STATIONS["fan"] puts the
shaft 800 mm from the line shaft (drives.flat_belt.centre_distance_mm) in the
flat pulley plane, tipped the smallest whole degree above horizontal that lets
the lower strand clear the side tower stringer.

FREE CONCEPT GEOMETRY, per SPRINT-PLAN rule 9, and NOT CITED: a belt-driven
centrifugal fan with the pulley overhung outboard of a bearing pedestal, a
scroll 460 mm across and 200 mm wide, an inlet collar on the +Y face at the
classifier duct bore, a rectangular outlet up, a base plate, and a stand of
four 50 mm legs to the floor. The stand stands on the FLOOR, not on the mill
frame, which keeps the fan out of study S4 and the fan's own unbalance off a
frame whose first mode is 1.31x the running line. The belt pull (143.5 N) is
reacted by the stand, which is not sized: rule 9, no element file asks for it.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python fan_envelope.py
"""
from build123d import Box, Location, Plane, Solid, Unit, export_step

import _feed_layout as FL
from _spec import EXPORTS, banner, spec

banner("fan_envelope")

FX, FZ = FL.STATIONS["fan"]
SHAFT_D = spec("classifier.fan_shaft_dia_mm")
Y_PULLEY = FL.Y_FLAT_PULLEY
PULLEY_FACE = spec("drives.flat_belt.pulley_face_width_mm")

# FREE CONCEPT VALUES, not spec keys and not catalogue dimensions
SCROLL_R, SCROLL_W, SCROLL_WALL = 230.0, 200.0, 3.0
PEDESTAL_L, PEDESTAL_W, PEDESTAL_BELOW, PEDESTAL_ABOVE = 180.0, 120.0, 110.0, 45.0
INLET_D, INLET_L = spec("classifier.duct_bore_mm"), 60.0   # the fines duct bore, classifier-duct.md
OUTLET_W, OUTLET_H = 150.0, 330.0
PLATE_T, LEG = 10.0, 50.0
GAP_PULLEY_PEDESTAL = 15.0
GAP_PEDESTAL_SCROLL = 20.0


def cyl_y(r: float, y0: float, length: float, x: float = FX, z: float = FZ) -> Solid:
    return Solid.make_cylinder(r, length, Plane(origin=(x, y0, z), z_dir=(0, 1, 0)))


def box(x0, x1, y0, y1, z0, z1) -> Solid:
    return Box(x1 - x0, y1 - y0, z1 - z0).moved(
        Location(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))


y_ped0 = Y_PULLEY + PULLEY_FACE / 2 + GAP_PULLEY_PEDESTAL
y_ped1 = y_ped0 + PEDESTAL_L
y_scr0 = y_ped1 + GAP_PEDESTAL_SCROLL
y_scr1 = y_scr0 + SCROLL_W
z_base = FZ - SCROLL_R - 10.0          # plate top, just under the scroll

shaft = cyl_y(SHAFT_D / 2, Y_PULLEY - PULLEY_FACE / 2 - 10.0,
              (y_scr0 + 10.0) - (Y_PULLEY - PULLEY_FACE / 2 - 10.0))
pedestal = box(FX - PEDESTAL_W / 2, FX + PEDESTAL_W / 2, y_ped0, y_ped1,
               z_base, FZ + PEDESTAL_ABOVE)
scroll = cyl_y(SCROLL_R, y_scr0, SCROLL_W).cut(
    cyl_y(SCROLL_R - SCROLL_WALL, y_scr0 + SCROLL_WALL, SCROLL_W - 2 * SCROLL_WALL))
inlet = cyl_y(INLET_D / 2, y_scr1, INLET_L).cut(cyl_y(INLET_D / 2 - SCROLL_WALL, y_scr1 - 1, INLET_L + 2))
outlet = box(FX + SCROLL_R - OUTLET_W, FX + SCROLL_R, y_scr0, y_scr1, FZ, FZ + OUTLET_H)
plate_x = (FX - SCROLL_R - 20.0, FX + SCROLL_R + 20.0)
plate_y = (y_ped0 - 20.0, y_scr1 + 20.0)
plate = box(*plate_x, *plate_y, z_base - PLATE_T, z_base)
legs = [box(x - LEG / 2, x + LEG / 2, y - LEG / 2, y + LEG / 2, 0.0, z_base - PLATE_T)
        for x in (plate_x[0] + LEG / 2, plate_x[1] - LEG / 2)
        for y in (plate_y[0] + LEG / 2, plate_y[1] - LEG / 2)]

fan = shaft.fuse(pedestal, scroll, inlet, outlet, plate, *legs).clean()
if len(fan.solids()) != 1:
    raise RuntimeError(f"fan envelope came out as {len(fan.solids())} solids, "
                       "so some piece is floating free of the rest")

out = EXPORTS / "fan_envelope.step"
export_step(fan, str(out), unit=Unit.MM)
bb = fan.bounding_box()
print(f"  ENVELOPE, FREE CONCEPT GEOMETRY, not catalogue dimensions")
print(f"  shaft axis at X {FX:.1f}, Z {FZ:.1f}, {SHAFT_D:.0f} mm (classifier.fan_shaft_dia_mm)")
print(f"  flat belt tipped {FL.FAN_TILT_DEG} deg, lower strand {FL.FAN_BELT_CLEARANCE:.1f} mm "
      f"over the side tower stringer")
print(f"  shaft runs Y {shaft.bounding_box().min.Y:.1f} to {shaft.bounding_box().max.Y:.1f}, "
      f"pulley plane Y {Y_PULLEY:.1f}")
print(f"  stand on the floor, not on the mill frame")
print(f"  bbox X {bb.min.X:.0f} to {bb.max.X:.0f}, Y {bb.min.Y:.0f} to {bb.max.Y:.0f}, "
      f"Z {bb.min.Z:.0f} to {bb.max.Z:.0f}")
print(f"  -> {out}")
