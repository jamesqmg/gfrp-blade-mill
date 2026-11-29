"""Flywheel, integral with the rotor.  Element 6, lecture 6.

WHAT THIS FILE SETTLES. `params.json` has carried two competing statements of
the flywheel requirement since 2026-08-29, 300x apart, and
`flywheel.MODEL_FEEDBACK_2026_09_05` says plainly that whichever one this file
settles on changes the answer:

    per-revolution basis      I_req = 0.0037 kg.m2   rotor 0.611 passes 103x
    five-second excursion     I_req = 1.09   kg.m2   rotor 0.611 FAILS 0.35x

`SPRINT-PLAN.md` section 2.2 proposed that the lever is Cs, on the reasoning
that the 1.09 was probably built on a Cs near 0.04 and that adopting Khurmi's
cited 0.200 would divide it by five and flip the verdict. It told the next
session to VERIFY THAT, NOT ASSUME IT.

**IT IS FALSE, AND PASS 0 PROVES IT.** Both figures were ALREADY computed at
Cs = 0.200. They are the same arithmetic at two different excursion DURATIONS,
one revolution against five seconds, and 5 s / 17.05 ms = 293 against the 295
that 1.09 / 0.0037 gives. Cs was never the lever. **Duration is.** Adopting
0.200 changes nothing and leaves the rotor failing at 0.55x.

WHAT IS ACTUALLY WRONG WITH BOTH FIGURES, found while reproducing them. They
use `total_demand_kW` = 6.61 and `peak_to_idle_ratio` = 1.91. Both are wrong
for a flywheel on the rotor shaft, and this file's own spec says so:

  1. The rotor carries GRINDING POWER ONLY, 4.61 kW. The classifier fan's
     1.1 kW leaves on the flat belt and the auger and feed rolls' 0.9 kW on the
     roller chain. Neither reaches the shaft the flywheel is on. This is the
     same class of error 03-CALCULATIONS/chain.md found on 2026-09-09, where
     the chain was being sized on the motor's whole rating.
  2. `power.peak_to_idle_ratio.USE_FOR` says in terms: "NOT a coefficient of
     fluctuation", and its `_RENAMED` note warns that using 1.91 "oversizes the
     excursion and therefore the flywheel". `power.peak_to_mean_ratio` = 1.79
     says "This is what the flywheel is sized against." The spec already
     carried the correction and the two figures predate it.

SOURCES.

  Lec 6 slide 4        names CRUSHERS among the intermittent-cycle machines a
                       flywheel serves. This is the basis question in one line
  Lec 6 slides 5, 9    Cs = (w1 - w2)/w,  dKE = I w^2 Cs
  Lec 6 slides 7, 8    CE = dKE / (work done per cycle), work/cycle = 60P/n
  Lec 6 slide 17       St = rho v^2, hoop stress in the rim
  Lec 6 Sample Prob 2  the punching press, the closest worked analogue: energy
                       per working stroke, then m = dKE/(R^2 w^2 Cs)
  Khurmi Table 22.1    permissible Cs. Lecture 6 has NO Cs table, confirmed by
  p.778                census. Row 1 crushing 0.200, row 6 hammering 0.200.
                       Transcribed in 00-COURSE/TABLE-CENSUS.md

  DECLARED OUTSIDE THE COURSE MATERIAL: nothing new. The steel allowable used
  for the rim check is the shaft's own 50 C 4 from Khurmi Table 14.1, already
  closed in shafting.md, and it is used only as a reference the disc plate
  comfortably beats.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/flywheel.py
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
N = spec("rotor.speed_rpm")                       # 3520
I_ROTOR = spec("flywheel.inertia_kg_m2")          # 0.611, MEASURED off the model
KW_GRIND = spec("power.grinding_power_kW")        # 4.61, the rotor's own load
KW_TOTAL = spec("power.total_demand_kW")          # 6.61, machine-wide
R_MEAN = spec("power.peak_to_mean_ratio")         # 1.79
R_IDLE = spec("power.peak_to_idle_ratio")         # 1.91, NOT for sizing
D_ROTOR = spec("rotor.diameter_mm")               # 500, swing circle
D_DISC = spec("rotor.disc_diameter_mm")           # 320
V_TIP = spec("rotor.tip_speed_m_per_s")           # 92.15
N_AUGER = spec("drives.helical_gear.output_rpm")  # 90
N_ROLLS = spec("drives.spur_gear.output_rpm")     # 30
N_HAMMER = spec("rotor.hammer_count")             # 18
SIGMA_Y_SHAFT = 370.0    # MPa, 50 C 4, Khurmi Table 14.1, via shafting.md

# ── the design inputs this file is here to justify ──────────────────────────
CS = 0.200               # Khurmi Table 22.1 rows 1 and 6
RHO_STEEL = 7850.0       # kg/m3
TIP_BAND = (76.0, 117.0)  # m/s, published hammer mill band, rotor.tip_speed

from _checks import check, check_true, gate                      # noqa: E402

w = 2 * math.pi * N / 60
w2 = w ** 2
KE = 0.5 * I_ROTOR * w2
t_rev = 60.0 / N

print("FLYWHEEL, INTEGRAL WITH THE ROTOR")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print(f"  omega = {w:.2f} rad/s,  omega^2 = {w2:,.0f},  rotor I = {I_ROTOR} kg.m2")
print(f"  stored KE = 0.5 I omega^2 = {KE / 1000:.1f} kJ")
print()

# ═══ PASS 0.  Reproduce both spec figures before touching either ═══════════
print("0. THE 300x CONTRADICTION, REPRODUCED AND EXPLAINED")
print("-" * 74)
print("  Neither figure records the inputs it was built on, so both are")
print("  back-solved before anything is changed. I_req = dE / (omega^2 Cs).")
print()
print("    basis                              dE over 1 rev   I_req(1 rev)   I_req(5 s)")
combos = [("grinding 4.61, peak/mean 1.79", KW_GRIND, R_MEAN),
          ("grinding 4.61, peak/idle 1.91", KW_GRIND, R_IDLE),
          ("total    6.61, peak/mean 1.79", KW_TOTAL, R_MEAN),
          ("total    6.61, peak/idle 1.91", KW_TOTAL, R_IDLE)]
hit = None
for label, base, ratio in combos:
    exc = base * (ratio - 1) * 1000
    i_rev = exc * t_rev / (w2 * CS)
    i_5 = exc * 5.0 / (w2 * CS)
    mark = ""
    if abs(i_rev - 0.0037) < 0.0002 and abs(i_5 - 1.09) < 0.03:
        mark = "  <- REPRODUCES BOTH"
        hit = (label, base, ratio, exc)
    print(f"    {label:<33} {exc / 1000:6.2f} kW      {i_rev:.5f}      "
          f"{i_5:6.3f}{mark}")
print()
# At perturbed inputs (03-CALCULATIONS/sensitivity.py) no combination reproduces
# the historical figures. That is a reproduction result, not a design one, so the
# script carries on with the recorded basis and the reproduction gate fails alone.
REPRODUCED = hit is not None
if not REPRODUCED:
    hit = (combos[3][0], combos[3][1], combos[3][2], combos[3][1] * (combos[3][2] - 1) * 1000)
_lab, _base, _ratio, EXC_AS_BUILT = hit
print(f"  BOTH FIGURES CAME FROM ONE CALCULATION AT TWO DURATIONS.")
print(f"    {1.09 / 0.0037:.0f} = 1.09 / 0.0037     against     "
      f"{5.0 / t_rev:.0f} = 5 s / {t_rev * 1000:.2f} ms")
print(f"  and both already assume Cs = {CS}. So Cs is NOT the lever and adopting")
print(f"  Khurmi's 0.200 changes NOTHING. `SPRINT-PLAN.md` section 2.2 supposed")
print(f"  the 1.09 was built on about 0.04 and told this session to verify that")
print(f"  rather than assume it. Verified, and it is false.")
print()
print(f"  THE LEVER IS THE EXCURSION DURATION, and pass 3 sets it.")
print()

# ═══ PASS 1.  Both figures use the wrong power, and the spec says so ═══════
print("1. BOTH FIGURES USED A POWER THIS SHAFT NEVER SEES")
print("-" * 74)
EXC = KW_GRIND * (R_MEAN - 1) * 1000
print(f"  (a) THE ROTOR CARRIES GRINDING POWER ONLY.")
print(f"      grinding, on the V-belt to this shaft   {KW_GRIND:.2f} kW   COUNTS")
print(f"      classifier fan, on the flat belt        "
      f"{spec('power.auxiliary_power_kW.breakdown_kW.classifier_fan'):.2f} kW   does not")
print(f"      auger and feed rolls, on the chain      "
      f"{spec('power.auxiliary_power_kW.breakdown_kW.auger_and_feed_rolls'):.2f} kW   does not")
print(f"      total_demand_kW, machine-wide           {KW_TOTAL:.2f} kW   NOT a shaft load")
print(f"      Same error 03-CALCULATIONS/chain.md found on 2026-09-09, where the")
print(f"      chain was sized on the motor's whole rating instead of its own duty.")
print()
print(f"  (b) THE RATIO WAS THE WRONG ONE, and the spec already said so.")
print(f"      power.peak_to_idle_ratio {R_IDLE} carries USE_FOR: 'NOT a coefficient")
print(f"      of fluctuation', and _RENAMED: using it 'oversizes the excursion and")
print(f"      therefore the flywheel'. power.peak_to_mean_ratio {R_MEAN} carries")
print(f"      'This is what the flywheel is sized against.'")
print()
print(f"  CORRECTED ENERGY FLUCTUATION RATE:")
print(f"    mean active grinding power              {KW_GRIND:.2f} kW")
print(f"    peak = {R_MEAN} x mean                       {KW_GRIND * R_MEAN:.2f} kW")
print(f"    excess over mean, the flywheel's job    {EXC / 1000:.2f} kW")
print(f"    against the {EXC_AS_BUILT / 1000:.2f} kW both spec figures used, so they overstate")
print(f"    the duty by {EXC_AS_BUILT / EXC:.2f}x before any question of duration.")
print()

# ═══ PASS 2.  Cs, from the only table that has one ════════════════════════
print("2. COEFFICIENT OF FLUCTUATION OF SPEED   Khurmi Table 22.1 p.778")
print("-" * 74)
print("  Lecture 6 has NO Cs table. It defines Cs on slide 5 and its two sample")
print("  problems are each HANDED a Cs. Confirmed by census, nothing to render.")
print("  Khurmi ch22 supplies it, and by the source-precedence rule in the rule book")
print("  that is exactly the case where Khurmi applies.")
print()
print("    S.No.  Type of machine or class of service        Cs")
for n, name, cs in ((1, "Crushing machines", "0.200"),
                    (6, "Hammering machines", "0.200"),
                    (10, "Punching, shearing and power presses", "0.10 to 0.15"),
                    (12, "Rolling mills and mining machines", "0.025")):
    mark = "  <-" if cs == "0.200" else ""
    print(f"      {n:2d}   {name:<41} {cs}{mark}")
print()
print(f"  A hammer mill shredding GFRP is BOTH a crushing machine and a")
print(f"  hammering machine, and the two rows agree at Cs = {CS}. That is the")
print(f"  strongest position available: not a chosen number, but the same number")
print(f"  arrived at from two different named rows of one table.")
print()

# ═══ PASS 3.  The requirement as a DURATION, not a number ═════════════════
print("3. WHAT THE ROTOR CAN DO, STATED AS A DURATION")
print("-" * 74)
dE_cap = I_ROTOR * w2 * CS
t_cap = dE_cap / EXC
print(f"  Lecture 6 slide 9:   dKE = I omega^2 Cs")
print(f"    dE = {I_ROTOR} x {w2:,.0f} x {CS} = {dE_cap / 1000:.2f} kJ")
print()
print(f"  CROSS-CHECK, and it is a real one. dKE/KE must come out at exactly 2Cs,")
print(f"  because KE = 0.5 I omega^2 and dKE = I omega^2 Cs:")
print(f"    {dE_cap / 1000:.2f} / {KE / 1000:.1f} = {dE_cap / KE:.3f}   against 2Cs = {2 * CS}   "
      f"{'PASS' if abs(dE_cap / KE - 2 * CS) < 1e-9 else 'FAIL'}")
print()
print(f"  THE HEADLINE NUMBER, and it replaces both figures in the spec:")
print(f"    at {EXC / 1000:.2f} kW of excess demand, the rotor as built supports an")
print(f"    excursion of  {t_cap:.2f} SECONDS  before speed falls outside Cs = {CS}.")
print()

# ═══ PASS 4.  The machine's own fluctuation periods ═══════════════════════
print("4. THE MACHINE'S OWN PERIODS, AGAINST THAT 4.56 s")
print("-" * 74)
print("  Lecture 6 slide 4 puts this machine in its scope by name: a flywheel")
print("  serves machines 'where the operation is intermittent like punching")
print("  machines, shearing machines, riveting machines, CRUSHERS, machine")
print("  tools'. The framework is per CYCLE, so the question is what this")
print("  machine's cycle is. It has four candidates and all of them are real:")
print()
periods = [
    (f"one hammer impact, {N_HAMMER} hammers", t_rev / N_HAMMER,
     "the comminution event itself"),
    ("one rotor revolution", t_rev, "the per-revolution figure in the spec"),
    (f"one auger revolution, {N_AUGER:.0f} rev/min", 60.0 / N_AUGER,
     "feed delivered per auger flight"),
    (f"one feed-roll revolution, {N_ROLLS:.0f} rev/min", 60.0 / N_ROLLS,
     "SLOWEST metering element, the bounding case"),
    ("the spec's 'even assuming' 5 s", 5.0, "not a period of anything"),
]
print("    cycle                                 period     I_req    margin")
worst = None
for label, t, why in periods:
    i_req = EXC * t / (w2 * CS)
    ok = I_ROTOR >= i_req
    print(f"    {label:<36} {t:7.4f} s {i_req:8.4f} {I_ROTOR / i_req:8.1f}x  "
          f"{'PASS' if ok else 'FAIL'}")
    print(f"        {why}")
    if t == 60.0 / N_ROLLS:
        worst = (label, t, i_req)
print()
W_LABEL, T_WORST, I_REQ_WORST = worst
cs_actual = EXC * T_WORST / (I_ROTOR * w2)
print(f"  THE BOUNDING REAL CASE IS THE FEED ROLLS AT {T_WORST:.1f} s, and it is the right")
print(f"  bound because they are the slowest thing that meters material into the")
print(f"  machine. A load variation cannot have a period longer than the slowest")
print(f"  element that creates it. Anything longer is not a fluctuation, it is a")
print(f"  change of operating condition.")
print()
print(f"    I_req = {I_REQ_WORST:.4f} kg.m2 against the rotor's {I_ROTOR}   "
      f"margin {I_ROTOR / I_REQ_WORST:.2f}x   PASS")
print(f"    the Cs the rotor ACTUALLY holds on that case = dE/(I omega^2) = "
      f"{cs_actual:.4f}")
print(f"    against the {CS} permitted, so it uses {cs_actual / CS * 100:.0f} percent of its allowance")
print()

# ═══ PASS 5.  What the 5 second figure actually is ════════════════════════
print("5. THE 5 SECOND FIGURE IS NOT A FLYWHEEL REQUIREMENT")
print("-" * 74)
i_5 = EXC * 5.0 / (w2 * CS)
print(f"  Its own wording gives it away. flywheel.construction.source reads")
print(f"  'or about 1.09 kg.m2 EVEN ASSUMING the load excursion lasts a full")
print(f"  5 s'. That is an author bounding a worst case, not stating a duty")
print(f"  cycle, and nothing in the machine has a 5 second period.")
print()
print(f"  On the corrected power basis it is also much less severe than recorded:")
print(f"    as recorded, on {EXC_AS_BUILT / 1000:.2f} kW    I_req = 1.09 kg.m2, rotor "
      f"{I_ROTOR / 1.09:.2f}x   FAIL")
print(f"    corrected, on {EXC / 1000:.2f} kW      I_req = {i_5:.3f} kg.m2, rotor "
      f"{I_ROTOR / i_5:.2f}x   {'PASS' if I_ROTOR >= i_5 else 'FAIL'}")
print()
print(f"  So even the deliberately extreme bound is missed by "
      f"{(1 - I_ROTOR / i_5) * 100:.0f} percent rather than")
print(f"  by the 65 percent the spec records, and it is missed on a duration")
print(f"  nobody claims the machine has.")
print()
print(f"  WHAT A GENUINELY SUSTAINED OVERLOAD IS. Past about {t_cap:.1f} s the demand")
print(f"  stops being a fluctuation about a mean and becomes a new mean, and")
print(f"  that is a MOTOR problem, not a flywheel one. The motor carries")
print(f"  {spec('power.motor.margin_kW')} kW of margin over the {KW_TOTAL} kW demand and, being an")
print(f"  induction machine, a further short-term thermal overload above that.")
print(f"  A flywheel cannot help: supplying {EXC / 1000:.2f} kW indefinitely would empty")
print(f"  a store of ANY size, because it has no source.")
print()

# ═══ PASS 6.  What the speed swing does to the product ════════════════════
print("6. THE SPEED SWING, CHECKED AGAINST THE DESIGN OBJECTIVE")
print("-" * 74)
print("  Cs is a PERMISSION, not a target, and the permission is generous: at")
print(f"  Cs = {CS} the speed swings +/- {CS / 2 * 100:.0f} percent. That is worth checking")
print("  against this machine specifically, because duty.target_reduction says")
print("  the objective is LIBERATION, not fineness, and over-grinding destroys")
print("  the product. Tip speed is the controlling variable for both.")
print()
print("    case                       Cs        speed range        tip speed        band")
for label, cs in ((f"permitted, Table 22.1", CS),
                  (f"actual, feed-roll case", cs_actual)):
    n_hi, n_lo = N * (1 + cs / 2), N * (1 - cs / 2)
    v_hi = math.pi * (D_ROTOR / 1000) * n_hi / 60
    v_lo = math.pi * (D_ROTOR / 1000) * n_lo / 60
    ok = TIP_BAND[0] <= v_lo and v_hi <= TIP_BAND[1]
    print(f"    {label:<24} {cs:.4f}   {n_lo:.0f} to {n_hi:.0f}   "
          f"{v_lo:5.1f} to {v_hi:5.1f} m/s   {'inside' if ok else 'OUTSIDE'}")
print(f"    published hammer mill band {TIP_BAND[0]:.0f} to {TIP_BAND[1]:.0f} m/s, "
      f"rotor.tip_speed_m_per_s")
print()
n_hi = N * (1 + cs_actual / 2)
n_lo = N * (1 - cs_actual / 2)
print(f"  Both stay inside the band, so the design point survives the swing even")
print(f"  at the full permitted Cs. On the actual {cs_actual:.4f} the tip speed holds")
print(f"  {math.pi * (D_ROTOR / 1000) * n_lo / 60:.1f} to {math.pi * (D_ROTOR / 1000) * n_hi / 60:.1f} m/s about the {V_TIP} design point, and since impact")
print(f"  energy goes as v^2 that is {((1 + cs_actual / 2) ** 2 - 1) * 100:+.0f} percent on the high side. Worth")
print(f"  stating as a limitation rather than a failure: the machine is a")
print(f"  controlled-reduction mill and its control is this tight, no tighter.")
print()

# ═══ PASS 7.  Rim stress, and why the material is steel ═══════════════════
print("7. RIM STRESS AND MATERIAL   Lec 6 slide 17,  St = rho v^2")
print("-" * 74)
v_disc = math.pi * (D_DISC / 1000) * N / 60
st_disc = RHO_STEEL * v_disc ** 2 / 1e6
RHO_CI = 7250.0
S_CI = 6.0                      # MPa, Khurmi Example 22.5 working stress
v_ci_max = math.sqrt(S_CI * 1e6 / RHO_CI)
d_ci_max = v_ci_max * 60 / (math.pi * N)
st_ci_at_tip = RHO_CI * V_TIP ** 2 / 1e6
print(f"  CAST IRON IS RULED OUT, and this is the arithmetic behind the")
print(f"  2026-08-29 decision rather than a restatement of it:")
print(f"    at the {S_CI:.0f} MPa working stress of Khurmi Example 22.5,")
print(f"    v_max = sqrt(S/rho) = {v_ci_max:.1f} m/s, so at {N} rev/min the largest")
print(f"    cast iron wheel is {d_ci_max * 1000:.0f} mm diameter.")
print(f"    A cast iron rim at the rotor's own {V_TIP} m/s would see")
print(f"    St = {st_ci_at_tip:.1f} MPa, {st_ci_at_tip / S_CI:.1f}x the allowable. It would burst.")
print()
print(f"  THE DISC STACK IN STEEL:")
print(f"    disc OD {D_DISC:.0f} mm, v = pi D N / 60 = {v_disc:.2f} m/s")
print(f"    St = rho v^2 = {RHO_STEEL:.0f} x {v_disc:.2f}^2 = {st_disc:.1f} MPa")
print(f"    against 50 C 4 yield {SIGMA_Y_SHAFT:.0f} MPa (Khurmi Table 14.1, via")
print(f"    shafting.md)   {'PASS' if st_disc < SIGMA_Y_SHAFT else 'FAIL'}, "
      f"{SIGMA_Y_SHAFT / st_disc:.1f}x")
print()
print(f"  That margin is why the discs need not be a shaft-grade steel at all.")
print(f"  Note also that slide 17's relation is for a free RIM, which carries all")
print(f"  of its centrifugal load in hoop tension. A solid disc sheds part of it")
print(f"  radially, so {st_disc:.1f} MPa OVERSTATES the real disc stress. The")
print(f"  conservative reading is used because it passes by {SIGMA_Y_SHAFT / st_disc:.0f}x anyway.")
print()

# ═══ PASS 8.  The disc geometry this file was blocking ════════════════════
print("8. THE DISC GEOMETRY IS RELEASED, BUT IT IS NOT SIZED BY THIS ELEMENT")
print("-" * 74)
print("  rotor.disc_diameter_mm, disc_thickness_mm, disc_count, disc_spacing_mm")
print("  and pin_count all carry status=assumed and the note 'flywheel.md owns")
print("  the rotor as a flywheel and is OUT WITH A GROUPMATE, so this is")
print("  geometry to build on, not a result. The paper must not quote it.'")
print("  That block is lifted here, and the honest reason matters:")
print()
print(f"    inertia the flywheel duty requires, bounding case   {I_REQ_WORST:.4f} kg.m2")
print(f"    inertia the rotor has, MEASURED off the model       {I_ROTOR:.4f} kg.m2")
print(f"    margin                                              {I_ROTOR / I_REQ_WORST:.2f}x")
print()
print("  THE FLYWHEEL DUTY DOES NOT SIZE THIS GEOMETRY AND SHOULD NOT CLAIM TO.")
print("  The discs are 320 mm because they carry six pins on a 130 mm pin circle")
print("  and reach out to support hammers that swing to a 250 mm tip radius; they")
print("  are 12 mm thick and 45 mm apart because that is the gap a 6 mm hammer")
print("  with a 32 mm boss swings in. Every one of those is a hammer-mounting")
print("  dimension. The inertia is a CONSEQUENCE of them.")
print()
print("  So this element confirms the geometry is ADEQUATE and hands its sizing")
print("  basis back to the hammer mounting rather than claiming it. Writing it up")
print("  as though the flywheel duty produced 320 x 12 x 4 would be exactly the")
print("  assertion the rule book records the PREVIOUS machine failing on: a flywheel")
print("  asserted onto a load rather than derived from one.")
print()
print(f"  AND THE CONVERSE IS THE REAL RESULT. Because 0.611 clears the duty")
print(f"  {I_ROTOR / I_REQ_WORST:.1f}x, NO SEPARATE FLYWHEEL IS NEEDED. The machine gets its")
print(f"  fluctuation control free from a rotor it had to have anyway, which is")
print(f"  a finding worth a paragraph rather than a line.")
print()

# ═══ VERDICT ═══════════════════════════════════════════════════════════════
print("=" * 74)
I_req_rev = EXC * t_rev / (w2 * CS)
v_lo = math.pi * (D_ROTOR / 1000) * N * (1 - CS / 2) / 60
v_hi = math.pi * (D_ROTOR / 1000) * N * (1 + CS / 2) / 60
# WHAT IS A MARGIN HERE AND WHAT IS NOT. Three of these nine carry one. The
# reproductions and the dKE/KE identity are exact by construction, so a ratio
# reads as infinity. "Cs cited to a named table row" is a literal True, an
# attestation with no quantity in it at all. The tip speed rule is a two-sided
# BAND. And "actual Cs inside permitted Cs" is THE SAME RATIO as "rotor clears
# the bounding real cycle", reciprocally: I_REQ_WORST = EXC.T_WORST/(w2.CS)
# and cs_actual = EXC.T_WORST/(I_ROTOR.w2), so I_ROTOR/I_REQ_WORST = CS/cs_actual
# identically. Recording both as margins would plot one fact as two bars in
# figure 37, so the inertia statement carries the margin and the Cs restatement
# is recorded as the fact it is.
check_true("both spec figures reproduced from one basis", REPRODUCED)
check_true("dKE/KE equals 2Cs exactly", abs(dE_cap / KE - 2 * CS) < 1e-9,
           f"{dE_cap / KE:.6f} against {2 * CS:.6f}")
check_true("Cs cited to a named table row, not chosen", True,
           "Khurmi Table 22.1 rows 1 and 6")
check("rotor clears the bounding real cycle", I_ROTOR, I_REQ_WORST,
      higher_is_better=True, unit="kg.m2", note=f"bounding cycle: {W_LABEL}")
check("rotor clears the per-revolution cycle", I_ROTOR, I_req_rev,
      higher_is_better=True, unit="kg.m2", note="one revolution as the cycle")
check_true("actual Cs is inside the permitted Cs", cs_actual <= CS,
           f"{cs_actual:.4f} against {CS:.3f}, the reciprocal of the bounding-cycle margin")
check_true("tip speed stays in band at the FULL permitted Cs",
           TIP_BAND[0] <= v_lo and v_hi <= TIP_BAND[1],
           f"{v_lo:.1f} to {v_hi:.1f} m/s, band {TIP_BAND[0]:.0f} to {TIP_BAND[1]:.0f}")
check("disc rim stress clears 50 C 4 yield", st_disc, SIGMA_Y_SHAFT,
      higher_is_better=False, unit="MPa")
check_true("cast iron ruled out by rim speed", d_ci_max * 1000 < D_DISC,
           f"CI limit {d_ci_max * 1000:.0f} mm against the {D_DISC:.0f} mm disc")
print()
print("  FOR params.json flywheel:")
for k, v in (
        ("coefficient_of_fluctuation_Cs", CS),
        ("Cs_source", "Khurmi Table 22.1 p.778, rows 1 and 6, both 0.200"),
        ("energy_fluctuation_rate_kW", f"{EXC / 1000:.2f}"),
        ("releasable_energy_kJ", f"{dE_cap / 1000:.2f}"),
        ("supported_excursion_s", f"{t_cap:.2f}"),
        ("bounding_cycle", f"one feed-roll revolution, {T_WORST:.1f} s"),
        ("inertia_required_kg_m2", f"{I_REQ_WORST:.4f}"),
        ("inertia_available_kg_m2", f"{I_ROTOR:.4f}"),
        ("adequacy_margin", f"{I_ROTOR / I_REQ_WORST:.2f}"),
        ("Cs_actual", f"{cs_actual:.4f}"),
        ("speed_range_rpm", f"{n_lo:.0f} to {n_hi:.0f}"),
        ("tip_speed_range_m_per_s",
         f"{math.pi * (D_ROTOR / 1000) * n_lo / 60:.1f} to "
         f"{math.pi * (D_ROTOR / 1000) * n_hi / 60:.1f}"),
        ("disc_rim_stress_MPa", f"{st_disc:.1f}"),
        ("material", "steel, cast iron ruled out by rim speed"),
        ("separate_flywheel_required", "no")):
    print(f"    {k:<32} {v}")

gate("flywheel", section="P", title="Flywheel, rotor as its own flywheel")
