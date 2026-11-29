"""The general arrangement's geometry: the render copy with every gear drawn as its blank.

MD2-101 drafted from machine_assembly_render.step did not finish in 19 minutes on
2026-09-16; the cut gears carry up to 1,947 faces each and a general arrangement
shows none of their teeth anyway (ISO 2203). Each gear child is swapped for the
blank gear_blanks.py builds, placed by the child's own location, which was
checked to reproduce the placed gear's bounding box.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python machine_ga.py
"""
from build123d import Axis, Compound, Unit, export_step, import_step

from _spec import EXPORTS, banner

banner("machine_ga")

BLANK_OF = {"helical_pinion": "helical_pinion", "helical_wheel": "helical_wheel", "spur_pinion": "spur_pinion",
            "spur_gear": "spur_gear", "oneone_gear_driven": "oneone_gear", "oneone_gear_idler": "oneone_gear"}

render = import_step(str(EXPORTS / "machine_assembly_render.step"))
children, swapped = [], 0
for c in render.children:
    if c.label in BLANK_OF:
        b = import_step(str(EXPORTS / f"{BLANK_OF[c.label]}_blank.step")).moved(c.location)
        cb, bb = c.bounding_box(), b.bounding_box()
        if max(abs(cb.min.X - bb.min.X), abs(cb.max.Z - bb.max.Z), abs(cb.min.Y - bb.min.Y)) > 2.0:
            raise RuntimeError(f"{c.label}: blank does not land on the placed gear")
        b.label = c.label
        children.append(b)
        swapped += 1
    else:
        children.append(c)
if swapped != len(BLANK_OF):
    raise RuntimeError(f"swapped {swapped} gears, expected {len(BLANK_OF)}")
ga = Compound(children=children)
ga.label = "machine_ga"
out = EXPORTS / "machine_ga.step"
export_step(ga, str(out), unit=Unit.MM)
# THE REAR ELEVATION, TRACEABILITY C14. draftwright plans front, plan, side and an
# iso and has no rear view, so MD2-103 is drafted from this same geometry turned
# 180 degrees about the vertical: its FRONT view is the machine seen from the rear.
rear = ga.rotate(Axis.Z, 180)
rear.label = "machine_ga_rear"
export_step(rear, str(EXPORTS / "machine_ga_rear.step"), unit=Unit.MM)
print(f"  {swapped} gears drawn as blanks, {len(render.faces()):,} -> {len(ga.faces()):,} faces")
print(f"  -> {out}")
