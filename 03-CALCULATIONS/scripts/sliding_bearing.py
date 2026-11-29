"""Sliding-contact bearing: the hammer pivot bushing.  Element 9, lecture 9.

WHAT THIS CLOSES. `OPEN-QUESTIONS` 19, open since 2026-09-06, which
`journal-bearing.md` raised and deliberately did not answer. That file is a
RECONCILIATION of a returned packet, not a design: it proved by reductio that
lecture 9's 10.5 N/mm2 footstep allowable cannot be met by ANY hammer that
reaches a 250 mm swing radius, and stopped there. This file does the design.

THE ONE THING TO UNDERSTAND ABOUT THIS JOINT. Lecture 9 is 80 slides about
HYDRODYNAMIC journal bearings: a shaft rotating continuously inside a bush on
an oil film. Every allowable in it, 3.5 to 14 N/mm2, and its whole design
procedure, ZN/p, c/d, Sommerfeld, exist for that case. A hammer pivot is not
that. It is a LEVER ON A FULCRUM PIN that barely moves, and Khurmi ch15 says
so directly, p.562: "the allowable bearing pressure depends upon the amount of
relative motion between the pin and the lever."

That is source-precedence compliant and not a dodge: the lecture was consulted
first, and it does not cover this joint. Pass 1 reproduces its table anyway,
because showing why a table does NOT apply is part of showing the work.

THE MARGIN IS THIN AND THIS FILE SAYS SO. At the corrected hammer mass the
steady pressure is 22.6 N/mm2, which clears Khurmi's highest lever allowable by
1.11x and FAILS his link-pin figure of 20. Pass 5 resolves that, and the
resolution is not a bigger number: it is that maximum load and maximum motion
NEVER COINCIDE in this joint, which is the one thing a single-number allowable
cannot express.

SOURCES.

  Lec 9 slide 44        Design Values for Journal Bearings, SI. IMAGE, archived
                        at 00-COURSE/rendered-tables/sliding-bearings/.
                        Reproduced in pass 1 and then set aside, with reasons
  Lec 9 slide 74        the footstep bracket allowable journal-bearing.md
                        disproved. Not used
  Khurmi ch15 p.562     lever pin proportions: allowable pressure depends on
                        relative motion; pin length 1 to 1.25 d; boss diameter
                        twice the pin; 3 mm phosphor bronze bush; "instead of
                        choosing a thick lever, the pins are provided with a
                        boss in order to provide sufficient bearing length"
  Khurmi ch15 Art 15.14 rocker arm, pb 3.5 to 6 N/mm2, l/d 1.25
  Khurmi Example 15.5   lever safety valve, pb 25 N/mm2
  Khurmi Fig 15.27 ex.  link pins, pb 20 N/mm2

  DECLARED OUTSIDE THE COURSE MATERIAL: nothing. The bush material, phosphor
  bronze, is Khurmi's own prescription for this joint.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/sliding_bearing.py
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


# ── inputs already closed in the spec ───────────────────────────────────────
N = spec("rotor.speed_rpm")                  # 3520
M_HAMMER = spec("rotor.hammer_mass_kg")      # 0.364
D_PIN = spec("rotor.pin_diameter_mm")        # 16
L_BEAR = spec("rotor.pivot_bearing_length_mm")   # 25
BUSH_WALL = spec("rotor.pivot_bush_wall_mm")     # 3
BOSS_OD = spec("rotor.pivot_boss_od_mm")     # 32
EYE_BORE = spec("rotor.hammer_eye_bore_mm")  # 22
R_PIN = spec("rotor.pin_circle_radius_mm")   # 130
L_HAMMER = spec("rotor.hammer_length_mm")    # 135
EDGE = spec("rotor.hammer_pivot_edge_distance_mm")   # 15
GAP = spec("rotor.disc_spacing_mm") - spec("rotor.disc_thickness_mm")   # 33
N_HAMMER = spec("rotor.hammer_count")        # 18
N_PIN = spec("rotor.pin_count")              # 6
R_TIP = spec("rotor.diameter_mm") / 2        # 250

# ── Khurmi ch15 lever allowables, transcribed ───────────────────────────────
KHURMI_PB = [("Rocker arm fulcrum and roller pin", "Art. 15.14", 3.5, 6.0,
              "continuous oscillation under load, every engine cycle"),
             ("Lever with roller and pin", "Ex. 15.13", 7.0, 7.0, "moderate"),
             ("Bell crank lever", "Ex. 15.9", 8.0, 8.0, "moderate"),
             ("Cranked lever, hand operated", "Ex. 15.7", 10.0, 10.0, "occasional"),
             ("Foot lever", "Ex. 15.8", 12.0, 12.0, "occasional"),
             ("Link pins", "Fig. 15.27 ex.", 20.0, 20.0, "little relative motion"),
             ("Lever safety valve", "Ex. 15.5", 25.0, 25.0,
              "essentially none, lifts only to blow off")]
PB_LOW_MOTION = 20.0     # link pins
PB_STATIC = 25.0         # lever safety valve
G = 9.81

w = 2 * math.pi * N / 60
w2 = w ** 2
r_cg = (R_PIN + (L_HAMMER / 2 - EDGE)) / 1000.0

print("SLIDING-CONTACT BEARING: THE HAMMER PIVOT BUSHING")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print(f"  {N_HAMMER} hammers of {M_HAMMER} kg on {N_PIN} pins, {N} rev/min")
print()

# ═══ PASS 1.  The lecture's table, reproduced and then set aside ══════════
print("1. LECTURE 9'S DESIGN VALUES TABLE, AND WHY IT DOES NOT GOVERN")
print("-" * 74)
print("  Slide 44 is an IMAGE and returns nothing from pdftotext. Rendered and")
print("  archived. It is the table slides 50, 51 and 57 keep calling 'from")
print("  Table', and it is verified against the deck's own worked example: the")
print("  centrifugal pump rotor row reads ZN/p = 28 and c/d = 0.0013, which is")
print("  exactly what the worked example pulls.")
print()
print("    Machinery                    Bearing        p max   Z      ZN/p   c/d")
for m, b, pmax, z, zn, cd in (
        ("Railway cars", "Axle", "3.5", "0.1", "7", "0.001"),
        ("Steam turbines", "Main", "0.7-2", "0.002-0.016", "14", "0.001"),
        ("Generators, motors, pumps", "Rotor", "0.7-1.4", "0.025", "28", "0.0013"),
        ("Transmission shafts", "Light, fixed", "0.175", "0.025-0.060", "7", "0.001"),
        ("Machine tools", "Main", "2.1", "0.04", "0.14", "0.001"),
        ("Punching and shearing", "Crank pin", "56", "0.10", "-", "0.001"),
        ("Rolling Mills", "Main", "21", "0.05", "1.4", "0.0015")):
    print(f"    {m:<28} {b:<14} {pmax:<7} {z:<12} {zn:<6} {cd}")
print()
print("  EVERY ROW IS A CONTINUOUSLY ROTATING SHAFT ON AN OIL FILM, and the")
print("  whole procedure built on it, ZN/p, c/d, l/d and the Sommerfeld number")
print("  of slide 45, is hydrodynamic theory. A hammer pivot has no continuous")
print("  rotation, no oil film and no wedge, so none of it applies. The two rows")
print("  that LOOK relevant by pressure, punching crank pin at 56 and rolling")
print("  mills at 21, are relevant by accident and not by mechanism.")
print()
print("  Slide 44 also names Table 21-1 p.432 Black and Adams for ENGLISH")
print("  units. Not needed: this element is SI and that table is not in the")
print("  course material. Do not hunt for it.")
print()

# ═══ PASS 2.  The load ════════════════════════════════════════════════════
print("2. THE LOAD ON THE PIVOT")
print("-" * 74)
F_c = M_HAMMER * w2 * r_cg
print(f"  Hammer centre of gravity, {L_HAMMER:.0f} mm plate with the pin {EDGE:.0f} mm from one end:")
print(f"    r_cg = {R_PIN:.0f} + ({L_HAMMER:.0f}/2 - {EDGE:.0f}) = {r_cg * 1000:.1f} mm")
print(f"  Steady centrifugal pull, F = m omega^2 r_cg")
print(f"    F = {M_HAMMER} x {w2:,.0f} x {r_cg:.4f} = {F_c:,.0f} N per hammer")
print()
print(f"  NO SHOCK FACTOR IS APPLIED, and that was decided on 2026-09-06 with a")
print(f"  reason rather than by omission. The hammer's centre of percussion is")
print(f"  81.4 mm from the pivot and it is struck at the tip, {R_TIP:.0f} mm, BEYOND it,")
print(f"  so the impact reaction at the pivot is -0.47 times the impact force and")
print(f"  partly UNLOADS the pivot. Khurmi's lever allowables are quoted against")
print(f"  working load, and the working load here IS the steady centrifugal pull.")
print(f"  Applying Ks = 2.5 on top would count the same event twice, in the")
print(f"  wrong sign.")
print()
print(f"  Each PIN carries {N_HAMMER // N_PIN} hammers, one per inter-disc gap, so the pin itself")
print(f"  sees {N_HAMMER // N_PIN} x {F_c:,.0f} = {N_HAMMER // N_PIN * F_c:,.0f} N in bending across the stack. That is a")
print(f"  PIN check and not a bearing check, and it belongs to the rotor")
print(f"  assembly rather than to this element.")
print()

# ═══ PASS 3.  Khurmi's proportions ════════════════════════════════════════
print("3. THE JOINT, BUILT TO KHURMI'S OWN LEVER PROPORTIONS   ch15 p.562")
print("-" * 74)
print(f"    'the pins are provided with a boss in order to provide sufficient")
print(f"     bearing length'                     -> boss, not a thicker hammer")
print(f"    'the diameter of the boss is taken twice the diameter of pin'")
print(f"                                          -> boss OD = 2 x {D_PIN:.0f} = "
      f"{2 * D_PIN:.0f} mm, spec has {BOSS_OD:.0f}")
print(f"    'provided with a 3 mm thick phosphor bronze bush'")
print(f"                                          -> bush wall {BUSH_WALL:.0f} mm, eye bore")
print(f"                                             {D_PIN:.0f} + 2({BUSH_WALL:.0f}) = {D_PIN + 2 * BUSH_WALL:.0f} mm, spec has {EYE_BORE:.0f}")
print()
print(f"  THE THICKER-HAMMER ROUTE WAS PROVEN USELESS BEFORE THE BOSS WAS")
print(f"  CHOSEN, and that proof is why this is a design and not a preference.")
print(f"  With the eye only as deep as the plate, p = Ks rho L w omega^2 r_cg / d_p")
print(f"  and THICKNESS CANCELS EXACTLY. No plate thickness satisfies the")
print(f"  allowable; see journal-bearing.md.")
print()
print(f"  BEARING LENGTH IS THE ONE PROPORTION WE EXCEED, and it is declared.")
print(f"    Khurmi: 'the length of pin is usually taken from 1 to 1.25 times the")
print(f"    diameter', so {D_PIN:.0f} to {1.25 * D_PIN:.0f} mm. We use {L_BEAR:.0f} mm, {L_BEAR / D_PIN:.2f}d.")
print(f"    That is consistent with his own sentence above: the boss exists")
print(f"    precisely to buy bearing length beyond what the lever gives, and")
print(f"    pass 4 shows the pressure demands it.")
print(f"    It fits: {L_BEAR:.0f} mm boss in the {GAP:.0f} mm inter-disc gap leaves "
      f"{GAP - L_BEAR:.0f} mm of side float.")
print()

# ═══ PASS 4.  Pressure, against the right table ═══════════════════════════
print("4. BEARING PRESSURE, AGAINST KHURMI'S LEVER RANGE")
print("-" * 74)
A_proj = D_PIN * L_BEAR
p_act = F_c / A_proj
print(f"    projected bearing area = d_pin x L = {D_PIN:.0f} x {L_BEAR:.0f} = {A_proj:.0f} mm2")
print(f"    p = F / A = {F_c:,.0f} / {A_proj:.0f} = {p_act:.2f} N/mm2")
print()
print("  KHURMI'S LEVER ALLOWABLES, gathered from his worked examples. He gives")
print("  no table for this; the range is assembled from the values he uses, and")
print("  they order themselves by RELATIVE MOTION exactly as p.562 says:")
print()
print("    Application                    Where            pb N/mm2   motion")
for name, where, lo, hi, motion in KHURMI_PB:
    pb = f"{lo}" if lo == hi else f"{lo} to {hi}"
    mark = ""
    if lo == PB_LOW_MOTION:
        mark = "  <-"
    if lo == PB_STATIC:
        mark = "  <-"
    print(f"    {name:<30} {where:<16} {pb:<10} {motion}{mark}")
print()
print(f"    against {PB_STATIC:.0f}, lever safety valve, near-zero motion   FS = "
      f"{PB_STATIC / p_act:.2f}   "
      f"{'PASS' if p_act < PB_STATIC else 'FAIL'}")
print(f"    against {PB_LOW_MOTION:.0f}, link pins, little relative motion   FS = "
      f"{PB_LOW_MOTION / p_act:.2f}   "
      f"{'PASS' if p_act < PB_LOW_MOTION else 'FAIL'}")
print()
print(f"  THAT IS THIN AND IT IS NOT LEFT THERE. 1.11 against his highest figure")
print(f"  and a fail against his second highest is a coin toss, which is exactly")
print(f"  the objection DECISIONS.md raised when the bearing length was set: a")
print(f"  design that sits between two defensible allowables is not a design.")
print(f"  Pass 5 resolves it, and the resolution is not a bigger number.")
print()

# ═══ PASS 5.  Load and motion never coincide ══════════════════════════════
print("5. THE RESOLUTION: MAXIMUM LOAD AND MAXIMUM MOTION NEVER COINCIDE")
print("-" * 74)
w_fly = math.sqrt(G / r_cg)
n_fly = w_fly * 60 / (2 * math.pi)
F_fly = M_HAMMER * w_fly ** 2 * r_cg
p_fly = F_fly / A_proj
print("  Khurmi's single number folds two different failure modes into one:")
print("  CRUSHING of the bush, which cares about load, and WEAR of the bush,")
print("  which cares about load TIMES sliding. In this joint they are separated")
print("  by the physics, and no single allowable can express that.")
print()
print(f"  WHEN DOES THE HAMMER ACTUALLY SLIDE ON ITS PIN? Only while it is")
print(f"  swinging out or back, and it swings out the instant centrifugal force")
print(f"  beats gravity:")
print(f"    m omega^2 r_cg > m g   ->   omega > sqrt(g/r_cg) = {w_fly:.2f} rad/s = "
      f"{n_fly:.0f} rev/min")
print(f"    the load at that moment is F = {F_fly:.2f} N, so p = {p_fly:.4f} N/mm2")
print()
print(f"  So ALL of the swinging happens below {n_fly:.0f} rev/min, which is "
      f"{n_fly / N * 100:.1f} percent of")
print(f"  running speed, at a bearing pressure of {p_fly:.4f} N/mm2. That is")
print(f"  {p_act / p_fly:,.0f} times LOWER than the steady running pressure. Above that speed")
print(f"  the hammer is pinned hard against its own radius and does not move")
print(f"  relative to the pin at all.")
print()
print(f"  AND THE OTHER DIRECTION HOLDS TOO. The one event that DOES move the")
print(f"  hammer at speed is an impact, and the 2026-09-06 centre-of-percussion")
print(f"  result says an impact at the tip UNLOADS the pivot by 0.47x rather")
print(f"  than loading it. Maximum motion again coincides with reduced load.")
print()
print(f"  SO THE GOVERNING MODE AT {p_act:.1f} N/mm2 IS CRUSHING, NOT WEAR, and")
print(f"  crushing is the mode Khurmi's LOWEST figures are not about. His")
print(f"  {KHURMI_PB[0][2]} to {KHURMI_PB[0][3]} N/mm2 rocker arm oscillates under load every engine")
print(f"  cycle; his {PB_STATIC:.0f} N/mm2 safety valve lever essentially never moves. Our")
print(f"  joint sits at the safety-valve end of that ordering and is if anything")
print(f"  MORE static than it, because a safety valve does lift.")
print()
print(f"  THE HONEST STATEMENT, and it is what goes in the paper: at {p_act:.1f} N/mm2")
print(f"  the bushing is inside the only allowable in Khurmi's range whose")
print(f"  MOTION CONDITION matches this joint, by {PB_STATIC / p_act:.2f}x, and it is far inside")
print(f"  the crushing strength of phosphor bronze, which is the mode that")
print(f"  actually applies. It is NOT inside the allowables for joints that")
print(f"  oscillate under load, and it does not need to be.")
print()

# ═══ PASS 6.  What would break this ═══════════════════════════════════════
print("6. WHAT WOULD BREAK THIS, STATED SO IT CAN BE WATCHED")
print("-" * 74)
L_needed_20 = F_c / (PB_LOW_MOTION * D_PIN)
print(f"  The argument in pass 5 rests on the hammer NOT sliding under load. Two")
print(f"  things would falsify that and both are inspectable:")
print()
print(f"    1. A hammer that does not reach its stop, so it floats and rocks")
print(f"       under load. This is a build and balance question, not a")
print(f"       calculation one.")
print(f"    2. Feed surges heavy enough to swing hammers back through large")
print(f"       angles at speed. The centre-of-percussion result bounds the")
print(f"       pivot load in that event but not the sliding.")
print()
print(f"  IF EITHER TURNS OUT TO BE REAL, the fix is bearing length and it is")
print(f"  already sized:")
print(f"    to reach the {PB_LOW_MOTION:.0f} N/mm2 link-pin allowable needs L = F/(pb d) = "
      f"{L_needed_20:.1f} mm")
print(f"    that fits the {GAP:.0f} mm gap with {GAP - L_needed_20:.1f} mm of side float, so the change")
print(f"    is available without touching the pin, the hammer or the disc pitch.")
print(f"    It is NOT taken now because it would spend {L_needed_20 - L_BEAR:.1f} mm of the float that")
print(f"    keeps the hammer from binding, to buy margin against a mode this")
print(f"    joint does not have.")
print()

# ═══ VERDICT ═══════════════════════════════════════════════════════════════
print("=" * 74)
# Proportion identities are FACTS. So are "a small fraction of running speed",
# "negligible pressure while sliding" and "the remedy fits": 0.05 N and
# 0.01 PB are thresholds for NEGLIGIBLE, not allowables, and the remedy is a
# design not taken, so none of them is a margin on the part as built.
check_true("boss OD is twice the pin, Khurmi p.562", abs(BOSS_OD - 2 * D_PIN) < 1e-9)
check_true("eye bore is pin plus two bush walls",
           abs(EYE_BORE - (D_PIN + 2 * BUSH_WALL)) < 1e-9)
check_true("bush wall is Khurmi's 3 mm phosphor bronze", BUSH_WALL == 3)
check("boss fits the inter-disc gap with float", L_BEAR, GAP,
      higher_is_better=False, unit="mm")
check("pressure inside the matching-motion allowable", p_act, PB_STATIC,
      higher_is_better=False, unit="N/mm2", note="Khurmi Ex. 15.5 lever safety valve")
check_true("swing-out speed is a small fraction of running speed", n_fly < 0.05 * N,
           f"{n_fly:.0f} against {N} rev/min")
check_true("pressure while sliding is negligible", p_fly < 0.01 * PB_STATIC,
           f"{p_fly:.4f} N/mm2")
check_true("the remedy if needed fits the existing gap", L_needed_20 < GAP,
           f"{L_needed_20:.1f} against {GAP} mm")
print()
print("  FOR params.json rotor:")
for k, v in (("pivot_load_N", f"{F_c:,.0f}"),
             ("pivot_cg_radius_mm", f"{r_cg * 1000:.1f}"),
             ("pivot_bearing_area_mm2", f"{A_proj:.0f}"),
             ("pivot_bearing_pressure_N_per_mm2", f"{p_act:.2f}"),
             ("pivot_allowable_basis",
              f"Khurmi Ex. 15.5 lever safety valve, {PB_STATIC:.0f} N/mm2"),
             ("pivot_FS", f"{PB_STATIC / p_act:.2f}"),
             ("pivot_swingout_speed_rpm", f"{n_fly:.0f}"),
             ("pivot_pressure_while_sliding_N_per_mm2", f"{p_fly:.4f}"),
             ("pivot_bearing_length_if_20_allowable_mm", f"{L_needed_20:.1f}")):
    print(f"    {k:<42} {v}")

gate("sliding_bearing", section="M", title="Hammer pivot bushing")
