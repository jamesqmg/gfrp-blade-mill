"""Flat belt pulley BODIES: rim, crown, web or arms, hub.

Written 2026-09-10. Extends `pulleys.md`, which designed the two V-belt
SHEAVE bodies and left the two FLAT belt pulleys undesigned. `flat-belt.md`
closed the drive itself, publishing 224 mm on the line shaft and 140 mm on
the classifier fan, but nothing sized the metal.

SOURCE PRECEDENCE, and it matters here. Lecture 2 IS "Flat Belt Pulleys" and
is therefore first by rule 1 of the rule book, but it was read on 2026-09-10 and
it is DESCRIPTIVE: it names the parts, explains crowning and covers fast and
loose pulleys, and states no design formula at all. So Khurmi Art. 19.5 is
the source, by rule 2, and that is recorded here rather than left to look
like the lecture was skipped.

  Khurmi Art. 19.5, Table 19.1   standard pulley diameters. Both 140 and 224
                                 are on it, so `flat-belt.md` selected from
                                 the standard series without saying so
  Khurmi Art. 19.5, Table 19.2   IS 2122 (Part I) 1973, pulley face width:
                                 belt width plus 13 mm up to 125 mm belt
  Khurmi Art. 19.5 (iii)         rim thickness D/300 + 2 to D/200 + 3 mm,
                                 single belt
  Khurmi Art. 19.5, 2 (i)        4 arms for 200 to 600 mm diameter, 6 for
                                 600 to 1500. UNDER 200 mm: SOLID DISC, web
                                 thickness equal to the rim thickness
  Khurmi Art. 19.5, 2 (ii)       elliptical arm, major axis a1 = 2 b1,
                                 designed as a cantilever, and only HALF the
                                 arms transmit torque at any time
  Khurmi Art. 19.1                crowning, 9 mm per 300 mm of face width
  pulleys.md section 2            hub OD = 2d and L = (pi/2)d bounded to
                                 [2B/3, B], the same rules used on the sheaves

THE FINDING. **The two pulleys are different KINDS of part, and Khurmi's own
200 mm rule is what splits them.** The 224 mm line shaft pulley is over the
threshold and gets four elliptical arms; the 140 mm fan pulley is under it
and is a solid disc. A project that drew them as two scaled copies of one
another would have drawn one of them wrong.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/flat_pulleys.py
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


BELT_W = spec("drives.flat_belt.belt_width_mm")
DRIVER_PD = spec("drives.flat_belt.driver_pulley_mm")
DRIVEN_PD = spec("drives.flat_belt.driven_pulley_mm")
T_TIGHT = spec("drives.flat_belt.tension_tight_N")
T_SLACK = spec("drives.flat_belt.tension_slack_N")
N_DRIVER = spec("lineshaft.speed_rpm")
N_DRIVEN = spec("drives.flat_belt.achieved_fan_rpm")
D_LINESHAFT = spec("lineshaft.diameter_mm")
D_FAN = spec("classifier.fan_shaft_dia_mm")

# Khurmi Art. 19.5 standard series, the part of it this machine can reach.
STD_DIA = [80, 90, 100, 112, 125, 140, 160, 180, 200, 224, 250, 280, 315]
STD_WIDTH = [16, 20, 25, 32, 40, 50, 63, 71, 80, 90, 100, 112, 125]
SIGMA_CI = 15.0        # MPa, cast iron pulley, Khurmi's own worked example
LOAD_FACTOR = 1.75     # Khurmi Art. 19.5 exercise 1, dynamic effects on arms
RHO_CI = 7.2e-6        # kg/mm3

bar = "=" * 74
print(bar)
print("  FLAT BELT PULLEY BODIES.  Extends pulleys.md, which did the two")
print("  V-belt sheaves and left these two undesigned.")
print(bar)
print()

print("0. WHY KHURMI AND NOT THE LECTURE")
print("-" * 74)
print("  Lecture 2 IS 'Flat Belt Pulleys' and is first by rule 1 of the rule book.")
print("  Read 2026-09-10: it names the parts, explains crowning and covers")
print("  fast and loose pulleys, and states NO DESIGN FORMULA. So Khurmi")
print("  Art. 19.5 governs by rule 2. Recorded so this does not read as the")
print("  lecture having been skipped.")
print()

print("1. BOTH DIAMETERS ARE ON KHURMI'S STANDARD SERIES ALREADY")
print("-" * 74)
print(f"  Table 19.1 near this machine: {', '.join(str(d) for d in STD_DIA)}")
for label, pd in (("driver, line shaft", DRIVER_PD), ("driven, fan", DRIVEN_PD)):
    ok = pd in STD_DIA
    print(f"  {label:22}{pd:>6.0f} mm   "
          f"{'ON the standard series' if ok else 'NOT STANDARD'}")
print("  flat-belt.md selected both from the standard series without saying")
print("  so. Confirmed here rather than assumed.")
print()

print("2. FACE WIDTH, IS 2122 (PART I) 1973, TABLE 19.2 TRANSCRIBED")
print("-" * 74)
print("    belt width up to 125 mm   ->  pulley wider by 13 mm")
print("    125 to 250                ->  wider by 25 mm")
print("    250 to 375                ->  wider by 38 mm")
print("    475 to 500                ->  wider by 50 mm")
face_min = BELT_W + 13.0
FACE = next(w for w in STD_WIDTH if w >= face_min)
print(f"  belt {BELT_W:.0f} mm, so the face must exceed {face_min:.0f} mm")
print(f"  Khurmi's standard pulley widths: "
      f"{', '.join(str(w) for w in STD_WIDTH)}")
print(f"  SELECTED face width                          {FACE:>6.0f} mm")
print(f"  cross-check, the 1.25 b rule gives           "
      f"{1.25*BELT_W:>6.1f} mm, and the")
print("  IS table is the stricter of the two, so it governs.")
print()

print("3. RIM THICKNESS AND CROWN")
print("-" * 74)
print("  Khurmi Art. 19.5 (iii), single belt: D/300 + 2 to D/200 + 3 mm")
print("  Khurmi Art. 19.1: crowning 9 mm per 300 mm of face width")
print()
CROWN = round(9.0 * FACE / 300.0, 1)
CAST_MIN = 6.0
print(f"  {'pulley':22}{'D':>6}{'D/300+2':>10}{'D/200+3':>10}"
      f"{'used':>8}{'crown':>8}")
rims = {}
for label, pd in (("driver, line shaft", DRIVER_PD), ("driven, fan", DRIVEN_PD)):
    lo, hi = pd / 300 + 2, pd / 200 + 3
    t = max(math.ceil(hi), CAST_MIN)
    rims[label] = t
    print(f"  {label:22}{pd:>6.0f}{lo:>10.2f}{hi:>10.2f}{t:>8.0f}{CROWN:>8.1f}")
print()
print(f"  BOTH RIMS ARE SET BY THE CASTING MINIMUM, NOT BY KHURMI'S RULE.")
print(f"  The rule returns {DRIVER_PD/200+3:.1f} and {DRIVEN_PD/200+3:.1f} mm, and a "
      f"{CAST_MIN:.0f} mm section is about")
print("  the thinnest a cast iron pulley of this size is made in. Reported")
print("  that way rather than as a computed result, the same way")
print("  flat-belt.md reported a belt width governed by the section table.")
print()

print("4. THE 200 mm RULE SPLITS THESE TWO PULLEYS INTO DIFFERENT PARTS")
print("-" * 74)
print("  Khurmi Art. 19.5, 2 (i) and its Note:")
print("    200 to 600 mm diameter   ->  4 arms")
print("    600 to 1500 mm           ->  6 arms")
print("    UNDER 200 mm             ->  SOLID DISC, web thickness equal to")
print("                                 the rim thickness")
print()
arms = {}
for label, pd in (("driver, line shaft", DRIVER_PD), ("driven, fan", DRIVEN_PD)):
    n = 0 if pd < 200 else (4 if pd <= 600 else 6)
    arms[label] = n
    kind = "solid disc web" if n == 0 else f"{n} elliptical arms"
    print(f"  {label:22}{pd:>6.0f} mm  ->  {kind}")
print()
print("  THIS IS THE FINDING. They are different KINDS of part and Khurmi's")
print("  own threshold is what separates them. Drawing the fan pulley as a")
print("  scaled copy of the line shaft pulley would have drawn it wrong.")
print()

print("5. ARM SECTION, DRIVER ONLY, AS A CANTILEVER")
print("-" * 74)
T_DRIVER = (T_TIGHT - T_SLACK) * (DRIVER_PD / 2)     # N.mm
n_arms = arms["driver, line shaft"]
R = DRIVER_PD / 2
print(f"  net belt pull  T1 - T2 = {T_TIGHT:.1f} - {T_SLACK:.1f} = "
      f"{T_TIGHT-T_SLACK:.1f} N")
print(f"  torque at the rim      T = (T1-T2) R = {T_DRIVER/1000:.2f} N.m")
print(f"  Khurmi Art. 19.5, 2 (ii): only HALF the arms transmit at any time")
print(f"  tangential load per arm  WT = 2T/(R n) = "
      f"{2*T_DRIVER/(R*n_arms):.1f} N")
w_arm = 2 * T_DRIVER / (R * n_arms)
M_arm = w_arm * R * LOAD_FACTOR
print(f"  bending moment at the hub end, x load factor {LOAD_FACTOR}"
      f"   {M_arm/1000:>8.2f} N.m")
print(f"  section modulus needed  Z = M/sigma = {M_arm/SIGMA_CI:.1f} mm3")
z_need = M_arm / SIGMA_CI
# Khurmi Art. 19.5 2 (ii) and Ex. 19.1: Z = (pi/32) b1 a1^2 = pi b1^3 / 8, the
# major axis in the plane of rotation, which is the plane of bending. Until
# 2026-09-26 this read pi a1 b1^2 / 32 = pi b1^3 / 16, half the modulus, and
# asked for 12.68 mm. Study P1 found it: its arm read far below a figure that
# assumed half the arms carried everything.
b1 = (z_need * 8 / math.pi) ** (1 / 3)
a1 = 2 * b1
# HELD at 13 mm, the size modelled, drawn and in the BOM since 2026-09-10. The
# corrected rule would round to 11 mm; shrinking a cast arm by 2 mm would change
# the CAD and drawings to save grams, so the larger arm stands (DECISIONS).
B1 = 13
A1 = 2 * B1
print(f"  elliptical, a1 = 2 b1, Z = (pi/32) b1 a1^2 = pi b1^3 / 8  (Ex. 19.1)")
print(f"    b1 required = {b1:.2f} mm, a1 = {a1:.2f} mm")
print(f"    SELECTED  b1 = {B1:.0f} mm, a1 = {A1:.0f} mm, held (DECISIONS 2026-09-26)")
print(f"    margin in section modulus {(B1/b1)**3:.2f}x;  sigma at 13 mm = "
      f"{M_arm / (math.pi * B1 ** 3 / 8):.2f} MPa against {SIGMA_CI:.0f}")
print()
CAST_FLOOR = 10.0
if b1 > CAST_FLOOR:
    print(f"  The arm is governed by stress, just: {b1:.2f} mm of minor axis against a")
    print(f"  casting floor of about {CAST_FLOOR:.0f} mm.")
else:
    print(f"  The arm is governed by the casting minimum rather than by stress:")
    print(f"  {b1:.2f} mm of minor axis is below the {CAST_FLOOR:.0f} mm floor.")
print()

print("6. HUBS, THE SAME RULES pulleys.md USED ON THE SHEAVES")
print("-" * 74)
hubs = {}
print(f"  {'pulley':22}{'shaft d':>9}{'hub OD':>9}{'L raw':>9}"
      f"{'bounds':>14}{'L used':>9}")
for label, pd, d in (("driver, line shaft", DRIVER_PD, D_LINESHAFT),
                     ("driven, fan", DRIVEN_PD, D_FAN)):
    hub_od = 2 * d
    l_raw = math.pi / 2 * d
    lo, hi = 2 * FACE / 3, FACE
    l_use = min(max(l_raw, lo), hi)
    hubs[label] = (hub_od, round(l_use))
    print(f"  {label:22}{d:>9.0f}{hub_od:>9.0f}{l_raw:>9.1f}"
          f"{f'[{lo:.0f}, {hi:.0f}]':>14}{l_use:>9.0f}")
print()

# ═══ CHECKS ═══════════════════════════════════════════════════════════════
print(bar)
checks = []


from _checks import fact, margin, write  # noqa: E402


def check(label, value, allowable, higher_is_better=True):
    # OPEN-QUESTIONS 50: the printed table below was already right; it just had
    # nowhere to put its numbers. margin() records them for figure 37 and prints
    # nothing, so this script's transcript is unchanged.
    ratio = (value / allowable) if higher_is_better else (allowable / value)
    checks.append((label, value, allowable, ratio, ratio >= 1.0))
    # A standard-series LOOKUP is encoded here as 1.0-or-0.0 against 1.0 so it
    # can share the printed table. It is a yes/no fact, not a margin, and
    # figure 37 must not plot it as one: a made-up 1.00x on a graded margin
    # axis reads as a part running exactly at its limit.
    if allowable == 1.0 and value in (0.0, 1.0):
        fact(label, value == 1.0)
    else:
        margin(label, value, allowable, higher_is_better)


check("driver diameter is on Khurmi's standard series",
      1.0 if DRIVER_PD in STD_DIA else 0.0, 1.0)
check("driven diameter is on Khurmi's standard series",
      1.0 if DRIVEN_PD in STD_DIA else 0.0, 1.0)
check("face width clears the IS 2122 minimum", FACE, face_min)
check("face width is on Khurmi's standard width list",
      1.0 if FACE in STD_WIDTH else 0.0, 1.0)
check("driver rim clears Khurmi's upper rule", rims["driver, line shaft"],
      DRIVER_PD / 200 + 3)
check("driven rim clears Khurmi's upper rule", rims["driven, fan"],
      DRIVEN_PD / 200 + 3)
check("driver is over the 200 mm arm threshold", DRIVER_PD, 200.0)
check("driven is under it, so a solid web is correct", 200.0, DRIVEN_PD)
check("arm minor axis clears the stress requirement", B1, b1)
check("driver hub clears the line shaft keyway",
      2 * D_LINESHAFT - D_LINESHAFT, 2 * 8.0)
check("crown is under 5 percent of the face", CROWN, 0.05 * FACE, False)
w = 52
print(f"  {'check':{w}}{'value':>10}{'allow':>10}{'margin':>9}")
for label, value, allowable, ratio, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'} {label:{w-5}}"
          f"{value:>10.4g}{allowable:>10.4g}{ratio:>8.2f}x")
print()
print("  FOR params.json drives.flat_belt (pulley bodies):")
for k, v in (("pulley_face_width_mm", f"{FACE:.0f}"),
             ("pulley_crown_mm", f"{CROWN:.1f}"),
             ("driver_rim_thickness_mm", f"{rims['driver, line shaft']:.0f}"),
             ("driven_rim_thickness_mm", f"{rims['driven, fan']:.0f}"),
             ("driver_arms", f"{arms['driver, line shaft']}"),
             ("driven_arms", f"{arms['driven, fan']} (solid disc web)"),
             ("driver_arm_major_axis_mm", f"{A1:.0f}"),
             ("driver_arm_minor_axis_mm", f"{B1:.0f}"),
             ("driver_hub_od_mm", f"{hubs['driver, line shaft'][0]:.0f}"),
             ("driver_hub_length_mm", f"{hubs['driver, line shaft'][1]:.0f}"),
             ("driven_hub_od_mm", f"{hubs['driven, fan'][0]:.0f}"),
             ("driven_hub_length_mm", f"{hubs['driven, fan'][1]:.0f}"),
             ("pulley_material", "cast iron")):
    print(f"    {k:<30} {v}")

write("flat_pulleys", section="D", title="Flat belt pulleys")
if not all(ok for *_, ok in checks):
    raise SystemExit("\n  a check FAILED, the flat pulleys are not sized")
