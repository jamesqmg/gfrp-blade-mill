"""Rotor shaft, plain 45 mm.  Generated from params.json.

Station positions come from the rotor_shaft block that OPEN QUESTION 6 closed:

    z=0  free end
         sheave face, centred on the overhang datum
    A    bearing A
    R    rotor disc stack, at mid-span
    B    bearing B

PLAIN 45 mm THROUGHOUT, AND THIS IS NOW CONFIRMED RATHER THAN PROVISIONAL.

An earlier version of this file said a step at bearing B was REQUIRED, reasoning
that since bearing B must drop a series it must also have a smaller bore. That
was wrong, and 03-CALCULATIONS/bearings.md settled it: a bearing's last two
digits set the BORE and its series digit sets the OD and width. 6409 and 6209
both bore 45 mm. Dropping a series changes the outside of the bearing, not the
inside, so the shaft runs at one diameter from end to end.

What is still open is axial LOCATION of each bearing, which is a shoulder, a
circlip groove or a locknut and washer. That is a fastening decision, not a
diameter, and it does not change the shaft blank.

Fillet radii still belong to shafting.md, which owes a stress concentration
check at any shoulder that does get cut.

Run:  .venv/bin/python 05-CAD/scripts/rotor_shaft.py
"""
import math

from build123d import (Align, Box, BuildPart, Cylinder, Locations, Mode, Unit,
                       export_step)

from _spec import EXPORTS, banner, spec

D = spec("rotor_shaft.diameter_mm")
OVERHANG = spec("rotor_shaft.overhang_mm")
SPAN = spec("rotor_shaft.span_mm")
ROTOR_FROM_A = spec("rotor_shaft.rotor_from_A_mm")
SHEAVE_FACE = spec("vbelt.sheave_width_mm")
KEY_W = spec("keys.section_w_mm")
KEY_DEPTH = spec("keys.section_t_mm") / 2   # half the key sits in the shaft
KEY_L_SHEAVE = spec("keys.sheave_key_length_mm")
KEY_L_ROTOR = spec("keys.rotor_key_length_mm")

banner("rotor_shaft")

# Axial layout. The two end allowances are the only judgement calls here and
# they are geometry, not load-bearing dimensions: enough shaft to mount the
# sheave and to seat bearing B plus a retaining arrangement.
END_OUTBOARD = 20.0
END_INBOARD = 40.0

z_sheave = END_OUTBOARD + SHEAVE_FACE / 2
z_brg_a = z_sheave + OVERHANG
z_rotor = z_brg_a + ROTOR_FROM_A
z_brg_b = z_brg_a + SPAN
length = z_brg_b + END_INBOARD

with BuildPart() as shaft:
    Cylinder(radius=D / 2, height=length,
             align=(Align.CENTER, Align.CENTER, Align.MIN))
    # Keyway under the sheave. Flat bottom at D/2 - KEY_DEPTH from the axis,
    # running the full key length. The slot is deliberately extended PAST the
    # shaft surface rather than stopped on it: a face that lands exactly
    # tangent to the cylinder is a non-manifold edge and fails the validity
    # gate while still looking correct in a render. Learned on the sheave.
    key_bot = D / 2 - KEY_DEPTH
    key_out = D                       # well clear of the D/2 surface
    with Locations((0, (key_bot + key_out) / 2, z_sheave)):
        Box(KEY_W, key_out - key_bot, KEY_L_SHEAVE, mode=Mode.SUBTRACT)
    # Keyway under the rotor disc stack. One continuous 147 mm key drives the
    # four discs together, so this is one slot rather than four. It was NOT cut
    # until 2026-09-05 because keys.rotor_key_length_mm was null: the length
    # follows the hub width, and the hub width follows the disc stack. Both are
    # fixed now. Same cut-past-the-surface treatment as above.
    with Locations((0, (key_bot + key_out) / 2, z_rotor)):
        Box(KEY_W, key_out - key_bot, KEY_L_ROTOR, mode=Mode.SUBTRACT)

V_PLAIN = math.pi * (D / 2) ** 2 * length
part = shaft.part
if part.volume >= V_PLAIN:
    raise RuntimeError(
        f"keyway cut removed nothing: {part.volume:,.0f} mm3 against a plain "
        f"shaft of {V_PLAIN:,.0f} mm3")
out = EXPORTS / "rotor_shaft.step"
export_step(part, str(out), unit=Unit.MM)

print(f"  diameter {D} mm, length {length:.1f} mm")
print("  stations along the shaft:")
for label, z in (("sheave centre", z_sheave), ("bearing A", z_brg_a),
                 ("rotor centre", z_rotor), ("bearing B", z_brg_b)):
    print(f"    {label:<15} z = {z:6.1f} mm")
print(f"  check: A to B = {z_brg_b - z_brg_a:.1f} mm against span {SPAN} mm")
print(f"  check: sheave to A = {z_brg_a - z_sheave:.1f} mm against "
      f"overhang {OVERHANG} mm")
print(f"  keyways {KEY_W:.0f} x {KEY_DEPTH:.0f} deep, "
      f"{KEY_L_SHEAVE:.0f} long at the sheave and {KEY_L_ROTOR:.0f} long under "
      f"the rotor, cut {(V_PLAIN - part.volume) / 1000:.1f} cm3 between them")
print(f"  the rotor key runs the full {KEY_L_ROTOR:.0f} mm hub, so it drives "
      f"all four discs and passes under the three spacer sleeves")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel 7.85 g/cm3")
print(f"  -> {out}")
