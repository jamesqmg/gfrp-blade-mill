"""Feed auger FLIGHTING.  Generated from params.json and _feed_layout.

RE-DATUMED 2026-09-15, SPRINT-PLAN A3. This part used to carry the 528 mm
helical wheel and the spur pinion as addendum blanks fused onto a 50 mm concept
core. `gears.py` cuts both as real parts and `auger_shaft.py` builds the 45 mm
drive section they key onto, so the blanks put both gears in the model twice
and, worse, `machine_assembly.py` read the auger's placement height off this
part's bounding radius: 270 mm with the wheel blank, 100 mm without. That is
190 mm of machine height spent on a duplicate.

WHAT THIS PART IS NOW. Local z = 0 is the end of the auger DRIVE SECTION
(`auger_shaft.step`), and this part continues from it: a core at the auger
shaft's own diameter, and the flight envelope, running to the tail bearing.
`auger-shaft.md` section 4 says exactly that: the flighting continues past
bearing B into the trough and is carried by its own tail bearing.

WHAT OWNS WHAT:
    flight OD           feed_auger.diameter_mm (design input, SPEC stack)
    core diameter       auger_shaft.diameter_mm, because it is a continuation
    flight extent       DERIVED in _feed_layout: it must deliver over the whole
                        inlet throat, which chamber.py cuts full internal width
    clearances          FREE (_feed_layout.FLIGHT_CLEAR, TROUGH_WALL)

THE FLIGHT BODY IS STILL AN ENVELOPE, NOT DESIGNED GEOMETRY. feed_auger._note:
"the auger BODY is not designed and no element file owns it". No pitch, no
helix, no flight thickness. Concept geometry per SPRINT-PLAN rule 9: never
dimensioned in the paper. The joint between the drive section and this core
(one-piece shaft or coupling) is not designed either; OPEN-QUESTIONS 65.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python feed_auger.py
"""
import math

from build123d import Align, BuildPart, Cylinder, Locations, Unit, export_step

import _feed_layout as FL
from _spec import EXPORTS, banner, envelope, spec

FLIGHT_OD = spec("feed_auger.diameter_mm")
CORE_D = spec("auger_shaft.diameter_mm")
TAIL_W = envelope("auger_tail_6209")["width_mm"]
TAIL_END = 15.0      # retaining allowance past the tail bearing, same as the drive section

banner("feed_auger")

Y0 = FL.Y_AUGER_SHAFT_END
z_flight0 = FL.Y_FLIGHT[0] - Y0
z_flight1 = FL.Y_FLIGHT[1] - Y0
z_tail = FL.Y_TAIL_BEARING - Y0
length = z_tail + TAIL_W / 2 + TAIL_END

if not 0.0 < z_flight0 < z_flight1 < z_tail:
    raise RuntimeError(
        f"flight {z_flight0:.1f} to {z_flight1:.1f} and tail bearing {z_tail:.1f} "
        f"are out of order on the core; _feed_layout's Y stations disagree")

with BuildPart() as auger:
    Cylinder(radius=CORE_D / 2, height=length,
             align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations((0, 0, z_flight0)):
        Cylinder(radius=FLIGHT_OD / 2, height=z_flight1 - z_flight0,
                 align=(Align.CENTER, Align.CENTER, Align.MIN))

part = auger.part
V_CORE = math.pi * (CORE_D / 2) ** 2 * length
V_EXPECT = V_CORE + math.pi * ((FLIGHT_OD / 2) ** 2 - (CORE_D / 2) ** 2) * (z_flight1 - z_flight0)
if len(part.solids()) != 1 or abs(part.volume - V_EXPECT) > 1.0:
    raise RuntimeError(
        f"flighting volume {part.volume:,.0f} mm3 against {V_EXPECT:,.0f} mm3 "
        f"expected for core plus flight envelope; a gear blank has crept back in "
        f"or the flight did not fuse")
bb = part.bounding_box()
if abs(bb.size.X - FLIGHT_OD) > 1e-6:
    raise RuntimeError(f"bounding diameter {bb.size.X:.1f} is not the flight OD "
                       f"{FLIGHT_OD}; something wider than the flight is on this part")

out = EXPORTS / "feed_auger.step"
export_step(part, str(out), unit=Unit.MM)

print("  FLIGHTING ONLY. Both gears are gears.py parts on auger_shaft.step.")
print(f"  local z = 0 at the drive section's end, machine Y = {Y0:.1f} mm")
print(f"  core {CORE_D:.0f} mm (auger_shaft.diameter_mm, a continuation), "
      f"length {length:.1f} mm")
print(f"  flight envelope {FLIGHT_OD:.0f} mm, z = {z_flight0:.1f} to {z_flight1:.1f} "
      f"(machine Y {FL.Y_FLIGHT[0]:.1f} to {FL.Y_FLIGHT[1]:.1f}), over a throat "
      f"at Y {FL.Y_THROAT[0]:.1f} to {FL.Y_THROAT[1]:.1f}")
print(f"  tail bearing at z = {z_tail:.1f} (Y {FL.Y_TAIL_BEARING:.1f}), 6209, auger_flight_core.py")
print(f"  bounding diameter {bb.size.X:.0f} mm, was 540 with the wheel blank")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel (envelope, overstates a real flight)")
print("  CONCEPT GEOMETRY: no pitch, helix or flight thickness is designed.")
print(f"  -> {out}")
