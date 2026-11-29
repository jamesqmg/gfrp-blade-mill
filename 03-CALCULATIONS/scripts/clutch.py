"""Centrifugal clutch, rotor engagement.  Element 7, lecture 7.

REDERIVED 2026-09-08 after the returned file sized the wrong clutch, and the
reason it sized the wrong clutch is ours. See 03-CALCULATIONS/clutch.md.

WHAT THIS IS. A centrifugal clutch incorporated into the motor sheave, which is
the configuration fixed on 2026-08-29 in DECISIONS.md. Shoes on a spider on the
motor shaft, thrown outward against the inside of the sheave rim, held in by
springs until three quarters of running speed. The lecture's own words on slide
55: "the centrifugal clutch is usually incorporated into the motor pulley."

WHAT THE RETURNED FILE GAVE US, AND IT IS NOT NOTHING. Johann Sebastian R.
Benito, 2 September. He sized a multiple disc plate clutch on the rotor shaft,
which is not this machine's clutch, because 09-BRIEFS/src/clutch.md told him to:
its warning box says centrifugal and its 140-line body, its section headings and
its deliverable checklist all say plate. He followed the body. Three things he
did survive the change of clutch type completely, and they are used below with
his name on them:

  1. THE STARTING CASE IS THE SIZING CASE, not the running torque. His relation
     Tf = I omega / ts is pure dynamics and does not care what kind of clutch it
     is. Here it is inverted, because a centrifugal clutch's capacity is set by
     its geometry rather than chosen: ts = I omega / T. Pass 5.
  2. HEAT PER ENGAGEMENT, Q = (1/2) I omega^2, derived from first principles in
     his section 04. It reproduces flywheel.stored_energy_kJ = 41.5 by a
     completely different route, which is a real verification result and is
     reported as one. Pass 5.
  3. THE FRICTION MATERIAL AND THE REASON FOR IT. Powder metal on cast iron or
     steel, dry, chosen for its 550 deg C ceiling rather than for its
     coefficient, because the heat per start is fixed by inertia and speed and
     cannot be reduced by clutch geometry. That argument is stronger here than
     it was in his own file. Pass 3.

WHAT DOES NOT TRANSFER, said plainly so nobody looks for it: uniform wear,
p r = C, W = 2 pi C (r1 - r2), R = (r1 + r2)/2, and n = n1 + n2 - 1. Those are
the plate and multiple disc relations. A centrifugal clutch has no axial thrust,
no annular friction face and no disc stack.

SOURCES. Lecture 7 carries the whole method, so by the precedence rule in
the rule book nothing outside it is needed for the mechanics.

  Lec 7, "Design of a Centrifugal Clutch"   Fc = m w^2 r, Fs = m w1^2 r,
                                            T = n f (Fc - Fs) R, l = R theta,
                                            Fc - Fs = l b p
  Lec 7, same slides                        w1 = 0.75 w, theta = 60 deg,
                                            p = 0.1 N/mm2 "in order to ensure
                                            reasonable life", radial clearance
                                            1.5 mm neglected
  Lec 7 slide 8, = Khurmi Table 24.1        powder metal on cast iron or steel,
                                            dry: f = 0.4, 550 deg C, 0.3 N/mm2
  Lec 7 Sample Problem 4                    the worked centrifugal clutch, four
                                            shoes, same sequence as below

  DECLARED OUTSIDE THE COURSE MATERIAL: the 1.5 overload factor, which is not
  new here. It is the same factor v-belt.md already declared and holds, and the
  clutch is in series with that belt, so the two carry the same design power or
  one of them is wrong.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/clutch.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import check, check_true, gate                      # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ── inputs, every one of them already closed in the spec ────────────────────
P_KW = P["power"]["motor"]["rated_kW"]
N_MOT = P["power"]["motor"]["speed_rpm"]
T_MOT = P["power"]["motor"]["torque_Nm"]
N_ROT = spec("rotor.speed_rpm")
I_ROT = spec("flywheel.inertia_kg_m2")
RATIO = spec("vbelt.ratio")
PD_DRIVER = spec("vbelt.driver_sheave_pd_mm")
PD_DRIVEN = spec("vbelt.driven_sheave_pd_mm")
M_DRIVEN = spec("vbelt.driven_sheave_mass_kg")
SHEAVE_W = spec("vbelt.sheave_width_mm")
GROOVE_DEPTH = spec("vbelt.groove_depth_below_pitch_mm")

# ── the design inputs this file is here to justify ──────────────────────────
KS = 1.5              # overload factor, v-belt.md, same drivetrain
N_SHOE = 4            # lecture Sample Problem 4
R_DRUM = 100.0        # mm, drum inside radius. Justified in pass 4.
THETA = math.pi / 3   # 60 deg, lecture
P_ALLOW = 0.1         # N/mm2, lecture, "to ensure reasonable life"
P_MAX_MAT = 0.3       # N/mm2, material table maximum
F_FRIC = 0.4          # powder metal on cast iron or steel, dry
T_MAX_MAT = 550       # deg C
ENGAGE = 0.75         # lecture: engagement at 3/4 of running speed
RHO = 7.85e-6         # kg/mm3
C_STEEL = 500.0       # J/(kg.K)
CLEARANCE = 1.5       # mm, lecture says neglect it, and it says why

print("CENTRIFUGAL CLUTCH, ROTOR ENGAGEMENT")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print(f"  configuration fixed 2026-08-29: centrifugal, in the MOTOR sheave")
print()

# ═══ PASS 1.  Which shaft, and why it changes every number ═════════════════
print("1. THE CLUTCH IS ON THE MOTOR SHAFT, AND THAT IS NOT A DETAIL")
print("-" * 74)
w_mot = 2 * math.pi * N_MOT / 60
w_rot = 2 * math.pi * N_ROT / 60
print(f"  motor  {N_MOT:.0f} rev/min  ->  omega = {w_mot:.2f} rad/s")
print(f"  rotor  {N_ROT:.0f} rev/min  ->  omega = {w_rot:.2f} rad/s   "
      f"(the returned file's 368.6, and it is right)")
print(f"  belt ratio {RATIO:.1f}, step UP, so the clutch shaft is the SLOW one")
print()
print("  The returned file put the clutch on the rotor shaft and used the rotor")
print("  speed throughout. Everything in it is internally consistent with that.")
print("  On the motor sheave the torque DOUBLES and omega squared falls by four,")
print("  and shoe mass goes as T / omega^2, so the shoe is EIGHT TIMES heavier")
print("  than the same clutch would be on the rotor shaft. That is not a")
print("  rounding difference, it is the difference between a buildable shoe and")
print("  a part nobody can make:")
print()
for label, w, t in (("on the rotor shaft, 3520", w_rot, T_MOT / RATIO),
                    ("on the motor sheave, 1760", w_mot, T_MOT)):
    # indicative shoe mass at a fixed geometry, to show the scaling only
    m_ind = (t * KS) / (N_SHOE * F_FRIC * (7 / 16) * w ** 2 * 0.0908 * 0.100)
    print(f"    {label:<26} T = {t * KS:5.1f} N.m  ->  shoe mass "
          f"{m_ind * 1000:6.1f} g")
_m_rotor_side = (T_MOT / RATIO * KS) / (
    N_SHOE * F_FRIC * (7 / 16) * w_rot ** 2 * 0.0908 * 0.100)
print(f"    A {_m_rotor_side * 1000:.0f} g shoe carrying a spring, a bonded lining and a radial")
print(f"    guide is not a component. This is a THIRD independent reason for the")
print(f"    2026-08-29 decision and it was not one of the three given at the time.")
print()

# ═══ PASS 2.  The load, referred to the clutch shaft ═══════════════════════
print("2. THE INERTIA, REFERRED TO THE CLUTCH SHAFT")
print("-" * 74)
print("  The spider is on the motor shaft and the drum IS the sheave, so")
print("  everything from the sheave onward is the load: driver sheave, belts,")
print("  driven sheave, rotor shaft, rotor.")
print()
I_driven_own = 0.5 * M_DRIVEN * (PD_DRIVEN / 2000) ** 2       # disc approximation
I_eq = (I_ROT + I_driven_own) * RATIO ** 2
print(f"    rotor, flywheel.inertia_kg_m2      {I_ROT:.3f} kg.m2 at {N_ROT:.0f}")
print(f"    driven sheave, {M_DRIVEN:.2f} kg as a disc  {I_driven_own:.5f} kg.m2 at {N_ROT:.0f}")
print(f"    referred by the square of the ratio, x{RATIO ** 2:.0f}")
print(f"    I_eq = {I_eq:.3f} kg.m2 at {N_MOT:.0f} rev/min")
print()
print("  THE INERTIA WAS NEVER MISSING. The returned file stops here and leaves")
print("  everything downstream symbolic, because the brief told it that I was")
print("  pending flywheel.md and journal-bearing.md. That was true on 29 August")
print("  and false by 2 September: the flywheel is INTEGRAL WITH THE ROTOR, so")
print("  there is no second inertia to add, and flywheel.inertia_kg_m2 has been")
print("  a computed number in the spec since revision 3. The file stopped")
print("  honestly at a missing input and the input was not missing. That is our")
print("  failure, not his, and it is the second half of the same brief defect.")
print()
print(f"  NOT INCLUDED, and it is owed by pulleys.md: the driver sheave's own")
print(f"  inertia, which is the drum and sits DIRECTLY on the clutch shaft with")
print(f"  no referral. Bounding it, a {PD_DRIVER:.0f} mm cast iron sheave of 12 kg as a")
i_drum_bound = 0.5 * 12.0 * (PD_DRIVER / 2000) ** 2
print(f"  disc is {i_drum_bound:.3f} kg.m2, which is {i_drum_bound / I_eq * 100:.1f} percent of I_eq and moves the")
print(f"  slip time in pass 5 by the same fraction. It cannot change a verdict.")
print()

# ═══ PASS 3.  Design torque and friction material ══════════════════════════
print("3. DESIGN TORQUE, AND THE MATERIAL   Lec 7 slide 8 = Khurmi Table 24.1")
print("-" * 74)
T_design = T_MOT * KS
print(f"  motor rated torque, power.motor.torque_Nm   {T_MOT:.1f} N.m")
print(f"  overload factor Ks, the SAME 1.5 v-belt.md declared and holds")
print(f"  design torque T = {T_MOT:.1f} x {KS} = {T_design:.2f} N.m")
print()
print("  The clutch is in SERIES with that belt. Sizing it on rated torque")
print("  while the belt beside it is sized on 1.5 x rated would put the weakest")
print("  link in the drivetrain at the one component whose whole purpose is to")
print("  survive every start the machine ever makes.")
print()
print(f"  Friction material: powder metal on cast iron or steel, DRY.")
print(f"    f = {F_FRIC}, max operating temperature {T_MAX_MAT} deg C, "
      f"max pressure {P_MAX_MAT} N/mm2")
print(f"  Carried over from the returned file WITH ITS REASONING, which is")
print(f"  stronger here than it was there: the heat per start is fixed by I and")
print(f"  omega alone and no clutch geometry reduces it, so the facing is chosen")
print(f"  for its temperature ceiling and not for its coefficient. {T_MAX_MAT} deg C is")
print(f"  more than double every other dry row in the table.")
print()

# ═══ PASS 4.  The shoes, the lecture's own three steps ═════════════════════
print("4. THE SHOES   Lec 7, Design of a Centrifugal Clutch, steps 1 to 3")
print("-" * 74)
groove_root = PD_DRIVER / 2 - GROOVE_DEPTH
print(f"  DRUM RADIUS FIRST, because everything scales off it. The drum is the")
print(f"  inside of the driver sheave rim. That sheave is CLOSED at {PD_DRIVER:.0f} mm pitch")
print(f"  diameter with grooves {GROOVE_DEPTH:.0f} mm deep, so its groove roots sit at")
print(f"  R = {groove_root:.0f} mm. Taking R = {R_DRUM:.0f} mm leaves {groove_root - R_DRUM:.0f} mm of rim between the")
print(f"  groove root and the friction surface.")
print()
print(f"  THAT {groove_root - R_DRUM:.0f} mm IS A CONSTRAINT THIS FILE PUBLISHES TO pulleys.md, not")
print(f"  a number it waits on. pulleys.md designs the sheave body and already")
print(f"  carries the callout that the driver sheave houses this clutch. The")
print(f"  functional requirement is the clutch's; the body accommodates it.")
print()

# Step 1, mass of shoes. m cancels out of the pressure relation, so the shoe
# FOOTPRINT can be found first and independently, which is worth showing.
l_shoe = R_DRUM * THETA
b_shoe = (T_design * 1000) / (N_SHOE * F_FRIC * R_DRUM ** 2 * THETA * P_ALLOW)

print("  THE FOOTPRINT FALLS OUT BEFORE THE MASS DOES, and the lecture does not")
print("  say so. Substituting Fc - Fs = l b p into T = n f (Fc - Fs) R and using")
print("  l = R theta, the shoe mass CANCELS:")
print()
print("        b = T / (n f R^2 theta p)")
print()
print(f"    l = R theta = {R_DRUM:.0f} x {THETA:.4f} = {l_shoe:.1f} mm")
print(f"    b = {T_design * 1000:,.0f} / ({N_SHOE} x {F_FRIC} x {R_DRUM:.0f}^2 x "
      f"{THETA:.4f} x {P_ALLOW}) = {b_shoe:.1f} mm")
print(f"    fits the {SHEAVE_W:.0f} mm sheave with {(SHEAVE_W - b_shoe) / 2:.1f} mm each side   "
      f"{'PASS' if b_shoe < SHEAVE_W else 'FAIL'}")
print()

# Step 1 proper: mass from torque, and the shoe has to actually weigh it.
# r_cg is the true centroid of an annular sector, not the mid-depth.
def r_cg_of(r_in: float) -> float:
    a = THETA / 2
    return (2 / 3) * (math.sin(a) / a) * (R_DRUM ** 3 - r_in ** 3) / \
           (R_DRUM ** 2 - r_in ** 2)


def m_required(r_cg_mm: float) -> float:
    return (T_design) / (N_SHOE * F_FRIC * (7 / 16) * w_mot ** 2
                         * (r_cg_mm / 1000) * (R_DRUM / 1000))


def m_geometric(r_in: float) -> float:
    return RHO * (THETA / 2) * (R_DRUM ** 2 - r_in ** 2) * b_shoe


# Close the loop: the shoe must weigh what the torque asks of it AT the radius
# its own geometry puts its centre of gravity. The lecture's Sample Problem 4
# never checks this and happens to pass it; here it is solved.
lo, hi = 1.0, R_DRUM - 0.01
for _ in range(200):
    mid = (lo + hi) / 2
    if m_geometric(mid) > m_required(r_cg_of(mid)):
        lo = mid
    else:
        hi = mid
R_IN = (lo + hi) / 2
R_CG = r_cg_of(R_IN)
M_SHOE = m_geometric(R_IN)
depth = R_DRUM - R_IN

Fc = M_SHOE * w_mot ** 2 * (R_CG / 1000)
Fs = M_SHOE * (ENGAGE * w_mot) ** 2 * (R_CG / 1000)
net = Fc - Fs
T_check = N_SHOE * F_FRIC * net * (R_DRUM / 1000)
p_actual = net / (l_shoe * b_shoe)

print("  STEP 1, MASS OF SHOES.  Fc = m w^2 r,  Fs = m w1^2 r with w1 = 0.75 w,")
print("  so Fc - Fs = (7/16) m w^2 r, and T = n f (Fc - Fs) R.")
print()
print(f"    SOLVED, not assumed: the shoe must WEIGH what the torque asks of it")
print(f"    at the radius its own geometry puts its centre of gravity. r is the")
print(f"    true centroid of an annular sector, (2/3)(sin a / a)(R^3 - Ri^3) /")
print(f"    (R^2 - Ri^2), not the mid-depth, which would read {(R_DRUM + R_IN) / 2:.1f} mm and be")
print(f"    {((R_DRUM + R_IN) / 2 - R_CG) / R_CG * 100:.1f} percent optimistic.")
print()
print(f"    shoe outer radius   R  = {R_DRUM:.1f} mm   (the drum bore)")
print(f"    shoe inner radius   Ri = {R_IN:.1f} mm")
print(f"    radial depth             {depth:.1f} mm")
print(f"    centre of gravity   r  = {R_CG:.1f} mm")
print(f"    mass per shoe       m  = {M_SHOE * 1000:.0f} g,  {N_SHOE} shoes = "
      f"{M_SHOE * N_SHOE * 1000:.0f} g total")
print()
print(f"    Fc = m w^2 r          = {Fc:8.1f} N")
print(f"    Fs = m (0.75w)^2 r    = {Fs:8.1f} N   = (9/16) Fc")
print(f"    Fc - Fs               = {net:8.1f} N   = (7/16) Fc")
print(f"    T = n f (Fc - Fs) R   = {T_check:8.2f} N.m against {T_design:.2f} required   "
      f"{'PASS' if T_check >= T_design - 0.01 else 'FAIL'}")
print()
print("  STEP 2, SIZE OF SHOES.  l = R theta, and Fc - Fs = l b p.")
print(f"    contact length l = {l_shoe:.1f} mm, width b = {b_shoe:.1f} mm, "
      f"area {l_shoe * b_shoe:,.0f} mm2")
print(f"    p = (Fc - Fs) / (l b) = {p_actual:.4f} N/mm2 against the {P_ALLOW} the")
print(f"    lecture recommends for reasonable life, and against the {P_MAX_MAT} N/mm2")
print(f"    the material allows. {P_MAX_MAT / p_actual:.1f}x of headroom on the material limit.")
print()
print(f"    THAT HEADROOM IS THE ANSWER TO THE ONE AWKWARD RESULT HERE. A {depth:.0f} mm")
print(f"    deep shoe is thin once a lining is bonded to it. It is thin because")
print(f"    omega^2 r is {w_mot ** 2 * R_CG / 1000:,.0f} N per kilogram at this radius, so very")
print(f"    little mass buys the force. If the fabricator wants a deeper, heavier")
print(f"    shoe for handling or for bonding, the torque and the pressure both")
print(f"    rise together and there is a factor of {P_MAX_MAT / p_actual:.1f} before the material")
print(f"    complains. Depth is therefore a MANUFACTURING choice inside a")
print(f"    verified envelope, which is a better thing to hand a shop than a")
print(f"    single number.")
print()
print("  STEP 3, DIMENSIONS OF SPRING.  The load on each spring is Fs.")
print(f"    Fs = (9/16) m w^2 r = {Fs:.1f} N per shoe, {N_SHOE} springs")
print(f"    Set so the shoes float at {ENGAGE:.2f} x running speed, "
      f"{ENGAGE * N_MOT:.0f} rev/min.")
print(f"    Below that the motor runs UNLOADED, which is the whole reason this")
print(f"    clutch is in the machine.")
print()
print(f"  Radial clearance {CLEARANCE} mm, shoe to rim, per the lecture's note. It is")
print(f"  {CLEARANCE / R_CG * 100:.1f} percent of r so it is neglected, exactly as the lecture says to.")
print()

# ═══ PASS 5.  Start-up, from the returned file's own relations ═════════════
print("5. THE START, ON THE RETURNED FILE'S OWN RELATIONS   credit: J. S. R. Benito")
print("-" * 74)
t_slip = I_eq * w_mot / T_check
Q = 0.5 * I_eq * w_mot ** 2
Q_rotor_only = 0.5 * (I_ROT * RATIO ** 2) * w_mot ** 2
area_total = N_SHOE * l_shoe * b_shoe
dT_shoes = Q / (M_SHOE * N_SHOE * C_STEEL)
print("  His Tf = I omega / ts, INVERTED. A plate clutch's capacity is chosen,")
print("  so he solved for the torque a wanted slip time demands. A centrifugal")
print("  clutch's capacity is fixed by its geometry, so the slip time is the")
print("  output. Same relation, read the other way round.")
print()
print(f"    ts = I_eq omega / T = {I_eq:.3f} x {w_mot:.2f} / {T_check:.2f} = {t_slip:.2f} s")
print(f"    LOWER BOUND, and honestly so: the shoes begin to grip at {ENGAGE:.2f} omega and")
print(f"    reach full force only at omega, so the real engagement is longer and")
print(f"    softer. Using full capacity gives the shortest slip and therefore the")
print(f"    HIGHEST heat flux, which is the conservative end for pass 5.")
print()
print(f"    During slip the clutch passes {T_check:.1f} N.m, which is {T_check / T_MOT:.2f}x the motor's")
print(f"    rated torque, for {t_slip:.1f} s. A TEFC induction motor at full speed has")
print(f"    two to two and a half times rated torque available, so this is inside")
print(f"    the machine and it is a short thermal overload rather than a stall.")
print(f"    Worth stating because it is the one thing the centrifugal clutch")
print(f"    BUYS: the motor is already at speed when it is asked for this.")
print()
print("  His Q = (1/2) I omega^2, UNCHANGED, and it lands on a number we already")
print("  had by a completely different route:")
print()
print(f"    Q = 0.5 x {I_eq:.3f} x {w_mot:.2f}^2 = {Q / 1000:.1f} kJ per engagement")
print(f"    rotor alone, no sheave                  {Q_rotor_only / 1000:.1f} kJ")
print(f"    flywheel.stored_energy_kJ, revision 3   "
      f"{spec('flywheel.stored_energy_kJ'):.1f} kJ")
print()
print("  Those are the same quantity reached two ways, and the agreement is not")
print("  a coincidence, it is the physical point: a clutch engaging a stationary")
print("  rotor from a driving side already at speed dissipates exactly the")
print("  kinetic energy the rotor ends up holding. Half the work the motor does")
print("  during the slip becomes heat. He derived it from first principles in a")
print("  file about a different clutch; the spec had it as stored energy from")
print("  the flywheel argument. Neither knew about the other.")
print()
print("  HEAT, BOUNDED RATHER THAN MODELLED")
print(f"    total friction area, {N_SHOE} shoes    {area_total:,.0f} mm2")
print(f"    energy per unit area                  {Q / area_total:.2f} J/mm2, "
      f"{Q / area_total:.1f} kJ per 1000 mm2")
print(f"    if ALL of it went into the shoes and none into the drum or the air,")
print(f"    bulk temperature rise = Q / (m c) = {dT_shoes:.0f} K")
print(f"    against the {T_MAX_MAT} deg C ceiling of the facing   "
      f"{'PASS' if dT_shoes < T_MAX_MAT else 'FAIL'}, {T_MAX_MAT / dT_shoes:.1f}x")
print()
print("  WHAT THAT BOUND DOES NOT COVER, and the returned file was right to say")
print("  so before we did: the table's temperature is a STEADY figure, not a")
print("  per-engagement energy limit, and a bulk rise is not a flash temperature")
print("  at the rubbing face. What the bound does establish is that there is no")
print("  case to answer on stored heat, because the drum is many times the mass")
print("  of the shoes and takes most of it. Repeated starting is the duty that")
print("  would change this, and this machine runs continuously.")
print()

# ═══ VERDICT ═══════════════════════════════════════════════════════════════
print("=" * 74)
# Torque capacity and the life-figure pressure are FACTS, not margins. b is
# solved from P_ALLOW and the shoe mass is bisected until the capacity equals
# T_design, so both ratios are 1.000 BY CONSTRUCTION. On the safety axis they
# would read as a clutch running at its limit, when all they prove is that the
# solve closed. The material maximum is the pressure check with a real margin.
check_true("torque capacity meets the design torque", T_check >= T_design - 0.01,
           f"{T_check:.2f} against {T_design:.2f} N.m, equal by the mass solve")
check_true("pressure at or under the lecture's life figure", p_actual <= P_ALLOW + 1e-6,
           f"{p_actual:.4f} against {P_ALLOW} N/mm2, equal because b is solved from it")
check("shoe footprint fits the sheave width", b_shoe, SHEAVE_W,
      higher_is_better=False, unit="mm")
check("pressure under the material maximum", p_actual, P_MAX_MAT,
      higher_is_better=False, unit="N/mm2", note="powder metal, dry")
check("drum fits inside the closed sheave", R_DRUM, groove_root,
      higher_is_better=False, unit="mm", note="rim left is published to pulleys.md")
check("shoe heat bound clears the facing ceiling", dT_shoes, T_MAX_MAT,
      higher_is_better=False, unit="deg C", note="upper bound, all heat into the shoes")
print()
print("  FOR params.json clutch:")
for k, v in (("type", "centrifugal, incorporated into the motor sheave"),
             ("shoe_count", N_SHOE),
             ("drum_inside_radius_mm", f"{R_DRUM:.0f}"),
             ("shoe_mass_kg", f"{M_SHOE:.3f}"),
             ("shoe_cg_radius_mm", f"{R_CG:.1f}"),
             ("shoe_inner_radius_mm", f"{R_IN:.1f}"),
             ("shoe_contact_length_mm", f"{l_shoe:.1f}"),
             ("shoe_width_mm", f"{b_shoe:.1f}"),
             ("shoe_angle_deg", f"{math.degrees(THETA):.0f}"),
             ("friction_material", "powder metal on cast iron or steel, dry"),
             ("friction_coefficient", F_FRIC),
             ("contact_pressure_N_per_mm2", f"{p_actual:.3f}"),
             ("spring_force_per_shoe_N", f"{Fs:.0f}"),
             ("engagement_speed_rpm", f"{ENGAGE * N_MOT:.0f}"),
             ("design_torque_Nm", f"{T_design:.2f}"),
             ("torque_capacity_Nm", f"{T_check:.2f}"),
             ("referred_inertia_kg_m2", f"{I_eq:.3f}"),
             ("slip_time_s", f"{t_slip:.2f}"),
             ("heat_per_engagement_kJ", f"{Q / 1000:.1f}"),
             ("sheave_rim_thickness_required_mm", f"{groove_root - R_DRUM:.0f}")):
    print(f"    {k:<34} {v}")

gate("clutch", section="N", title="Centrifugal clutch, motor sheave")
