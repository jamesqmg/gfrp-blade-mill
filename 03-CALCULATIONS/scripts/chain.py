"""Roller chain drive, motor to countershaft.  Element 5, lecture 5.

ENGLISH UNITS THROUGHOUT, and that is deliberate. Eleven of the twelve lectures
in this course are SI. This one is not: it is derived from Faires and Black and
Adams, and its rating chart and rating tables are entered in horsepower, inches
and rev/min. A pitch read off Fig. 15-6 cannot be converted mid-derivation
without leaving the chart's own basis behind. Results are converted to SI at
the end, both figures side by side, and nowhere else.

WHAT THIS DRIVE ACTUALLY CARRIES, and it is not the motor rating. The chain
runs motor -> countershaft. Everything downstream of the countershaft is the
screw auger, through helical gears, and the counter-rotating feed rolls,
through spur gears. That whole slow-speed side is
power.auxiliary_power_kW.breakdown_kW.auger_and_feed_rolls = 0.9 kW. The
rotor's 4.61 kW leaves on the V-belt and the classifier fan's 1.1 kW on the
flat belt, and neither touches this chain.

  09-BRIEFS/src/chain.md line 40 says the calculation runs on 10 hp "since the
  motor frame is already standardised to that rating". That conflates the
  motor's RATING with the chain's TRANSMITTED power, and lecture 5 slide 24 is
  explicit: it is the transmitted horsepower that is multiplied by a service
  factor. The brief is superseded here. Decided 2026-09-09, see chain.md.

SOURCES.  Lecture 5 carries the whole method. Its two tables are live text and
are transcribed in 00-COURSE/rendered-tables/README.md; its chart and rating
tables are images and are archived as PNGs in 00-COURSE/rendered-tables/chain/.

  Lec 5 slide 24, Table 15-1        service factors, roller and silent chain
  Lec 5 slide 26                    standard pitches and the chain-number rule
  Lec 5 slide 27, Fig. 15-6 p.306   trial selection chart, read below
  Lec 5 slide 28, Appendix XVI      hp ratings by tooth count and rpm
  Lec 5 slide 31, Art. 15-8         maximum sprocket bore, Tmin = 4d/p + 5
  Lec 5 slides 7 to 10              D = p csc(180/T), K, C, Cave (Faires)
  Lec 5 slides 34 to 37             Sample Problem 1, the method model AND the
                                    validation case reproduced in pass 0

  DECLARED OUTSIDE THE COURSE MATERIAL, three items and no more:
    1. Motor shaft diameter 38 mm. IEC 60072-1 frame 132M, which is the frame
       a 7.5 kW 4-pole machine sits in. params.json already carries this gap
       as MOTOR_FRAME_NOT_CITED and OPEN-QUESTIONS 15. The bore check cannot
       be done without a shaft diameter, and this one GOVERNS the answer, so
       it is declared loudly rather than buried.
    2. Gear-train efficiency 0.94 for two gear stages at 0.97 each. Used only
       to show the selection is insensitive to it.
    3. Motor breakdown torque 2.5x rated, IEC 60034-12 design N. Used only in
       the jam case of pass 7, which is a check, not a sizing.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/chain.py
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
N1 = spec("drives.roller_chain.input_rpm")          # 1760 rev/min, motor
N2_TARGET = spec("drives.roller_chain.output_rpm")  # 440 rev/min, countershaft
RATIO = spec("drives.roller_chain.ratio")           # 4.0
KW_DOWNSTREAM = P["power"]["auxiliary_power_kW"]["breakdown_kW"][
    "auger_and_feed_rolls"]                          # 0.9 kW
T_MOT = P["power"]["motor"]["torque_Nm"]            # 40.7 N.m
KW_MOTOR = P["power"]["motor"]["rated_kW"]          # 7.5 kW

# ── declared outside the course material, see the docstring ─────────────────
D_SHAFT_MM = 38.0        # IEC 60072-1 frame 132M
ETA_GEARS = 0.94         # two gear stages at 0.97
BREAKDOWN = 2.5          # IEC 60034-12 design N

# ── the design inputs this file is here to justify ──────────────────────────
KS = 1.4                 # Table 15-1, roller chain, moderate shock, 24 hr/day
PITCH = 0.25             # in, chain No. 25, selected in pass 3
T1 = 31                  # teeth, selected in pass 4
HP_PER_KW = 1.0 / 0.7457
IN_TO_MM = 25.4

from _checks import check, check_true, gate                      # noqa: E402

# ── Appendix XVI, transcribed.  rows are tooth counts, cols are rev/min ─────
# Fig. XVI-1, No. 25, 1/4 in pitch, p.565.  Only the bracketing columns.
XVI_1 = {28: {1200: 1.38, 1800: 1.99},
         30: {1200: 1.49, 1800: 2.14},
         32: {1200: 1.60, 1800: 2.30}}
# Fig. XVI-3, No. 40, 1/2 in pitch, p.567.  For the durability note, pass 8.
XVI_3 = {20: {1200: 7.69, 1800: 11.1},
         21: {1200: 8.11, 1800: 11.7},
         22: {1200: 8.52, 1800: 12.3}}
# Fig. XVI-4, No. 50, 5/8 in pitch, p.568.  The validation case only, pass 0.
XVI_4 = {18: {1200: 13.4}, 19: {1200: 14.2}}


def interp(x, x0, x1, y0, y1):
    """Straight-line interpolation, written out so the arithmetic is visible."""
    return y0 + (x - x0) / (x1 - x0) * (y1 - y0)


def rating(table, teeth, rpm, lo_rpm=1200, hi_rpm=1800):
    """Rated hp, single strand, by interpolating teeth then rev/min."""
    rows = sorted(table)
    lo_t = max(t for t in rows if t <= teeth)
    hi_t = min(t for t in rows if t >= teeth)
    at_lo = (table[lo_t][lo_rpm] if lo_t == hi_t else
             interp(teeth, lo_t, hi_t, table[lo_t][lo_rpm], table[hi_t][lo_rpm]))
    at_hi = (table[lo_t][hi_rpm] if lo_t == hi_t else
             interp(teeth, lo_t, hi_t, table[lo_t][hi_rpm], table[hi_t][hi_rpm]))
    return interp(rpm, lo_rpm, hi_rpm, at_lo, at_hi), at_lo, at_hi


def pitch_dia(p_in, teeth):
    """D = p csc(180/T), lecture slide 7."""
    return p_in / math.sin(math.radians(180.0 / teeth))


print("ROLLER CHAIN DRIVE, MOTOR TO COUNTERSHAFT")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print(f"  ENGLISH UNITS.  hp, in, rev/min, fpm.  SI conversions at the end only.")
print()

# ═══ PASS 0.  Prove the tables are being read correctly ════════════════════
print("0. THE TABLE-READING IS VALIDATED BEFORE IT IS TRUSTED")
print("-" * 74)
print("  Appendix XVI is an image with no text layer, so every number below was")
print("  read off a rendered PNG by eye. Before using it, the same reading is")
print("  put through the lecture's own worked answer.")
print()
print("  Sample Problem 1, slides 34 to 37: 10 hp, 1200 rev/min, 24 hr/day")
print("  moderate shock, so design hp = 10 x 1.4 = 14 hp. The lecture selects")
print("  RC 50 and then reads '19-tooth sprocket' off Appendix XVI.")
print()
print(f"    Fig. XVI-4, No. 50, at 1200 rev/min")
print(f"      18 teeth   {XVI_4[18][1200]:5.1f} hp   short of 14")
print(f"      19 teeth   {XVI_4[19][1200]:5.1f} hp   clears 14")
_v = XVI_4[18][1200] < 14.0 <= XVI_4[19][1200]
print(f"    19 is the SMALLEST count that clears the design hp   "
      f"{'PASS' if _v else 'FAIL'}")
print()
print("  That is exactly why the lecture picks 19 and not 17 or 21, and it")
print("  reproduces his answer from the same PNG this file reads. The method")
print("  below is therefore reading the tables the way he does.")
print()

# ═══ PASS 1.  What the chain actually transmits ════════════════════════════
print("1. TRANSMITTED POWER, AND A CORRECTION TO THE BRIEF")
print("-" * 74)
kw_at_chain = KW_DOWNSTREAM / ETA_GEARS
hp_tx = KW_DOWNSTREAM * HP_PER_KW
hp_tx_loss = kw_at_chain * HP_PER_KW
print(f"  The countershaft's entire downstream load:")
print(f"    screw auger, through helical gears      ")
print(f"    counter-rotating feed rolls, through spur gears")
print(f"    power.auxiliary...auger_and_feed_rolls  {KW_DOWNSTREAM:.2f} kW"
      f"  = {hp_tx:.2f} hp")
print()
print(f"  NOT on this chain, and this is the whole correction:")
print(f"    rotor grinding power, on the V-belt     "
      f"{spec('power.grinding_power_kW'):.2f} kW")
print(f"    classifier fan, on the flat belt        "
      f"{P['power']['auxiliary_power_kW']['breakdown_kW']['classifier_fan']:.2f} kW")
print(f"    motor rating, which is the sum of all   {KW_MOTOR:.2f} kW = "
      f"{KW_MOTOR * HP_PER_KW:.2f} hp")
print()
print(f"  With the two gear stages at {ETA_GEARS:.2f} the chain must deliver "
      f"{kw_at_chain:.3f} kW = {hp_tx_loss:.2f} hp.")
print(f"  Both figures are carried below and pass 3 shows the selection does")
print(f"  not change between them, which matters because the {KW_DOWNSTREAM} kW is itself")
print(f"  a blanket allowance with WHO_OWNS_THE_REMAINDER still open in the spec.")
print()

# ═══ PASS 2.  Design horsepower ════════════════════════════════════════════
print("2. DESIGN HORSEPOWER   Table 15-1, lecture 5 slide 25")
print("-" * 74)
print("    Type of load          Roller 10 hr/day   Roller 24 hr/day")
print("    Uniform, average             1.0                1.2")
print("    Moderate shock               1.2               [1.4]")
print("    Heavy shock                  1.4                1.7")
print()
print("  ROW: moderate shock. The feed end of a hammer mill takes lumps of")
print("  pre-cut GFRP into a nip, so the load is neither uniform nor the heavy")
print("  shock of a reversing or impacting drive. The chain is on the FEED side,")
print("  not the rotor, and the rotor's impacts are isolated from it by the")
print("  V-belt on a separate shaft path.")
print("  COLUMN: 24 hr/day. duty.throughput is a continuous 200 kg/h process.")
print()
hp_design = hp_tx * KS
hp_design_loss = hp_tx_loss * KS
print(f"  Design hp = transmitted hp x Ks")
print(f"    on {KW_DOWNSTREAM} kW alone        {hp_tx:.2f} x {KS} = {hp_design:.2f} hp")
print(f"    with gear losses         {hp_tx_loss:.2f} x {KS} = {hp_design_loss:.2f} hp  <- carried forward")
print()

# ═══ PASS 3.  Trial chain from Fig. 15-6 ═══════════════════════════════════
print("3. TRIAL CHAIN   Fig. 15-6 p.306, lecture 5 slide 27")
print("-" * 74)
print("  Log-log, equivalent hp against rev/min of the small sprocket, one")
print("  curve per chain number. Read at 1760 rev/min, single strand, off")
print("  00-COURSE/rendered-tables/chain/fig15-6-trial-selection-p306.png:")
print()
FIG_156_AT_1760 = {"RC 25": 2.61, "RC 35": 5.46, "RC 40": 12.64}
for name, cap in FIG_156_AT_1760.items():
    mark = "  <- lowest curve that clears the design hp" if name == "RC 25" else ""
    print(f"    {name}   {cap:6.2f} hp{mark}")
print()
print(f"  {hp_design_loss:.2f} hp design falls below the RC 25 curve, so the trial chain is")
print(f"  RC 25, pitch 1/4 in, SINGLE STRAND. It also falls below RC 25 on the")
print(f"  {hp_design:.2f} hp figure, which is the insensitivity promised in pass 1.")
print()
print("  READ THE CHAIN NUMBER, slide 26: the left digits are the number of")
print("  eighths of an inch in the pitch and the right digit is 0 for usual")
print("  proportion with a roller, 1 for lightweight, 5 for ROLLERLESS BUSHING.")
print("  No. 25 is therefore a rollerless bushing chain. That is carried to")
print("  pass 8, because this machine's dust is abrasive and it matters.")
print()

# ═══ PASS 4.  Tooth count, and the check that governs it ═══════════════════
print("4. TOOTH COUNT   Art. 15-8 bore check, lecture 5 slide 31")
print("-" * 74)
d_in = D_SHAFT_MM / IN_TO_MM
t_min_bore = 4 * d_in / PITCH + 5
print(f"  THE BORE CHECK GOVERNS THIS ELEMENT, not the horsepower. The small")
print(f"  sprocket sits on the motor shaft and has to be big enough to bore for")
print(f"  it with a keyway.")
print()
print(f"    Tmin = 4d/p + 5          for pitches to 1 in")
print(f"    d = {D_SHAFT_MM:.0f} mm = {d_in:.4f} in   DECLARED, IEC 60072-1 frame 132M")
print(f"    Tmin = 4({d_in:.4f})/{PITCH} + 5 = {t_min_bore:.2f}  ->  {math.ceil(t_min_bore):.0f} teeth minimum")
print()
for t in (29, 31):
    d_max_in = (t - 5) * PITCH / 4
    print(f"    T = {t}:  d_max = (T-5)p/4 = {d_max_in:.4f} in = "
          f"{d_max_in * IN_TO_MM:6.2f} mm,  margin "
          f"{d_max_in * IN_TO_MM - D_SHAFT_MM:5.2f} mm")
print()
print(f"  29 teeth satisfies the rule and leaves 0.10 mm. That is not a margin,")
print(f"  it is a coincidence, and it would be consumed by any real motor whose")
print(f"  shaft is a millimetre over nominal. T1 = {T1} is selected instead: the")
print(f"  next ODD count, which slide 23 prefers so that a given tooth does not")
print(f"  meet the same link every revolution, and it clears the shaft by 3.3 mm.")
print()
print(f"  Against the lecture's other tooth-count guidance, slide 22 and 23:")
print(f"    not fewer than 17 at moderate speed, 21 at high speed   T1 = {T1}  PASS")
print(f"    preferably not fewer than 24                            T1 = {T1}  PASS")
print(f"    odd number preferred                                    T1 = {T1}  PASS")
print()
T2 = int(round(T1 * RATIO))
n2_actual = N1 * T1 / T2
print(f"  THE RATIO LANDS EXACTLY, which was worth checking and is not always so:")
print(f"    T2 = T1 x ratio = {T1} x {RATIO:.1f} = {T2} teeth, an integer")
print(f"    N2 = N1 T1/T2 = {N1} x {T1}/{T2} = {n2_actual:.1f} rev/min against the "
      f"{N2_TARGET} target")
print(f"    error {abs(n2_actual - N2_TARGET) / N2_TARGET * 100:.3f} percent. The ratio is a whole number, so any T1")
print(f"    works and no sprocket had to be distorted to hit the speed.")
print()

print("  RATED HORSEPOWER   Fig. XVI-1, No. 25, p.565")
print("-" * 74)
print("  1760 rev/min falls between the 1200 and 1800 columns and 31 teeth")
print("  falls between the 30 and 32 rows, so this is a DOUBLE interpolation")
print("  and both halves are shown. Bracketing block, transcribed from the PNG:")
print()
print("    teeth |  1200 rpm   1800 rpm")
for t in sorted(XVI_1):
    print(f"     {t:3d}  |   {XVI_1[t][1200]:5.2f}      {XVI_1[t][1800]:5.2f}")
print()
r30_1200, r30_1800 = XVI_1[30][1200], XVI_1[30][1800]
r32_1200, r32_1800 = XVI_1[32][1200], XVI_1[32][1800]
at_1200 = interp(T1, 30, 32, r30_1200, r32_1200)
at_1800 = interp(T1, 30, 32, r30_1800, r32_1800)
hp_rated, _a, _b = rating(XVI_1, T1, N1)
print(f"    on teeth, at 1200:  {r30_1200} + ({T1}-30)/(32-30) x ({r32_1200} - {r30_1200}) "
      f"= {at_1200:.3f} hp")
print(f"    on teeth, at 1800:  {r30_1800} + ({T1}-30)/(32-30) x ({r32_1800} - {r30_1800}) "
      f"= {at_1800:.3f} hp")
print(f"    on speed, at {N1}:  {at_1200:.3f} + ({N1}-1200)/(1800-1200) x "
      f"({at_1800:.3f} - {at_1200:.3f})")
print(f"                        = {hp_rated:.3f} hp, single strand")
print()
margin = hp_rated / hp_design_loss
print(f"    rated  {hp_rated:.3f} hp  against  design {hp_design_loss:.2f} hp   "
      f"{'PASS' if hp_rated >= hp_design_loss else 'FAIL'}, {margin:.2f}x")
print()

# ═══ PASS 5.  Geometry ═════════════════════════════════════════════════════
print("5. GEOMETRY, CENTRE DISTANCE AND CHAIN LENGTH   slides 7 to 10, 32")
print("-" * 74)
D1 = pitch_dia(PITCH, T1)
D2 = pitch_dia(PITCH, T2)
print(f"  D = p csc(180/T)")
print(f"    D1 = {PITCH} csc(180/{T1})  = {D1:7.4f} in = {D1 * IN_TO_MM:7.2f} mm")
print(f"    D2 = {PITCH} csc(180/{T2}) = {D2:7.4f} in = {D2 * IN_TO_MM:7.2f} mm")
print()
c_ave = D2 + D1 / 2
print(f"  Average good centre distance, Faires, slide 10:  Cave = D2 + D1/2")
print(f"    Cave = {D2:.4f} + {D1:.4f}/2 = {c_ave:.4f} in = {c_ave * IN_TO_MM:.1f} mm")
print()
k_raw = ((T1 + T2) / 2 + 2 * c_ave / PITCH
         + ((T2 - T1) / (2 * math.pi)) ** 2 * (PITCH / c_ave))
k_even = 2 * round(k_raw / 2)
print(f"  K = (T1+T2)/2 + 2C/p + [(T2-T1)/2pi]^2 (p/C)")
print(f"    = {(T1 + T2) / 2:.1f} + {2 * c_ave / PITCH:.3f} + "
      f"{((T2 - T1) / (2 * math.pi)) ** 2:.2f} x {PITCH / c_ave:.6f}")
print(f"    = {k_raw:.2f} links  ->  {k_even} links, rounded to an even number")
print()
# back-solve the centre distance the even link count actually gives
e = k_even - (T1 + T2) / 2
f = 8 * ((T2 - T1) / (2 * math.pi)) ** 2
C = (PITCH / 4) * (e + math.sqrt(e ** 2 - f))
sag = 3.0 / IN_TO_MM     # slide 9: reduce C by 2 to 5 mm for initial sag
C_set = C - sag
L = k_even * PITCH
print(f"  C back-solved from {k_even} links, slide 9:")
print(f"    C = (p/4){{ [K-(T1+T2)/2] + sqrt([K-(T1+T2)/2]^2 - 8[(T2-T1)/2pi]^2) }}")
print(f"      = {C:.4f} in = {C * IN_TO_MM:.1f} mm")
print(f"    less 2 to 5 mm for initial sag, take 3 mm:")
print(f"      C = {C_set:.4f} in = {C_set * IN_TO_MM:.1f} mm  <- the mounting dimension")
print(f"    chain length L = Kp = {k_even} x {PITCH} = {L:.2f} in = {L * IN_TO_MM:.0f} mm")
print()
print("  CENTRE DISTANCE CHECKED AGAINST ALL THREE RULES, slide 10:")
c_khurmi_min = (D1 + D2) / 2 + 30.0 / IN_TO_MM
arc = 180 - 2 * math.degrees(math.asin((D2 - D1) / (2 * C)))
checks_c = [
    (f"30p to 50p  ({30 * PITCH:.1f} to {50 * PITCH:.1f} in)",
     30 * PITCH <= C <= 50 * PITCH, f"{C:.2f} in"),
    (f"Khurmi Cmin = (D1+D2)/2 + 30 mm = {c_khurmi_min * IN_TO_MM:.0f} mm",
     C >= c_khurmi_min, f"{C * IN_TO_MM:.0f} mm"),
    ("arc of contact on the small sprocket >= 120 deg",
     arc >= 120, f"{arc:.1f} deg"),
]
for label, ok, got in checks_c:
    print(f"    {'PASS' if ok else 'FAIL'}  {label:<52} {got}")
print()
v_fpm = T1 * PITCH * N1 / 12
print(f"  Chain speed, slide 8:  v = T1 p N1 / 12")
print(f"    v = {T1} x {PITCH} x {N1} / 12 = {v_fpm:.1f} fpm = {v_fpm * 0.00508:.2f} m/s")
print(f"    against the 2500 fpm economical limit for bush roller chain, slide 17"
      f"   {'PASS' if v_fpm <= 2500 else 'FAIL'}")
print()

# ═══ PASS 6.  Lubrication, and a contradiction inside the lecture ══════════
print("6. LUBRICATION CLASS, AND THE LECTURE CONTRADICTS ITSELF HERE")
print("-" * 74)
print("  There are two rules in lecture 5 for the lubrication class and at this")
print("  drive's speed they give different answers. Both are reported.")
print()
print(f"  RULE A, slide 28, chain-speed caps: Type I to 100 fpm, Type II to 300,")
print(f"  Type III to 1000. At {v_fpm:.0f} fpm this drive would need Type IV.")
print()
print("  RULE B, the Appendix XVI staircase. The rating tables carry a stepped")
print("  line dividing Type I / II / III / IV. On Fig. XVI-1, rows 28 to 32, the")
print("  Type I band ends at the 100 column and Type II runs from 500 to 3000,")
print("  with Type III starting at 3500. At 31 teeth and 1760 rev/min this drive")
print("  is in the TYPE II band, drip lubrication.")
print()
print("  WHICH ONE HE ACTUALLY USES, settled from his own worked answer. This")
print("  was READ WRONG here until 2026-09-09 and the correction is below.")
print("  Sample Problem 1 runs RC 50 at 19 teeth and 1200 rev/min, which is")
print(f"  19 x 0.625 x 1200/12 = {19 * 0.625 * 1200 / 12:.1f} fpm. Rule A caps Type III at 1000 fpm")
print("  and would demand Type IV. He writes 'type III lubrication satisfactory'.")
print("  On Fig. XVI-4 the Type II/III staircase for the 17 to 19 tooth block runs")
print("  between the 500 and 900 columns, so 19 teeth at 1200 rev/min sits in the")
print("  TYPE III band. His stated class IS the table band read directly. He does")
print("  not step up from it, and he does not use rule A at all.")
print()
print("  This file previously claimed he specifies 'one step above the band', on a")
print("  reading of that same cell as Type II. That rule does not exist. Applying")
print("  the taught method as he actually applies it gives TYPE II for this drive.")
print()
print("  WHAT IS PUBLISHED, AND WHY IT IS NOT TYPE II. The lecture's two rules")
print("  disagree by two full steps here: the table says Type II, the speed cap")
print("  says Type IV, and nothing in the course material reconciles them.")
print("  TYPE III, OIL BATH OR OIL SLINGER is taken as the middle, and it is")
print("  declared as a judgement rather than derived. Slide 33 requires an")
print("  enclosed chain case regardless, so an oil bath costs a sump and an oil")
print("  level rather than a pump and a nozzle, which is why the conservative")
print("  side is cheap to take here.")
LUBE = "Type III, oil bath or oil slinger"
print()

# ═══ PASS 7.  The jam case ═════════════════════════════════════════════════
print("7. THE JAM, WHICH NO CHAIN SIZE FIXES")
print("-" * 74)
w1 = 2 * math.pi * N1 / 60
t_running = (kw_at_chain * 1000) / w1
t_chain_cap = (hp_rated / HP_PER_KW * 1000) / w1
t_jam = BREAKDOWN * T_MOT
print("  The thing this chain drives is the thing that JAMS. A slug of GFRP")
print("  bridging the feed rolls stalls the auger, and when it does the rotor")
print("  is already unloaded, because the feed has stopped. The V-belt is then")
print("  taking windage only and the motor's whole breakdown torque has one")
print("  place to go.")
print()
print(f"    running torque at the motor sprocket    {t_running:6.2f} N.m")
print(f"    chain rated capacity, {hp_rated:.2f} hp at {N1}   {t_chain_cap:6.2f} N.m")
print(f"    motor breakdown, {BREAKDOWN}x rated, DECLARED     {t_jam:6.2f} N.m")
print(f"    overload on the chain                   {t_jam / t_chain_cap:6.1f}x")
print()
print("  A chain rated for that would have to carry "
      f"{t_jam / t_chain_cap * hp_rated:.0f} hp at 1760 rev/min,")
print("  which off Fig. 15-6 is RC 60 or RC 80 territory. Putting an RC 80")
print("  chain on a 0.9 kW feed drive to survive an event that a five dollar")
print("  shear pin prevents is not conservatism, it is a design error with a")
print("  large mass penalty.")
print()
t_limit = 0.8 * t_chain_cap
print(f"  A TORQUE LIMITER IS REQUIRED, and the chain sets its window:")
print(f"    must trip above the running torque        > {t_running:.2f} N.m")
print(f"    must trip below the chain's capacity      < {t_chain_cap:.2f} N.m")
print(f"    set at 0.8 of capacity                      {t_limit:.2f} N.m at the motor sprocket")
print(f"    referred to the countershaft, x{RATIO:.0f}          {t_limit * RATIO:.1f} N.m")
print(f"    headroom over running torque             {t_limit / t_running:.2f}x")
print()
print("  This is a NEW requirement on the machine, not a chain dimension, and")
print("  it is published to params.json and raised as an open question so the")
print("  countershaft design carries it.")
print()

# ═══ PASS 8.  The durability departure, declared not hidden ════════════════
print("8. NO. 25 IS ROLLERLESS, AND THIS MACHINE MAKES ABRASIVE DUST")
print("-" * 74)
hp_rc40, _, _ = rating(XVI_3, 21, N1)
t_min_40 = 4 * d_in / 0.5 + 5
v_40 = 21 * 0.5 * N1 / 12
print("  The method's answer is RC 25 and every check above passes on it. One")
print("  thing the method does not ask about is what the chain runs IN.")
print()
print("  By the slide 26 rule a right-hand digit of 5 means a rollerless bushing")
print("  chain, so No. 25 and No. 35 are both rollerless and No. 40 is the")
print("  smallest TRUE roller chain. Without a roller, the bushing slides on the")
print("  sprocket tooth instead of rolling on it, and this machine's whole")
print("  output is milled glass fibre, which is abrasive and airborne.")
print()
print("  The cost of stepping to No. 40 is small and is stated rather than")
print("  guessed at, off Fig. XVI-3 p.567 at the same 1760 rev/min:")
print()
print(f"    No. 40, p = 1/2 in, Tmin from bore = 4({d_in:.4f})/0.5 + 5 = {t_min_40:.2f} -> 21 teeth")
print(f"    rated at 21 teeth, interpolated 1200/1800   {hp_rc40:.2f} hp")
print(f"    against the same design hp                  {hp_design_loss:.2f} hp   "
      f"{hp_rc40 / hp_design_loss:.1f}x")
print(f"    chain speed                                 {v_40:.0f} fpm "
      f"against {v_fpm:.0f} for RC 25")
print(f"    small sprocket PD  {pitch_dia(0.5, 21) * IN_TO_MM:.0f} mm, large "
      f"{pitch_dia(0.5, 84) * IN_TO_MM:.0f} mm, against {D1 * IN_TO_MM:.0f} and {D2 * IN_TO_MM:.0f}")
print()
print("  RC 25 IS WHAT THIS FILE PUBLISHES, because it is what the taught method")
print("  gives and every check clears. The No. 40 step-up is recorded as a")
print("  DESIGN DECISION for the design lead, with its numbers already worked,")
print("  and it is raised as an open question rather than taken here. Choosing")
print("  it would cost a 6.4x oversized chain on power and a larger driven")
print("  sprocket, and would buy a rolling contact in an abrasive duty.")
print()

# ═══ VERDICT ═══════════════════════════════════════════════════════════════
print("=" * 74)
bore_max = (T1 - 5) * PITCH / 4 * IN_TO_MM
# FACTS, not margins, and each for its own reason. The table read is a
# reproduction with no scale to it. The whole-tooth-count and even-link tests
# are IDENTITIES: a zero difference is perfect, so a ratio reads as infinity
# and swamps the margin plot. The speed tolerance is the same shape. The
# centre-distance rule is a two-sided BAND, and a band has no single safe
# direction to orient onto an axis where 1.0 is the limit.
check_true("table reading reproduces Sample Problem 1's 19 teeth", _v)
check("rated hp clears design hp", hp_rated, hp_design_loss,
      higher_is_better=True, unit="hp", note="Appendix XVI rating against the design power")
check("selection unchanged on the no-loss transmitted power", hp_rated, hp_design,
      higher_is_better=True, unit="hp")
check("sprocket bores for the motor shaft with a keyway", bore_max, D_SHAFT_MM,
      higher_is_better=True, unit="mm", note="Art. 15-8 maximum sprocket bore")
check("T1 meets the high-speed tooth count floor of 21", T1, 21.0,
      higher_is_better=True, unit="teeth")
check_true("T2 is a whole number of teeth", abs(T1 * RATIO - T2) < 1e-9,
           f"{T1} x {RATIO} = {T2}")
check_true("output speed within 0.5 percent of target",
           abs(n2_actual - N2_TARGET) / N2_TARGET < 0.005,
           f"{n2_actual:.2f} against {N2_TARGET:.2f} rev/min")
check_true("centre distance within 30p to 50p", 30 * PITCH <= C <= 50 * PITCH,
           f"{C:.2f} in, band {30 * PITCH:.1f} to {50 * PITCH:.1f} in")
check("centre distance clears Khurmi minimum", C, c_khurmi_min,
      higher_is_better=True, unit="in", note="slide 10, Cmin = (D1+D2)/2 + 30 mm")
check("arc of contact at least 120 deg", arc, 120.0,
      higher_is_better=True, unit="deg", note="small sprocket")
check_true("chain length is an even number of links", k_even % 2 == 0,
           f"{k_even} links")
check("chain speed under the 2500 fpm economical limit", v_fpm, 2500.0,
      higher_is_better=False, unit="fpm", note="slide 8")
check("torque limiter window exists", t_running, t_chain_cap,
      higher_is_better=False, unit="N.m", note="running torque under the chain's capacity")
print()
print("  FOR params.json drives.roller_chain:")
for k, v in (
        ("chain_number", "No. 25"),
        ("pitch_in", f"{PITCH}"),
        ("pitch_mm", f"{PITCH * IN_TO_MM:.2f}"),
        ("strands", 1),
        ("driver_teeth", T1),
        ("driven_teeth", T2),
        ("driver_pd_mm", f"{D1 * IN_TO_MM:.2f}"),
        ("driven_pd_mm", f"{D2 * IN_TO_MM:.2f}"),
        ("centre_distance_mm", f"{C_set * IN_TO_MM:.1f}"),
        ("chain_links", k_even),
        ("chain_length_mm", f"{L * IN_TO_MM:.0f}"),
        ("chain_speed_fpm", f"{v_fpm:.0f}"),
        ("chain_speed_m_per_s", f"{v_fpm * 0.00508:.2f}"),
        ("transmitted_kW", f"{kw_at_chain:.3f}"),
        ("service_factor", KS),
        ("design_hp", f"{hp_design_loss:.2f}"),
        ("rated_hp_single_strand", f"{hp_rated:.2f}"),
        ("capacity_margin", f"{margin:.2f}"),
        ("lubrication", LUBE),
        ("torque_limiter_Nm_at_motor", f"{t_limit:.2f}"),
        ("torque_limiter_Nm_at_countershaft", f"{t_limit * RATIO:.1f}"),
        ("output_rpm", f"{n2_actual:.1f}")):
    print(f"    {k:<36} {v}")

gate("chain", section="E", title="Roller chain drive, line shaft to countershaft")
