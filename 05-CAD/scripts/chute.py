"""Discharge chute.  Generated from params.json.

Built in MACHINE COORDINATES, like frame.py and chamber.py.

WHAT IT IS. A shroud that slips over the lower half of the chamber, catches
everything that passes the screen, and converges to a slot that feeds the
classifier. It is open at both ends: it butts to the chamber at the horizontal
joint, Z = 950, and discharges at Z = 279.

IT CONVERGES IN ONE DIRECTION ONLY, which is the single real decision in this
part. The chute holds the chamber's full OUTER width in Y all the way down and
narrows only in X, so the outlet is a 262 x 150 mm SLOT and not a square or a
cone. That shape is forced twice over:

  - A plane-flow hopper arches at roughly HALF the critical outlet dimension of
    an equivalent conical one, and this machine's product is the arching case.
    Liberated fibre at preserved aspect ratio is long, flaky and interlocking,
    which is exactly what bridges. The design objective that makes the product
    valuable is the same objective that makes it hard to discharge.
  - A cone steep enough for that material would not fit. There are about 470 mm
    between the chamber invert and the frame underside, and a plane-flow hopper
    needs less angle for the same flow regime.

THE OUTLET IS SIZED BY ARCHING, AND FOR ONCE THAT CAN BE PROVEN RATHER THAN
ASSERTED. The slot is 0.0393 m2 and the machine runs 200 kg/h. Getting the
material to leave at even 1 m/s, which is still slower than it falls, would need
a bulk density of 1.41 kg/m3, lighter than air. So the bulk density that
spur-gear.md and helical-gear.md both owe from ANSI/CEMA 350 provably cannot
change this dimension. The script prints the arithmetic.

WHY THE CONVERGING WALLS CANNOT START AT THE FLANGE. A 60 degree wall run up
from the horizontal joint cuts straight through the chamber, which is 286 mm
wide at that height and still 268 mm a hundred millimetres below it. So the
chute runs VERTICALLY past the chamber first and only then converges. The
changeover is the knuckle, and chamber.shroud_clearance_mm is the gap at it, so
that material coming off the bottom of the screen falls through rather than
landing on the corner.

THE OUTER FACES ARE FLUSH AT THE KNUCKLE, changed 2026-09-16. The converging
transition is offset outward by 3 / sin(60) = 3.46 mm so its inclined wall is a
true 3 mm plate. Until 2026-09-16 the vertical collar was offset by only 3 mm,
leaving a 0.46 mm step in the outer surface at the knuckle. That step was below
ISO 2768-m and harmless to make, but it produced four 0.46 mm edges that the
drawing generator dimensioned and then flagged as errors on MD2-008
(OPEN-QUESTIONS 53). The collar now takes the same 3.46 mm offset, so the two
outer faces meet flush and the collar X walls are 0.46 mm thicker than they need
to be, on the safe side. The Y end walls keep 3 mm; they carry no step.

NOT DESIGNED HERE. The joint to the classifier, which is a duct and is blocked
on SPEC 36 anyway. And the chute's own support: it hangs off the chamber, and
the chamber hangs off nothing, so this part makes OPEN-QUESTIONS 16 worse rather
than better. It is now 59.9 kg of chamber, screen and chute entering the frame
at a point nobody has chosen.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python chute.py
"""
import math

from build123d import (Box, BuildPart, BuildSketch, Cylinder, Location,
                       Locations, Plane, Rectangle, Unit, export_step, loft)

from _spec import EXPORTS, banner, spec

CL = spec("frame.rotor_centreline_height_mm")
SWING_R = spec("rotor.diameter_mm") / 2
R_O = SWING_R + spec("chamber.tip_clearance_mm") + spec("chamber.wall_thickness_mm")
W_IN = spec("chamber.internal_width_mm")
C_WALL = spec("chamber.end_plate_thickness_mm")   # sets the Y width
ANG = spec("chute.wall_angle_deg")
SLOT = spec("chute.outlet_slot_width_mm")
CLR = spec("chute.shroud_clearance_mm")
T = spec("chute.wall_thickness_mm")
APERTURE = spec("classifier.screen_aperture_mm")
THROUGHPUT = spec("duty.throughput_kg_per_h")
STATIONS = spec("rotor_shaft.stations_mm")
RHO = 7.85e-6

banner("chute")

Y_C = STATIONS["rotor_centre"]
# The chute wraps OUTSIDE the chamber's end plates, not between them. Its inner
# width is therefore the chamber's OUTER width, W_IN + two end plates, and its
# inner walls butt to the outer faces of those plates.
Y_HALF = W_IN / 2 + C_WALL
INVERT = CL - R_O
Z_KNUCKLE = INVERT - CLR
DROP = (R_O - SLOT / 2) * math.tan(math.radians(ANG))
Z_OUT = Z_KNUCKLE - DROP
T_H = T / math.sin(math.radians(ANG))       # horizontal offset for a true T wall

# ── everything that has to close before a solid is built ────────────────────
if not 45 < ANG < 80:
    raise ValueError(f"{ANG} deg wall is outside anything defensible for chutework")
if SLOT >= 2 * R_O:
    raise ValueError(f"{SLOT} mm slot is not a convergence, it is the same opening")
if SLOT <= 3 * APERTURE:
    raise ValueError(
        f"{SLOT} mm slot against a {APERTURE} mm screen aperture is asking to bridge")
if Z_KNUCKLE >= INVERT:
    raise ValueError("the taper starts above the chamber invert and will cut it")
if Z_OUT <= 0:
    raise ValueError(
        f"chute reaches Z = {Z_OUT:.0f} mm, which is below ground. Either the "
        f"wall angle or the slot width has to give.")

GROUND_CLEAR = 120.0                         # frame underside, from frame.py
if Z_OUT <= GROUND_CLEAR:
    raise ValueError(
        f"outlet at {Z_OUT:.0f} mm is below the {GROUND_CLEAR:.0f} mm frame "
        f"underside, so the machine cannot discharge without being raised")


def taper(x_half_top: float, x_half_bot: float, y_half: float,
          z_top: float, z_bot: float):
    """A wedge converging in X only, holding y_half all the way down."""
    with BuildPart() as w:
        with BuildSketch(Plane.XY.offset(z_bot)):
            Rectangle(2 * x_half_bot, 2 * y_half)
        with BuildSketch(Plane.XY.offset(z_top)):
            Rectangle(2 * x_half_top, 2 * y_half)
        loft()
    return w.part


# ── outer envelope, collar plus transition ─────────────────────────────────
with BuildPart() as outer:
    with Locations((0, 0, (CL + Z_KNUCKLE) / 2)):
        Box(2 * (R_O + T_H), 2 * (Y_HALF + T), CL - Z_KNUCKLE)
outer_solid = outer.part + taper(R_O + T_H, SLOT / 2 + T_H, Y_HALF + T,
                                 Z_KNUCKLE, Z_OUT)

# ── the flow path, run PAST both ends so the chute is open at each ─────────
# The inner void is exactly the chamber's outer envelope down to the knuckle,
# which is what makes this a shroud rather than a box sitting underneath.
EXT = 30.0
with BuildPart() as inner:
    with Locations((0, 0, (CL + EXT + Z_KNUCKLE) / 2)):
        Box(2 * R_O, 2 * Y_HALF, CL + EXT - Z_KNUCKLE)
inner_solid = inner.part + taper(
    R_O, SLOT / 2 - EXT / math.tan(math.radians(ANG)), Y_HALF,
    Z_KNUCKLE, Z_OUT - EXT)

chute = outer_solid - inner_solid

# ── the shaft notch, which the interference test found and nothing else did ──
# The chute's end walls run up to the horizontal joint at Z = CL, and the rotor
# shaft crosses that joint. Its lower half therefore sits inside both walls: a
# 4.77 cm3 clash, which is exactly a 22.5 mm half disc through 3 mm of plate,
# twice. Caught on 2026-09-06 when the chute first entered the assembly.
#
# The cut leaves a semicircular notch in the top edge of each end wall rather
# than a bore, because the wall stops at the shaft centreline. That is what the
# fabrication has too. It is bored to the SAME key as the chamber's own
# penetration, so the two line up by construction and not by coincidence.
BORE = spec("chamber.shaft_penetration_bore_mm")
chute = chute - Cylinder(BORE / 2, 4 * (Y_HALF + T),
                         rotation=(-90, 0, 0)).located(Location((0, 0, CL)))
chute = chute.moved(Location((0, Y_C, 0)))

if len(chute.solids()) != 1:
    raise RuntimeError(f"chute came apart into {len(chute.solids())} solids")
if chute.volume >= outer_solid.volume:
    raise RuntimeError("the flow path removed nothing")

out = EXPORTS / "chute.step"
export_step(chute, str(out), unit=Unit.MM)

# ── what the outlet is actually sized by ───────────────────────────────────
area_m2 = (SLOT / 1000) * (2 * Y_HALF / 1000)
kg_s = THROUGHPUT / 3600
rho_for_1ms = kg_s / (area_m2 * 1.0)          # bulk density giving 1 m/s
mass = chute.volume * RHO
bb = chute.bounding_box()

print(f"  collar {2 * R_O:.0f} x {2 * Y_HALF:.0f} mm, Z {Z_KNUCKLE:.0f} to {CL:.0f}")
print(f"  wraps the chamber, whose invert is {INVERT:.0f} mm, "
      f"{CLR:.0f} mm above the knuckle")
print(f"  transition {ANG:.0f} deg from horizontal, converging in X only")
print(f"  outlet {SLOT:.0f} x {2 * Y_HALF:.0f} mm slot at Z = {Z_OUT:.0f} mm")
print(f"  drop {DROP:.0f} mm over a {R_O - SLOT / 2:.0f} mm half-width reduction")
print()
print("  THE OUTLET IS SIZED BY ARCHING, NOT BY FLOW")
print(f"    slot area {area_m2:.4f} m2 against {THROUGHPUT:.0f} kg/h "
      f"= {kg_s:.4f} kg/s")
print(f"    to move that at 1 m/s the material would have to be "
      f"{rho_for_1ms:.2f} kg/m3")
print(f"    which is lighter than air, and 1 m/s is slower than it falls")
print(f"    -> the bulk density spur-gear.md and helical-gear.md owe from")
print(f"       ANSI/CEMA 350 cannot change this dimension. Not blocked.")
print(f"    slot is {SLOT / APERTURE:.1f}x the {APERTURE:.0f} mm screen aperture")
print()
print(f"  wall {T:.0f} mm. Collar and transition both offset {T_H:.2f} mm in X, so the")
print(f"  outer faces meet flush at the knuckle; the transition is a true {T:.0f} mm plate")
print(f"  and the collar X walls {T_H:.2f} mm.")
print()
print(f"  volume {chute.volume / 1000:,.0f} cm3, mass {mass:,.1f} kg")
print(f"  bbox {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm, "
      f"{len(chute.solids())} solid")
print(f"  {Z_OUT - GROUND_CLEAR:.0f} mm between the outlet and the frame "
      f"underside for a duct")
print()
print("  NOT DESIGNED HERE: the duct to the classifier, which is blocked on")
print("  SPEC 36. And this part's own support, because it hangs off the")
print("  chamber and the chamber hangs off nothing. OPEN-QUESTIONS 16 now")
print(f"  carries {32.0 + 4.3 + mass:.1f} kg rather than 36.3.")
print(f"  -> {out}")
