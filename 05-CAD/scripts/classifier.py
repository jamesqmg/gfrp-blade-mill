"""Air classifier, single-pass vertical elutriator.  Generated from params.json.

UNBLOCKED 2026-09-09 (SPEC 36 resolved). DECIDED against a zig-zag: this
classifier separates by a terminal-velocity balance at 0.127 m/s, not by
re-entrainment in a baffled channel at 1 to 3 m/s, which is a different
principle a zig-zag would invalidate. Modelled as an EXPANSION CHAMBER, per
SPRINT-PLAN.md section 4 row 9: small inlet duct, 763 mm classifying section,
tapered transitions, fines out the top, coarse out the bottom.

THE 763 mm IS ONE STATION'S EXPANSION, NOT THE MACHINE'S WIDTH. An elutriator
expands into a slow settling section and narrows again, so this is one part,
not a footprint claim.

ONLY THE THROAT DIAMETER IS A SPEC KEY. The duct and feed inlet bore is
classifier.duct_bore_mm (classifier-duct.md). Section heights and tapers are FREE
CONCEPT GEOMETRY: no element file sets a residence height. Built as an open shell (real wall thickness, real through-flow), not
a capped envelope, because the checked property here is that air actually
passes through it.

Run:  .venv/bin/python 05-CAD/scripts/classifier.py
"""
from build123d import (Align, Axis, BuildLine, BuildPart, BuildSketch, Cylinder,
                       Location, Locations, Mode, Plane, Polyline, Unit,
                       export_step, make_face, revolve)

from _spec import EXPORTS, banner, spec

THROAT_D = spec("classifier.throat_diameter_mm")
CUT_UM = spec("classifier.cut_size_um")

banner("classifier")

# THE DUCT BORE IS A SPEC KEY SINCE 2026-09-15 (classifier-duct.md, HSG258 Table
# 12). It was a free 150 mm, which at the classifier's own 0.0579 m3/s is 3.3 m/s
# and would have let the feed settle out in the duct.
DUCT_D = spec("classifier.duct_bore_mm")
# FREE CONCEPT VALUES, not spec keys. See docstring.
WALL_T = 5.0
Z0, Z1, Z2, Z3, Z4, Z5 = 0.0, 80.0, 300.0, 700.0, 920.0, 1000.0
INLET_D = DUCT_D
INLET_Z = 500.0

r_duct = DUCT_D / 2
r_throat = THROAT_D / 2
t = WALL_T

with BuildSketch(Plane.XZ) as sk:
    with BuildLine():
        Polyline(
            (r_duct + t, Z0), (r_duct + t, Z1), (r_throat + t, Z2), (r_throat + t, Z3),
            (r_duct + t, Z4), (r_duct + t, Z5),
            (r_duct, Z5), (r_duct, Z4), (r_throat, Z3), (r_throat, Z2),
            (r_duct, Z1), (r_duct, Z0),
            close=True)
    make_face()

with BuildPart() as body:
    revolve(sk.sketch, axis=Axis.Z)
    with Locations(Location((0, 0, INLET_Z), (90, 0, 0))):
        Cylinder(radius=INLET_D / 2, height=r_throat + t + 40,
                 align=(Align.CENTER, Align.CENTER, Align.MIN))

part = body.part
out = EXPORTS / "classifier.step"
export_step(part, str(out), unit=Unit.MM)

bb = part.bounding_box()
print(f"  throat {THROAT_D:.0f} mm dia (SPEC 36, 60 micron cut), classifying "
      f"velocity is what SETS this, not vice versa")
print(f"  ducts {DUCT_D:.0f} mm dia top and bottom (concept, chute duct is "
      f"NOT DESIGNED per chute.py)")
print(f"  overall height {Z5:.0f} mm, wall {WALL_T:.1f} mm, feed inlet "
      f"{INLET_D:.0f} mm at z={INLET_Z:.0f} (all concept)")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel 7.85 g/cm3")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
