"""Frame envelope for pictures and drawings.  Same standing as screen_envelope.

WHY. frame.py fuses 161 welded tubes into one solid of 7,368 faces. That is the
deliverable and the mass the BOM reads, and it defeats the drawing pipeline:
drafting MD2-010 ran over fifteen minutes on 2026-09-16 without finishing, even
with auto-dimensioning off, and MD2-101 carries the same frame. The perforated
screen hit this first and the answer was an envelope for anything LOOKED AT.

WHAT. One solid square bar per member of frame_members.json, the member's outer
section along its own centreline, collected as a compound and NOT fused. Each
bar is six faces, so the whole frame is about a thousand. Overlaps at the joints
are left in, which is why this file is never weighed: masses come from
frame.step, and exploded.py and S4 never read this one.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python frame_envelope.py
"""
import json
import math

from build123d import Compound, Location, Plane, Solid, Unit, Vector, export_step

from _spec import EXPORTS, banner

banner("frame_envelope")

members = json.loads((EXPORTS / "frame_members.json").read_text())["members"]
bars = []
for m in members:
    p0, p1 = Vector(*m["p0"]), Vector(*m["p1"])
    length = (p1 - p0).length
    if length < 1e-6:
        raise ValueError(f"zero-length member {m['tag']} at {m['p0']}")
    o = m["outer_mm"]
    bar = Solid.make_box(o, o, length).moved(Location((-o / 2, -o / 2, 0)))
    bars.append(bar.moved(Location(Plane(origin=p0, z_dir=(p1 - p0)))))

env = Compound(children=bars)

# THE WELDMENT AS SEPARATE BODIES, OPEN-QUESTIONS 73, 2026-09-16. frame.step is
# one fused solid that re-imports with 2 of 7,368 faces flagged. This writes the
# same members as HOLLOW tubes, each its own valid solid, unfused: the way a
# weldment is usually handed to another CAD package (Fusion 360 imports each as a
# body). Joint overlaps are double counted here too, so frame.step keeps the mass.
tubes = []
for m, bar in zip(members, bars):
    p0, p1 = Vector(*m["p0"]), Vector(*m["p1"])
    length = (p1 - p0).length
    o, w = m["outer_mm"], m["wall_mm"]
    tube = (Solid.make_box(o, o, length).moved(Location((-o / 2, -o / 2, 0)))
            - Solid.make_box(o - 2 * w, o - 2 * w, length).moved(Location((-o / 2 + w, -o / 2 + w, 0))))
    tube = tube.moved(Location(Plane(origin=p0, z_dir=(p1 - p0))))
    if not tube.is_valid:
        raise RuntimeError(f"member {m['tag']} at {m['p0']} is not a valid solid")
    tubes.append(tube)
weld = Compound(children=tubes)
weld.label = "frame_weldment"
export_step(weld, str(EXPORTS / "frame_weldment.step"), unit=Unit.MM)
print(f"  {len(tubes)} hollow member bodies, all valid -> {EXPORTS / 'frame_weldment.step'}")
env.label = "frame_envelope"
out = EXPORTS / "frame_envelope.step"
export_step(env, str(out), unit=Unit.MM)
bb = env.bounding_box()
print(f"  {len(bars)} bars, {len(env.faces()):,} faces, bbox {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm")
print(f"  NOT weighed: joint overlaps are double counted; frame.step carries the mass")
print(f"  -> {out}")
