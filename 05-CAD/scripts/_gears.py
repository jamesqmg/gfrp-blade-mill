"""Involute tooth profiles, shared by every gear in the machine.

Written 2026-09-10. Until today every gear in this project was an ADDENDUM
BLANK: a plain cylinder standing at PD + 2m, correct for interference and
mass and honest about being a blank, but not a gear. `countershaft.py`'s
docstring said so in as many words. This module is what replaces them.

THE PROFILE IS GENERATED, NOT DRAWN. Every point comes from the involute
function and the module, tooth count and pressure angle in `params.json`, so
a change to the gear element re-cuts the teeth on the next run. That is the
same parametric rule the rest of the project follows, applied to the one
feature that had been exempt from it.

THE CONSTRUCTION, and it is standard rather than invented:

    r_pitch = m z / 2                    pitch circle
    r_base  = r_pitch cos(phi)           base circle, the involute's origin
    r_add   = r_pitch + m                addendum circle, Khurmi's 1 m
    r_root  = r_pitch - 1.25 m           dedendum circle, Khurmi's 1.25 m
    inv(a)  = tan(a) - a                 the involute function
    a(r)    = arccos(r_base / r)         pressure angle AT radius r
    psi(r)  = pi/(2z) + inv(phi) - inv(a(r))     half tooth angle at radius r

`psi` is the whole profile. At the pitch circle a(r) = phi, so psi = pi/(2z)
and the tooth arc thickness is pi m / 2, which is half the circular pitch:
the standard tooth. Above the pitch circle the tooth narrows and below it
thickens, which is what an involute does and what a blank cannot represent.

WHERE THE ROOT FALLS BELOW THE BASE CIRCLE the involute is not defined, so
the flank continues as a radial line down to the root. That is the real
manufactured shape for a low tooth count, and it happens on every 18-tooth
gear in this machine: 18 teeth at 6 mm module puts the root at 46.5 mm and
the base circle at 50.74 mm.

WHAT IS STILL NOT MODELLED, stated rather than implied:
  - the trochoidal ROOT FILLET a hob actually cuts. The root here is a sharp
    corner, which is conservative for interference and wrong for a stress
    concentration. No study in SIMULATION.md meshes a gear, so this costs
    nothing that the project uses.
  - profile shift, backlash allowance and tip relief. All three are refinements
    on a standard full depth tooth and none is specified by any element file.

SOURCES.
  Khurmi Art. 28.4, Table 28.1   20 degree full depth involute system,
                                 addendum 1 m, dedendum 1.25 m
  Lecture 11 slides 8 to 12      the involute and the base circle
  Lecture 12 slides 5 to 8       the helical tooth and the helix angle
"""
import math
import pathlib

from build123d import (Align, BuildLine, BuildPart, BuildSketch, Cylinder,
                       Locations, Mode, Plane, Polyline, Solid, add, make_face)


def _inv(a: float) -> float:
    return math.tan(a) - a


def tooth_geometry(module: float, teeth: int, pressure_angle_deg: float):
    """The four circles, in mm."""
    r_p = module * teeth / 2.0
    return {
        "r_pitch": r_p,
        "r_base": r_p * math.cos(math.radians(pressure_angle_deg)),
        "r_add": r_p + module,
        "r_root": r_p - 1.25 * module,
    }


def profile_points(module: float, teeth: int, pressure_angle_deg: float,
                   flank_points: int = 9):
    """The closed outline of a full gear, as a list of (x, y) in mm.

    Counter-clockwise, starting at the root of tooth 0's leading flank.
    """
    g = tooth_geometry(module, teeth, pressure_angle_deg)
    r_base, r_add, r_root = g["r_base"], g["r_add"], g["r_root"]
    phi = math.radians(pressure_angle_deg)
    half_at_pitch = math.pi / (2 * teeth)

    def psi(r):
        # Below the base circle the involute does not exist; hold the angle
        # it had AT the base circle and run in radially.
        if r <= r_base:
            return half_at_pitch + _inv(phi)
        return half_at_pitch + _inv(phi) - _inv(math.acos(r_base / r))

    r_lo = max(r_root, r_base)
    radii = [r_lo + (r_add - r_lo) * i / (flank_points - 1)
             for i in range(flank_points)]
    if r_root < r_base:                      # radial run-in below the base
        radii = [r_root] + radii

    pitch_angle = 2 * math.pi / teeth
    pts = []
    for i in range(teeth):
        c = i * pitch_angle
        # leading flank, root outward
        for r in radii:
            a = c - psi(r)
            pts.append((r * math.cos(a), r * math.sin(a)))
        # tip land, a short arc across the addendum circle
        a0, a1 = c - psi(r_add), c + psi(r_add)
        for j in range(1, 4):
            a = a0 + (a1 - a0) * j / 3
            pts.append((r_add * math.cos(a), r_add * math.sin(a)))
        # trailing flank, tip inward
        for r in reversed(radii):
            a = c + psi(r)
            pts.append((r * math.cos(a), r * math.sin(a)))
        # root arc across to the next tooth
        b0 = c + psi(r_root)
        b1 = c + pitch_angle - psi(r_root)
        for j in range(1, 4):
            a = b0 + (b1 - b0) * j / 3
            pts.append((r_root * math.cos(a), r_root * math.sin(a)))

    # The tip land and the root arc each END on a point the next flank
    # BEGINS on, so the raw list carries a coincident pair at every one of
    # those joins. OCC refuses a zero-length edge outright rather than
    # tolerating it, which is the correct behaviour and is why this filter
    # exists rather than a tolerance fudge somewhere downstream.
    clean = [pts[0]]
    for x, y in pts[1:]:
        px, py = clean[-1]
        if math.hypot(x - px, y - py) > 1e-7:
            clean.append((x, y))
    if math.hypot(clean[-1][0] - clean[0][0],
                  clean[-1][1] - clean[0][1]) < 1e-7:
        clean.pop()
    return clean


# Gear construction, Khurmi Art. 28.20 "Design of gear blank" and common
# workshop practice. A large gear is NOT a solid disc: it is a rim carrying
# the teeth, a hub carrying the bore and key, and a web joining them. These
# three proportions are the rule this project builds AND calculates to, so
# the mass in auger-shaft.md and the mass measured off the STEP agree by
# construction rather than by a fudge factor.
# The construction RULE is owned by the calculation side and imported here,
# not restated. The rule book's dependency direction: calculations first,
# params.json is the interface, CAD is downstream.
import sys as _sys
_CALC = str(pathlib.Path(__file__).resolve().parents[2]
            / "03-CALCULATIONS" / "scripts")
if _CALC not in _sys.path:
    _sys.path.insert(0, _CALC)
from _gear_blank import (blank_volume as webbed_volume, gear_mass_kg,
                         is_webbed)
from _spec import spec as _spec

RIM_BELOW_ROOT = _spec("gear_blank.rim_below_root_x_module")
WEB_OF_FACE = _spec("gear_blank.web_of_face")
HUB_OF_BORE = _spec("gear_blank.hub_of_bore")


def gear_solid(module: float, teeth: int, pressure_angle_deg: float,
               face_width: float, bore: float = 0.0,
               helix_angle_deg: float = 0.0, flank_points: int = 9,
               webbed: bool | None = None):
    """A cut gear, spur when helix_angle_deg is 0 and helical otherwise.

    The helical twist is the real one implied by the helix angle and the face
    width, twist = face tan(beta) / r_pitch, NOT a chosen-looking number.
    """
    pts = profile_points(module, teeth, pressure_angle_deg, flank_points)
    with BuildSketch(Plane.XY) as sk:
        with BuildLine():
            Polyline(*pts, close=True)
        make_face()
    face = sk.sketch.faces()[0]

    if abs(helix_angle_deg) < 1e-9:
        solid = Solid.extrude(face, (0, 0, face_width))
    else:
        r_p = module * teeth / 2.0
        twist = math.degrees(
            face_width * math.tan(math.radians(helix_angle_deg)) / r_p)
        solid = Solid.extrude_linear_with_rotation(
            face, center=(0, 0, 0), normal=(0, 0, face_width), angle=twist)

    if webbed is None:
        webbed = bore > 0 and is_webbed(module, teeth, bore)

    with BuildPart() as part:
        add(solid)
        if webbed:
            g = tooth_geometry(module, teeth, pressure_angle_deg)
            rim_id = g["r_root"] - RIM_BELOW_ROOT * module
            hub_r = HUB_OF_BORE * bore / 2.0
            recess = (face_width - WEB_OF_FACE * face_width) / 2.0
            for z in (0.0, face_width - recess):
                with Locations((0, 0, z)):
                    Cylinder(radius=rim_id, height=recess,
                             align=(Align.CENTER, Align.CENTER, Align.MIN),
                             mode=Mode.SUBTRACT)
                    Cylinder(radius=hub_r, height=recess,
                             align=(Align.CENTER, Align.CENTER, Align.MIN),
                             mode=Mode.ADD)
        if bore > 0:
            Cylinder(radius=bore / 2, height=face_width * 3,
                     align=(Align.CENTER, Align.CENTER, Align.CENTER),
                     mode=Mode.SUBTRACT)
    return part.part


def blank_volume(module: float, teeth: int, face_width: float,
                 bore: float = 0.0) -> float:
    """The addendum-circle blank this gear replaces, for comparison."""
    r_add = module * teeth / 2.0 + module
    return math.pi * (r_add ** 2 - (bore / 2) ** 2) * face_width
