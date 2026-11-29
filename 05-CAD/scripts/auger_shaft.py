"""Auger shaft, 45 mm.  Generated from params.json.

OPEN-QUESTIONS 48, closed by `03-CALCULATIONS/auger-shaft.md`. Station datum
z=0 at bearing A, matching the calculation:

    z=0    bearing A
    95     helical wheel, 88 T, 528 mm PD, the heaviest rotating part in the
           machine outside the rotor itself
    205    spur reduction pinion, 18 T, 108 mm PD, drives the feed rolls
    300    bearing B

PLAIN 45 mm THROUGHOUT, keyed at both hubs. Sized on the ASME code at the
worst corner of the Km/Kt band, and the wheel's own WEIGHT rather than its
tooth loads is what governs the bending. See `auger-shaft.md` section 1.

THE GEARS ARE SEPARATE PARTS and are built by `gears.py`. This script cuts
the keyways they sit on and nothing else, which is what the shaft actually
is. Until 2026-09-10 every gear in this project was a blank fused onto its
shaft; see `DECISIONS.md` for why that changed.

KEYWAYS ARE CUT, at 16 x 10 mm from `keys-drivetrain.md`. That file sized
fifteen joints across six shafts, of which this shaft owns two.

Run:  .venv/bin/python 05-CAD/scripts/auger_shaft.py
"""
import math

from build123d import Align, BuildPart, Cylinder, Unit, export_step

from _features import assert_cut, keyway
from _spec import EXPORTS, banner, spec

D = spec("auger_shaft.diameter_mm")
SPAN = spec("auger_shaft.bearing_span_mm")
Z_WHEEL = spec("auger_shaft.gear_station_mm")
Z_PINION = spec("auger_shaft.spur_pinion_station_mm")
KEY_W, KEY_T = 16.0, 10.0                       # keys.auger_shaft_key_section_mm
KEY_L_WHEEL = spec("keys.auger_shaft_wheel_key_length_mm")
KEY_L_PINION = spec("keys.auger_shaft_pinion_key_length_mm")

banner("auger_shaft")

END = 15.0                    # retaining nut or circlip allowance, both ends
length = SPAN + 2 * END
z_a, z_b = END, END + SPAN
z_wheel, z_pinion = END + Z_WHEEL, END + Z_PINION

if not (z_a < z_wheel < z_pinion < z_b):
    raise RuntimeError(
        "stations are out of order against auger-shaft.md; a station outside "
        "the bearing span turns a simply supported beam into an overhung one")

with BuildPart() as shaft:
    Cylinder(radius=D / 2, height=length,
             align=(Align.CENTER, Align.CENTER, Align.MIN))
    plain = shaft.part.volume
    keyway(D, KEY_W, KEY_T, KEY_L_WHEEL, z_wheel)
    keyway(D, KEY_W, KEY_T, KEY_L_PINION, z_pinion)

part = shaft.part
assert_cut(part, plain, "auger shaft keyways")

out = EXPORTS / "auger_shaft.step"
export_step(part, str(out), unit=Unit.MM)
bb = part.bounding_box()
print(f"  diameter {D:.0f} mm, length {length:.1f} mm")
print("  stations along the shaft:")
for label, z in (("bearing A", z_a), ("helical wheel (88 T)", z_wheel),
                 ("spur pinion (18 T)", z_pinion), ("bearing B", z_b)):
    print(f"    {label:<24} z = {z:6.1f} mm")
print(f"  check: A to B = {z_b - z_a:.1f} mm against span {SPAN} mm")
print(f"  keyways {KEY_W:.0f} x {KEY_T/2:.0f} deep, {KEY_L_WHEEL:.0f} long at "
      f"the wheel and {KEY_L_PINION:.0f} at the pinion")
print(f"  volume {part.volume/1000:,.1f} cm3, mass {part.volume*7.85e-6:,.2f} kg")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
