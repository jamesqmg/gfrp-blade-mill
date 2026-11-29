"""Half section of the driver sheave, for figure register slot 28.

WHY A SEPARATE PART RATHER THAN A SECTION VIEW ON MD2-011. The figure register
asks for "sheave section, rim/web/hub proportions, dimensioned", and the thing
worth seeing is that the rim's THINNEST point is not where anyone looks for it.
The wall at the groove root is 14 mm, which is the groove root radius (114 mm)
less the clutch drum radius (100 mm), and it sits at the bottom of a groove cut
rather than at the outside diameter. An outside view cannot show that, and
draftwright's own section support is behind a private `_views` argument that
this project is not going to depend on. Cutting the solid and drafting the cut
solid is the same picture through the public API.

WHAT IS REMOVED. Everything at y > 0, so the sheet shows the half at y <= 0
with the full axial stack in true section: hub bore, web, rim, the three
V-grooves and the drum cavity they wrap. The cut plane passes through the bore
axis, which is what makes the wall thicknesses readable at all.

NOT A NEW DESIGN. This part is `driver_sheave.step` minus a half-space and it
carries no dimension of its own. If the sheave changes, this changes with it,
because it is derived from the exported solid rather than rebuilt from the
spec. The mass printed below is HALF the sheave's and is reported as a check
that the cut took exactly half, not as a component mass: it must not appear in
the bill of materials, and exploded.py does not read this file.

Run:  .venv/bin/python 05-CAD/scripts/driver_sheave_section.py
"""
from build123d import Align, Box, Location, Mode, Unit, export_step, import_step

from _spec import EXPORTS, banner, spec

RHO = 7.2e-6   # cast iron, the density driver_sheave.py and the BOM both use

banner("driver_sheave_section")

whole = import_step(str(EXPORTS / "driver_sheave.step"))
bb = whole.bounding_box()
whole_vol = whole.volume

# Half-space covering everything at y > 0, oversized in x and z so the cut is
# governed by the plane alone and never by the box running out.
pad = 10.0
cutter = Box(bb.size.X + pad, bb.size.Y + pad, bb.size.Z + pad,
             align=(Align.CENTER, Align.MIN, Align.CENTER)).locate(
    Location(((bb.min.X + bb.max.X) / 2, 0.0, (bb.min.Z + bb.max.Z) / 2)))

part = whole - cutter

# THE CUT MUST TAKE HALF. A half-space through the bore axis of a part that is
# a solid of revolution removes exactly half its volume, so this is a check the
# geometry guarantees rather than an eyeball on a plausible number. It catches
# the cutter being mispositioned or too small, both of which leave a shape that
# still renders as a section.
half = whole_vol / 2
if abs(part.volume - half) > 0.005 * half:
    raise RuntimeError(
        f"section removed {whole_vol - part.volume:,.0f} mm3 of {whole_vol:,.0f}, "
        f"leaving {part.volume:,.0f} against {half:,.0f} expected for a true half. "
        f"The cutter is mispositioned or does not reach")
if not part.is_valid:
    raise RuntimeError("section solid is not valid")

out = EXPORTS / "driver_sheave_section.step"
export_step(part, str(out), unit=Unit.MM)

sbb = part.bounding_box()
print("  half section of driver_sheave.step, cut on the plane y = 0")
print(f"  whole sheave {whole_vol / 1000:,.1f} cm3, section {part.volume / 1000:,.1f} cm3, "
      f"{100 * part.volume / whole_vol:.2f} percent (50.00 is a true half)")
ROOT_R = (spec("vbelt.driver_sheave_od_mm") / 2
          - spec("vbelt.pitch_to_groove_top_a_mm")
          - spec("vbelt.groove_depth_below_pitch_mm"))
RIM_WALL = ROOT_R - spec("clutch.drum_inside_radius_mm")
print(f"  groove root radius {ROOT_R:.1f} mm less drum radius "
      f"{spec('clutch.drum_inside_radius_mm'):.0f} mm gives a rim wall of "
      f"{RIM_WALL:.1f} mm,")
print("  which is the THINNEST point in the rim and is at the bottom of a")
print("  groove cut, not at the OD. That is the reason this sheet exists.")
print(f"  bbox {sbb.size.X:.1f} x {sbb.size.Y:.1f} x {sbb.size.Z:.1f} mm, "
      f"mass {part.volume * RHO:,.2f} kg at cast iron 7.2 g/cm3 (half, a check not a BOM row)")
print(f"  -> {out}")
