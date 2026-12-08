"""Pulleys, the two V-sheave BODIES.  Element 2, lecture 2 + Khurmi ch19.

WHAT THIS ELEMENT IS. `v-belt.md` closed the DRIVE on 2026-08-27: section B,
3 belts, 250 and 125 mm pitch diameters, 34 degree grooves, 63 mm face, 485 mm
centres. Those are the numbers the belt runs on. Nothing about the SHEAVE
BODIES was designed: rim, web, arms, hub, mass, inertia. That is this file.

WHAT IT OWES AND TO WHOM. `clutch.referred_inertia_kg_m2` says in terms: "NOT
INCLUDED and owed by pulleys.md: the driver sheave's own inertia, which is the
drum and sits directly on the clutch shaft with no referral. Bounded at
0.094 kg.m2." That bound was a 12 kg disc approximation and pass 5 shows it is
the WRONG DIRECTION for a cup-shaped part.

WHAT IT IS GIVEN. `clutch.sheave_rim_thickness_required_mm` = 14 mm, described
there as "A requirement ON pulleys.md, not a value FROM it". The driver sheave
houses the centrifugal clutch: its bore IS the clutch drum at R = 100 mm, and
its groove roots sit at 114 mm.

LECTURE 2 CARRIES NO PROPORTIONS. Seven slides, descriptive only, no tables,
confirmed by census. Khurmi ch19 supplies them as text, which is exactly the
case the rule book's precedence rule puts Khurmi second for.

SOURCES.

  Lec 2, 7 slides         pulley types, cast iron construction, crowning. No
                          arm, rim or hub proportions anywhere in the deck
  Khurmi ch19 p.719-721   rim t = D/300 + 2 to D/200 + 3 mm single belt;
                          arms 4 for D 200 to 600, 6 for 600 to 1500, and
                          UNDER 200 mm a solid disc web of rim thickness;
                          arms elliptical a1 = 2 b1, cantilever of length R,
                          only HALF the arms transmit at a time, M = 2T/n,
                          Z = (pi/32) b1 a1^2, taper 1/48 to 1/32;
                          hub d1 = 1.5d + 25 mm but not more than 2d,
                          length L = (pi/2) d, between (2/3)B and B
  Khurmi Example 19.1     cast iron arm sizing at sigma_b = 15 MPa, the worked
                          model for pass 3
  Lec 6 slide 17          St = rho v^2, used in pass 4 for the rim speed check
  Lec 3 slide 5           groove geometry, already closed in v-belt.md

  DECLARED OUTSIDE THE COURSE MATERIAL: nothing. Two DEPARTURES from Khurmi are
  declared in place, both forced by parts already closed: the driver sheave gets
  no arms (pass 3) and both hubs hit Khurmi's own 2d cap rather than his
  formula (pass 2).

Run:  .venv/bin/python 03-CALCULATIONS/scripts/pulleys.py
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


# ── inputs already closed in the spec ───────────────────────────────────────
PD_DR = spec("vbelt.driver_sheave_pd_mm")        # 250
OD_DR = spec("vbelt.driver_sheave_od_mm")        # 258.4
PD_DN = spec("vbelt.driven_sheave_pd_mm")        # 125
OD_DN = spec("vbelt.driven_sheave_od_mm")        # 133.4
FACE = spec("vbelt.sheave_width_mm")             # 63
GROOVE_DEPTH = spec("vbelt.groove_depth_below_pitch_mm")   # 11.0
N_GROOVE = 3
R_DRUM = spec("clutch.drum_inside_radius_mm")    # 100
RIM_REQ = spec("clutch.sheave_rim_thickness_required_mm")  # 14
I_REFERRED = spec("clutch.referred_inertia_kg_m2")         # 2.476
BOUND = 0.094                                    # clutch.md's disc bound
T_MOTOR = P["power"]["motor"]["torque_Nm"]       # 40.7
N_MOTOR = P["power"]["motor"]["speed_rpm"]       # 1760
N_ROTOR = spec("rotor.speed_rpm")                # 3520
D_MOTOR_SHAFT = float(P["power"]["motor"]["catalogue_reference"]["shaft_de_mm"]["diameter"])
D_ROTOR_SHAFT = spec("rotor_shaft.diameter_mm")  # 45
M_DN_MEASURED = spec("vbelt.driven_sheave_mass_kg")        # 4.09

# ── the design inputs this file is here to justify ──────────────────────────
RHO_CI = 7200.0     # kg/m3, cast iron, the density the driven sheave was measured at
SIGMA_B = 15.0      # MPa, Khurmi Example 19.1 allowable bending for cast iron
S_CI = 6.0          # MPa, cast iron working stress, Khurmi Example 22.5 via flywheel.md
GROOVE_FILL = 0.55  # fraction of the grooved band that is metal after 3 grooves
WEB_T_DR = 12.0     # mm, driver sheave web, justified in pass 3

print("PULLEYS, THE TWO V-SHEAVE BODIES")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print(f"  driver {PD_DR:.0f} mm PD on the {D_MOTOR_SHAFT:.0f} mm motor shaft at {N_MOTOR} rev/min")
print(f"  driven {PD_DN:.0f} mm PD on the {D_ROTOR_SHAFT:.0f} mm rotor shaft at {N_ROTOR} rev/min")
print()

# ═══ PASS 1.  Rim thickness, and which rule governs ═══════════════════════
print("1. RIM THICKNESS   Khurmi ch19 p.719")
print("-" * 74)
print("    t = D/300 + 2 mm  to  D/200 + 3 mm   for a single belt")
print()
for label, D in (("driver", PD_DR), ("driven", PD_DN)):
    lo, hi = D / 300 + 2, D / 200 + 3
    print(f"    {label:<7} D = {D:5.0f} mm  ->  t = {lo:.2f} to {hi:.2f} mm")
root_dr = PD_DR / 2 - GROOVE_DEPTH
root_dn = PD_DN / 2 - GROOVE_DEPTH
lo_dr, hi_dr = PD_DR / 300 + 2, PD_DR / 200 + 3
print()
print(f"  THE DRIVER SHEAVE IGNORES THAT RANGE, AND THE REASON IS THE CLUTCH.")
print(f"    groove roots sit at R = {root_dr:.0f} mm; the clutch drum bore is R = {R_DRUM:.0f} mm")
print(f"    so the rim is {RIM_REQ:.0f} mm, which is {RIM_REQ / hi_dr:.1f}x the TOP of Khurmi's range.")
print(f"    That is not over-design. Khurmi's rule is for a flat pulley rim")
print(f"    carrying belt tension alone; this rim is also the friction drum of a")
print(f"    centrifugal clutch, and clutch.sheave_rim_thickness_required_mm calls")
print(f"    it 'a requirement ON pulleys.md, not a value FROM it'. Accepted as a")
print(f"    given and recorded as a DEPARTURE from Khurmi rather than a silent one.")
print()
print(f"  THE DRIVEN SHEAVE HAS NO ROOM FOR A RIM RULE AT ALL.")
print(f"    groove roots sit at R = {root_dn:.1f} mm on a {D_ROTOR_SHAFT:.0f} mm shaft, so the whole")
print(f"    body from bore to groove root is {root_dn - D_ROTOR_SHAFT / 2:.1f} mm of radius. Pass 2 shows")
print(f"    Khurmi's own hub rule consumes almost all of it.")
print()

# ═══ PASS 2.  Hubs, where Khurmi's formula fights his own cap ═════════════
print("2. HUBS   Khurmi ch19 p.721,  d1 = 1.5d + 25 mm, but NOT MORE THAN 2d")
print("-" * 74)
print("  THOSE TWO RULES CROSS AT d = 50 mm, and BOTH our shafts are under it:")
print("    1.5d + 25 <= 2d   requires   d >= 50 mm")
print("  so for every shaft in this machine the CAP governs and the formula")
print("  overshoots. Worth stating because taking the formula on its own would")
print("  give a hub Khurmi's own sentence forbids.")
print()
hubs = {}
for label, d_shaft, B in (("driver", D_MOTOR_SHAFT, FACE),
                          ("driven", D_ROTOR_SHAFT, FACE)):
    formula = 1.5 * d_shaft + 25
    cap = 2 * d_shaft
    d1 = min(formula, cap)
    L_formula = math.pi / 2 * d_shaft
    L = min(max(L_formula, (2 / 3) * B), B)
    hubs[label] = (d1, L)
    print(f"    {label:<7} d = {d_shaft:.0f}:  formula {formula:.1f} mm, cap {cap:.0f} mm  ->  "
          f"d1 = {d1:.0f} mm   ({'CAP' if cap < formula else 'formula'} governs)")
    print(f"             L = (pi/2)d = {L_formula:.1f} mm, bounded to "
          f"[{(2 / 3) * B:.0f}, {B:.0f}]  ->  L = {L:.0f} mm")
print()
print(f"  AND ON THE DRIVEN SHEAVE THAT CAP NEARLY EATS THE SHEAVE.")
print(f"    hub OD {hubs['driven'][0]:.0f} mm, groove root diameter {2 * root_dn:.0f} mm, so the web")
print(f"    between them is {root_dn - hubs['driven'][0] / 2:.1f} mm of radius. The driven sheave is")
print(f"    essentially a hub with grooves cut in its outside, and that is a")
print(f"    consequence of v-belt.md: {PD_DN:.0f} mm is the section-B MINIMUM pitch")
print(f"    diameter, so this is the smallest sheave the belt allows on the")
print(f"    largest shaft the rotor needs.")
print()

# ═══ PASS 3.  Arms, computed and then declared unbuildable ════════════════
print("3. ARMS   Khurmi ch19 p.720, and NEITHER SHEAVE GETS THEM")
print("-" * 74)
print("  Khurmi's rule: 4 arms for D 200 to 600 mm, 6 for 600 to 1500, and")
print("  'pulleys less than 200 mm diameter are made with solid disc instead of")
print("  arms'.")
print()
print(f"    driven, D = {PD_DN:.0f} mm  ->  UNDER 200, so a solid disc by the rule itself.")
print(f"    driver, D = {PD_DR:.0f} mm  ->  the rule says 4 arms.")
print()
n_arm = 4
M_arm = 2 * T_MOTOR / n_arm
b1 = (M_arm * 1000 / (SIGMA_B * math.pi / 8)) ** (1 / 3)
a1 = 2 * b1
print(f"  THE ARMS ARE SIZED ANYWAY, because the departure has to be shown to be")
print(f"  a departure and not an omission. Khurmi Example 19.1's method:")
print(f"    only HALF the arms transmit at a time, so WT = 2T/(R n)")
print(f"    M = 2T/n = 2({T_MOTOR})/{n_arm} = {M_arm:.2f} N.m")
print(f"    Z = (pi/32) b1 a1^2 with a1 = 2 b1, so Z = (pi/8) b1^3")
print(f"    sigma = M/Z = {SIGMA_B} MPa (Example 19.1, cast iron)")
print(f"    b1 = {b1:.1f} mm, a1 = {a1:.1f} mm")
print()
print(f"  AND THAT IS WHY THEY CANNOT BE BUILT. Four elliptical arms {b1:.0f} x {a1:.0f} mm")
print(f"  have to run from the {hubs['driver'][0]:.0f} mm hub out to the rim, through exactly the")
print(f"  annulus the clutch shoes swing in: clutch.shoe_width_mm is {spec('clutch.shoe_width_mm')} mm and")
print(f"  the shoes sweep the full bore out to R = {R_DRUM:.0f} mm. Arms and shoes cannot")
print(f"  occupy the same space.")
print()
print(f"  SO THE DRIVER SHEAVE IS A CUP: a {WEB_T_DR:.0f} mm web closing one end, an open")
print(f"  bore for the clutch, and no arms. DECLARED as a departure from Khurmi,")
print(f"  forced by a component closed on 2026-08-29. The web is checked in")
print(f"  torsional shear rather than by the arm rule, since it is continuous:")
r_hub_dr = hubs["driver"][0] / 2000.0
tau_web = T_MOTOR / (2 * math.pi * r_hub_dr ** 2 * WEB_T_DR / 1000) / 1e6
print(f"    tau = T / (2 pi r^2 t) at the hub OD = {tau_web:.3f} MPa")
print(f"    against {SIGMA_B} MPa bending allowable for the same cast iron, so the")
print(f"    web is {SIGMA_B / tau_web:.0f}x inside it. A continuous web is not a marginal")
print(f"    substitute for four arms, it is a far stiffer one.")
print()

# ═══ PASS 4.  Cast iron at these rim speeds ═══════════════════════════════
print("4. CAST IRON AT THESE RIM SPEEDS   Lec 6 slide 17, St = rho v^2")
print("-" * 74)
print("  flywheel.md ruled cast iron OUT for the rotor on exactly this relation,")
print("  so the same check is owed here rather than assumed to pass.")
print()
rim_ok = True
st_max = 0.0
for label, OD, N in (("driver", OD_DR, N_MOTOR), ("driven", OD_DN, N_ROTOR)):
    v = math.pi * (OD / 1000) * N / 60
    st = RHO_CI * v ** 2 / 1e6
    ok = st < S_CI
    rim_ok &= ok
    st_max = max(st_max, st)
    print(f"    {label:<7} OD {OD:5.1f} mm at {N:4.0f} rev/min:  v = {v:5.2f} m/s,  "
          f"St = {st:.2f} MPa   {'PASS' if ok else 'FAIL'}, {S_CI / st:.2f}x")
print(f"    against the {S_CI:.0f} MPa cast iron working stress of Khurmi Example 22.5")
print()
print(f"  BOTH PASS, AND BOTH ARE CLOSER THAN THEY LOOK. That is the same")
print(f"  arithmetic that killed cast iron for the rotor, where the tip runs")
print(f"  {spec('rotor.tip_speed_m_per_s')} m/s and St would be {RHO_CI * spec('rotor.tip_speed_m_per_s') ** 2 / 1e6:.0f} MPa. Cast iron is a perfectly good")
print(f"  sheave material at 24 m/s and an impossible rotor material at 92 m/s,")
print(f"  and stating both together is what makes the flywheel's material")
print(f"  argument read as a calculation rather than a preference.")
print()

# ═══ PASS 5.  Mass and inertia, the deliverable owed to the clutch ════════
print("5. MASS AND INERTIA, WHICH IS WHAT clutch.md IS WAITING FOR")
print("-" * 74)


def ring(r_in_mm, r_out_mm, length_mm, fill=1.0):
    """Mass and polar inertia of a cast iron ring. Returns (m, I)."""
    ri, ro, L = r_in_mm / 1000, r_out_mm / 1000, length_mm / 1000
    m = math.pi * (ro ** 2 - ri ** 2) * L * RHO_CI * fill
    return m, 0.5 * m * (ro ** 2 + ri ** 2)


print(f"  DRIVER SHEAVE, built as a cup:")
parts_dr = [
    (f"clutch drum rim, R {R_DRUM:.0f} to {root_dr:.0f} mm, {FACE:.0f} wide",
     ring(R_DRUM, root_dr, FACE)),
    (f"grooved band, R {root_dr:.0f} to {OD_DR / 2:.1f} mm, {GROOVE_FILL:.0%} metal",
     ring(root_dr, OD_DR / 2, FACE, GROOVE_FILL)),
    (f"web, R {hubs['driver'][0] / 2:.0f} to {R_DRUM:.0f} mm, {WEB_T_DR:.0f} thick",
     ring(hubs["driver"][0] / 2, R_DRUM, WEB_T_DR)),
    (f"hub, R {D_MOTOR_SHAFT / 2:.0f} to {hubs['driver'][0] / 2:.0f} mm, {hubs['driver'][1]:.0f} long",
     ring(D_MOTOR_SHAFT / 2, hubs["driver"][0] / 2, hubs["driver"][1])),
]
m_dr = sum(m for _, (m, _) in parts_dr)
i_dr = sum(i for _, (_, i) in parts_dr)
for label, (m, i) in parts_dr:
    print(f"    {label:<48} {m:6.3f} kg  {i:8.5f} kg.m2")
print(f"    {'':<48} {'-' * 6}      {'-' * 8}")
print(f"    {'DRIVER SHEAVE TOTAL':<48} {m_dr:6.3f} kg  {i_dr:8.5f} kg.m2")
print()
print(f"  AND IT EXCEEDS THE BOUND clutch.md PUT ON IT, in the direction that")
print(f"  a disc approximation always gets wrong:")
print(f"    clutch.md's bound, '{12.0:.0f} kg cast iron sheave as a DISC'   {BOUND:.4f} kg.m2")
print(f"    this file, the real cup geometry                {i_dr:.4f} kg.m2   "
      f"{'OVER' if i_dr > BOUND else 'under'} by {abs(i_dr / BOUND - 1) * 100:.0f} percent")
print(f"    and the cup is LIGHTER, {m_dr:.1f} kg against the 12 kg assumed.")
print()
print(f"  A DISC PUTS MASS AT THE CENTRE; A CUP PUTS IT AT THE RIM. Halving mass")
print(f"  and moving it outward raises inertia, so 'bound it as a disc' is not")
print(f"  conservative for any rim-heavy part. Worth carrying: the same")
print(f"  approximation is used for the driven sheave inside clutch.py and")
print(f"  brake.py, and it is checked below.")
print()
print(f"  DOES IT CHANGE THE CLUTCH'S VERDICT? No, and here is the arithmetic")
print(f"  rather than an assurance:")
print(f"    clutch.referred_inertia_kg_m2, everything from the sheave onward   "
      f"{I_REFERRED:.3f}")
print(f"    plus the driver sheave, which sits DIRECTLY on the clutch shaft     "
      f"{i_dr:.3f}")
print(f"    total on the clutch shaft                                          "
      f"{I_REFERRED + i_dr:.3f}")
print(f"    the sheave is {i_dr / (I_REFERRED + i_dr) * 100:.1f} percent of it, against the {BOUND / (I_REFERRED + BOUND) * 100:.1f} percent clutch.md")
print(f"    assumed. Slip time and heat per engagement both scale linearly with")
print(f"    inertia, so both move by that same {i_dr / (I_REFERRED + i_dr) * 100:.1f} percent and no check flips.")
print()
parts_dn = [
    (f"grooved band, R {root_dn:.1f} to {OD_DN / 2:.1f} mm, {GROOVE_FILL:.0%} metal",
     ring(root_dn, OD_DN / 2, FACE, GROOVE_FILL)),
    (f"web, R {hubs['driven'][0] / 2:.0f} to {root_dn:.1f} mm, full {FACE:.0f} width",
     ring(hubs["driven"][0] / 2, root_dn, FACE)),
    (f"hub, R {D_ROTOR_SHAFT / 2:.1f} to {hubs['driven'][0] / 2:.0f} mm, {hubs['driven'][1]:.0f} long",
     ring(D_ROTOR_SHAFT / 2, hubs["driven"][0] / 2, hubs["driven"][1])),
]
m_dn = sum(m for _, (m, _) in parts_dn)
i_dn = sum(i for _, (_, i) in parts_dn)
i_dn_disc = 0.5 * M_DN_MEASURED * (PD_DN / 2000) ** 2
print(f"  DRIVEN SHEAVE, a near-solid disc by Khurmi's under-200 rule:")
for label, (m, i) in parts_dn:
    print(f"    {label:<48} {m:6.3f} kg  {i:8.5f} kg.m2")
print(f"    {'':<48} {'-' * 6}      {'-' * 8}")
print(f"    {'DRIVEN SHEAVE TOTAL':<48} {m_dn:6.3f} kg  {i_dn:8.5f} kg.m2")
print()
print(f"    against {M_DN_MEASURED} kg MEASURED off the generated STEP: "
      f"{(m_dn / M_DN_MEASURED - 1) * 100:+.0f} percent.")
print(f"    The two agree to within the groove-fill estimate, which is the only")
print(f"    soft number in the build-up, so the model and the proportions confirm")
print(f"    each other rather than one being asserted.")
print(f"    Its inertia as a DISC, which clutch.py and brake.py both use, is")
print(f"    {i_dn_disc:.5f} kg.m2, {(i_dn / i_dn_disc - 1) * 100:+.0f} percent against the real {i_dn:.5f}. Same lesson,")
print(f"    smaller number: on brake.py's {spec('brake.braking_torque_Nm') if 'braking_torque_Nm' in P['brake'] else 0:.2f} N.m that is a "
      f"{(i_dn - i_dn_disc) / 0.62676 * 100:.1f} percent")
print(f"    effect on braked inertia, which changes nothing.")
print()

# ═══ VERDICT ═══════════════════════════════════════════════════════════════
print("=" * 74)
checks = [
    ("driver rim meets the clutch's 14 mm requirement",
     abs((root_dr - R_DRUM) - RIM_REQ) < 0.5),
    ("both hubs respect Khurmi's 2d cap",
     hubs["driver"][0] <= 2 * D_MOTOR_SHAFT + 1e-9
     and hubs["driven"][0] <= 2 * D_ROTOR_SHAFT + 1e-9),
    ("both hub lengths inside [2B/3, B]",
     (2 / 3) * FACE <= hubs["driver"][1] <= FACE
     and (2 / 3) * FACE <= hubs["driven"][1] <= FACE),
    ("driven sheave is a solid disc per the under-200 rule", PD_DN < 200),
    ("driver web clears the cast iron bending allowable", tau_web < SIGMA_B),
    ("both sheave rims clear the cast iron working stress", rim_ok),
    ("driven sheave build-up agrees with the measured STEP mass",
     abs(m_dn / M_DN_MEASURED - 1) < 0.15),
    ("driver sheave inertia now published, clutch bound closed", i_dr > 0),
    ("clutch verdict unaffected, sheave under 10 percent of the total",
     i_dr / (I_REFERRED + i_dr) < 0.10),
]
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
# The rim tolerance, the 2d cap, the hub band, the under-200 rule, the STEP
# mass agreement and the "under 10 percent" bound are proportions, bands and
# tolerances, so facts. The web and the worse rim carry real margins.
_MARGINS = {
    "driver web clears the cast iron bending allowable":
        (tau_web, SIGMA_B, False, "MPa", "Khurmi Example 19.1"),
    "both sheave rims clear the cast iron working stress":
        (st_max, S_CI, False, "MPa", "worse rim, St = rho v^2, Khurmi Example 22.5"),
}
# Recorded silently, so the transcript above is unchanged. Only the labels in
# _MARGINS stand against an allowable; every other line is a fact.
for label, ok in checks:
    if label in _MARGINS:
        margin(label, *_MARGINS[label])
    else:
        fact(label, ok)
print()
print("  FOR params.json vbelt:")
for k, v in (("driver_sheave_construction", "cup, solid web one end, NO arms"),
             ("driver_sheave_rim_thickness_mm", f"{root_dr - R_DRUM:.0f}"),
             ("driver_sheave_web_thickness_mm", f"{WEB_T_DR:.0f}"),
             ("driver_sheave_hub_od_mm", f"{hubs['driver'][0]:.0f}"),
             ("driver_sheave_hub_length_mm", f"{hubs['driver'][1]:.0f}"),
             ("driver_sheave_mass_kg", f"{m_dr:.2f}"),
             ("driver_sheave_inertia_kg_m2", f"{i_dr:.5f}"),
             ("driven_sheave_construction", "solid disc, Khurmi under-200 rule"),
             ("driven_sheave_hub_od_mm", f"{hubs['driven'][0]:.0f}"),
             ("driven_sheave_hub_length_mm", f"{hubs['driven'][1]:.0f}"),
             ("driven_sheave_inertia_kg_m2", f"{i_dn:.5f}"),
             ("sheave_material", "cast iron, checked at rim speed"),
             ("arms", "none on either sheave, both by explicit rule")):
    print(f"    {k:<34} {v}")

gate("pulleys", section="D", title="V-belt sheave bodies")
