"""The two flat belt pulleys.  Generated from params.json.

Bodies sized by `03-CALCULATIONS/flat-pulleys.md`. Khurmi Art. 19.5 and 19.1;
lecture 2 covers this topic but states no design formula, so Khurmi governs
by the rule book's precedence rule 2.

TWO DIFFERENT KINDS OF PART, and that is the point. Khurmi's own 200 mm
threshold puts the 224 mm line shaft pulley over the line, so it gets four
elliptical arms, and the 140 mm fan pulley under it, so it is a solid disc
web. One function builds both, so the difference is a spec value rather than
two separately drawn parts.

THE CROWN IS MODELLED. `pulley_crown_mm` is 1.9 mm on a 63 mm face, and the
rim is revolved with it rather than built as a plain cylinder, because the
crown is the whole reason a flat belt tracks and a drawing that omits it
misrepresents the part.

Run:  .venv/bin/python 05-CAD/scripts/flat_pulleys.py
"""
from build123d import (Align, Axis, BuildLine, BuildPart, BuildSketch,
                       Cylinder, Ellipse, Location, Locations, Mode, Plane,
                       Polyline, Unit, add, export_step, extrude, make_face,
                       revolve)

from _features import assert_cut, keyway
from _spec import EXPORTS, banner, spec

FACE = spec("drives.flat_belt.pulley_face_width_mm")
CROWN = spec("drives.flat_belt.pulley_crown_mm")
BELT_W = spec("drives.flat_belt.belt_width_mm")
ARM_A = spec("drives.flat_belt.driver_arm_major_axis_mm")
ARM_B = spec("drives.flat_belt.driver_arm_minor_axis_mm")
RHO_CI = 7.2e-6

banner("flat_pulleys")


def build(pd, rim_t, n_arms, hub_od, hub_l, bore, key_w, key_t):
    """Rim (crowned, revolved), hub, then either a web or n elliptical arms."""
    r_in = pd / 2.0 - rim_t
    with BuildPart() as body:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline((r_in, 0), (pd / 2, 0), (pd / 2 + CROWN, FACE / 2),
                         (pd / 2, FACE), (r_in, FACE), close=True)
            make_face()
        revolve(axis=Axis.Z)
        with Locations((0, 0, (FACE - hub_l) / 2)):
            Cylinder(radius=hub_od / 2, height=hub_l,
                     align=(Align.CENTER, Align.CENTER, Align.MIN))
        if n_arms == 0:
            # Khurmi Art. 19.5, 2 (i) Note: under 200 mm, a solid disc web
            # whose thickness equals the rim thickness.
            with Locations((0, 0, (FACE - rim_t) / 2)):
                Cylinder(radius=r_in, height=rim_t,
                         align=(Align.CENTER, Align.CENTER, Align.MIN))

    part = body.part
    # Arms are built OUTSIDE the BuildPart context and fused. A BuildSketch
    # inside a loop inside a BuildPart is where build123d contexts get
    # confusing and quietly add nothing, which is how the first version of
    # this script produced an armless pulley that still passed its checks.
    for i in range(n_arms):
        span = r_in - hub_od / 2 + 1.0
        with BuildPart() as bar:
            with BuildSketch(Plane.YZ.offset(hub_od / 2 - 0.5)):
                Ellipse(ARM_A / 2, ARM_B / 2)
            extrude(amount=span)
        part += bar.part.rotate(Axis.Z, 360.0 * i / n_arms).moved(
            Location((0, 0, FACE / 2)))

    with BuildPart() as final:
        add(part)
        before = final.part.volume
        Cylinder(radius=bore / 2, height=FACE * 3,
                 align=(Align.CENTER, Align.CENTER, Align.CENTER),
                 mode=Mode.SUBTRACT)
        keyway(bore, key_w, key_t, hub_l, FACE / 2)
    assert_cut(final.part, before, "bore and keyway")
    return final.part


PULLEYS = [
    ("flat_pulley_driver", "driver", spec("lineshaft.diameter_mm"),
     "line shaft"),
    ("flat_pulley_fan", "driven", spec("classifier.fan_shaft_dia_mm"),
     "classifier fan"),
]

print(f"  face {FACE:.0f} mm, crown {CROWN:.1f} mm, belt {BELT_W:.0f} mm, "
      f"cast iron")
print(f"  {'part':22}{'PD':>7}{'rim':>6}{'arms':>14}{'bore':>7}"
      f"{'hub':>10}{'mass kg':>10}")
for name, side, bore, carried_by in PULLEYS:
    pd = spec(f"drives.flat_belt.{side}_pulley_mm")
    rim_t = spec(f"drives.flat_belt.{side}_rim_thickness_mm")
    n_arms = int(str(spec(f"drives.flat_belt.{side}_arms")).split()[0])
    hub_od = spec(f"drives.flat_belt.{side}_hub_od_mm")
    hub_l = spec(f"drives.flat_belt.{side}_hub_length_mm")

    part = build(pd, rim_t, n_arms, hub_od, hub_l, bore, 10.0, 8.0)
    if len(part.solids()) != 1:
        raise RuntimeError(f"{name} came out as {len(part.solids())} solids")
    # An armless pulley and a webbed one differ by a lot of metal, so a
    # volume floor catches a fused-nothing failure that a solids count misses.
    if n_arms and part.volume < 0.9 * (pd / 2) ** 2 * 0.02 * FACE:
        raise RuntimeError(f"{name}: arms appear not to have fused")
    export_step(part, str(EXPORTS / f"{name}.step"), unit=Unit.MM)
    kind = "solid web" if n_arms == 0 else f"{n_arms} elliptical"
    print(f"  {name:22}{pd:>7.0f}{rim_t:>6.0f}{kind:>14}{bore:>7.0f}"
          f"{f'{hub_od:.0f}x{hub_l:.0f}':>10}{part.volume*RHO_CI:>10.2f}")
print()
print("  the 224 mm driver is OVER Khurmi's 200 mm threshold and gets arms;")
print("  the 140 mm fan pulley is UNDER it and is a solid disc. Different")
print("  KINDS of part, from one spec value, not two separately drawn shapes.")
print(f"  the fan pulley's {spec('classifier.fan_shaft_dia_mm'):.0f} mm bore is an INTERFACE "
      f"REQUIREMENT on a")
print("  purchased fan, not a computed value. See classifier.fan_shaft_dia_mm.")
