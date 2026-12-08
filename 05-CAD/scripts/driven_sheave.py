"""Driven (rotor) V-sheave, 3 groove, section B.  Generated from params.json.

Every dimension is a spec key. There are no literals in the geometry below, per
the rule book's working agreement.

    OD 133.4, PD 125, face 63, bore 45, 3 grooves at 19 mm pitch, 34 deg included.

The bore carries a 16 x 10 keyway, cut to half the key thickness into the hub,
now that 03-CALCULATIONS/keys.md has fixed the section.

NOT MODELLED YET, and deliberately:
  - Hub, set screws, taper bush. Sheaves of this size are normally bought with a
    taper bush; the bill of materials will name one and the model follows it.

Run:  .venv/bin/python 05-CAD/scripts/driven_sheave.py
"""
import math

from build123d import (Align, Axis, Box, BuildLine, BuildPart, BuildSketch,
                       Cylinder, Hole, Locations, Mode, Plane, Polyline, Unit,
                       export_step, make_face, revolve)

from _spec import EXPORTS, banner, spec

OD = spec("vbelt.driven_sheave_od_mm")
FACE = spec("vbelt.sheave_width_mm")
BORE = spec("vbelt.bore_mm")
N_GROOVE = spec("vbelt.n_belts")
ANGLE = spec("vbelt.groove_angle_deg")
E_PITCH = spec("vbelt.groove_pitch_e_mm")
F_EDGE = spec("vbelt.edge_distance_f_mm")
A_TOP = spec("vbelt.pitch_to_groove_top_a_mm")
W_TOP = spec("vbelt.belt_top_width_mm")
DEPTH_BELOW = spec("vbelt.groove_depth_below_pitch_mm")
KEY_W = spec("keys.section_w_mm")
KEY_T = spec("keys.section_t_mm")
KEY_DEPTH = KEY_T / 2          # half the key sits in the hub, half in the shaft

banner("driven_sheave")

# Groove trapezoid in the radius/axial plane, revolved about the shaft axis.
r_top = OD / 2
groove_depth = A_TOP + DEPTH_BELOW
r_bot = r_top - groove_depth
half_angle = math.radians(ANGLE / 2)
w_bot = W_TOP - 2 * groove_depth * math.tan(half_angle)
if w_bot <= 0:
    raise ValueError(f"groove closes on itself: bottom width {w_bot:.2f} mm")

# Groove centres across the face: f, f+e, f+2e, ...
centres = [F_EDGE + i * E_PITCH for i in range(int(N_GROOVE))]
if abs(centres[-1] + F_EDGE - FACE) > 1e-9:
    raise ValueError(
        f"grooves do not fit the face: (n-1)e + 2f = "
        f"{(N_GROOVE - 1) * E_PITCH + 2 * F_EDGE} against face {FACE}")

with BuildPart() as sheave:
    Cylinder(radius=OD / 2, height=FACE,
             align=(Align.CENTER, Align.CENTER, Align.MIN))
    for zc in centres:
        with BuildSketch(Plane.XZ) as groove:
            with BuildLine():
                Polyline((r_top, zc - W_TOP / 2), (r_top, zc + W_TOP / 2),
                         (r_bot, zc + w_bot / 2), (r_bot, zc - w_bot / 2),
                         close=True)
            make_face()
        revolve(axis=Axis.Z, mode=Mode.SUBTRACT)
    Hole(radius=BORE / 2)
    # Keyway in the hub. Its flat bottom sits at BORE/2 + KEY_DEPTH from the
    # axis and it opens into the bore, which is the real geometry.
    #
    # Two traps here, both caught by measuring rather than by looking:
    #  1. Building the Box then calling .locate() does NOT work. The subtract
    #     happens at the origin and .locate() returns a new object that is
    #     never added, so the cut silently removes nothing.
    #  2. Spanning the slot from exactly BORE/2 outward leaves its bottom face
    #     TANGENT to the bore cylinder at one point, which is a non-manifold
    #     edge and fails the validity gate even though it renders fine. The
    #     slot must pass THROUGH the bore void, not touch it.
    v_no_key = sheave.part.volume      # measured before the keyway, for the cut check
    key_top = BORE / 2 + KEY_DEPTH
    with Locations((0, key_top / 2, FACE / 2)):
        Box(KEY_W, key_top, FACE * 2, mode=Mode.SUBTRACT)

V_NO_KEY = v_no_key
part = sheave.part
if part.volume >= V_NO_KEY:
    raise RuntimeError(
        f"keyway cut removed nothing: volume {part.volume:,.0f} mm3 is not "
        f"below the {V_NO_KEY:,.0f} mm3 of the unkeyed sheave")
out = EXPORTS / "driven_sheave.step"
export_step(part, str(out), unit=Unit.MM)

bb = part.bounding_box()
print(f"  grooves at z = {', '.join(f'{c:.1f}' for c in centres)} mm")
print(f"  groove {groove_depth:.1f} mm deep, {W_TOP:.1f} mm wide at OD, "
      f"{w_bot:.2f} mm at root")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.2e-6:,.2f} kg at cast iron 7.2 g/cm3")
print(f"  keyway {KEY_W:.0f} x {KEY_DEPTH:.0f} mm deep in the hub, "
      f"cut volume {(V_NO_KEY - part.volume) / 1000:.1f} cm3")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
