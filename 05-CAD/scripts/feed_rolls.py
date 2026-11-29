"""Counter-rotating feed rolls.  Generated from params.json.

Two parallel rolls, each a plain cylinder at the spec diameter and face width.
Driven by the spur gear pair (drives.spur_gear), one roll off the reduction
mesh and the other off the 1:1 mesh that makes them counter-rotate.

KNURLED OR RUBBER-LINED SURFACE IS NOT MODELLED. feed_rolls.roll_surface is a
manufacturing spec (a real one: spur-gear.md's angle-of-nip condition only
passes at a knurled surface), not a geometric feature this script can cut, so
the rolls are built as plain cylinders and the surface treatment is a BOM /
process note.

THE ROLL GAP IS NOT A SPEC KEY. Nip geometry (angle of nip, friction) sets
max_feed_piece_mm in spur-gear.md, but no calculation publishes the actual
running clearance between the two roll surfaces, so this script cannot read
one. GAP_CONCEPT_MM below is a placeholder purely so the two solids do not
overlap in the render; it is concept geometry per PIPELINE.md and must never be
quoted as a designed clearance.

Run:  .venv/bin/python 05-CAD/scripts/feed_rolls.py
"""
from build123d import (Align, BuildPart, Compound, Cylinder, Location, Unit,
                       export_step)

from _spec import EXPORTS, banner, spec

D = spec("feed_rolls.roll_diameter_mm")
FACE = spec("feed_rolls.roll_face_width_mm")
MAX_PIECE = spec("feed_rolls.max_feed_piece_mm")

banner("feed_rolls")

GAP_CONCEPT_MM = 2.0   # NOT a spec key. Visual clearance only, see docstring.
centre_distance = D + GAP_CONCEPT_MM

with BuildPart() as roll:
    Cylinder(radius=D / 2, height=FACE,
             align=(Align.CENTER, Align.CENTER, Align.MIN))
roll_a = roll.part.moved(Location((-centre_distance / 2, 0, 0)))
roll_b = roll.part.moved(Location((centre_distance / 2, 0, 0)))
roll_a.label = "feed_roll_a"
roll_b.label = "feed_roll_b"

part = Compound(children=[roll_a, roll_b])
out = EXPORTS / "feed_rolls.step"
export_step(part, str(out), unit=Unit.MM)

bb = part.bounding_box()
print(f"  two rolls, {D:.0f} mm dia x {FACE:.0f} mm face")
print(f"  max self-feeding piece {MAX_PIECE:.0f} mm (spur-gear.md, knurled surface)")
print(f"  centre distance {centre_distance:.1f} mm (concept gap {GAP_CONCEPT_MM:.1f} mm, "
      f"not a spec key)")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel 7.85 g/cm3")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
