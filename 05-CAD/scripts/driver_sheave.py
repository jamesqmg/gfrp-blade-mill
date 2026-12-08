"""Driver (motor) V-sheave, cup construction, bore IS the clutch drum.

Generated from params.json. Companion to the existing driven_sheave.py, which
is the plain solid-disc rotor sheave. This one is the one clutch.md and
vbelt.md both describe as a departure from Khurmi ch19's arm rule: no arms,
because four elliptical arms at this size would run through the exact annulus
the centrifugal clutch shoes sweep. Instead it is a CUP: a solid web closes
one end, and the shoes live in the cavity the web encloses.

Axial layout, z=0 at the web's outer (motor-facing) face:

    z = -hub_length .. 0        hub, bored to the motor shaft
    z = 0 .. web_thickness      solid web, full rim diameter
    z = web_thickness .. +face  rim: V-grooves outside, clutch drum cavity inside

    3 grooves at 19 mm pitch, 34 deg included, OD 258.4, face 63.
    Drum cavity bore 100 mm radius. Rim wall at the groove root is 14 mm,
    which is groove root radius (114) less drum radius (100), and it is the
    THINNEST point in the rim, at the bottom of the groove cut, not the OD.

THE BORE IS NOT KEYWAYED. No key section is published for the 38 mm motor
shaft: keys.md sizes only the 45 mm rotor shaft's two keys. Same standing as
countershaft.py's plain bores.

Run:  .venv/bin/python 05-CAD/scripts/driver_sheave.py
"""
import math

from build123d import (Align, Axis, BuildLine, BuildPart, BuildSketch, Cylinder,
                       Hole, Locations, Mode, Plane, Polyline, Unit, export_step,
                       make_face, revolve)

from _spec import EXPORTS, banner, spec, spec_block

OD = spec("vbelt.driver_sheave_od_mm")
FACE = spec("vbelt.sheave_width_mm")
N_GROOVE = spec("vbelt.n_belts")
ANGLE = spec("vbelt.groove_angle_deg")
E_PITCH = spec("vbelt.groove_pitch_e_mm")
F_EDGE = spec("vbelt.edge_distance_f_mm")
A_TOP = spec("vbelt.pitch_to_groove_top_a_mm")
W_TOP = spec("vbelt.belt_top_width_mm")
DEPTH_BELOW = spec("vbelt.groove_depth_below_pitch_mm")

DRUM_R = spec("clutch.drum_inside_radius_mm")
RIM_T = spec("clutch.sheave_rim_thickness_required_mm")
WEB_T = spec("vbelt.driver_sheave_web_thickness_mm")
HUB_OD = spec("vbelt.driver_sheave_hub_od_mm")
HUB_L = spec("vbelt.driver_sheave_hub_length_mm")
BORE = float(spec_block("power.motor.catalogue_reference")["shaft_de_mm"]["diameter"])   # motor shaft

banner("driver_sheave")

r_top = OD / 2
groove_depth = A_TOP + DEPTH_BELOW
r_bot = r_top - groove_depth
groove_root_r = r_bot
if abs((groove_root_r - DRUM_R) - RIM_T) > 0.5:
    raise ValueError(
        f"groove root {groove_root_r:.1f} mm less drum radius {DRUM_R:.0f} mm "
        f"= {groove_root_r - DRUM_R:.1f} mm, does not match rim thickness "
        f"{RIM_T:.0f} mm")
half_angle = math.radians(ANGLE / 2)
w_bot = W_TOP - 2 * groove_depth * math.tan(half_angle)
if w_bot <= 0:
    raise ValueError(f"groove closes on itself: bottom width {w_bot:.2f} mm")

centres = [WEB_T + F_EDGE + i * E_PITCH for i in range(int(N_GROOVE))]
span_check = (N_GROOVE - 1) * E_PITCH + 2 * F_EDGE
if abs(span_check - FACE) > 1e-9:
    raise ValueError(
        f"grooves do not fit the face: (n-1)e + 2f = {span_check} against face {FACE}")

with BuildPart() as sheave:
    Cylinder(radius=OD / 2, height=WEB_T + FACE,
             align=(Align.CENTER, Align.CENTER, Align.MIN))
    for zc in centres:
        with BuildSketch(Plane.XZ) as groove:
            with BuildLine():
                Polyline((r_top, zc - W_TOP / 2), (r_top, zc + W_TOP / 2),
                         (r_bot, zc + w_bot / 2), (r_bot, zc - w_bot / 2),
                         close=True)
            make_face()
        revolve(axis=Axis.Z, mode=Mode.SUBTRACT)
    # Drum cavity, cut from the open end straight through, well past the top
    # face so the cut is never left tangent to a boundary. Trap 2 in
    # PIPELINE.md is about a cut that STOPS on a surface; this one clears it.
    with Locations((0, 0, WEB_T)):
        Cylinder(radius=DRUM_R, height=FACE + 50,
                 align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    # Hub, protruding on the motor side, below the web.
    with Locations((0, 0, -HUB_L)):
        Cylinder(radius=HUB_OD / 2, height=HUB_L,
                 align=(Align.CENTER, Align.CENTER, Align.MIN))
    # Bore, full length, hub through the web. Extended past both ends.
    with Locations((0, 0, -HUB_L - 10)):
        Cylinder(radius=BORE / 2, height=HUB_L + WEB_T + FACE + 60,
                 align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

part = sheave.part
V_SOLID_BLANK = math.pi * (OD / 2) ** 2 * (WEB_T + FACE) + math.pi * (HUB_OD / 2) ** 2 * HUB_L
if part.volume >= V_SOLID_BLANK:
    raise RuntimeError(
        f"no material was cut: volume {part.volume:,.0f} mm3 not below the "
        f"solid blank {V_SOLID_BLANK:,.0f} mm3")

out = EXPORTS / "driver_sheave.step"
export_step(part, str(out), unit=Unit.MM)

bb = part.bounding_box()
print(f"  cup sheave, OD {OD:.1f} mm, web {WEB_T:.0f} mm, rim/groove face {FACE:.0f} mm")
print(f"  grooves at z = {', '.join(f'{c:.1f}' for c in centres)} mm, "
      f"root radius {groove_root_r:.1f} mm")
print(f"  drum cavity {DRUM_R:.0f} mm radius, rim wall {groove_root_r - DRUM_R:.1f} mm "
      f"against spec {RIM_T:.0f} mm")
print(f"  hub {HUB_OD:.0f} mm OD x {HUB_L:.0f} mm, bore {BORE:.0f} mm (motor shaft)")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.2e-6:,.2f} kg at cast iron 7.2 g/cm3 "
      f"(against clutch.md's 10.95 kg estimate)")
print(f"  bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  -> {out}")
