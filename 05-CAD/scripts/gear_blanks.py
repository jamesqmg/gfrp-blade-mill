"""Gear blanks for drawing sheets: each cut gear with its teeth filled to the tip circle.

WHY. A gear is drawn CONVENTIONALLY (ISO 2203): the blank outline, the tip and
pitch circles, and a gear data table, never every tooth. Drafting the cut solids
also stalls the pipeline: the 88-tooth helical wheel ran 28 minutes on
2026-09-16 without producing a sheet. So drawings.py draws these blanks, and the
tooth data goes on the sheet as a note block read from params.json.

WHAT. A fresh annulus of the full face width from the tip
radius inward by 3 modules, which covers the whole 2.25-module tooth depth and
stops short of any web (the check below). Hub, web, bore and keyway stay real.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python gear_blanks.py
"""
from build123d import Solid, Unit, export_step, import_step

from _spec import EXPORTS, banner, spec

banner("gear_blanks")

T_HEL = spec("helical_gear.pinion_teeth")
M_HEL = spec("helical_gear.pinion_pitch_dia_mm") / T_HEL           # transverse module
M_SPUR = spec("spur_gear.module_mm")
GEARS = {"helical_pinion": M_HEL, "helical_wheel": M_HEL, "spur_pinion": M_SPUR,
         "spur_gear": M_SPUR, "oneone_gear": M_SPUR}

for stem, m in GEARS.items():
    gear = import_step(str(EXPORTS / f"{stem}.step")).solids()[0]
    bb = gear.bounding_box()
    r_tip = max(bb.max.X, -bb.min.X, bb.max.Y, -bb.min.Y)
    width = bb.max.Z - bb.min.Z
    r_in = r_tip - 3 * m
    # The annulus must not reach into a web: every cylindrical face that is not a
    # tooth flank lies either inside the hub or outside r_in.
    inner = [f.radius for f in gear.faces() if f.geom_type.name == "CYLINDER" and f.radius < r_tip - 3 * m]
    if any(r_in - 1e-6 < r < r_tip for r in inner):
        raise RuntimeError(f"{stem}: 3-module annulus from r {r_in:.1f} would fill a web face")
    if abs(bb.min.Z) > 1e-6:
        raise RuntimeError(f"{stem}: expected the face to start at z = 0, got {bb.min.Z:.3f}")
    ring = Solid.make_cylinder(r_tip, width) - Solid.make_cylinder(r_in, width)
    # Built as a fresh ring plus the gear's own core inside r_in, NOT gear + ring:
    # fusing onto the cut gear left every tooth tip land as a separate face on the
    # tip cylinder (1,471 of them on the wheel), which is the drafting load this
    # file exists to remove.
    core = gear.intersect(Solid.make_cylinder(r_in, width))
    blank = ring.fuse(*core).clean()           # intersect returns a ShapeList, the known trap
    if len(blank.solids()) != 1:
        raise RuntimeError(f"{stem}: blank came apart into {len(blank.solids())} solids")
    out = EXPORTS / f"{stem}_blank.step"
    export_step(blank, str(out), unit=Unit.MM)
    print(f"  {stem:<15} tip r {r_tip:6.1f}, filled to r {r_in:6.1f} (3 x {m:.3f} mm), "
          f"{len(gear.faces()):>5} -> {len(blank.faces()):>3} faces")
