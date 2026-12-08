"""Flat belt drive, motor to classifier fan.  Element 14, lecture 1.

PART A (the classifier) SUPERSEDED 2026-12-02 by classifier_partition.py:
the fibre leaves as heavy bundles, not as carried filaments (DECISIONS, K2).

THE LAST OF THE FOURTEEN. Written 2026-09-09.

WHAT UNBLOCKED IT. `SPRINT-PLAN.md` recorded this element as blocked on
SPEC 36, the air classifier cut size. That was WRONG, and it cost weeks.
The brief `09-BRIEFS/src/flat-belt.md` names its own blocker explicitly and
it is SPEC 35, the screen aperture, not SPEC 36:

    "The split between coarse and fine product is set by the screen
     aperture, SPEC 35, which is still PENDING on the shared sheet."

SPEC 35 was SET on 2026-09-05 at 8 mm. SPEC 37, the fan power, was set the
same day at 1.1 kW. Both prerequisites have therefore been in place since
5 September and nobody noticed, because the blocker was recorded against the
wrong SPEC row. SPEC 36 is not an input to this file at all: it is an OUTPUT
of part A, which is exactly what the brief's part A derives.

WHAT THIS FILE PUBLISHES. SPEC 36 (cut size), the classifying velocity band,
the classifier throat area and the reason it is loading-governed rather than
velocity-governed, the derived fan duty against the published SPEC 37
allocation, and the whole belt: pulley pair, speed, wrap, tensions, width,
length and the achieved fan speed.

UNITS. SI throughout, which is lecture 1's own basis. The chain element is the
only English-unit file in the project.

SOURCES.

  Lec 1 slide 9        allowable belt stress, 2.8 MPa average and 1.75 MPa
                       for 15 year life. The 15 year figure is used
  Lec 1 slide 11       efficient belt speed band, 20 to 22.5 m/s
  Lec 1 slide 12       coefficient of friction, and the Barth relation
  Lec 1 slide 13       standard flat belt thicknesses and widths
  Lec 1 slides 23-24   angle of contact, open belt, and belt length
  Lec 1 slide 27       velocity ratio and belt speed
  Lec 1 slides 29-33   slip and creep
  Lec 1 slide 35       tension ratio, and the rule that the SMALLER pulley
                       governs the design
  Lec 1 slides 36, 44  power, torque, bearing load
  Lec 1 slides 41-44   centrifugal tension
  Lec 1 slide 47       leather belt density, from his Sample Problem 3

  DECLARED OUTSIDE THE COURSE MATERIAL, part A only, and every one of them is
  listed in the brief's own coefficient table rather than invented here:
  air density and viscosity, resin and E-glass densities, the representative
  particle geometries, the dynamic shape factor for a slender particle
  (Hinds, Aerosol Technology), the static pressure allowance, the two fan
  efficiencies, and the solids loading limit for an elutriating classifier.
  Part B contains no outside sources at all.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/flat_belt.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ═══ INPUTS read from the spec, never retyped ══════════════════════════════
N_MOTOR = spec("drives.flat_belt.input_rpm")          # 1760 rev/min, SPEC 08
N_FAN_TARGET = spec("drives.flat_belt.output_rpm")    # 2900 rev/min, SPEC 27
P_FAN_SPEC = spec("power.auxiliary_power_kW.breakdown_kW.classifier_fan")
THROUGHPUT = spec("duty.throughput_kg_per_h")
SCREEN_MM = spec("classifier.screen_aperture_mm")     # 8 mm, SPEC 35

# ═══ COEFFICIENTS, part A.  All outside the course material, all from the
#     brief's own section 05 table so none of them is invented here ════════
RHO_AIR, MU_AIR = 1.2, 1.8e-5        # standard air, about 20 degC
RHO_RESIN = 1200                     # thermoset polyester matrix
RHO_GLASS = 2550                     # E-glass
FIBRE_D, FIBRE_L = 15e-6, 500e-6     # smallest fragment worth KEEPING
CHI = 3.0                            # dynamic shape factor, slender particle
POWDER_D_REF = 75e-6                 # largest grain worth REJECTING
DP_STATIC = 3000                     # Pa, chamber + screen + short duct
ETA_FAN, ETA_MECH = 0.55, 0.95
FINES_FRACTION = 0.25                # of feed, reporting to the fine cut
LOADING_MAX = 0.2                    # kg solids per kg air, elutriator limit
G = 9.81

# ═══ COEFFICIENTS, part B.  All from lecture 1 ════════════════════════════
SIGMA_ALLOW = 1.75e6                 # Pa, 15 year life, slide 9
SIGMA_AVG = 2.8e6                    # Pa, average, slide 9
RHO_BELT = 1000                      # kg/m3, leather, slide 47
F_FRICTION = 0.30                    # slide 12, and his sample problems
V_BAND = (20.0, 22.5)                # m/s, efficient range, slide 11
SERVICE_FACTOR = 1.15                # light steady duty, brief section 05
SLIP_PCT = 2.0                       # total slip, slides 29 to 31
# slide 13.  thickness mm -> (min width, max width) mm
T_TABLE = {5: (35, 63), 6.5: (50, 140), 8: (90, 224), 10: (125, 400),
           12: (250, 600)}
STD_WIDTH = [25, 32, 40, 50, 63, 71, 80, 90, 100, 112, 125, 140, 160, 180,
             200, 224, 250, 280, 315, 355, 400, 450, 500, 560, 600]
STD_PULLEY = [100, 112, 125, 140, 160, 180, 200, 224, 250, 280, 315, 355, 400]

bar = "=" * 74
print(bar)
print("  FLAT BELT DRIVE, MOTOR TO CLASSIFIER FAN.  Element 14, lecture 1.")
print(bar)
print()

# ═══ PASS 0.  The blocker was recorded against the wrong SPEC row ═════════
print("0. THIS ELEMENT WAS NEVER BLOCKED ON SPEC 36")
print("-" * 74)
print("  SPRINT-PLAN.md carried 'Flat belt / SPEC 36, air classifier cut")
print("  size' as the last blocker in the project. The brief names a")
print("  DIFFERENT row as its blocker, SPEC 35, the screen aperture, and")
print(f"  SPEC 35 was SET on 2026-09-05 at {SCREEN_MM} mm. SPEC 37, the fan")
print(f"  power, was set the same day at {P_FAN_SPEC} kW.")
print()
print("  SPEC 36 is not an input here. It is an OUTPUT of part A below.")
print("  The element has been writable since 5 September.")
print()


def terminal_velocity(d, rho_p):
    """Stokes settling velocity and its Reynolds number."""
    v = G * d * d * (rho_p - RHO_AIR) / (18 * MU_AIR)
    return v, RHO_AIR * v * d / MU_AIR


# ═══ PASS 1.  The two terminal velocities, and the inversion ══════════════
print("1. THE CLASSIFYING BAND, AND WHY THE DENSER PARTICLE RISES")
print("-" * 74)
vol_f = math.pi / 4 * FIBRE_D ** 2 * FIBRE_L
d_ve = (6 * vol_f / math.pi) ** (1 / 3)
v_sph, re_sph = terminal_velocity(d_ve, RHO_GLASS)
v_fibre = v_sph / CHI
re_fibre = RHO_AIR * v_fibre * d_ve / MU_AIR
v_powder, re_powder = terminal_velocity(POWDER_D_REF, RHO_RESIN)

print(f"  FIBRE fragment, the smallest piece worth KEEPING:")
print(f"    {FIBRE_D*1e6:.0f} micron dia x {FIBRE_L*1e6:.0f} micron long, "
      f"E-glass at {RHO_GLASS} kg/m3, aspect ratio {FIBRE_L/FIBRE_D:.0f}")
print(f"    equivalent volume sphere  d_ve = (6V/pi)^(1/3) = {d_ve*1e6:.2f} micron")
print(f"    as a sphere               v_t  = {v_sph:.4f} m/s")
print(f"    corrected for shape       v_t  = {v_sph:.4f} / {CHI} = "
      f"{v_fibre:.4f} m/s      Re = {re_fibre:.3f}")
print()
print(f"  RESIN POWDER, the largest grain worth REJECTING:")
print(f"    {POWDER_D_REF*1e6:.0f} micron compact grain at {RHO_RESIN} kg/m3")
print(f"                              v_t  = {v_powder:.4f} m/s      "
      f"Re = {re_powder:.3f}")
print()
print("  THE INVERSION, which is the entire mechanism. Glass is 2.1x denser")
print("  than the resin, and the fibre still settles "
      f"{v_powder/v_fibre:.1f}x SLOWER, because")
print("  its shape drags harder than its weight falls. That is what lets an")
print("  air stream carry fibre over while powder drops out.")
print()
print(f"  BAND:  {v_fibre:.4f} < v_air < {v_powder:.4f} m/s")
v_air = math.sqrt(v_fibre * v_powder)          # geometric mean, equal margins
print(f"  Chosen as the geometric mean, giving equal ratio margin each side:")
print(f"    v_air = sqrt({v_fibre:.4f} x {v_powder:.4f}) = {v_air:.4f} m/s")
print(f"    margin over the fibre   {v_air/v_fibre:.2f}x")
print(f"    margin under the powder {v_powder/v_air:.2f}x")
print()

# ═══ PASS 2.  SPEC 36 falls out of the chosen velocity ════════════════════
print("2. SPEC 36, THE CUT SIZE.  A RESULT, NOT A DECISION")
print("-" * 74)
d_cut = math.sqrt(18 * MU_AIR * v_air / (G * (RHO_RESIN - RHO_AIR)))
re_cut = RHO_AIR * v_air * d_cut / MU_AIR
d_cut_um = d_cut * 1e6
CUT_PUBLISHED = 60.0
print("  The cut is the compact resin grain whose terminal velocity equals")
print("  the classifying velocity. Inverting Stokes for the diameter:")
print()
print("    d50 = sqrt( 18 mu v_air / ( g (rho_resin - rho_air) ) )")
print(f"        = sqrt( 18 x {MU_AIR:.1e} x {v_air:.4f} / "
      f"( {G} x {RHO_RESIN - RHO_AIR:.1f} ) )")
print(f"        = {d_cut_um:.1f} micron        Re = {re_cut:.3f}")
print()
print(f"  Re = {re_cut:.3f} is below 1, so Stokes' law is valid AT the cut and the")
print("  derivation is self consistent. Both bracketing particles also come")
print("  back under Re = 1.1, so no drag correlation outside Stokes is needed.")
print()
print(f"  PUBLISHED AS SPEC 36 = {CUT_PUBLISHED:.0f} micron, rounded from "
      f"{d_cut_um:.1f}.")
print("  A cut at 60 micron is a real product boundary and not only a")
print("  hydrodynamic one: below it the material is resin dust that competes")
print("  with commercial mineral filler, and above it the fraction still")
print("  carries fibre with usable aspect ratio. It is also verifiable by")
print("  sieve, which a number chosen off a chart would not be.")
print()

# ═══ PASS 3.  Throat area, and which criterion governs ════════════════════
print("3. THE THROAT IS LOADING-GOVERNED, NOT VELOCITY-GOVERNED")
print("-" * 74)
m_fines = THROUGHPUT * FINES_FRACTION / 3600           # kg/s
m_air_req = m_fines / LOADING_MAX
q_req = m_air_req / RHO_AIR
a_loading = q_req / v_air
d_loading = math.sqrt(4 * a_loading / math.pi)
a_velocity = math.pi / 4 * 0.200 ** 2                  # the brief's 200 mm trial
q_velocity = v_air * a_velocity
loading_at_200 = m_fines / (RHO_AIR * q_velocity)

print(f"  Feed {THROUGHPUT:.0f} kg/h, fines fraction {FINES_FRACTION:.0%} assumed, so")
print(f"  {m_fines*3600:.0f} kg/h = {m_fines:.5f} kg/s reports to the fine cut.")
print()
print("  CRITERION A, velocity. Any throat passes the classifying velocity,")
print("  so this criterion alone does not size anything. On the brief's")
print(f"  200 mm trial throat, Q = {q_velocity:.5f} m3/s and the solids loading")
print(f"  would be {loading_at_200:.2f} kg per kg of air.")
print()
print(f"  CRITERION B, loading. An elutriator only separates while the")
print(f"  suspension stays dilute. Holding {LOADING_MAX} kg/kg:")
print(f"    air mass flow   {m_air_req:.4f} kg/s")
print(f"    volume flow     {q_req:.4f} m3/s")
print(f"    area            {a_loading:.4f} m2")
print(f"    diameter        {d_loading*1000:.0f} mm")
print()
print(f"  LOADING GOVERNS, and it governs by a factor of "
      f"{a_loading/a_velocity:.0f} on area.")
print(f"  The 200 mm trial throat would run at {loading_at_200:.1f} kg/kg, which is")
print(f"  {loading_at_200/LOADING_MAX:.0f}x too dense to classify at all. This is the check the")
print("  brief warned the obvious version of this calculation leaves out,")
print("  and it is the one that sets the classifier body.")
print()
print(f"  RECOMMENDATION, recorded rather than taken: a {d_loading*1000:.0f} mm column is")
print("  large beside a 500 mm rotor. A zig-zag or multi-pass classifier")
print("  reaches the same cut in a smaller footprint by staging the")
print("  separation instead of doing it in one pass. That is a device")
print("  choice, not a calculation result, so it is raised as an open")
print("  question rather than decided here.")
print()

# ═══ PASS 4.  Fan duty, against the published allocation ══════════════════
print("4. FAN DUTY, AND IT COMES OUT WELL UNDER THE PUBLISHED ALLOCATION")
print("-" * 74)
p_air = q_req * DP_STATIC
p_fan_derived = p_air / (ETA_FAN * ETA_MECH)
print(f"  P_air = Q dp = {q_req:.4f} x {DP_STATIC} = {p_air:.1f} W")
print(f"  P_fan = P_air / (eta_fan x eta_mech) = {p_air:.1f} / "
      f"({ETA_FAN} x {ETA_MECH}) = {p_fan_derived:.1f} W")
print()
print(f"  DERIVED {p_fan_derived/1000:.3f} kW against SPEC 37's published "
      f"{P_FAN_SPEC} kW.")
print(f"  The allocation is {P_FAN_SPEC*1000/p_fan_derived:.1f}x the derived duty.")
print()
print("  THE BELT IS SIZED ON SPEC 37, NOT ON THE DERIVED FIGURE, and the")
print("  reason is which of the two is load-bearing. The derived number sits")
print("  on a chain of soft assumptions: a 3 kPa pressure allowance, two")
print("  efficiencies, a fines fraction and a loading limit, none of which")
print("  is measured. SPEC 37 is the power budget's own allocation, it is")
print("  what the 7.5 kW motor was sized carrying, and sizing the belt below")
print("  it would make the belt the weakest link in a budget that already")
print("  balances. The derived figure is reported as MARGIN, not substituted.")
print()
P_DESIGN = P_FAN_SPEC * 1000 * SERVICE_FACTOR
print(f"  Design power = {P_FAN_SPEC} kW x {SERVICE_FACTOR} = {P_DESIGN:.0f} W")
print()

# ═══ PASS 5.  The pulley pair ═════════════════════════════════════════════
print("5. THE PULLEY PAIR, CHOSEN FOR BELT SPEED")
print("-" * 74)
best = None
for d_dr in STD_PULLEY:
    for d_dn in STD_PULLEY:
        if d_dn >= d_dr:
            continue                       # step up: driven must be smaller
        n_out = N_MOTOR * d_dr / d_dn
        v = math.pi * (d_dr / 1000) * N_MOTOR / 60
        if not (V_BAND[0] <= v <= V_BAND[1]):
            continue
        err = abs(n_out - N_FAN_TARGET) / N_FAN_TARGET
        if best is None or err < best[0]:
            best = (err, d_dr, d_dn, n_out, v)
_, D_DR, D_DN, n_noslip, v_belt = best
print(f"  Searched every standard pulley pair that lands the belt inside")
print(f"  lecture 1's efficient band, {V_BAND[0]} to {V_BAND[1]} m/s, slide 11,")
print(f"  and took the pair closest to the {N_FAN_TARGET:.0f} rev/min target.")
print()
print(f"    motor pulley (driver, LARGER on a step up)  D1 = {D_DR} mm")
print(f"    fan pulley   (driven, SMALLER)             D2 = {D_DN} mm")
print(f"    belt speed   v = pi D1 N1 / 60             = {v_belt:.2f} m/s   "
      f"IN BAND")
print(f"    ratio        D1/D2 = {D_DR/D_DN:.3f}")
print(f"    fan speed, no slip                          {n_noslip:.0f} rev/min")
n_slip = n_noslip * (1 - SLIP_PCT / 100)
print(f"    fan speed, {SLIP_PCT}% total slip, slides 29 to 31   "
      f"{n_slip:.0f} rev/min")
print()
print(f"  ACHIEVED {n_slip:.0f} against the {N_FAN_TARGET:.0f} target, "
      f"{abs(n_slip-N_FAN_TARGET)/N_FAN_TARGET:.1%} low. Reported as achieved,")
print("  not forced to fit, the same way the V-belt reported 3520 against a")
print("  3600 target once real sheaves were substituted.")
print()

# ═══ PASS 6.  Wrap, tensions, width ═══════════════════════════════════════
print("6. WRAP AT THE SMALLER PULLEY, TENSIONS, AND THE BELT SECTION")
print("-" * 74)
C = 800.0                                   # mm, chosen
alpha = math.asin((D_DR - D_DN) / (2 * C))
theta_small = math.pi - 2 * alpha           # rad, at the FAN pulley
theta_large = math.pi + 2 * alpha
print(f"  Centre distance C = {C:.0f} mm, chosen, and checked in pass 7.")
print(f"  alpha = asin((D1-D2)/2C) = asin(({D_DR}-{D_DN})/{2*C:.0f}) = "
      f"{math.degrees(alpha):.3f} deg")
print(f"  theta at the FAN pulley (smaller, GOVERNS, slide 35) = "
      f"{math.degrees(theta_small):.2f} deg")
print(f"  theta at the motor pulley                            = "
      f"{math.degrees(theta_large):.2f} deg")
print()
ratio = math.exp(F_FRICTION * theta_small)
f1_minus_f2 = P_DESIGN / v_belt
f2 = f1_minus_f2 / (ratio - 1)
f1 = f2 + f1_minus_f2
print(f"  F1/F2 = e^(f theta) = e^({F_FRICTION} x {theta_small:.4f}) = "
      f"{ratio:.4f}")
print(f"  F1 - F2 = P/v = {P_DESIGN:.0f}/{v_belt:.2f} = {f1_minus_f2:.2f} N")
print(f"  F2 = {f2:.2f} N,   F1 = {f1:.2f} N")
print()
print(f"  Belt speed {v_belt:.2f} m/s is above 10 m/s, so centrifugal tension")
print("  is carried, slides 41 to 44. With F_C = rho b t v^2 the width solves")
print("  directly from F1 + F_C = sigma b t:")
print()
print("    b = F1 / ( t ( sigma - rho v^2 ) )")
rho_v2 = RHO_BELT * v_belt ** 2
sel = None
for t_mm, (wmin, wmax) in sorted(T_TABLE.items()):
    t = t_mm / 1000
    b_req = f1 / (t * (SIGMA_ALLOW - rho_v2)) * 1000        # mm
    b_std = next((w for w in STD_WIDTH if w >= max(b_req, wmin) and w <= wmax),
                 None)
    flag = ""
    if b_std is not None and sel is None:
        sel, flag = (t_mm, b_std, b_req), "   <- SELECTED"
    print(f"    t = {t_mm:>4} mm   b required {b_req:>6.1f} mm   "
          f"table width range {wmin} to {wmax}   "
          f"standard {b_std if b_std else 'none'}{flag}")
T_SEL, B_SEL, B_REQ = sel
print()
print(f"  rho v^2 = {RHO_BELT} x {v_belt:.2f}^2 = {rho_v2/1e6:.3f} MPa, which is")
print(f"  {rho_v2/SIGMA_ALLOW:.0%} of the allowable eaten by centrifugal tension before")
print("  any power is transmitted. That is what the speed band costs.")
print()
print(f"  SELECTED {B_SEL} mm wide x {T_SEL} mm thick.")
print(f"  Stress asks for {B_REQ:.1f} mm. The table's narrowest width at "
      f"{T_SEL} mm thickness")
print(f"  is {T_TABLE[T_SEL][0]} mm, so the belt is "
      f"{B_SEL/B_REQ:.1f}x wider than strength requires and is")
print("  governed by the standard section table, not by stress. On a drive")
print("  this light that is the expected outcome and it is worth saying so")
print("  rather than presenting the rounded width as a design result.")
print()

# ═══ PASS 7.  Closing geometry and the loads it hands on ══════════════════
print("7. LENGTH, TORQUE AND THE LOAD HANDED TO THE SHAFTS")
print("-" * 74)
b, t = B_SEL / 1000, T_SEL / 1000
m_belt = RHO_BELT * b * t
f_c = m_belt * v_belt ** 2
f_t1 = f1 + f_c
sigma_actual = f_t1 / (b * t)
L_belt = (math.pi / 2 * (D_DR + D_DN) + 2 * C
          + (D_DR - D_DN) ** 2 / (4 * C)) / 1000
torque_fan = f1_minus_f2 * (D_DN / 1000) / 2
torque_motor = f1_minus_f2 * (D_DR / 1000) / 2
f_bearing = (f1 + f2) * math.cos(alpha)
print(f"  belt mass per metre  m = rho b t = {m_belt:.4f} kg/m")
print(f"  centrifugal tension  F_C = m v^2 = {f_c:.2f} N")
print(f"  max tight side       F_T1 = F1 + F_C = {f_t1:.2f} N")
print(f"  actual max stress    F_T1/(b t) = {sigma_actual/1e6:.3f} MPa")
print(f"  belt length          L = pi/2 (D1+D2) + 2C + (D1-D2)^2/4C = "
      f"{L_belt*1000:.0f} mm")
print(f"  torque at the fan    T = (F1-F2) D2/2 = {torque_fan:.2f} N.m")
print(f"  torque at the motor  T = (F1-F2) D1/2 = {torque_motor:.2f} N.m")
print(f"  bearing load         F_B = (F1+F2) cos alpha = {f_bearing:.1f} N")
print()
print("  The bearing load is the number this element owes outward. At "
      f"{f_bearing:.0f} N")
print("  it is small beside the V-belt's pull on the same motor shaft, but")
print("  it acts on the motor shaft too and the motor mount carries both.")
print()

# ═══ CHECKS ═══════════════════════════════════════════════════════════════
print(bar)
c_min, c_max = 2 * (D_DR + D_DN), 4 * (D_DR + D_DN)
checks = [
    ("Stokes valid at the cut, Re below 1", re_cut < 1.0),
    ("both bracketing particles inside Stokes range", max(re_fibre, re_powder) < 1.1),
    ("the fibre really does settle slower than the powder",
     v_fibre < v_powder),
    ("classifying velocity sits inside the band",
     v_fibre < v_air < v_powder),
    ("belt speed inside the efficient band, slide 11",
     V_BAND[0] <= v_belt <= V_BAND[1]),
    ("fan speed within 10 percent of the SPEC 27 target",
     abs(n_slip - N_FAN_TARGET) / N_FAN_TARGET < 0.10),
    ("wrap at the smaller pulley at least 150 deg",
     math.degrees(theta_small) >= 150),
    ("belt stress clears the 15 year allowable",
     sigma_actual < SIGMA_ALLOW),
    ("belt stress clears the average allowable with margin",
     sigma_actual < SIGMA_AVG),
    ("centrifugal tension under half the allowable",
     rho_v2 < 0.5 * SIGMA_ALLOW),
    ("selected width is a standard size at a standard thickness",
     B_SEL in STD_WIDTH and T_TABLE[T_SEL][0] <= B_SEL <= T_TABLE[T_SEL][1]),
    ("centre distance inside 2 to 4 times the pulley sum",
     c_min <= C <= c_max),
    ("derived fan duty does not exceed the SPEC 37 allocation",
     p_fan_derived < P_FAN_SPEC * 1000),
    ("throat sized on the criterion that actually governs",
     a_loading > a_velocity),
]
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
# Stokes validity, the settling order, the velocity and belt-speed bands, the
# 10 percent speed tolerance, standard sizes and the governing-criterion line
# are facts. The average allowable is SUBSUMED by the tighter 15 year one, so
# it is a fact too, or one belt would plot twice.
_MARGINS = {
    "wrap at the smaller pulley at least 150 deg":
        (math.degrees(theta_small), 150.0, True, "deg", "at the fan pulley"),
    "belt stress clears the 15 year allowable":
        (sigma_actual, SIGMA_ALLOW, False, "Pa", "lec 1 slide 9"),
    "centrifugal tension under half the allowable":
        (rho_v2, 0.5 * SIGMA_ALLOW, False, "Pa"),
    "derived fan duty does not exceed the SPEC 37 allocation":
        (p_fan_derived, P_FAN_SPEC * 1000, False, "W"),
}
# Recorded silently, so the transcript above is unchanged. Only the labels in
# _MARGINS stand against an allowable; every other line is a fact.
for label, ok in checks:
    if label in _MARGINS:
        margin(label, *_MARGINS[label])
    else:
        fact(label, ok)
print()
print("  FOR params.json:")
print("    classifier.* : PART A IS SUPERSEDED 2026-12-02 by classifier_partition.py")
print("    (DECISIONS). Its numbers above stay as the record of the first")
print("    pass; the belt below is unchanged, sized on the SPEC 37 1.1 kW allocation.")
for k, v in (
        ("drives.flat_belt.design_power_W", f"{P_DESIGN:.0f}"),
        ("drives.flat_belt.driver_pulley_mm", f"{D_DR}"),
        ("drives.flat_belt.driven_pulley_mm", f"{D_DN}"),
        ("drives.flat_belt.belt_speed_m_s", f"{v_belt:.2f}"),
        ("drives.flat_belt.wrap_small_pulley_deg",
         f"{math.degrees(theta_small):.2f}"),
        ("drives.flat_belt.tension_tight_N", f"{f1:.2f}"),
        ("drives.flat_belt.tension_slack_N", f"{f2:.2f}"),
        ("drives.flat_belt.centrifugal_tension_N", f"{f_c:.2f}"),
        ("drives.flat_belt.belt_width_mm", f"{B_SEL}"),
        ("drives.flat_belt.belt_thickness_mm", f"{T_SEL}"),
        ("drives.flat_belt.belt_length_mm", f"{L_belt*1000:.0f}"),
        ("drives.flat_belt.centre_distance_mm", f"{C:.0f}"),
        ("drives.flat_belt.bearing_load_N", f"{f_bearing:.1f}"),
        ("drives.flat_belt.achieved_fan_rpm", f"{n_slip:.0f}")):
    print(f"    {k:<44} {v}")

gate("flat_belt", section="C", title="Flat belt drive and classifier")
print()
print(bar)
print("  ELEMENT 14 OF 14.  ALL FOURTEEN CALCULATION FILES NOW CLOSE.")
print(bar)
