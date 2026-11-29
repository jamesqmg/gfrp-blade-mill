"""Feed roll shafts, 60 mm, driven and idler, with their rolls.

OPEN-QUESTIONS 59, closed by `03-CALCULATIONS/feed-roll-shaft.md`. These are
the shafts OPEN-QUESTIONS 48 said did not exist. Station datum z=0 at the
reduction gear, matching the calculation:

    z=0    reduction gear, 54 T (DRIVEN shaft only), overhung
    70     bearing A
    235    roll centre
    400    bearing B
    470    one-to-one timing gear, 36 T, overhung at the OPPOSITE end

BOTH GEARS ARE OVERHUNG AND ON OPPOSITE ENDS. The rolls must touch, so
nothing can live between the bearings but the roll itself. Stacking both
gears at the drive end was tried and needed a 100 mm shaft; one per end
needs 60 mm, a 2.8x saving in section area from moving parts rather than
calculating harder.

THE ROLL IS A SEPARATE KEYED PART, exported as `feed_roll.step` and used
twice. The gears are separate too, from `gears.py`.

THE 200 mm ROLLS SIT 216 mm APART, not the 202 mm the old placeholder used.
That centre distance is SET BY the 36-tooth timing gears, which are on the
roll axes, and it is why the roll gap is 16 mm. See OPEN-QUESTIONS 58, which
found the pair specified at 18 teeth, a 108 mm centre distance between two
rolls 200 mm in diameter.

KNURLED OR RUBBER-LINED SURFACE IS NOT MODELLED, as in the superseded
`feed_rolls.py`: it is a process spec, not a geometric feature.

Run:  .venv/bin/python 05-CAD/scripts/feed_roll_shaft.py
"""
from build123d import (Align, BuildPart, Cylinder, Locations, Mode, Unit,
                       export_step)

from _features import assert_cut, keyway
from _spec import EXPORTS, banner, spec

D = spec("feed_roll_shaft.diameter_mm")
Z_RED = spec("feed_roll_shaft.reduction_gear_station_mm")
Z_11 = spec("feed_roll_shaft.oneone_gear_station_mm")
SPAN = spec("feed_roll_shaft.bearing_span_mm")
OVER_RED = spec("feed_roll_shaft.reduction_gear_overhang_mm")
OVER_11 = spec("feed_roll_shaft.oneone_gear_overhang_mm")
Z_ROLL = spec("feed_roll_shaft.roll_station_mm")
ROLL_D = spec("feed_rolls.roll_diameter_mm")
ROLL_FACE = spec("feed_rolls.roll_face_width_mm")
CENTRES = spec("feed_rolls.centre_distance_mm")
GAP = spec("feed_rolls.roll_gap_mm")
KEY_W, KEY_T = 20.0, 12.0                # keys.feed_roll_shaft_key_section_mm
KEY_L_GEAR = spec("keys.feed_roll_driven_reduction_key_length_mm")
KEY_L_ROLL = spec("keys.feed_roll_driven_roll_key_length_mm")
GEAR_FACE = spec("spur_gear.face_width_mm")

banner("feed_roll_shaft")

END = 20.0
z_a, z_b = Z_RED + OVER_RED, Z_RED + OVER_RED + SPAN
# BOTH gears are overhung and both sit at an END station, so the shaft has to
# run PAST each of them by half a face width plus a retaining allowance. The
# first version ran from station 0 to station 470 and left half of each gear
# hanging off the metal it is keyed to.
z_start = Z_RED - GEAR_FACE / 2 - END
z_end = Z_11 + GEAR_FACE / 2 + END
length = z_end - z_start
if abs((z_b + OVER_11) - Z_11) > 1e-6:
    raise RuntimeError(
        f"the one-to-one gear station {Z_11} does not agree with bearing B "
        f"at {z_b} plus its {OVER_11} mm overhang")

# The roll gap the timing gears leave must be the one the spec publishes.
if abs((CENTRES - ROLL_D) - GAP) > 1e-6:
    raise RuntimeError(
        f"centre distance {CENTRES} less roll diameter {ROLL_D} is "
        f"{CENTRES - ROLL_D} mm, not the published {GAP} mm gap")


def build_shaft(with_reduction_gear_keyway):
    with BuildPart() as s:
        with Locations((0, 0, z_start)):
            Cylinder(radius=D / 2, height=length,
                     align=(Align.CENTER, Align.CENTER, Align.MIN))
        plain = s.part.volume
        keyway(D, KEY_W, KEY_T, KEY_L_ROLL, Z_ROLL)
        keyway(D, KEY_W, KEY_T, KEY_L_GEAR, Z_11)
        if with_reduction_gear_keyway:
            keyway(D, KEY_W, KEY_T, KEY_L_GEAR, Z_RED)
    assert_cut(s.part, plain, "feed roll shaft keyways")
    return s.part


with BuildPart() as roll:
    Cylinder(radius=ROLL_D / 2, height=ROLL_FACE,
             align=(Align.CENTER, Align.CENTER, Align.MIN))
    solid = roll.part.volume
    Cylinder(radius=D / 2, height=ROLL_FACE * 3,
             align=(Align.CENTER, Align.CENTER, Align.CENTER),
             mode=Mode.SUBTRACT)
assert_cut(roll.part, solid, "feed roll bore")

driven = build_shaft(True)
idler = build_shaft(False)

for name, part in (("feed_roll_shaft_driven", driven),
                   ("feed_roll_shaft_idler", idler),
                   ("feed_roll", roll.part)):
    if len(part.solids()) != 1:
        raise RuntimeError(f"{name} came out as {len(part.solids())} solids")
    export_step(part, str(EXPORTS / f"{name}.step"), unit=Unit.MM)

print(f"  shaft diameter {D:.0f} mm, length {length:.0f} mm "
      f"(station {z_start:.0f} to {z_end:.0f}), span {SPAN:.0f} mm")
print("  stations, datum at the reduction gear:")
for label, z in (("reduction gear (54 T)", Z_RED), ("bearing A", z_a),
                 ("roll centre", Z_ROLL), ("bearing B", z_b),
                 ("timing gear (36 T)", Z_11)):
    print(f"    {label:<24} z = {z:6.1f} mm")
print(f"  roll {ROLL_D:.0f} dia x {ROLL_FACE:.0f} face, {D:.0f} mm bore, "
      f"{roll.part.volume*7.85e-6:.1f} kg")
print(f"  centre distance {CENTRES:.0f} mm, roll gap {GAP:.0f} mm, both SET BY")
print(f"    the 36-tooth timing gears on the roll axes (OPEN-QUESTIONS 58)")
print(f"  driven shaft {driven.volume*7.85e-6:.2f} kg (3 keyways), "
      f"idler {idler.volume*7.85e-6:.2f} kg (2 keyways)")
print(f"  -> {EXPORTS}/feed_roll_shaft_{{driven,idler}}.step, feed_roll.step")
