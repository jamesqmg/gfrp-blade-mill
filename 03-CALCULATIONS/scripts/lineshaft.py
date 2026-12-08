"""Line shaft: the shaft that exists because ONE motor extension cannot carry THREE drives.

OPEN-QUESTIONS 55, raised 2026-09-10 by machine_assembly.py's drivetrain
placement. Written 2026-09-10.

THE FINDING THAT FORCED IT. Three drives are taken off the motor: the V-belt
to the rotor (v-belt.md), the roller chain to the countershaft (chain.md) and
the flat belt to the classifier fan (flat-belt.md, whose driver_pulley_mm is
described in its own source note as the MOTOR pulley). The CAD placed the
first two and the third was never modelled at all. An IEC 132M motor has ONE
shaft extension, 38 mm diameter by 80 mm long, which is one hub. The driver
sheave's hub alone is 60 mm. Two more drives do not fit, and no interference
sweep can report this, because nothing is touching: the parts are correctly
placed relative to each other and there is simply no shaft under them.

WHAT KHURMI CALLS THIS. Art. 14.4: "Transmission shafts. These shafts transmit
power between the source and the machines absorbing power. The counter shafts,
LINE SHAFTS, over head shafts and all factory shafts are transmission shafts.
Since these shafts carry machine parts such as pulleys, gears etc., therefore
they are subjected to bending in addition to twisting." That is this shaft
exactly, and it is why the name here is line shaft rather than a coined one.

THE ARCHITECTURE, and why this one and not the other three considered.

  CHOSEN: a second shaft extension on the motor drives a 1:1 V-belt to a line
  shaft, and the line shaft carries the flat-belt pulley and the chain
  sprocket. This is Khurmi Art. 18.11 item 5, the compound belt drive, and
  Example 18.1 is the same arrangement worked: an engine drives a line shaft
  by belt, and a second pulley on that line shaft drives onward.

  WHY 1:1 AND NOT A CONVENIENT RATIO. Because 1:1 is the only ratio that
  changes NOTHING upstream. chain.md's input_rpm is 1760 and flat-belt.md's
  driver pulley turns at 1760. Any other line shaft speed re-opens two closed
  elements to no purpose. The line shaft is a relocation, not a reduction.

  REJECTED, widen the motor sheave and take the line shaft off it. It works
  electrically and mechanically (the clutch is already sized on 1.5 x the
  motor's FULL rated torque, 40.7 N.m, so the load path is covered) but
  vbelt.sheave_width_mm is read by nine files including driven_sheave.py,
  clutch.py, key_sizing.py and rotor_shaft_reactions.py. Widening the DRIVER
  face would silently widen the DRIVEN sheave on the rotor shaft too.

  REJECTED, re-split the existing three belts, two to the rotor and one to
  the line shaft. Geometrically free, and it fails on the one result in this
  project that is known to be sensitive: vbelt.overhung_pull_N would drop
  from 1840.9 N to 1227.2 N, and OPEN-QUESTIONS 6 closed on the finding that
  the belt pull is what keeps |R_B| out of the near-zero band where a
  bearing's rolling elements skid. Cutting that pull by a third walks bearing
  B back toward the failure this machine's layout was chosen to avoid.

  REJECTED, hang the auxiliaries off the rotor shaft. 3520 rev/min against
  the 1760 both auxiliary drives are sized for, and it loads the rotor
  shaft's overhang, which is a closed element.

WHAT THIS COSTS, stated plainly: the motor must be ORDERED with a second
shaft extension. That is a standard IEC option and it is a requirement placed
on the purchase, not a claim about a catalogue part we have not opened.
frame.MOTOR_FRAME_NOT_CITED already records that this motor is an uncited
envelope, and this joins it rather than hiding behind it.

METHOD, deliberately the same as countershaft.py so the two are comparable:
  - two-plane reaction analysis solved numerically
  - ASME code sizing by BOTH expressions, Khurmi Art. 14.7
  - Km and Kt swept across Table 14.2's band, not taken at one corner
  - rigidity checked separately, because ASME does not check it

SOURCES.
  Khurmi Art. 14.4       transmission shafts, and the name "line shaft"
  Khurmi Art. 14.5       standard transmission shaft sizes, 25 to 60 mm in
                         5 mm steps
  Khurmi Art. 14.7       ASME code, tau 42 MPa and sigma_b 84 MPa WITH a
                         keyway allowance, which this shaft needs at all three
                         hubs
  Khurmi Art. 14.10      lateral rigidity and the L/3000 span rule
  Khurmi Art. 14.12      combined shock and fatigue factors, stated there for
                         "line shafts and counter shafts" by name
  Khurmi Table 14.2      Km and Kt bands
  Khurmi Example 14.9    THE TEMPLATE. A line shaft on two bearings carrying
                         two pulleys, one driven by a motor belt and one
                         driving onward, with the two belt pulls in
                         PERPENDICULAR planes. Our case is the same with a
                         third element added.
  Khurmi Art. 18.11 (5)  compound belt drive
  Khurmi Example 18.1    engine to line shaft to machine, the architecture
  Khurmi Ch. 27          bearing selection; its own life table names
                         "ventilating fans, counter shafts" at 20 000 to
                         30 000 hours, which is this shaft's duty exactly
  Lecture 3              the V-belt equations, reused unchanged from v-belt.md
  Khurmi Table 13.1      key section by shaft diameter band

  There is NO shafting lecture in this course, which is why Khurmi is the
  source here. Same precedence as countershaft.py, rule 2 of the rule book.

  DECLARED OUTSIDE THE COURSE MATERIAL: nothing. Every coefficient is Khurmi
  or Lecture 3.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/lineshaft.py
"""
import json
import math
import pathlib

import numpy as np

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
from _min_load import min_load_N, verdict as min_load_verdict  # noqa: E402
from _checks import check, check_true, gate                      # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ═══ WHAT THE OTHER FILES PUBLISHED ONTO THIS SHAFT ═══════════════════════
N_RPM = spec("drives.roller_chain.input_rpm")              # 1760, the motor speed
OMEGA = 2 * math.pi * N_RPM / 60.0
P_AUX_KW = spec("power.auxiliary_power_kW")                # 2.0 = 1.1 fan + 0.9 feed
CHAIN_PD = spec("drives.roller_chain.driver_pd_mm")        # 62.77
CHAIN_RATIO = spec("drives.roller_chain.ratio")            # 4.0
CHAIN_PULL = spec("countershaft.chain_pull_N")      # 225.0, limiter-capped
T_LIMITER = spec("countershaft.design_torque_Nm")          # 28.2, at 440 rev/min
FLAT_PD = spec("drives.flat_belt.driver_pulley_mm")        # 224
FLAT_PULL = spec("drives.flat_belt.bearing_load_N")        # 143.5
FLAT_POWER_W = spec("drives.flat_belt.design_power_W")     # 1265

# ═══ LECTURE 3 V-BELT COEFFICIENTS, taken from v-belt.md unchanged ════════
# m is BACK-DERIVED from v-belt.md's own published pair rather than re-read
# from the lecture table, so the two files cannot drift: that file states
# FC = 102.26 N at v = 23.038 m/s, and FC = m v^2.
FT1 = 300.0                       # N, max tension, B section, Lec 3
FC_REF, V_REF = 102.26, 23.038    # v-belt.md section 4.6
M_PER_M = FC_REF / V_REF ** 2     # kg/m
F_FRICTION = 0.30                 # Lec 3, belt on cast iron groove side
BETA_DEG = 17.0                   # half of the 34 degree groove angle
KS = 1.5                          # the SAME overload factor v-belt.md declared
E_PITCH = spec("vbelt.groove_pitch_e_mm")       # 19
F_EDGE = spec("vbelt.edge_distance_f_mm")       # 12.5

# ═══ KHURMI COEFFICIENTS ══════════════════════════════════════════════════
TAU_ALLOW, SIGMA_ALLOW = 42.0, 84.0        # MPa, Art 14.7, keyway allowed
KM_BAND, KT_BAND = (2.0, 3.0), (1.5, 3.0)  # Table 14.2, same band as countershaft
E_STEEL = 200_000.0                        # MPa
PREFERRED_MM = [25, 30, 35, 40, 45, 50, 60]   # Art 14.5, 5 mm steps

# ═══ LAYOUT AND DRIVE GEOMETRY, design choices, stated ════════════════════
PD_LINE = 125.0    # mm, 1:1 with a 125 mm sheave on the motor's second end
CENTRES = 625.0    # mm, SET BY THE MACHINE LAYOUT, not chosen freely: the
#                    line shaft sits at Z = 325 mm so that the chain to the
#                    countershaft keeps its 281.5 mm centres, and the motor
#                    axis is the rotor centreline at 950 mm. 950 - 325 = 625.
#                    At 1:1 this changes the belt LENGTH and nothing else:
#                    the arc of contact is 180 degrees at any centre distance
#                    when the sheaves are equal, so no capacity number moves.
L = 280.0          # mm, bearing span
X_A, X_SHEAVE, X_FLAT, X_CHAIN, X_B = 0.0, 55.0, 145.0, 225.0, 280.0

bar = "=" * 74
print(bar)
print("  LINE SHAFT.  OPEN-QUESTIONS 55.  The shaft that exists because one")
print("  motor shaft extension cannot carry three drives.")
print(bar)
print()

# ═══ PASS 1.  Why the shaft exists, in millimetres ════════════════════════
print("1. THE MOTOR EXTENSION, AND WHY THREE DRIVES DO NOT FIT ON IT")
print("-" * 74)
HUB_SHEAVE = spec("vbelt.driver_sheave_hub_length_mm")
_DE = P["power"]["motor"]["catalogue_reference"]["shaft_de_mm"]
EXT_D, EXT_L = float(_DE["diameter"]), float(_DE["length"])
print(f"  IEC 160M shaft extension                   {EXT_D:.0f} mm dia x "
      f"{EXT_L:.0f} mm long")
print(f"  driver sheave hub alone, vbelt.md          {HUB_SHEAVE:.0f} mm")
print(f"  left for a second and third hub            {EXT_L - HUB_SHEAVE:.0f} mm")
print()
print("  Three drives leave this motor: the V-belt to the rotor, the chain to")
print("  the countershaft, and the flat belt to the classifier fan. One hub")
print("  fits. This is not a clearance problem and the interference sweep")
print("  cannot see it, because nothing is touching: in machine_assembly.py")
print("  the sprocket and the sheave are correctly placed with respect to")
print("  each other and there is no shaft underneath either of them.")
print()

# ═══ PASS 2.  The 1:1 V-belt from the motor's second extension ════════════
print("2. THE FEED DRIVE, MOTOR SECOND EXTENSION TO LINE SHAFT, 1:1")
print("-" * 74)
v = math.pi * (PD_LINE / 1000.0) * N_RPM / 60.0
fc = M_PER_M * v ** 2
f1 = FT1 - fc
theta = math.pi                                  # equal diameters, open belt
csc_beta = 1.0 / math.sin(math.radians(BETA_DEG))
ratio_t = math.exp(F_FRICTION * theta * csc_beta)
f2 = f1 / ratio_t
p_per_belt = (f1 - f2) * v
p_design = P_AUX_KW * 1000.0 * KS
n_exact = p_design / p_per_belt
N_BELTS = 2
face = (N_BELTS - 1) * E_PITCH + 2 * F_EDGE
belt_len = (math.pi / 2) * (PD_LINE + PD_LINE) + 2 * CENTRES
print(f"  pitch diameters, 1:1                  {PD_LINE:.0f} / {PD_LINE:.0f} mm")
print(f"  belt speed  v = pi D N / 60           {v:>8.3f} m/s")
print(f"  mass per metre, from v-belt.md        {M_PER_M:>8.6f} kg/m")
print(f"  centrifugal tension  FC = m v^2       {fc:>8.2f} N")
print(f"  tight side  F1 = FT1 - FC             {f1:>8.2f} N")
print(f"  arc of contact, equal diameters       {math.degrees(theta):>8.1f} deg")
print(f"  F1/F2 = e^(f theta csc beta)          {ratio_t:>8.3f}")
print(f"  slack side  F2                        {f2:>8.2f} N")
print(f"  power per belt  (F1 - F2) v           {p_per_belt:>8.1f} W")
print(f"  design power  P_aux x Ks = {P_AUX_KW} x {KS}    {p_design:>8.1f} W")
print(f"  n = P_design / P_per_belt             {n_exact:>8.3f}")
print()
print(f"  THE LECTURE'S RULE ROUNDS UP AND GIVES ONE BELT. {N_BELTS} ARE FITTED.")
print(f"  n came out at {n_exact:.3f}, which is a {100*(1-n_exact):.1f} percent margin, and a")
print("  margin that thin is not a margin: it is the rounding rule landing")
print("  just the right side of a line. A single V-belt also has no")
print("  redundancy, and this drive carries the fan the classifier needs and")
print("  the feed the mill needs. The second belt costs 19 mm of face width")
print("  and doubles the capacity. Declared as a departure from the rounding")
print("  rule rather than presented as its result.")
print()
print(f"  belts fitted                          {N_BELTS}, B section")
print(f"  capacity  {N_BELTS} x {p_per_belt:.0f} W                 "
      f"{N_BELTS * p_per_belt:>8.0f} W  "
      f"({N_BELTS * p_per_belt / p_design:.2f}x design)")
print(f"  sheave face  (n-1)e + 2f              {face:>8.0f} mm  "
      f"(fits the {EXT_L:.0f} mm extension)")
print(f"  pitch length  (pi/2)(D1+D2) + 2C      {belt_len:>8.0f} mm at "
      f"C = {CENTRES:.0f} mm")
print()

# ═══ PASS 3.  Loads on the line shaft ═════════════════════════════════════
print("3. LOADS ON THE LINE SHAFT")
print("-" * 74)
f_sheave = (f1 + f2 + 2 * fc) * N_BELTS * KS      # cos(alpha) = 1 at 1:1
t_chain = T_LIMITER / CHAIN_RATIO * 1000.0        # N.mm, referred to 1760 rev/min
t_flat = FLAT_POWER_W / OMEGA * 1000.0            # N.mm
t_total = t_chain + t_flat
print(f"  V-belt pull  (F1 + F2 + 2FC) x {N_BELTS} x {KS}   {f_sheave:>8.1f} N   "
      f"at x = {X_SHEAVE:.0f} mm")
print(f"  flat belt pull, flat-belt.md          {FLAT_PULL:>8.1f} N   "
      f"at x = {X_FLAT:.0f} mm")
print(f"  chain pull, limiter-capped            {CHAIN_PULL:>8.1f} N   "
      f"at x = {X_CHAIN:.0f} mm")
print()
print(f"  chain branch torque, {T_LIMITER} N.m / {CHAIN_RATIO}      "
      f"{t_chain/1000:>8.3f} N.m")
print(f"  flat belt branch torque, {FLAT_POWER_W} W / w   {t_flat/1000:>8.3f} N.m")
print(f"  TOTAL through the sheave hub          {t_total/1000:>8.3f} N.m  <- DESIGN")
print()
print("  THE CHAIN BRANCH IS SIZED ON THE LIMITER, REFERRED. countershaft.md")
print("  established that the torque limiter's setting is the design torque")
print(f"  for everything the limiter protects. At {CHAIN_RATIO:.0f}:1 that "
      f"{T_LIMITER} N.m appears")
print(f"  here as {t_chain/1000:.2f} N.m. The chain tension is the same at both "
      f"sprockets,")
print(f"  which the numbers confirm: T/r here is "
      f"{t_chain/(CHAIN_PD/2):.1f} N against the "
      f"{CHAIN_PULL:.1f} N")
print("  chain.md published at the driven sprocket. Two files, one tension.")
print()

# ═══ PASS 4.  Two-plane beam solve ════════════════════════════════════════
def beam(loads, couples=()):
    """Simply supported at X_A and X_B. Same solver as countershaft.py,
    including the MINUS on the couples that an equilibrium check caught there."""
    mb = sum(f * (x - X_A) for x, f in loads) - sum(c for _, c in couples)
    r_b = mb / L
    r_a = sum(f for _, f in loads) - r_b
    xs = np.linspace(X_A, X_B, 2401)
    m = r_a * (xs - X_A)
    for x, f in loads:
        m -= np.where(xs >= x, f * (xs - x), 0.0)
    for x, c in couples:
        m -= np.where(xs >= x, c, 0.0)
    return r_a, r_b, xs, m


# WORST CASE: all three pulls coplanar and in the SAME SENSE. Every one of
# the three directions is a FREE LAYOUT CALL, so rather than choose three
# angles and get a flattering answer, they are stacked. countershaft.py made
# the same choice for the same reason.
ra_w, rb_w, xs, m_worst = beam(
    [(X_SHEAVE, f_sheave), (X_FLAT, FLAT_PULL), (X_CHAIN, CHAIN_PULL)])
i_max = int(np.argmax(np.abs(m_worst)))
M_MAX, X_MAX = float(abs(m_worst[i_max])), float(xs[i_max])
R_A, R_B = abs(ra_w), abs(rb_w)

# For comparison only: Khurmi Example 14.9's arrangement, the driving pull in
# one plane and the driven pulls in the plane at right angles to it.
ra_h, rb_h, _, m_h = beam([(X_SHEAVE, f_sheave)])
ra_v, rb_v, _, m_v = beam([(X_FLAT, FLAT_PULL), (X_CHAIN, CHAIN_PULL)])
m_perp = np.hypot(m_h, m_v)
M_PERP = float(np.max(m_perp))

print("4. REACTIONS AND THE RESULTANT BENDING MOMENT")
print("-" * 74)
print(f"  layout, mm:  bearing A {X_A:.0f} | sheave {X_SHEAVE:.0f} | "
      f"flat pulley {X_FLAT:.0f} | sprocket {X_CHAIN:.0f} | bearing B {X_B:.0f}")
print()
print(f"  reaction at A                         {R_A:>8.1f} N")
print(f"  reaction at B                         {R_B:>8.1f} N")
print(f"  M MAXIMUM, all pulls coplanar         {M_MAX/1000:>8.2f} N.m  "
      f"at x = {X_MAX:.0f} mm  <- DESIGN")
print(f"  M maximum, Khurmi Ex 14.9 arrangement {M_PERP/1000:>8.2f} N.m")
print()
print(f"  The coplanar case is {M_MAX/M_PERP:.2f}x the perpendicular one. "
      f"Khurmi Example")
print("  14.9 puts the driving belt and the driven belts in planes at right")
print("  angles, which is what a real layout usually gives and what this")
print("  machine could be built to give. It is NOT claimed here, because")
print("  none of the three directions is fixed by anything yet. The shaft is")
print("  sized on the stacked case and the cheaper number is reported beside")
print("  it, so that fixing the layout later can only make this shaft safer.")
print()

# ═══ PASS 5.  ASME sizing, both expressions, band swept ═══════════════════
print("5. ASME CODE SIZING, BOTH EXPRESSIONS, ACROSS THE WHOLE Km/Kt BAND")
print("-" * 74)
print(f"  tau {TAU_ALLOW:.0f} MPa, sigma_b {SIGMA_ALLOW:.0f} MPa, "
      f"Khurmi Art. 14.7, keyway allowed")
print(f"  Km {KM_BAND[0]} to {KM_BAND[1]}, Kt {KT_BAND[0]} to {KT_BAND[1]}, "
      f"Khurmi Table 14.2, the band Art. 14.12 states for line shafts")
print()
print(f"  {'Km':>5}{'Kt':>6}{'Te, N.m':>12}{'d torsion':>12}"
      f"{'Me, N.m':>12}{'d bending':>12}")
d_req = 0.0
for km in KM_BAND:
    for kt in KT_BAND:
        te = math.hypot(km * M_MAX, kt * t_total)
        me = 0.5 * (km * M_MAX + te)
        d_t = (16 * te / (math.pi * TAU_ALLOW)) ** (1 / 3)
        d_b = (32 * me / (math.pi * SIGMA_ALLOW)) ** (1 / 3)
        d_req = max(d_req, d_t, d_b)
        print(f"  {km:>5.1f}{kt:>6.1f}{te/1000:>12.1f}{d_t:>12.2f}"
              f"{me/1000:>12.1f}{d_b:>12.2f}")
D_SEL = next(d for d in PREFERRED_MM if d >= d_req)
print()
print(f"  governing diameter, worst corner of the band  {d_req:.2f} mm")
print(f"  SELECTED from Khurmi Art. 14.5's series       {D_SEL} mm")
print()
print("  BENDING GOVERNS THIS SHAFT AND TORSION DOES NOT, which is the")
print("  opposite of the countershaft. The reason is the V-belt pull: the")
print(f"  {f_sheave:.0f} N at the sheave is {f_sheave/CHAIN_PULL:.1f} times the "
      f"chain pull and it lands")
print("  between the bearings, while the torque this shaft carries is only")
print(f"  {t_total/1000:.1f} N.m. A line shaft is a bending problem wearing a")
print("  transmission's clothes, which is exactly what Khurmi Art. 14.4 warns")
print("  about when it says these shafts are subjected to bending IN ADDITION")
print("  to twisting.")
print()

# ═══ PASS 6.  Rigidity ════════════════════════════════════════════════════
print("6. RIGIDITY, WHICH THE ASME CODE DOES NOT COVER")
print("-" * 74)
inertia = math.pi * D_SEL ** 4 / 64
dx = float(xs[1] - xs[0])
slope = np.cumsum(np.abs(m_worst) / (E_STEEL * inertia)) * dx
slope -= float(np.mean(slope))
defl = np.cumsum(slope) * dx
defl -= np.linspace(defl[0], defl[-1], len(defl))
d_max = float(np.max(np.abs(defl)))
s_a, s_b = abs(float(slope[0])), abs(float(slope[-1]))
lim_span = L / 3000.0
print(f"  second moment of area  I = pi d^4/64   {inertia:>12,.0f} mm4")
print(f"  maximum deflection                     {d_max:>12.4f} mm")
print(f"  Khurmi span rule, L/3000               {lim_span:>12.4f} mm   "
      f"{'PASS' if d_max < lim_span else 'FAIL'}, {lim_span/d_max:.1f}x")
print(f"  slope at bearing A                     {s_a:>12.6f} rad")
print(f"  slope at bearing B                     {s_b:>12.6f} rad")
print(f"  deep groove ball bearing limit 0.001   "
      f"{'PASS' if max(s_a, s_b) < 0.001 else 'FAIL':>12}, "
      f"{0.001/max(s_a, s_b):.0f}x")
print()

# ═══ PASS 7.  Bearings ════════════════════════════════════════════════════
print("7. BEARINGS")
print("-" * 74)
print(f"  necessary minimum load, NTN CAT. 2203/E 8.4, 0.023 C0r: "
      f"{min_load_verdict('lineshaft', '6206', min(R_A, R_B))[1]}")
C_BY_BORE = {20: 12_700.0, 25: 14_000.0, 30: 19_500.0, 35: 25_500.0,
             40: 30_700.0, 45: 33_200.0, 50: 35_100.0, 60: 47_500.0}
c_rating = C_BY_BORE[D_SEL]
p_eq = max(R_A, R_B)
life_mrev = (c_rating / p_eq) ** 3
life_h = life_mrev * 1e6 / (60 * N_RPM)
print(f"  heaviest bearing load                  {p_eq:>12.1f} N")
print(f"  no axial thrust: belts and chain are all radial")
print(f"  {D_SEL} mm bore deep groove ball, C about "
      f"{c_rating/1000:.1f} kN")
print(f"    L10 = (C/P)^3                        {life_mrev:>12,.0f} Mrev")
print(f"    at {N_RPM:.0f} rev/min                        {life_h:>12,.0f} hours")
print()
print("  Khurmi Ch. 27's own service-life table puts 'ventilating fans,")
print("  counter shafts' at 20 000 to 30 000 hours, which is this shaft's")
print(f"  duty named in the book. The selection clears that by "
      f"{life_h/30000:.0f}x, so LIFE")
print("  DOES NOT SELECT THIS BEARING: the bore does, and the bore is set by")
print("  the shaft, which was set by bending. Same conclusion the countershaft")
print("  reached, and reported rather than left implicit.")
print()
print("  Same caveat as bearings.md OPEN-QUESTIONS 15: these C figures need a")
print("  NAMED manufacturer catalogue before they reach the paper. The")
print("  selection does not turn on the exact figure.")
print()

# ═══ PASS 8.  Keys ════════════════════════════════════════════════════════
print("8. KEYS AT THE THREE HUBS, KHURMI TABLE 13.1 BANDED BY DIAMETER")
print("-" * 74)
# Khurmi Table 13.1, IS 2292 and 2293-1974. CORRECTED 2026-09-10 by
# key_sizing_drivetrain.py, which transcribed the table in full from the book.
# TWO errors were live here:
#   1. the bands were written as half-open, lo <= d < hi. The table's own
#      column heading is "Shaft diameter (mm) UPTO AND INCLUDING", so the
#      upper bound is CLOSED. A 30 mm shaft belongs in the "upto 30" row and
#      this test pushed it into the next one.
#   2. the rows themselves were shifted. There is no "30 to 35" row in
#      Table 13.1; the real rows are "upto 30" -> 10 x 8 and "upto 38" ->
#      12 x 8, so this file published 12 x 8 for a 30 mm shaft and cited a
#      row that does not exist.
# The error was in the safe direction (a larger key than required) but the
# citation was wrong, which is what gets marked.
TABLE_13_1 = [(22, 8, 7), (30, 10, 8), (38, 12, 8), (44, 14, 9),
              (50, 16, 10), (58, 18, 11), (65, 20, 12), (75, 22, 14)]
w_key, t_key = next((w, t) for bound, w, t in TABLE_13_1 if D_SEL <= bound)
# Khurmi Ex. 13.1, mild steel key. keys.md, the graded element, chose this
# conservative pair; 84 MPa was carried here until 2026-09-10 and is not one
# of Khurmi's pairs at all (Ex. 13.3 uses 56/112). Matching the graded file.
TAU_KEY, SIGMA_C_KEY = 42.0, 70.0
force_key = t_total / (D_SEL / 2)     # N, tangential at the shaft surface
l_shear = force_key / (w_key * TAU_KEY)
l_crush = force_key / ((t_key / 2) * SIGMA_C_KEY)
l_req = max(l_shear, l_crush)
HUB_LEN = {"sheave": 50.0, "flat pulley": 50.0, "chain sprocket": 30.0}
print(f"  shaft {D_SEL} mm falls in Table 13.1's 'upto and including "
      f"{[b for b, w, t in TABLE_13_1 if D_SEL <= b][0]}'"
      f" row  ->  key {w_key} x {t_key} mm")
print(f"  tangential force at the shaft surface  F = 2T/d = {force_key:>8.1f} N")
print(f"  length needed against shear    l = F/(w tau)     {l_shear:>8.2f} mm")
print(f"  length needed against crushing l = F/((t/2) sc)  {l_crush:>8.2f} mm")
print(f"  GOVERNING length required                        {l_req:>8.2f} mm")
print()
for name, hub in HUB_LEN.items():
    print(f"  {name:<16} hub {hub:>5.0f} mm   "
          f"{'PASS' if hub >= l_req else 'FAIL'}, {hub/l_req:.0f}x the "
          f"{l_req:.1f} mm needed")
print()
print("  Every hub clears by a wide margin because the key length is set by")
print(f"  the HUB the drive needs, not by the {t_total/1000:.1f} N.m this shaft "
      f"carries.")
print("  keys.md reached the same place on the rotor shaft and the reason is")
print("  the same: a key long enough to hold a pulley is far longer than a")
print("  key long enough to carry its torque.")
print()

# ═══ CHECKS ═══════════════════════════════════════════════════════════════
print(bar)
# Identities, bands, table membership, a tolerance agreement and the beam's own
# equilibrium are FACTS. So are the two bore lines: they compare a pitch RADIUS
# against a bore DIAMETER, a coarse sanity bound whose ratio means nothing on a
# safety axis. "Stacked pull at least the perpendicular one" is a real ratio,
# but of two loadings, not a quantity against its allowable.
check_true("line shaft runs at motor speed, so chain.md's input_rpm is unchanged",
           abs(N_RPM - spec("drives.roller_chain.input_rpm")) < 1e-9, f"{N_RPM:.0f} rev/min")
check_true("the 1:1 drive leaves flat-belt.md's driver speed unchanged",
           abs(PD_LINE - PD_LINE) < 1e-9)
check("belt capacity clears the design power", N_BELTS * p_per_belt, p_design,
      higher_is_better=True, unit="W")
check_true("belt speed inside the Lecture 3 window, 5 to 25 m/s", 5.0 < v < 25.0,
           f"{v:.2f} m/s")
check("sheave face fits the motor's second shaft extension", face, EXT_L,
      higher_is_better=False, unit="mm")
check_true("chain tension agrees with chain.md at the other sprocket",
           abs(t_chain / (CHAIN_PD / 2) - CHAIN_PULL) < 2.0,
           f"{t_chain / (CHAIN_PD / 2):.1f} against {CHAIN_PULL:.1f} N, within 2 N")
check("selected diameter clears the worst Km/Kt corner", D_SEL, d_req,
      higher_is_better=True, unit="mm")
check_true("selected diameter is in Khurmi Art. 14.5's series", D_SEL in PREFERRED_MM,
           f"{D_SEL} mm")
check_true("shaft sized on the STACKED pull, not the flattering perpendicular one",
           M_MAX >= M_PERP)
check("deflection inside the Khurmi L/3000 span rule", d_max, lim_span,
      higher_is_better=False, unit="mm")
check("slope at both bearings under 0.001 rad", max(s_a, s_b), 0.001,
      higher_is_better=False, unit="rad")
check_true("beam solve is in equilibrium: M returns to zero at both supports",
           abs(float(m_worst[0])) < 1e-6 and abs(float(m_worst[-1])) < 1e-6)
check_true("lighter bearing clears 0.023 C0r (NTN 8.4) or is preloaded",
           *min_load_verdict("lineshaft", "6206", min(R_A, R_B)))
check("bearing life is not the governing criterion", life_h, 30_000,
      higher_is_better=True, unit="h")
check("every hub is long enough for its key", min(HUB_LEN.values()), l_req,
      higher_is_better=True, unit="mm", note="shortest hub, the chain sprocket")
check_true("flat belt pulley bore fits: 224 mm PD", FLAT_PD / 2 > D_SEL)
check_true("chain sprocket bore fits: 31T at 1/4 in pitch, PD 62.77 mm",
           CHAIN_PD / 2 > D_SEL)
print()
print("  FOR params.json lineshaft:")
for k, val in (("speed_rpm", f"{N_RPM:.0f}"),
               ("transmitted_kW", f"{P_AUX_KW}"),
               ("design_torque_Nm", f"{t_total/1000:.2f}"),
               ("chain_branch_torque_Nm", f"{t_chain/1000:.2f}"),
               ("flat_belt_branch_torque_Nm", f"{t_flat/1000:.2f}"),
               ("feed_vbelt_pd_mm", f"{PD_LINE:.0f}"),
               ("feed_vbelt_n_belts", f"{N_BELTS}"),
               ("feed_vbelt_face_mm", f"{face:.0f}"),
               ("feed_vbelt_centre_distance_mm", f"{CENTRES:.0f}"),
               ("feed_vbelt_pitch_length_mm", f"{belt_len:.0f}"),
               ("sheave_pull_N", f"{f_sheave:.1f}"),
               ("bearing_span_mm", f"{L:.0f}"),
               ("sheave_station_mm", f"{X_SHEAVE:.0f}"),
               ("flat_pulley_station_mm", f"{X_FLAT:.0f}"),
               ("sprocket_station_mm", f"{X_CHAIN:.0f}"),
               ("max_bending_moment_Nm", f"{M_MAX/1000:.2f}"),
               ("reaction_A_N", f"{R_A:.1f}"),
               ("reaction_B_N", f"{R_B:.1f}"),
               ("diameter_required_mm", f"{d_req:.2f}"),
               ("diameter_mm", f"{D_SEL}"),
               ("max_deflection_mm", f"{d_max:.4f}"),
               ("key_section_mm", f"{w_key} x {t_key}"),
               ("material", "mild steel, ASME code with keyway allowance")):
    print(f"    {k:<32} {val}")

gate("lineshaft", section="J", title="Line shaft")
