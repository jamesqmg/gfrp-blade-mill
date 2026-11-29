"""Countershaft, plain 30 mm.  Generated from params.json.

Carries the roller chain's driven sprocket (124 T, sprockets.py) and the
helical pinion that drives the auger branch. Station datum z=0 at bearing A,
matching countershaft.md:

    z=0    bearing A
    60     driven sprocket (drives.roller_chain, 124 T)
    180    helical pinion (drives.helical_gear, 18 T, 108 mm PD)
    240    bearing B

PLAIN 30 mm THROUGHOUT. Sized on the ASME code at the worst corner of the
Km/Kt band (Khurmi Table 14.2), the same method rotor_shaft.py uses. No shaft
lecture exists in this course; see countershaft.md.

THE HELICAL PINION IS NOT PART OF THIS SOLID, as of 2026-09-15 (SPRINT-PLAN
A2). It was an addendum blank fused on here until `gears.py` cut the real
18-tooth pinion as its own part on 2026-09-10; after that the pinion existed in
the model twice. `machine_assembly.py` places `helical_pinion.step` at the
pinion station instead.

NO KEYWAY IS CUT for the sprocket or the pinion. Neither has a key spec: the
CLOSED keys.md element covers only the 45 mm rotor shaft (sheave and rotor
hubs). Fastening this shaft's sprocket and pinion is an open detail, not yet
owned by any element file, so the bores here are plain.

BEARING ENVELOPES are `bearings.py`'s `countershaft_6206`, placed by the
assembly at the two bearing stations.

Run:  .venv/bin/python 05-CAD/scripts/countershaft.py
"""
import math

from build123d import Align, BuildPart, Cylinder, Unit, export_step

from _spec import EXPORTS, banner, spec

D = spec("countershaft.diameter_mm")
SPAN = spec("countershaft.bearing_span_mm")
Z_SPROCKET = spec("countershaft.sprocket_station_mm")
Z_PINION = spec("countershaft.pinion_station_mm")

banner("countershaft")

# End allowances past each bearing, for a retaining nut or circlip. Geometry,
# not load-bearing, same standing as rotor_shaft.py's END_OUTBOARD/END_INBOARD.
END = 15.0
length = SPAN + 2 * END
z_brg_a = END
z_brg_b = END + SPAN
z_sprocket = END + Z_SPROCKET
z_pinion = END + Z_PINION

with BuildPart() as shaft:
    Cylinder(radius=D / 2, height=length,
             align=(Align.CENTER, Align.CENTER, Align.MIN))

part = shaft.part
V_SHAFT_ONLY = math.pi * (D / 2) ** 2 * length
if len(part.solids()) != 1 or abs(part.volume - V_SHAFT_ONLY) > 1.0:
    raise RuntimeError(
        f"countershaft should be a plain {D} mm bar now the pinion is its own "
        f"part: volume {part.volume:,.0f} mm3 against {V_SHAFT_ONLY:,.0f} mm3")

out = EXPORTS / "countershaft.step"
export_step(part, str(out), unit=Unit.MM)

bb = part.bounding_box()
print(f"  diameter {D:.0f} mm, length {length:.1f} mm")
print("  stations along the shaft:")
for label, z in (("bearing A", z_brg_a), ("sprocket (124 T)", z_sprocket),
                 ("helical pinion (18 T)", z_pinion), ("bearing B", z_brg_b)):
    print(f"    {label:<22} z = {z:6.1f} mm")
print(f"  check: A to B = {z_brg_b - z_brg_a:.1f} mm against span {SPAN} mm")
print("  helical pinion is gears.py's cut part, placed by the assembly")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel 7.85 g/cm3")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
