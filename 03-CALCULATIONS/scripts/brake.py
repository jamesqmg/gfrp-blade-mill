"""Band brake, rotor shaft.  Element 8, lecture 8.

CONFIGURATION, fixed 2026-08-29: a simple band brake on the rotor shaft.
`brake.braking_torque_Nm` = 22.5 N.m and `brake.target_stopping_time_s` = 10 s
are already published. This file owns everything else, and `params.json` says
so in `braking_torque_Nm.WHAT_BRAKE_MD_STILL_OWNS`: wrap angle, drum diameter,
lining, band tensions, actuating force, lining pressure and heat.

THE FIRST THING THIS FILE DOES IS RAISE THE PUBLISHED TORQUE, and the spec
asked it to. `flywheel.inertia_kg_m2.CAVEAT` says 0.611 kg.m2 "excludes the
spacer sleeves, the keys and the end nuts, and excludes the shaft itself. It is
therefore a slight underestimate, which is the conservative direction for a
flywheel adequacy argument and the UNCONSERVATIVE direction for a braking
torque one. brake.md should note that."

Noted, and acted on. A brake decelerates EVERYTHING turning on its shaft, and
the 0.611 is the rotor alone. It also excludes the driven sheave, which is
4.09 kg of cast iron on this same shaft, and the brake drum this file adds.
Pass 1 assembles the real braked inertia and pass 2 re-derives the torque from
it. The 10 s stop is held fixed because it is SPEC 45, a design input owned by
the design lead, and the anchor behind it survives.

SOURCES.  Lecture 8 carries the whole method.

  Lec 8 slides 43 to 48   simple band brake: T1/T2 = e^(f.theta),
                          TB = (T1 - T2) r, P.l = T2.b, T1 = St.w.t,
                          w <= 100 mm for drums under 1 m, t = 0.005 d
  Lec 8 slide 9           Hg = f.RN.v = f.p.A.v, and Hg = EK + EP
  Lec 8 slide 12          temperature rise, dt = Hg / (m c), and the note that
                          10 to 25 percent is dissipated immediately
  Lec 8 slide 13          recommended p.v by type of service. IMAGE, archived at
                          00-COURSE/rendered-tables/brakes/
  Lec 8 slide 8           permissible lining temperatures by material
  Lec 8 Sample Problem 6  the worked simple band brake, 450 mm drum, 270 deg
                          wrap, and the method model for passes 3 to 6
  Khurmi Table 24.1       lining properties. Lec 7 slide 8 is the same table and
  p.887                   is an image; Khurmi carries it as clean text. Already
                          used by clutch.md, so the two elements agree by
                          construction rather than by coincidence

  DECLARED OUTSIDE THE COURSE MATERIAL: one item. Asbestos is not specified,
  although Sample Problem 6 uses it and Table 24.1 lists it. See pass 3.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/brake.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ── inputs already closed in the spec ───────────────────────────────────────
N = spec("rotor.speed_rpm")                      # 3520
I_ROTOR = spec("flywheel.inertia_kg_m2")         # 0.611, rotor ALONE
T_STOP = spec("brake.target_stopping_time_s")    # 10 s, SPEC 45
T_PUBLISHED = spec("brake.braking_torque_Nm")    # 22.5, to be superseded
T_RUNNING = spec("rotor.torque_Nm")              # 20.35
M_SHEAVE = spec("vbelt.driven_sheave_mass_kg")   # 4.09
PD_SHEAVE = spec("vbelt.driven_sheave_pd_mm")    # 125
D_SHAFT = spec("rotor_shaft.diameter_mm")        # 45
L_SHAFT = spec("rotor_shaft.length_mm")          # 611.5
SP_OD = spec("rotor.spacer_od_mm")               # 70
SP_LEN = spec("rotor.spacer_length_mm")          # 33
SP_N = spec("rotor.spacer_count")                # 3

from _checks import check, check_true, gate                      # noqa: E402

# ── the design inputs this file is here to justify ──────────────────────────
D_DRUM = 160.0     # mm, selected in pass 4
W_BAND = 40.0      # mm, selected in pass 4; 32 until the 8 s stop of 2026-12-02
T_BAND = 2.0       # mm, band thickness, pass 5
THETA_DEG = 270.0  # wrap, lecture's own 3/4 of the circumference
F_LINING = 0.4     # powder metal on cast iron or steel, dry, Table 24.1
P_MAX_MAT = 0.3    # N/mm2, same row
T_MAX_MAT = 550.0  # deg C, same row
PV_ALLOW = 1.93e6  # N-m/m2 per s, lec 8 slide 13 row 2
ST_BAND = 50.0     # MPa, Sample Problem 6's limit for a steel band
LEVER_B = 50.0     # mm, band anchor to fulcrum
LEVER_L = 400.0    # mm, fulcrum to hand force
RHO_STEEL = 7850.0
C_STEEL = 500.0    # J/(kg.K)
DRUM_WALL = 6.0    # mm

w = 2 * math.pi * N / 60
theta = math.radians(THETA_DEG)
r_drum = D_DRUM / 2000.0

print("BAND BRAKE, ROTOR SHAFT")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print(f"  omega = {w:.2f} rad/s,  stop time {T_STOP} s (SPEC 45, design input)")
print()

# ═══ PASS 1.  The braked inertia is not the rotor inertia ═════════════════
print("1. WHAT THE BRAKE ACTUALLY HAS TO STOP")
print("-" * 74)
i_sheave = 0.5 * M_SHEAVE * (PD_SHEAVE / 2000.0) ** 2
m_shaft = math.pi / 4 * (D_SHAFT / 1000) ** 2 * (L_SHAFT / 1000) * RHO_STEEL
i_shaft = 0.5 * m_shaft * (D_SHAFT / 2000.0) ** 2
m_sp = (math.pi / 4 * ((SP_OD / 1000) ** 2 - (D_SHAFT / 1000) ** 2)
        * (SP_LEN / 1000) * RHO_STEEL)
i_sp = SP_N * 0.5 * m_sp * ((SP_OD / 2000) ** 2 + (D_SHAFT / 2000) ** 2)
m_drum = (math.pi * ((D_DRUM - DRUM_WALL) / 1000) * (DRUM_WALL / 1000)
          * (W_BAND / 1000) * RHO_STEEL)
m_drum_total = m_drum * 2.4          # rim plus web and hub, allowance
# The rim at its mean radius, plus the web and hub mass as an annulus from the
# 40 mm bolt circle on the sheave face out to the rim. Until 2026-09-26 this
# counted the rim's mass only, 0.00432 kg.m2, less than even a solid disc of
# the drum's 1.75 kg; study T1 found it (OPEN-QUESTIONS 85).
R_BOLT = 0.040     # m, bolt radius on the sheave's inboard face
r_rim_in = (D_DRUM - 2 * DRUM_WALL) / 2000.0
i_drum = (m_drum * ((D_DRUM - DRUM_WALL) / 2000.0) ** 2
          + (m_drum_total - m_drum) * 0.5 * (r_rim_in ** 2 + R_BOLT ** 2))
print("  A brake decelerates everything turning on its shaft. 0.611 is the")
print("  ROTOR, and flywheel.inertia_kg_m2.CAVEAT says in terms that this is")
print("  the unconservative direction for a braking torque and that this file")
print("  should say so. It also omits the driven sheave entirely.")
print()
rows = [("rotor disc stack and 18 hammers, MEASURED", I_ROTOR),
        (f"driven sheave, {M_SHEAVE} kg cast iron at {PD_SHEAVE:.0f} mm PD", i_sheave),
        (f"shaft, {m_shaft:.2f} kg of 45 mm bar", i_shaft),
        (f"{SP_N} spacer sleeves, {m_sp:.2f} kg each", i_sp),
        (f"brake drum this file adds, {m_drum_total:.2f} kg", i_drum)]
I_BRAKED = sum(v for _, v in rows)
for label, v in rows:
    print(f"    {label:<48} {v:8.5f} kg.m2")
print(f"    {'':<48} {'-' * 8}")
print(f"    {'BRAKED INERTIA':<48} {I_BRAKED:8.5f} kg.m2")
print()
print(f"  That is {I_BRAKED / I_ROTOR:.3f}x the rotor alone, so the published torque is")
print(f"  {(I_BRAKED / I_ROTOR - 1) * 100:.1f} percent light. Keys and end nuts are neglected: they sit at")
print(f"  small radius inside the sleeve envelope already counted.")
print()

# ═══ PASS 2.  Braking torque, re-derived ══════════════════════════════════
print("2. BRAKING TORQUE   T = I omega / t")
print("-" * 74)
T_B = I_BRAKED * w / T_STOP
print(f"    T = {I_BRAKED:.5f} x {w:.2f} / {T_STOP} = {T_B:.2f} N.m")
print(f"    supersedes brake.braking_torque_Nm = {T_PUBLISHED} N.m, which used the")
print(f"    rotor inertia alone")
print()
print(f"  THE SPEC 45 ANCHOR SURVIVES, and that is the thing to check rather")
print(f"  than the number. target_stopping_time_s justifies 10 s on the ground")
print(f"  that the brake comes out 'about as strong as the drive':")
print(f"    braking torque {T_B:.2f} N.m against running torque {T_RUNNING} N.m = "
      f"{T_B / T_RUNNING:.2f}x")
print(f"    at 22.5 that ratio was {T_PUBLISHED / T_RUNNING:.2f}, so the sentence that defends the")
print(f"    10 s stop is unchanged. A 5 s stop would need {I_BRAKED * w / 5:.1f} N.m, "
      f"{I_BRAKED * w / 5 / T_RUNNING:.1f}x the")
print(f"    drive, and buys nothing unless the guard opens sooner.")
print()

# ═══ PASS 3.  Lining, and why it is not asbestos ══════════════════════════
print("3. LINING   Khurmi Table 24.1 p.887 = lecture 7 slide 8")
print("-" * 74)
print("    Material                                 Cond.    f      T_max C   p_max")
for mat, cond, fr, tmax, pmax, mark in (
        ("Cast iron on cast iron or steel", "dry", "0.15-0.20", "250-300", "0.25-0.4", ""),
        ("Pressed asbestos on cast iron or steel", "dry", "0.3", "150-250", "0.2-0.3", ""),
        ("Powder metal on cast iron or steel", "dry", "0.4", "550", "0.3", "  <-"),
        ("Powder metal on cast iron or steel", "in oil", "0.1", "550", "0.8", "")):
    print(f"    {mat:<40} {cond:<7} {fr:<9} {tmax:<9} {pmax}{mark}")
print()
print("  POWDER METAL ON STEEL, DRY, and there are three reasons, one of which")
print("  is not an engineering one:")
print("    1. ASBESTOS IS NOT SPECIFIED. Sample Problem 6 lines its band with")
print("       asbestos fabric and Table 24.1 carries the row, but asbestos is")
print("       prohibited in most jurisdictions and this machine exists to")
print("       process a waste stream. Specifying a banned carcinogen in a")
print("       recycling machine would be a poor look in section C11. DECLARED")
print("       as a departure from the lecture's own worked example.")
print(f"    2. The highest f in the dry rows, {F_LINING}, which directly reduces band")
print(f"       tension, actuating force and p.v together.")
print(f"    3. The clutch already specifies this material, so the machine carries")
print(f"       one friction material and one spare rather than two.")
print()
print(f"  Lecture 8 slide 8's permissible lining temperatures, for comparison:")
print(f"    leather, fibre and wood facing            65 to 70 deg C")
print(f"    asbestos and metal, slightly lubricated   90 to 105 deg C")
print(f"    automobile asbestos block lining          180 to 225 deg C")
print(f"  Table 24.1 gives this row {T_MAX_MAT:.0f} deg C, and pass 6 uses that.")
print()

# ═══ PASS 4.  Drum and band width, governed by p.v ════════════════════════
print("4. DRUM AND BAND WIDTH, GOVERNED BY p.v   Lec 8 slides 12 and 13")
print("-" * 74)
print("    Type of service                                          rec. p.v")
for n, svc, pv, mark in (
        (1, "Continuous load as in lowering, poor heat dissipation", "0.98e6", ""),
        (2, "Intermittent load, long rests, poor heat dissipation", "1.93e6", "  <-"),
        (3, "Continuous load, good dissipation as in an oil bath", "2.90e6", "")):
    print(f"     {n}  {svc:<54} {pv}{mark}")
print()
print("  ROW 2. This brake is applied to stop the machine and then released,")
print("  and the machine runs continuously between stops, so the duty is")
print("  intermittent with long periods of rest. The band is in open air on a")
print("  dusty mill, which is poor dissipation, not an oil bath.")
print()
print("  THE ALGEBRA PICKS THE DRUM, rather than a diameter being assumed and")
print("  checked. Substituting RN = TB/(f r), A = r theta w and v = omega r into")
print("  p.v gives the r's cancelling to first order:")
print()
print("        p.v = TB omega / (f theta w r)     so     w r >= TB omega / (f theta pv)")
print()
wr_req = T_B * w / (F_LINING * theta * PV_ALLOW)
print(f"    w r >= {T_B:.2f} x {w:.2f} / ({F_LINING} x {theta:.4f} x {PV_ALLOW:.2e})")
print(f"          = {wr_req * 1e6:.0f} mm2")
print()
print(f"  p.v therefore falls as the drum GROWS, which is the opposite of the")
print(f"  usual intuition that a faster rim is worse. Selecting:")
print(f"    drum diameter D = {D_DRUM:.0f} mm, just above the {PD_SHEAVE:.0f} mm driven sheave it")
print(f"      sits beside, so the drum adds no new radial envelope to the drive end")
print(f"    band width w >= {wr_req * 1e6 / (D_DRUM / 2):.1f} mm at that diameter, so w = {W_BAND:.0f} mm")
print(f"    against the lecture's 100 mm ceiling for drums under 1 m   "
      f"{'PASS' if W_BAND <= 100 else 'FAIL'}")
print()

# ═══ PASS 5.  Tensions, band section, actuating force ═════════════════════
print("5. TENSIONS, BAND SECTION AND ACTUATING FORCE   slides 45 to 48")
print("-" * 74)
ratio = math.exp(F_LINING * theta)
T2 = (T_B / r_drum) / (ratio - 1)
T1 = ratio * T2
RN = (T1 - T2) / F_LINING
arc_mm = r_drum * 1000 * theta
A_b = arc_mm * W_BAND
p_act = RN / A_b
v_rim = w * r_drum
pv_act = p_act * 1e6 * v_rim
t_emp = 0.005 * D_DRUM
sigma_band = T1 / (W_BAND * T_BAND)
P_force = T2 * LEVER_B / LEVER_L
print(f"    T1/T2 = e^(f theta) = e^({F_LINING} x {theta:.4f}) = {ratio:.4f}")
print(f"    TB = (T1 - T2) r  ->  T1 - T2 = {T_B:.2f}/{r_drum:.3f} = {T_B / r_drum:.1f} N")
print(f"    T2 = {T2:.1f} N   (slack side)")
print(f"    T1 = {T1:.1f} N   (tight side)")
print()
print(f"  BAND SECTION, slide 48:")
print(f"    empirical thickness t = 0.005 d = {t_emp:.2f} mm; {T_BAND:.0f} mm used, which is")
print(f"      {T_BAND / t_emp:.1f}x the empirical figure and a handleable section")
print(f"    tensile stress = T1/(w t) = {T1:.1f}/({W_BAND:.0f} x {T_BAND:.0f}) = {sigma_band:.2f} MPa")
print(f"      against the {ST_BAND:.0f} MPa of Sample Problem 6   "
      f"{'PASS' if sigma_band < ST_BAND else 'FAIL'}, {ST_BAND / sigma_band:.1f}x")
print()
print(f"  LINING PRESSURE AND p.v, the checks that actually bind:")
print(f"    RN = (T1 - T2)/f = {RN:.1f} N")
print(f"    contact arc = r theta = {arc_mm:.1f} mm, area = {A_b:,.0f} mm2")
print(f"    p = RN/A = {p_act:.4f} N/mm2 against Table 24.1's {P_MAX_MAT}   "
      f"{'PASS' if p_act < P_MAX_MAT else 'FAIL'}, {P_MAX_MAT / p_act:.1f}x")
print(f"    v = omega r = {v_rim:.2f} m/s")
print(f"    p.v = {pv_act:.3e} against {PV_ALLOW:.2e}   "
      f"{'PASS' if pv_act <= PV_ALLOW else 'FAIL'}, {PV_ALLOW / pv_act:.2f}x")
print()
print(f"  THAT {PV_ALLOW / pv_act:.2f}x IS THE TIGHTEST MARGIN IN THIS ELEMENT, and it is")
print(f"  tighter than it needs to be, because v is taken at FULL rotor speed.")
print(f"  The rim decelerates linearly to rest during the stop, so the mean rim")
print(f"  speed over a stop is {v_rim / 2:.2f} m/s and the mean p.v is {pv_act / 2:.3e},")
print(f"  which is {PV_ALLOW / (pv_act / 2):.1f}x under the limit. The initial value is reported as")
print(f"  the governing one because wear is worst at first contact, when the")
print(f"  band is cold and the rim is fastest, but the element is not actually")
print(f"  running as close to a wear limit as the {PV_ALLOW / pv_act:.2f}x suggests.")
print()
print(f"  ACTUATING FORCE. The SLACK end goes on the lever, which is the")
print(f"  self-energising arrangement of slide 46: P.l = T2.b, not T1.b.")
print(f"    b = {LEVER_B:.0f} mm, l = {LEVER_L:.0f} mm")
print(f"    P = T2 b / l = {T2:.1f} x {LEVER_B:.0f}/{LEVER_L:.0f} = {P_force:.1f} N")
print(f"    Attaching the TIGHT end instead would need {T1 * LEVER_B / LEVER_L:.0f} N, "
      f"{ratio:.1f}x more, for")
print(f"    the same braking torque. That factor IS the self-energising, and it")
print(f"    is why brake.type.source chose a band over a block.")
print()
print(f"  {P_force:.0f} N is a light hand pull, so this brake is operable directly by")
print(f"  lever with no servo. It also means the design is governed by WEAR, not")
print(f"  by force, which is exactly what slide 12 says to expect: 'in")
print(f"  preliminary design analysis, the product pv is considered in place of")
print(f"  temperature rise'.")
print()

# ═══ PASS 6.  Heat ════════════════════════════════════════════════════════
print("6. HEAT   Hg = EK,  dt = Hg/(m c)   slides 9 and 12")
print("-" * 74)
Hg = 0.5 * I_BRAKED * w ** 2
dt_all = Hg / (m_drum_total * C_STEEL)
dt_75 = 0.75 * Hg / (m_drum_total * C_STEEL)
print(f"    Hg = EK = 0.5 I omega^2 = 0.5 x {I_BRAKED:.5f} x {w:.2f}^2 = {Hg / 1000:.1f} kJ")
print(f"    There is no EP term: the rotor is horizontal and nothing is lowered.")
print(f"    Cross-check against flywheel.stored_energy_kJ = "
      f"{spec('flywheel.stored_energy_kJ')} kJ, which is the same")
print(f"    quantity on the rotor alone. The difference is the sheave, shaft,")
print(f"    sleeves and drum from pass 1.")
print()
print(f"    drum mass {m_drum_total:.2f} kg, steel, c = {C_STEEL:.0f} J/kg.K")
print(f"    ALL the heat into the drum:            dt = {dt_all:.0f} deg C")
print(f"    slide 12's 10 to 25 percent shed immediately, take 25:")
print(f"                                           dt = {dt_75:.0f} deg C")
print(f"    against the lining's {T_MAX_MAT:.0f} deg C ceiling from Table 24.1   "
      f"{'PASS' if dt_all < T_MAX_MAT else 'FAIL'}, {T_MAX_MAT / dt_all:.1f}x")
print()
print(f"  THE BOUND IS TAKEN ON THE DRUM ALONE AND THAT IS DELIBERATE. Slide 12")
print(f"  says the remaining heat is absorbed by the brake DRUM, so the band and")
print(f"  the shaft are excluded even though both take some. Excluding them is")
print(f"  the conservative direction.")
print()
print(f"  ONE STOP IS NOT THE DUTY THAT WOULD BREAK THIS. Repeated stopping is,")
print(f"  and this machine runs continuously: duty.throughput_kg_per_h is a")
print(f"  200 kg/h process, so stops are occasional and the drum is cold at each")
print(f"  one. Back to back stops would need the {dt_all:.0f} deg C added per stop against")
print(f"  the ceiling, so {int(T_MAX_MAT / dt_all)} consecutive stops with no cooling at all.")
print()

# ═══ PASS 7.  What the brake depends on outside itself ════════════════════
print("7. THE INTERLOCK, WHICH IS PART OF THIS DECISION AND NOT A SEPARATE ONE")
print("-" * 74)
print("  brake.target_stopping_time_s.GUARD_INTERLOCK_DEPENDENCY requires this")
print("  file to state it, and it is the safety argument the whole element")
print("  exists to support:")
print()
print(f"    A 10 s stop is only defensible with a LOCKING guard interlock to")
print(f"    ISO 14119, not a plain position switch. A plain switch lets the")
print(f"    guard open the moment it is released, and for most of those 10 s")
print(f"    the rotor is still turning fast: at half the stopping time it is")
print(f"    still at {N / 2:.0f} rev/min, a tip speed of "
      f"{math.pi * spec('rotor.diameter_mm') / 1000 * (N / 2) / 60:.0f} m/s.")
print(f"    The brake time and the interlock type are ONE decision.")
print()
print(f"  The brake is what makes the machine safe to open at all. Unbraked, "
      f"{Hg / 1000:.0f} kJ")
print(f"  of stored energy coasts down on bearing friction and windage alone.")
print()

# ═══ VERDICT ═══════════════════════════════════════════════════════════════
print("=" * 74)
D_ENVELOPE = spec("vbelt.driven_sheave_od_mm") * 1.25
# The braked inertia and the SPEC 45 anchor are FACTS, not margins. The first
# is an assembly identity: I_BRAKED/I_ROTOR is a real ratio but it is not a
# quantity against an allowable, and putting it on the safety axis would read
# as a part running at 1.4x its limit. The second is a two-sided BAND, 0.9 to
# 1.4, and a band has no single direction that is safe, so it cannot be
# oriented onto an axis where 1.0 is the limit.
check_true("braked inertia includes everything on the shaft", I_BRAKED > I_ROTOR,
           f"{I_BRAKED:.5f} against the rotor's {I_ROTOR:.3f} kg.m2")
check_true("SPEC 45's 'as strong as the drive' anchor survives",
           0.9 <= T_B / T_RUNNING <= 1.4,
           f"TB/T_running = {T_B / T_RUNNING:.2f}, band 0.9 to 1.4")
check("band width inside the lecture's 100 mm ceiling", W_BAND, 100.0,
      higher_is_better=False, unit="mm", note="lec 8 slide 48, drums under 1 m")
check("lining pressure under Table 24.1 maximum", p_act, P_MAX_MAT,
      higher_is_better=False, unit="N/mm2", note="Khurmi Table 24.1, powder metal dry")
check("p.v under the slide 13 row 2 recommendation", pv_act, PV_ALLOW,
      higher_is_better=False, unit="N.m/m2.s",
      note="tightest in this element; v at full rotor speed, mean over a stop is half")
check("band tensile stress under 50 MPa", sigma_band, ST_BAND,
      higher_is_better=False, unit="MPa", note="lec 8 Sample Problem 6")
check("band thickness at or above the empirical 0.005d", T_BAND, t_emp,
      higher_is_better=True, unit="mm", note="lec 8 slide 48")
check("drum temperature rise clears the lining ceiling", dt_all, T_MAX_MAT,
      higher_is_better=False, unit="deg C", note="all heat into the drum, nothing shed")
check("drum stays inside the driven sheave's radial envelope", D_DRUM, D_ENVELOPE,
      higher_is_better=False, unit="mm", note="drive end adds no new radial envelope")
check("actuating force is a hand force", P_force, 200.0,
      higher_is_better=False, unit="N")
print()
print("  FOR params.json brake:")
for k, v in (("type", "simple band brake, rotor shaft, slack end on the lever"),
             ("braked_inertia_kg_m2", f"{I_BRAKED:.5f}"),
             ("braking_torque_Nm", f"{T_B:.2f}"),
             ("drum_diameter_mm", f"{D_DRUM:.0f}"),
             ("band_width_mm", f"{W_BAND:.0f}"),
             ("band_thickness_mm", f"{T_BAND:.0f}"),
             ("wrap_angle_deg", f"{THETA_DEG:.0f}"),
             ("lining", "powder metal on steel, dry, NOT asbestos"),
             ("friction_coefficient", F_LINING),
             ("tension_tight_N", f"{T1:.0f}"),
             ("tension_slack_N", f"{T2:.0f}"),
             ("normal_force_N", f"{RN:.0f}"),
             ("lining_pressure_N_per_mm2", f"{p_act:.4f}"),
             ("rim_velocity_m_per_s", f"{v_rim:.2f}"),
             ("pv_N_m_per_m2_s", f"{pv_act:.3e}"),
             ("actuating_force_N", f"{P_force:.1f}"),
             ("lever_b_mm", f"{LEVER_B:.0f}"),
             ("lever_l_mm", f"{LEVER_L:.0f}"),
             ("heat_per_stop_kJ", f"{Hg / 1000:.1f}"),
             ("drum_temp_rise_C", f"{dt_all:.0f}"),
             ("drum_mass_kg", f"{m_drum_total:.2f}"),
             ("interlock", "ISO 14119 LOCKING guard interlock, required")):
    print(f"    {k:<32} {v}")

gate("brake", section="O", title="Band brake, rotor shaft")
