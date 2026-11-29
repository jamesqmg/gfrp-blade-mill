"""Hopper feeding the feed rolls.  Generated from params.json.

FREE GEOMETRY, per SPRINT-PLAN.md section 4 row 6: no element file constrains
this part, so nothing here is a dimension the paper may cite. Only the outlet
footprint is tied to a spec key, because it has to actually feed the rolls;
the rest (taper, height) is a modelling choice sized to look plausible and
never claimed as designed.

A simple four-sided frustum, wide mouth at the top for hand-fed sacks, narrow
outlet at the bottom sized to the roll pair it feeds.

Run:  .venv/bin/python 05-CAD/scripts/hopper.py
"""
from build123d import BuildPart, BuildSketch, Plane, Rectangle, Unit, export_step, loft

import _feed_layout as FL
from _spec import EXPORTS, banner, spec

ROLL_FACE = spec("feed_rolls.roll_face_width_mm")
ROLL_DIA = spec("feed_rolls.roll_diameter_mm")

banner("hopper")

# Outlet: over the roll pair footprint, one roll diameter deep in the feed
# direction. Real spec keys, so this face is not arbitrary.
OUTLET_W = ROLL_FACE
OUTLET_D = ROLL_DIA

# FREE CHOICES, not spec keys. Concept geometry only.
TOP_SCALE = FL.HOPPER_TOP_SCALE    # shared with frame.py's brackets since OQ66
HEIGHT = FL.HOPPER_HEIGHT
WALL_T = FL.HOPPER_WALL


def frustum(w_bot: float, d_bot: float, w_top: float, d_top: float, h: float):
    with BuildPart() as body:
        with BuildSketch(Plane.XY) as bottom:
            Rectangle(w_bot, d_bot)
        with BuildSketch(Plane.XY.offset(h)) as top:
            Rectangle(w_top, d_top)
        loft()
    return body.part


outer = frustum(OUTLET_W + 2 * WALL_T, OUTLET_D + 2 * WALL_T,
                 OUTLET_W * TOP_SCALE + 2 * WALL_T, OUTLET_D * TOP_SCALE + 2 * WALL_T,
                 HEIGHT)
inner = frustum(OUTLET_W, OUTLET_D, OUTLET_W * TOP_SCALE, OUTLET_D * TOP_SCALE, HEIGHT)
part = outer - inner

if part.volume >= outer.volume:
    raise RuntimeError("hopper wall cut removed nothing")

out = EXPORTS / "hopper.step"
export_step(part, str(out), unit=Unit.MM)

bb = part.bounding_box()
print(f"  FREE GEOMETRY, not dimensioned from a calculation")
print(f"  outlet {OUTLET_W:.0f} x {OUTLET_D:.0f} mm, over the feed roll pair")
print(f"  top mouth {OUTLET_W * TOP_SCALE:.0f} x {OUTLET_D * TOP_SCALE:.0f} mm, "
      f"height {HEIGHT:.0f} mm, wall {WALL_T:.1f} mm (all concept, not spec keys)")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel 7.85 g/cm3")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
