"""Every bearing in the machine, as catalogue envelopes.

Written 2026-09-10. UNTIL TODAY THIS MACHINE HAD NO BEARINGS ANYWHERE IN ITS
GEOMETRY. Twelve of them carry every rotating shaft, `bearings.md` selected
two and four more shafts have been designed since, and not one appeared in a
STEP file. The consequences were quiet rather than dramatic: the clash sweep
could not see a bearing, the bill of materials had no bearing rows, and the
assembly showed shafts floating in air where a housing has to go.

THESE ARE ENVELOPES, NOT DESIGNS, AND THAT IS DELIBERATE. `SIMULATION.md`'s
rule is that only parts we design get meshed, and a bought bearing enters a
study as a load or a restraint. So each one here is a plain ring at its
catalogue bore, outside diameter and width: enough to check that it fits, that
nothing runs through it and that its housing has somewhere to go, and no more.
Rolling elements, cages, seals and shoulders are not modelled and would be
false precision on a part nobody in this project chose the geometry of.

THE CITATION GAP IS REAL AND IT IS ONE GAP, NOT SIX. The basic dynamic load
ratings C that every shaft calculation ran on ARE sourced: lecture 10 Table 6
was rendered and read, and it gives C and C0 by bearing number. It gives no
bore, no outside diameter and no width. Those are ISO 15 boundary dimensions,
standardised rather than manufacturer specific, and the project still has no
citation for them. `OPEN-QUESTIONS` 15, unchanged by this file.

Run:  .venv/bin/python 05-CAD/scripts/bearings.py
"""
from build123d import Align, BuildPart, Cylinder, Mode, Unit, export_step

from _spec import EXPORTS, banner, envelope, spec

banner("bearings")


# Where each envelope is used, and how many of it the machine needs. Stations
# are shaft-local and are read from the shaft that owns them, so a shaft that
# moves takes its bearings with it.
USAGE = [
    ("station_A_6409", "rotor shaft, bearing A", 1),
    ("station_B_6209", "rotor shaft, bearing B", 1),
    ("countershaft_6206", "countershaft, both bearings", 2),
    ("lineshaft_6206", "line shaft, both bearings", 2),
    ("auger_shaft_6209", "auger shaft, both bearings", 2),
    ("feed_roll_6212", "feed roll shafts, both ends of both", 4),
    ("auger_tail_6209", "auger flight tail, 6209 (auger_flight_core.py)", 1),
]

print(f"  {'envelope':22}{'bore':>6}{'OD':>6}{'width':>7}{'off':>5}"
      f"{'mass kg':>10}  used on")
total = 0
built = set()
for key, where, qty in USAGE:
    e = envelope(key)
    bore, od, w = e["bore_mm"], e["OD_mm"], e["width_mm"]

    with BuildPart() as ring:
        Cylinder(radius=od / 2, height=w,
                 align=(Align.CENTER, Align.CENTER, Align.MIN))
        solid = ring.part.volume
        Cylinder(radius=bore / 2, height=w * 3,
                 align=(Align.CENTER, Align.CENTER, Align.CENTER),
                 mode=Mode.SUBTRACT)
    if ring.part.volume >= solid:
        raise RuntimeError(f"{key}: the bore removed nothing")
    if len(ring.part.solids()) != 1:
        raise RuntimeError(f"{key} came out as {len(ring.part.solids())} solids")

    # A ring whose bore does not match the shaft it is on is the one error
    # this file can actually make, so it is checked rather than trusted.
    shaft_key = {
        "countershaft_6206": "countershaft.diameter_mm",
        "lineshaft_6206": "lineshaft.diameter_mm",
        "auger_shaft_6209": "auger_shaft.diameter_mm",
        "feed_roll_6212": "feed_roll_shaft.diameter_mm",
        "station_A_6409": "rotor_shaft.diameter_mm",
        "station_B_6209": "rotor_shaft.diameter_mm",
        "auger_tail_6209": "auger_shaft.diameter_mm",
    }[key]
    shaft_d = spec(shaft_key)
    if abs(bore - shaft_d) > 1e-6:
        raise RuntimeError(
            f"{key} has a {bore} mm bore but sits on a {shaft_d} mm shaft "
            f"({shaft_key})")

    out = EXPORTS / f"bearing_{key}.step"
    if key not in built:
        export_step(ring.part, str(out), unit=Unit.MM)
        built.add(key)
    mass = ring.part.volume * 7.85e-6
    total += mass * qty
    print(f"  {key:22}{bore:>6.0f}{od:>6.0f}{w:>7.0f}{qty:>5}"
          f"{mass:>10.3f}  {where}")

print()
print(f"  {sum(q for *_, q in USAGE)} bearings, {total:.2f} kg, "
      f"{len(built)} distinct envelopes")
print("  every bore checked against the shaft diameter it is published for")
print("  ENVELOPES ONLY: no rolling elements, cages, seals or shoulders.")
print("  SIMULATION.md's rule is that a bought part enters a study as a load")
print("  or a restraint and is never meshed, so modelling more would be false")
print("  precision on geometry nobody in this project chose.")
