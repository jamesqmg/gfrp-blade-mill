"""Auger shaft: the last undesigned shaft in the machine.

OPEN-QUESTIONS 48, open since the countershaft closed on 2026-09-09. Written
2026-09-10.

WHAT IT CARRIES. The helical gear's 528 mm wheel at one end, the spur
reduction pinion that drives the feed rolls, the auger flighting's own torque
reaction, and the 131.7 N axial thrust that `helical-gear.md` published and
`countershaft.md` located on its own side. It runs at 90 rev/min, the slowest
speed in the machine, and it is the most heavily torqued shaft in the
drivetrain.

TWO FINDINGS, and the second one is the one a shaft calculation normally
drops.

  1. THE SHAFT HAS TWO DISTINCT WORST CASES AND THEY LOAD DIFFERENT PARTS
     OF IT. The torque limiter caps what reaches this branch, but it does not
     say where the jam is. If the FEED ROLLS jam, the whole limiter torque
     leaves through the spur pinion and its tooth load is at maximum. If the
     AUGER jams, no tooth load appears at the pinion at all and the same
     torque runs the full length of the shaft as torsion. Neither case
     contains the other, so the shaft is sized on the ENVELOPE of both
     rather than on one of them.

  2. THE GEAR'S OWN WEIGHT GOVERNS THE BENDING, NOT THE TOOTH LOADS. A
     528 mm wheel on 75 mm face is a substantial mass, and at this shaft's
     radius the tooth loads are small because the torque is large only
     because the speed is low. A calculation that carries WT, WR and WA and
     forgets that the wheel weighs what it weighs understates the bending.

  And the thrust couple that `countershaft.md` learned to carry is FIVE
  TIMES larger here, because WA acts at the 264 mm gear pitch radius rather
  than the 54 mm pinion radius. OPEN-QUESTIONS 48 flagged this in advance
  and it is the single biggest bending term at the gear station.

METHOD, deliberately identical to `countershaft.py` so the two shafts are
comparable and so a reader checking one has checked the other:
  - two-plane reaction analysis, solved numerically rather than by hand
  - ASME code sizing by BOTH its expressions, Khurmi Art. 14.7
  - Km and Kt swept across Table 14.2's full band, not taken at one corner
  - rigidity checked separately, because ASME does not check it
  - the equilibrium self-check that caught the couple sign on the countershaft

SOURCES.
  Khurmi Art. 14.7      ASME code, tau 42 MPa and sigma_b 84 MPa WITH a
                        keyway allowance, which this shaft needs at both ends
  Khurmi Table 14.2     Km 2.0 to 3.0, Kt 1.5 to 3.0, rotating shaft with
                        gradually applied load
  Khurmi Art. 14.10     lateral rigidity, and the L/3000 span rule
  Khurmi Art. 14.5      preferred standard shaft sizes
  Lecture 12 slide 5    the helical gear's three force components
  Lecture 11 slide 19   the radial term
  helical-gear.md 4.4   WT 361.7, WA 131.7, WR 131.7 at running torque
  chain.md section 7    the torque limiter window and its setting
  countershaft.md       the limiter-is-the-design-torque argument, applied
                        here to the other side of the same mesh

  There is NO shafting lecture in this course, which is why Khurmi is the
  source here. The rule book's precedence rule 2.

  DECLARED OUTSIDE THE COURSE MATERIAL: nothing. Every coefficient is Khurmi
  or one of the two gear lectures.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/auger_shaft.py
"""
import json
import math
import pathlib

import numpy as np

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
from _min_load import min_load_N, verdict as min_load_verdict  # noqa: E402

from _gear_blank import gear_mass_kg
from _checks import fact, margin, write  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ═══ WHAT THE OTHER FILES PUBLISHED ONTO THIS SHAFT ═══════════════════════
N_RPM = spec("drives.helical_gear.output_rpm")            # 90
GEAR_PD = spec("helical_gear.gear_pitch_dia_mm")          # 528
PINION_PD_H = spec("helical_gear.pinion_pitch_dia_mm")    # 108
GEAR_FACE = spec("helical_gear.face_width_mm")            # 75
PHI = spec("helical_gear.transverse_pressure_angle_deg")  # 20
T_GEAR_RUN = spec("helical_gear.gear_torque_Nm") * 1000   # N.mm, 92.63
T_LIMIT_CS = spec("countershaft.design_torque_Nm") * 1000  # N.mm, 28.2
T_PINION_RUN = spec("helical_gear.pinion_torque_Nm") * 1000  # N.mm, 19.53

SPUR_PINION_T = spec("spur_gear.reduction_pinion_teeth")  # 18
SPUR_GEAR_T = spec("spur_gear.reduction_gear_teeth")      # 54
SPUR_M = spec("spur_gear.module_mm")                      # 6
SPUR_PHI = spec("spur_gear.pressure_angle_deg")           # 20
SPUR_FACE = spec("spur_gear.face_width_mm")               # 60
T_FEEDROLL = spec("spur_gear.feed_roll_torque_Nm") * 1000  # N.mm, 132.37

SPUR_PINION_PD = SPUR_PINION_T * SPUR_M                   # 108 mm
SPUR_RATIO = SPUR_GEAR_T / SPUR_PINION_T                  # 3.0

# ═══ KHURMI COEFFICIENTS ══════════════════════════════════════════════════
TAU_ALLOW, SIGMA_ALLOW = 42.0, 84.0        # MPa, Art 14.7, keyway allowed
KM_BAND, KT_BAND = (2.0, 3.0), (1.5, 3.0)  # Table 14.2
E_STEEL = 200_000.0                        # MPa
RHO_STEEL = 7.85e-6                        # kg/mm3
PREFERRED_MM = [25, 30, 35, 40, 45, 50, 55, 60, 70, 80]  # Art 14.5

# ═══ LAYOUT, a design choice, stated ══════════════════════════════════════
# The flighting continues past bearing B into the auger trough and is carried
# by its own tail bearing at the chamber end, so this is the DRIVE SECTION:
# the gear and the pinion between two bearings, with the auger's torque
# reaction passing out through B. That is Khurmi Example 14.9's arrangement,
# the same one the line shaft uses.
L = 300.0
X_A, X_GEAR, X_SPUR, X_B = 0.0, 95.0, 205.0, 300.0

bar = "=" * 74
print(bar)
print("  AUGER SHAFT.  OPEN-QUESTIONS 48.  The 528 mm helical wheel, the spur")
print("  reduction pinion, the auger flighting.  The last undesigned shaft.")
print(bar)
print()

# ═══ PASS 1.  Design torque, referred through the mesh ════════════════════
print("1. THE DESIGN TORQUE IS STILL THE LIMITER SETTING, REFERRED DOWN")
print("-" * 74)
W_T_MESH = T_LIMIT_CS / (PINION_PD_H / 2)      # N, mesh tangential at limit
ETA_GEAR = T_GEAR_RUN / (T_PINION_RUN * (GEAR_PD / PINION_PD_H))
T_DESIGN = W_T_MESH * (GEAR_PD / 2) * ETA_GEAR  # N.mm at this shaft
print(f"  limiter setting at the countershaft            "
      f"{T_LIMIT_CS/1000:>8.2f} N.m")
print(f"  helical ratio, 88/18                           "
      f"{GEAR_PD/PINION_PD_H:>8.4f}")
print(f"  mesh efficiency implied by the closed element  "
      f"{ETA_GEAR:>8.4f}")
print(f"  DESIGN TORQUE at this shaft                    "
      f"{T_DESIGN/1000:>8.2f} N.m   <- DESIGN CASE")
print(f"  running torque, helical-gear.md                "
      f"{T_GEAR_RUN/1000:>8.2f} N.m")
print()
print("  Same argument as countershaft.md and it has to be, because this is")
print("  the other side of the same mesh. The limiter is upstream of both")
print(f"  shafts, so neither can see more than {T_DESIGN/1000:.1f} N.m here, and")
print("  sizing on the running torque would undersize the shaft for exactly")
print("  the event the limiter exists to survive.")
print()

# ═══ PASS 2.  The two jam cases ═══════════════════════════════════════════
print("2. TWO JAM CASES, AND NEITHER CONTAINS THE OTHER")
print("-" * 74)
T_SPUR_RUN = T_FEEDROLL / SPUR_RATIO
T_AUGER_RUN = T_GEAR_RUN - T_SPUR_RUN
print(f"  running split of the {T_GEAR_RUN/1000:.2f} N.m arriving at the gear:")
print(f"    to the spur pinion, {T_FEEDROLL/1000:.2f}/{SPUR_RATIO:.0f}   "
      f"{T_SPUR_RUN/1000:>8.2f} N.m")
print(f"    to the auger flighting, remainder    {T_AUGER_RUN/1000:>8.2f} N.m")
print()
print("  The limiter caps the TOTAL. It does not say where the jam is, and")
print("  the two possibilities load different parts of this shaft:")
print()
print(f"  CASE J1, FEED ROLLS JAM.  All {T_DESIGN/1000:.1f} N.m leaves through the")
print("    spur pinion. Tooth load at the pinion is at its maximum. Torsion")
print(f"    runs only from the gear to the pinion, over {X_SPUR-X_GEAR:.0f} mm.")
print(f"  CASE J2, AUGER JAMS.  All {T_DESIGN/1000:.1f} N.m leaves through the")
print("    flighting. NO tooth load at the spur pinion at all, and the same")
print(f"    torque runs the full {L:.0f} mm to bearing B and out.")
print()
print("  Sized on the ENVELOPE of both. A shaft sized on one of them is")
print("  undersized for the other, and which one you happen to pick is not")
print("  an engineering argument.")
print()

# ═══ PASS 3.  Loads, including the one that governs ═══════════════════════
print("3. LOADS AT THE DESIGN TORQUE")
print("-" * 74)
w_t_g = W_T_MESH
w_r_g = w_t_g * math.tan(math.radians(PHI))
w_a_g = w_t_g * math.tan(math.radians(PHI))
m_axial = w_a_g * (GEAR_PD / 2)

m_gear_solid = math.pi / 4 * GEAR_PD ** 2 * GEAR_FACE * RHO_STEEL
# CORRECTED 2026-09-10. This was a solid disc x a GUESSED 0.55 web factor,
# giving 70.9 kg, and this file said in as many words that the guess was its
# largest single term. Cutting the real gear falsified it: a solid cut gear
# is 127.6 kg and a properly webbed one is 63.0 kg, so 70.9 was neither.
# It now comes from params.json gear_blank, the rim-web-hub rule that
# 05-CAD/scripts/_gears.py BUILDS to, and the two agree to 0.15 percent.
m_gear = gear_mass_kg(spec("helical_gear.transverse_module_mm"),
                      spec("helical_gear.gear_teeth"), GEAR_FACE, 45.0)
w_gear = m_gear * 9.81

w_t_s_j1 = T_DESIGN / (SPUR_PINION_PD / 2)
w_r_s_j1 = w_t_s_j1 * math.tan(math.radians(SPUR_PHI))
m_spur = gear_mass_kg(SPUR_M if (SPUR_M := spec("spur_gear.module_mm")) else 6.0,
                      SPUR_PINION_T, SPUR_FACE, 45.0)
w_spur = m_spur * 9.81

print(f"  HELICAL WHEEL, at the {GEAR_PD/2:.0f} mm pitch radius")
print(f"    tangential   WT = T/r                        {w_t_g:>8.1f} N")
print(f"    radial       WR = WT tan(20 deg)             {w_r_g:>8.1f} N")
print(f"    AXIAL        WA = WT tan(20 deg)             {w_a_g:>8.1f} N")
print(f"    thrust couple   M = WA x r_gear              "
      f"{m_axial/1000:>8.2f} N.m")
print(f"    solid-disc mass  pi/4 D^2 b rho              {m_gear_solid:>8.1f} kg")
print(f"    rim-web-hub blank plus teeth, gear_blank  {m_gear:>8.1f} kg")
print(f"    WEIGHT                                       {w_gear:>8.1f} N")
print()
print(f"  SPUR PINION, case J1 only, at the {SPUR_PINION_PD/2:.0f} mm pitch radius")
print(f"    tangential   WT = T/r                        {w_t_s_j1:>8.1f} N")
print(f"    radial       WR = WT tan(20 deg)             {w_r_s_j1:>8.1f} N")
print(f"    weight                                       {w_spur:>8.1f} N")
print()
print("  THE WHEEL'S WEIGHT IS THE LARGEST SINGLE VERTICAL LOAD ON THIS")
print(f"  SHAFT. {w_gear:.0f} N against a tangential tooth load of {w_t_g:.0f} N. This shaft")
print("  runs at 90 rev/min, so its torque is large and its tooth loads are")
print("  not, and the mass that torque needs a big wheel to deliver is what")
print("  actually bends it. Dropping the wheel weight, which a force-triangle")
print(f"  treatment does, understates the bending at the gear station.")
print()
print("  THE THRUST COUPLE IS FIVE TIMES THE COUNTERSHAFT'S. Same WA, but")
print(f"  applied at {GEAR_PD/2:.0f} mm instead of {PINION_PD_H/2:.0f} mm: "
      f"{m_axial/1000:.2f} N.m against 10.26 N.m.")
print("  OPEN-QUESTIONS 48 predicted this and it is the biggest bending")
print("  contribution at the gear.")
print()


# ═══ PASS 4.  Two-plane beam solve, both cases ════════════════════════════
def beam(loads, couples):
    """Simply supported at X_A and X_B. Returns reactions and M(x).

    The MINUS on the couples is the same sign trap countershaft.py
    documents: a concentrated couple enters the support-reaction equation
    with the opposite sign to the one it carries in M(x). The equilibrium
    check at the end of this file is what catches getting it wrong.
    """
    mb = sum(f * (x - X_A) for x, f in loads) - sum(c for _, c in couples)
    r_b = mb / L
    r_a = sum(f for _, f in loads) - r_b
    xs = np.linspace(X_A, X_B, 3001)
    m = r_a * (xs - X_A)
    for x, f in loads:
        m -= np.where(xs >= x, f * (xs - x), 0.0)
    for x, c in couples:
        m -= np.where(xs >= x, c, 0.0)
    return r_a, r_b, xs, m


def solve_case(name, spur_active, couple_sign=1):
    """Horizontal plane carries WR and the spur WR; vertical carries WT,
    the weights and the thrust couple."""
    h_loads = [(X_GEAR, w_r_g)]
    v_loads = [(X_GEAR, w_t_g + w_gear), (X_SPUR, w_spur)]
    if spur_active:
        h_loads.append((X_SPUR, w_r_s_j1))
        v_loads.append((X_SPUR, w_t_s_j1))
    # THE THRUST COUPLE BENDS IN THE RADIAL PLANE, WITH WR (corrected
    # 2026-09-26, study B1): WA acts at the pitch point, on the line of WR, so
    # r_p n x WA e_z bends the shaft in WR's plane. It was carried with WT.
    # Its SIGN is set by the helix hand, and it is SPECIFIED: the thrust on the
    # wheel points toward bearing A (away from the spur pinion), which in this
    # beam's convention is +m_axial. The other hand is solved for the record.
    ra_h, rb_h, xs, m_h = beam(h_loads, [(X_GEAR, couple_sign * m_axial)])
    ra_v, rb_v, _, m_v = beam(v_loads, [])
    m_res = np.hypot(m_h, m_v)
    return {
        "name": name, "xs": xs, "m": m_res,
        "r_a": math.hypot(ra_h, ra_v), "r_b": math.hypot(rb_h, rb_v),
        "m_max": float(np.max(m_res)), "x_max": float(xs[int(np.argmax(m_res))]),
        "ends": (abs(float(m_res[0])), abs(float(m_res[-1]))),
    }


j1 = solve_case("J1 feed rolls jam", True)
j2 = solve_case("J2 auger jams", False)
J1_WRONG_HAND = solve_case("J1, the other helix hand", True, couple_sign=-1)

print("4. REACTIONS AND THE RESULTANT BENDING MOMENT, BOTH CASES")
print("-" * 74)
print(f"  layout, mm:  bearing A {X_A:.0f} | helical wheel {X_GEAR:.0f} | "
      f"spur pinion {X_SPUR:.0f} | bearing B {X_B:.0f}")
print()
print(f"  {'case':22}{'R_A, N':>12}{'R_B, N':>12}{'M_max, N.m':>14}{'at x, mm':>12}")
for c in (j1, j2):
    print(f"  {c['name']:22}{c['r_a']:>12.1f}{c['r_b']:>12.1f}"
          f"{c['m_max']/1000:>14.2f}{c['x_max']:>12.0f}")
print()
GOV = j1 if j1["m_max"] >= j2["m_max"] else j2
M_MAX = GOV["m_max"]
R_A = max(j1["r_a"], j2["r_a"])
R_B = max(j1["r_b"], j2["r_b"])
print(f"  bending governed by {GOV['name']}, M = {M_MAX/1000:.2f} N.m")
print(f"  HELIX HAND SPECIFIED: thrust on the wheel toward bearing A. The other hand")
print(f"  puts the couple against the jam loads: M = {J1_WRONG_HAND['m_max']/1000:.2f} N.m, which at the")
print(f"  worst Km/Kt corner would need just over 45 mm. The hand is a drawing requirement.")
print(f"  torsion is {T_DESIGN/1000:.2f} N.m in both cases, over different lengths")
print()

# ═══ PASS 5.  ASME sizing, both expressions, band swept ═══════════════════
print("5. ASME CODE SIZING, BOTH EXPRESSIONS, ACROSS THE WHOLE Km/Kt BAND")
print("-" * 74)
print(f"  tau {TAU_ALLOW:.0f} MPa, sigma_b {SIGMA_ALLOW:.0f} MPa, "
      f"Khurmi Art. 14.7, keyway allowed")
print(f"  Km {KM_BAND[0]} to {KM_BAND[1]}, Kt {KT_BAND[0]} to {KT_BAND[1]}, "
      f"Khurmi Table 14.2")
print()
print(f"  {'Km':>5}{'Kt':>6}{'Te, N.m':>12}{'d torsion':>12}"
      f"{'Me, N.m':>12}{'d bending':>12}")
d_req = 0.0
for km in KM_BAND:
    for kt in KT_BAND:
        te = math.hypot(km * M_MAX, kt * T_DESIGN)
        me = 0.5 * (km * M_MAX + te)
        d_t = (16 * te / (math.pi * TAU_ALLOW)) ** (1 / 3)
        d_b = (32 * me / (math.pi * SIGMA_ALLOW)) ** (1 / 3)
        d_req = max(d_req, d_t, d_b)
        print(f"  {km:>5.1f}{kt:>6.1f}{te/1000:>12.1f}{d_t:>12.2f}"
              f"{me/1000:>12.1f}{d_b:>12.2f}")
D_SEL = next(d for d in PREFERRED_MM if d >= d_req)
print()
print(f"  governing diameter, worst corner of the band  {d_req:.2f} mm")
print(f"  SELECTED from the preferred series            {D_SEL} mm")
print()
print("  Both expressions are reported because the code contains both, NOT")
print("  as a verification of each other: they share M, T, Km and Kt, so")
print("  agreement between them proves arithmetic and nothing more.")
print()

# ═══ PASS 6.  Rigidity ════════════════════════════════════════════════════
print("6. RIGIDITY, WHICH THE ASME CODE DOES NOT COVER")
print("-" * 74)
inertia = math.pi * D_SEL ** 4 / 64
xs = GOV["xs"]
dx = float(xs[1] - xs[0])
slope = np.cumsum(GOV["m"] / (E_STEEL * inertia)) * dx
slope -= float(np.mean(slope))
defl = np.cumsum(slope) * dx
defl -= np.linspace(defl[0], defl[-1], len(defl))
d_max = float(np.max(np.abs(defl)))
s_a, s_b = abs(float(slope[0])), abs(float(slope[-1]))
lim_span = L / 3000.0
j_polar = math.pi * D_SEL ** 4 / 32
G_STEEL = 80_000.0
twist = T_DESIGN * L / (G_STEEL * j_polar)
twist_lim = math.radians(0.25) * L / 1000.0
print(f"  second moment of area  I = pi d^4/64 = {inertia:,.0f} mm4")
print(f"  maximum deflection                    {d_max:.4f} mm")
print(f"  Khurmi span rule, L/3000              {lim_span:.4f} mm       "
      f"{'PASS' if d_max < lim_span else 'FAIL'}, {lim_span/d_max:.1f}x")
print(f"  slope at bearing A                    {s_a:.6f} rad")
print(f"  slope at bearing B                    {s_b:.6f} rad")
print(f"  deep groove ball bearing limit 0.001  "
      f"{'PASS' if max(s_a, s_b) < 0.001 else 'FAIL'}, "
      f"{0.001/max(s_a, s_b):.0f}x")
print(f"  angle of twist over the span          {math.degrees(twist):.4f} deg")
print(f"  Khurmi 0.25 deg per metre             "
      f"{math.degrees(twist_lim):.4f} deg     "
      f"{'PASS' if twist < twist_lim else 'FAIL'}, {twist_lim/twist:.1f}x")
print()

# ═══ PASS 7.  Bearings, and the thrust that has to be located ═════════════
print("7. BEARINGS.  THIS IS THE SHAFT THAT LOCATES THE THRUST")
print("-" * 74)
C_BY_BORE = {25: 14_000.0, 30: 19_500.0, 35: 25_500.0, 40: 30_700.0,
             45: 33_200.0, 50: 35_100.0, 55: 43_600.0, 60: 47_500.0,
             70: 55_300.0, 80: 70_200.0}
c_dyn = C_BY_BORE[D_SEL]
p_eq = max(R_A, R_B)
life_mrev = (c_dyn / p_eq) ** 3
life_h = life_mrev * 1e6 / (60 * N_RPM)
lightest = min(R_A, R_B)
min_load = min_load_N("6209")      # NTN CAT. 2203/E 8.4, 0.023 C0r, OPEN-QUESTIONS 15 closed
print(f"  heaviest bearing load                  {p_eq:.1f} N")
print(f"  lighter bearing load                   {lightest:.1f} N")
print(f"  AXIAL THRUST to be located             {w_a_g:.1f} N")
print()
print("  helical-gear.md published WA as a load 'owed to the auger shaft")
print("  bearing' and countershaft.md located the equal and opposite half on")
print("  its own side. This file is where that debt is paid: ONE bearing on")
print("  this shaft is the locating bearing and takes the whole thrust, the")
print("  other floats. A deep groove ball bearing carries axial load, so no")
print("  separate thrust bearing is needed at this magnitude.")
print()
print(f"  a {D_SEL} mm bore deep groove ball bearing has C about "
      f"{c_dyn/1000:.1f} kN, so:")
print(f"    L10 = (C/P)^3 = {life_mrev:,.0f} million revolutions")
print(f"    at {N_RPM:.0f} rev/min that is {life_h:,.0f} hours")
print()
print("  As on the countershaft, that is not a design result. At 90 rev/min")
print("  this bearing turns so slowly that life cannot select it. It is")
print("  selected by the shaft bore and by the thrust.")
print(f"  necessary minimum load, NTN CAT. 2203/E 8.4: "
      f"{min_load_verdict('auger_shaft', '6209', lightest)[1]}")
print("  The drive section alone. With the flight core on it the shaft runs on three")
print("  bearings and bearing B's lightest case drops; auger_flight_core.py checks that.")
print()

# ═══ CHECKS, in the (label, value, allowable, ratio) convention ═══════════
print(bar)
print("  CHECKS.  Reported as value against allowable with the margin, per")
print("  OPEN-QUESTIONS 50, so figure slot 37 can plot them.")
print("-" * 74)
checks = []


def check(label, value, allowable, higher_is_better=True):
    # OPEN-QUESTIONS 50: the printed table below was already right; it just had
    # nowhere to put its numbers. margin() records them for figure 37 and prints
    # nothing, so this script's transcript is unchanged.
    ratio = (value / allowable) if higher_is_better else (allowable / value)
    checks.append((label, value, allowable, ratio, ratio >= 1.0))
    # A yes/no LOOKUP is encoded here as 1.0-or-0.0 against 1.0 so it can share
    # the printed table. It is a fact, not a margin, and figure 37 must not plot
    # it as one: a made-up 1.00x on a graded margin axis reads as a part running
    # exactly at its limit, which is the opposite of what it means.
    if allowable == 1.0 and value in (0.0, 1.0):
        fact(label, value == 1.0)
    else:
        margin(label, value, allowable, higher_is_better)


check("design torque exceeds the running torque", T_DESIGN, T_GEAR_RUN)
check("selected diameter clears the worst Km/Kt corner", D_SEL, d_req)
check("deflection inside the Khurmi L/3000 span rule", d_max, lim_span, False)
check("slope at the worst bearing under 0.001 rad",
      max(s_a, s_b), 0.001, False)
check("angle of twist inside 0.25 deg per metre", twist, twist_lim, False)
check("lighter bearing clears 0.023 C0r (NTN 8.4), drive section alone", lightest, min_load)
check("bearing life is not the governing criterion", life_h, 100_000.0)
check("helical wheel bore fits the shaft", GEAR_PD / 2, D_SEL)
check("spur pinion bore fits the shaft", SPUR_PINION_PD / 2, D_SEL)
check("gear face width clears the bearing span",
      L, GEAR_FACE + SPUR_FACE, True)
# These three are the file's own findings stated as checks, so that a
# reader can see they were TESTED rather than asserted in prose. Each
# compares two real quantities; none of them is true by construction.
check("wheel weight exceeds the tangential tooth load, so it governs",
      w_gear, w_t_g)
check("thrust couple exceeds the countershaft's 10.26 N.m, per OQ48",
      m_axial / 1000, 10.26)
check("the two jam cases differ by more than 5 percent, so the envelope "
      "did work",
      abs(j1["m_max"] - j2["m_max"]) / max(j1["m_max"], j2["m_max"]), 0.05)
check("J1 beam solve in equilibrium, M zero at supports",
      max(j1["ends"]), 1e-6, False)
check("J2 beam solve in equilibrium, M zero at supports",
      max(j2["ends"]), 1e-6, False)

w = 54
print(f"  {'check':{w}}{'value':>10}{'allow':>10}{'margin':>9}")
for label, value, allowable, ratio, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'} {label:{w-5}}"
          f"{value:>10.4g}{allowable:>10.4g}{ratio:>8.2f}x")
print()

print("  FOR params.json auger_shaft:")
for k, v in (("speed_rpm", f"{N_RPM:.0f}"),
             ("design_torque_Nm", f"{T_DESIGN/1000:.2f}"),
             ("running_torque_Nm", f"{T_GEAR_RUN/1000:.2f}"),
             ("bearing_span_mm", f"{L:.0f}"),
             ("gear_station_mm", f"{X_GEAR:.0f}"),
             ("spur_pinion_station_mm", f"{X_SPUR:.0f}"),
             ("spur_pinion_pd_mm", f"{SPUR_PINION_PD:.0f}"),
             ("gear_tangential_N", f"{w_t_g:.1f}"),
             ("gear_radial_N", f"{w_r_g:.1f}"),
             ("gear_axial_N", f"{w_a_g:.1f}"),
             ("gear_mass_kg", f"{m_gear:.1f}"),
             ("gear_weight_N", f"{w_gear:.1f}"),
             ("thrust_bending_couple_Nm", f"{m_axial/1000:.2f}"),
             ("spur_tangential_jam_N", f"{w_t_s_j1:.1f}"),
             ("spur_radial_jam_N", f"{w_r_s_j1:.1f}"),
             ("max_bending_moment_Nm", f"{M_MAX/1000:.2f}"),
             ("governing_case", GOV["name"]),
             ("reaction_A_N", f"{R_A:.1f}"),
             ("reaction_B_N", f"{R_B:.1f}"),
             ("diameter_required_mm", f"{d_req:.2f}"),
             ("diameter_mm", f"{D_SEL}"),
             ("max_deflection_mm", f"{d_max:.4f}"),
             ("angle_of_twist_deg", f"{math.degrees(twist):.4f}"),
             ("locating_bearing_thrust_N", f"{w_a_g:.1f}"),
             ("material", "mild steel, ASME code with keyway allowance")):
    print(f"    {k:<30} {v}")

write("auger_shaft", section="I", title="Auger shaft")
if not all(ok for *_, ok in checks):
    raise SystemExit("\n  a check FAILED, the auger shaft is not sized")
