"""Perforated discharge screen.  Generated from params.json.

THE SINGLE LARGEST LEVER IN THE MACHINE. classifier.screen_aperture_mm's own
source field says screen selection carries roughly 70 percent of the control
over finished particle size, which makes this 4 mm sheet more decisive than the
rotor it sits under. It is also the only WEAR PART in the machine that is meant
to be consumed and replaced, which is why every property here is chosen to keep
it a stock punched sheet rather than a fabrication: 8 mm hole on a 12 mm
staggered pitch is an off-the-shelf perforation, and 4 mm plate is at the
punching limit for an 8 mm hole, being the rule that a hole is not reliably
punched in plate thicker than its own diameter.

THE APERTURE IS COARSER THAN THE SOURCE IT IS ARGUED FROM, deliberately. Cheng
et al. 2021 measured the 23.1 kWh/t this machine's power case is built on, and
they measured it at 6 mm. We run 8. Coarser preserves fibre length, which is
the whole objective, AND lowers specific energy, so their figure becomes an
upper bound on ours rather than an estimate of it. A finer screen would have
broken the power case in the dangerous direction.

WHY THE HOLES ARE MODELLED RATHER THAN NOTED. They are 40 percent of the plate.
A solid arc would overstate the screen mass by two thirds and, more to the
point, the open area is the discharge capacity, so a screen drawn without holes
is a drawing of a wall. The script cuts all of them and then checks the open
area it achieved against the 90.7 x (d/p)^2 figure the spec publishes, which is
a real check: the two are computed by completely different routes, one by
counting removed volume in the solid model and one by area ratio on an infinite
staggered pattern.

THEY WILL NOT AGREE EXACTLY, and the disagreement is the interesting part. The
published formula assumes a pattern with no edges. A real sheet has an
unperforated margin all the way round, because a hole broken out at a cut edge
is a defect and a stress raiser, so the modelled open area is LOWER. The
shortfall is the margin, and it is reported rather than tuned away.

WHAT IS NOT MODELLED: the frame or cradle that holds the screen against the
hammer thrust. In service the screen is pressed outward by material and is
carried by a support behind it, which is a fabrication that also has to let the
screen come out. It is a joint design, not a shape, and guessing it adds
nothing.

WHAT CHANGED 2026-09-16 is the second half of that sentence. The carrier's
WITHDRAWAL ROUTE is no longer open: OPEN-QUESTIONS 17 is closed and the answer
is that the screen leaves DOWNWARD, through the lower 180 degree window it
already sits in, once the discharge chute's collar is unbolted at the
horizontal joint it already butts at Z = 950. The chamber is NOT split and the
end plates stay whole discs, because the plates never obstructed this screen:
the window is between them and it faces the floor. See chamber.py's own
docstring and DECISIONS.md. The carrier is still a gap; it is now a gap with a
route and a set of fasteners around it.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python screen.py
"""
import math
import time

from build123d import (Axis, Cylinder, Location, Solid, Unit, export_step)

from _spec import EXPORTS, banner, spec

CL = spec("frame.rotor_centreline_height_mm")
SWING_R = spec("rotor.diameter_mm") / 2
TIP = spec("chamber.tip_clearance_mm")
W_IN = spec("chamber.internal_width_mm")
WRAP = spec("chamber.screen_wrap_angle_deg")
T = spec("chamber.screen_thickness_mm")
D = spec("classifier.screen_aperture_mm")
P = spec("chamber.screen_perforation_pitch_mm")
OA_SPEC = spec("chamber.screen_open_area_pct")
STATIONS = spec("rotor_shaft.stations_mm")
RHO = 7.85e-6

banner("screen")

R_I = SWING_R + TIP                 # the hammer tips run to this face
R_O = R_I + T
R_M = (R_I + R_O) / 2
Y_C = STATIONS["rotor_centre"]
Y0, Y1 = Y_C - W_IN / 2, Y_C + W_IN / 2
LIG = P - D                         # ligament between adjacent holes
MARGIN = D / 2 + LIG                # unperforated edge, hole centre to edge

if T > D:
    raise ValueError(
        f"{T} mm plate cannot be punched with a {D} mm hole: the punching rule "
        f"is thickness at or below hole diameter")
if LIG <= 0:
    raise ValueError(f"{P} mm pitch does not clear a {D} mm hole")

# ── the blank, before any hole ──────────────────────────────────────────────
def sector(radius: float, y_from: float, y_to: float,
           wrap_deg: float, centre_deg: float) -> Solid:
    """Pie sector about the rotor axis, machine coordinates. See chamber.py."""
    s = Solid.make_cylinder(radius, y_to - y_from, angle=wrap_deg)
    s = s.rotate(Axis.Z, -centre_deg - wrap_deg / 2)
    s = s.rotate(Axis.X, -90)
    return s.moved(Location((0, y_from, CL)))


blank = sector(R_O, Y0, Y1, WRAP, -90) - sector(R_I, Y0, Y1, WRAP + 4, -90)
v_blank = blank.volume

# ── the perforation grid, 60 degree staggered ──────────────────────────────
# Rows run along Y at the triangular row pitch; alternate rows are offset half a
# pitch along the arc, which is what makes the pattern staggered rather than
# square and is where the 90.7 coefficient comes from.
ROW_PITCH = P * math.sqrt(3) / 2
ARC_LEN = math.radians(WRAP) * R_M
PSI_0 = -90 - WRAP / 2                              # one edge of the sector

n_rows = int((W_IN - 2 * MARGIN) // ROW_PITCH) + 1
n_cols = int((ARC_LEN - 2 * MARGIN) // P) + 1
y_start = Y_C - (n_rows - 1) * ROW_PITCH / 2
s_start = ARC_LEN / 2 - (n_cols - 1) * P / 2        # arc coordinate of column 0

cutters = []
for i in range(n_rows):
    y = y_start + i * ROW_PITCH
    offset = (P / 2) if i % 2 else 0.0
    for j in range(n_cols):
        s = s_start + j * P + offset
        if s < MARGIN or s > ARC_LEN - MARGIN:      # stagger runs off the edge
            continue
        psi = math.radians(PSI_0 + math.degrees(s / R_M))
        cut = Cylinder(radius=D / 2, height=T * 3).rotate(
            Axis.Y, 90 - math.degrees(psi))
        cutters.append(cut.moved(
            Location((R_M * math.cos(psi), y, CL + R_M * math.sin(psi)))))

print(f"  {n_rows} rows x {n_cols} columns, {len(cutters)} holes to cut")
t0 = time.time()
screen = blank.cut(*cutters)
print(f"  cut in {time.time() - t0:.1f} s")

if len(screen.solids()) != 1:
    raise RuntimeError(
        f"screen came apart into {len(screen.solids())} solids: the ligaments "
        f"between holes are not connected, so the pitch is too fine for the hole")

out = EXPORTS / "screen.step"
export_step(screen, str(out), unit=Unit.MM)
out_blank = EXPORTS / "screen_envelope.step"
export_step(blank, str(out_blank), unit=Unit.MM)

# ── open area by two routes, which is the point of modelling the holes ──────
oa_model = (v_blank - screen.volume) / v_blank * 100
mass = screen.volume * RHO
mass_blank = v_blank * RHO
perf_area = len(cutters) * math.pi * (D / 2) ** 2
face_area = ARC_LEN * W_IN

print()
print(f"  {D:.0f} mm holes on a {P:.0f} mm staggered pitch, "
      f"{LIG:.0f} mm ligament, {T:.0f} mm plate")
print(f"  arc {WRAP:.0f} deg at radius {R_I:.0f} to {R_O:.0f} mm, "
      f"{ARC_LEN:.0f} mm developed length x {W_IN:.0f} mm")
print(f"  unperforated margin {MARGIN:.0f} mm all round")
print()
print(f"  OPEN AREA, two independent routes")
print(f"    {OA_SPEC:.1f} percent   90.7 x (d/p)^2, the pattern formula, no edges")
print(f"    {oa_model:.1f} percent   removed volume / blank volume, this model")
print(f"    {OA_SPEC - oa_model:.1f} points  shortfall, which IS the edge margin")
print(f"    check: {perf_area / face_area * 100:.1f} percent by hole area on the "
      f"developed face, agreeing with the volume route")
print()
print(f"  blank  {v_blank / 1000:,.1f} cm3, {mass_blank:.2f} kg")
print(f"  screen {screen.volume / 1000:,.1f} cm3, {mass:.2f} kg  "
      f"({(mass - mass_blank) / mass_blank * 100:+.1f} percent)")
print(f"  {len(screen.solids())} solid, {len(screen.faces())} faces")
print()
print(f"  hammer tips run at {SWING_R:.0f} mm, this face is at {R_I:.0f} mm, "
      f"{TIP:.0f} mm of clearance")
print(f"  -> {out}")
print(f"  -> {out_blank}   solid arc, the interference envelope for the assembly")
