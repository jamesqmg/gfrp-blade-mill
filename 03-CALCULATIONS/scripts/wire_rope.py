"""Wire rope sack hoist.  Element 4, lecture 4.

WHAT IT LIFTS AND WHY IT EXISTS. A 25 kg sack of pre-cut GFRP to a hopper inlet
3.0 m up. `hoist.sack_mass_kg.WHY_THE_HOIST_IS_NOT_DECORATIVE` states the case:
the sack is liftable at grade and is NOT liftable to 3.0 m, and 25 kg is
ISO 11228-1's reference mass for adult male lifting, so it is standards
anchored rather than picked. The rule book names decoration as the failure mode the
flywheel correction already taught us, so that sentence has to survive.

NO RENDERING WAS NEEDED FOR THIS ELEMENT. The deck says "from the Table" on
slides 18, 20, 22 and 26 without reproducing any of them, which is the same
pattern as chain slide 27. They are Khurmi ch20 and extract as clean text. The
lecture's design procedure is Khurmi's procedure nearly verbatim, so the two
agree and are cited together.

THE RESULT IS THAT NEITHER STRENGTH NOR THE ROPE SIZES THIS HOIST. Pass 2 shows
the strength calculation asks for a 3.3 mm rope, which is below the smallest
rope the table lists, so the rope is set by AVAILABILITY. Pass 4 then shows
that once a 6 mm rope is bent round a sheave, BENDING is 84 percent of the
working load and the sheave diameter is the only real design variable left.
That is the same shape of finding as chain.md, where the drive was set by the
shaft it mounts on rather than by the power it carries.

SOURCES.

  Lec 4 slides 13 to 17   the five stresses: direct Sd = (W+w)/A, bending
                          Sb = Er dw / D and Wb = Sb A, acceleration
                          Wa = ((W+w)/g) a, starting impact Wst = 2(W+w) when
                          there is no slack, and the effective-load combinations
  Lec 4 slide 18          the seven-step design procedure, followed exactly
  Lec 4 slide 14          Er = 84 kN/mm2 for steel ropes
  Lec 4 Sample Problem 1  the worked mine hoist, the method model
  Khurmi Table 20.5       standard designation and application. 6 x 19 is "a
  p.745                   standard hoisting rope"
  Khurmi Table 20.7       steel wire SUSPENSION ropes for lifts, elevators and
  p.746                   HOISTS. Nominal diameters and tensile strength
  Khurmi Table 20.10      wire diameter dw and rope area A
  Khurmi Table 20.11      factor of safety by application
  Khurmi Table 20.12      sheave diameters, minimum and preferred
  Khurmi Table 20.13      rope fastener efficiencies

  DECLARED OUTSIDE THE COURSE MATERIAL: two items, both design inputs rather
  than sources. A 5 kg carrier allowance on top of the sack, and a hoisting
  speed of 0.25 m/s reached in 1 s. Both are stated in pass 1 and both are
  shown in pass 5 to be far too small to change any verdict.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/wire_rope.py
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
M_SACK = spec("hoist.sack_mass_kg")      # 25 kg, SPEC 38
H_LIFT = spec("hoist.lift_height_m")     # 3.0 m, SPEC 39

# ── declared design inputs, see the docstring ───────────────────────────────
M_CARRIER = 5.0        # kg, hook and sling
V_HOIST = 0.25         # m/s
T_ACCEL = 1.0          # s
ROPE_SLACK = 0.0       # m, taut rope at start, so Wst = 2(W+w)

# ── the design inputs this file is here to justify ──────────────────────────
D_ROPE = 6.0           # mm, smallest nominal in Table 20.7, pass 2
SHEAVE_MULT = 60       # x d, pass 4
G = 9.81
ER = 84_000.0          # N/mm2, steel ropes, lec 4 slide 14
FOS_TABLE = 7          # Table 20.11, small electric and air hoists
FOS_MULT = 2.25        # lecture step 2: "2 to 2.5 times", midpoint
TENSILE_COEF = 435.0   # N per mm2 of d^2, Table 20.7, 6x19, 1250-1400 MPa wire
WT_COEF = 0.0383       # N/m per mm2 of d^2, Table 20.7, 6x19
DW_COEF = 0.063        # Table 20.10, 6x19
A_COEF = 0.38          # Table 20.10, 6x19
ROPE_LEN = 4.0         # m, lift height plus reeving allowance

W = (M_SACK + M_CARRIER) * G

print("WIRE ROPE SACK HOIST")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print(f"  {M_SACK:.0f} kg sack + {M_CARRIER:.0f} kg carrier, lifted {H_LIFT} m")
print()

# ═══ PASS 1.  Step 1, rope type ═══════════════════════════════════════════
print("1. ROPE TYPE   step 1, Khurmi Table 20.5 p.745")
print("-" * 74)
print("    Designation   Application")
for des, app, mark in (
        ("6 x 7", "standard coarse laid haulage rope: mines, tramways, "
                  "power transmission", ""),
        ("6 x 19", "STANDARD HOISTING ROPE: mines, quarries, cranes, "
                   "dredges, elevators", "  <-"),
        ("6 x 37", "extra flexible hoisting rope: steel mill ladles, "
                   "high speed elevators", ""),
        ("8 x 19", "also an extra flexible hoisting rope", "")):
    print(f"    {des:<12}  {app}{mark}")
print()
print("  6 x 19, and the table names our application in its own words. The")
print("  extra-flexible 6 x 37 is for high speed elevators and mill ladles,")
print("  which a sack hoist making 8 lifts an hour is not.")
print()
print(f"  LOAD.  W = ({M_SACK:.0f} + {M_CARRIER:.0f}) x {G} = {W:.1f} N")
print(f"    The {M_CARRIER:.0f} kg carrier is DECLARED, not sourced: a hook and sling for a")
print(f"    sack. Pass 5 shows the whole hoist is bending-dominated, so this")
print(f"    allowance moves the answer by well under one percent.")
print()

# ═══ PASS 2.  Steps 2 and 3, and the rope is not sized by strength ════════
print("2. DESIGN LOAD AND ROPE DIAMETER   steps 2 and 3")
print("-" * 74)
print("    Application of wire rope              FoS      Application       FoS")
for a, f1, b, f2, mark in (
        ("Track cables", "4.2", "Derricks", "6", ""),
        ("Guys", "3.5", "Haulage ropes", "6", ""),
        ("Mine hoists, up to 150 m", "8", "Small electric and air hoists", "7", "  <-"),
        ("Miscellaneous hoists", "5", "Overhead and gantry cranes", "6", "")):
    print(f"    {a:<36} {f1:<8} {b:<17} {f2}{mark}")
print("    Khurmi Table 20.11 p.747")
print()
fos_design = FOS_MULT * FOS_TABLE
W_design = fos_design * W
print(f"  Step 2, the lecture's own wording: 'assuming a factor of safety 2 to")
print(f"  2.5 times the factor of safety given in the Table'.")
print(f"    FoS_design = {FOS_MULT} x {FOS_TABLE} = {fos_design:.2f}")
print(f"    design load = {fos_design:.2f} x {W:.1f} = {W_design:,.0f} N")
print()
print(f"  Step 3, equate the rope's tensile strength to that design load.")
print(f"  Khurmi Table 20.7, steel wire SUSPENSION ropes for lifts, elevators")
print(f"  and hoists, 6 x 19 on 1250 to 1400 MPa wire: strength = {TENSILE_COEF:.0f} d^2 N.")
d_req = math.sqrt(W_design / TENSILE_COEF)
print(f"    {TENSILE_COEF:.0f} d^2 = {W_design:,.0f}   ->   d = {d_req:.2f} mm")
print()
print(f"  AND THAT IS SMALLER THAN ANY ROPE THE TABLE LISTS. Table 20.7's")
print(f"  nominal diameters for 6 x 19 begin at 6 mm:")
print(f"    6, 8, 10, 12, 14, 16, 18, 20, 22, 25 mm")
print(f"  so the rope is selected by AVAILABILITY and not by strength:")
print(f"    d = {D_ROPE:.0f} mm, the smallest nominal size, which is {D_ROPE / d_req:.2f}x the")
print(f"    diameter the strength calculation asks for.")
print()
print(f"  WHY TABLE 20.7 AND NOT 20.9. The lecture's own Sample Problem 1 uses")
print(f"  the general-engineering figure for a mine hoist. Table 20.7 names")
print(f"  'lifts, elevators and hoists' exactly, and its coefficient is LOWER,")
print(f"  {TENSILE_COEF:.0f} d^2 against 590 d^2, so choosing the application-matched table")
print(f"  is also the conservative choice. It is worth saying which way that")
print(f"  falls, because matching the application does not always.")
print()

# ═══ PASS 3.  Step 4, rope properties ═════════════════════════════════════
print("3. ROPE PROPERTIES   step 4, Khurmi Table 20.10 p.747")
print("-" * 74)
print("    Type of rope        6 x 8      6 x 19     6 x 37     8 x 19")
print("    Wire diameter dw    0.106 d    0.063 d    0.045 d    0.050 d")
print("    Area of rope A      0.38 d^2   0.38 d^2   0.38 d^2   0.35 d^2")
print()
dw = DW_COEF * D_ROPE
A = A_COEF * D_ROPE ** 2
w_rope = WT_COEF * D_ROPE ** 2 * ROPE_LEN
F_break = TENSILE_COEF * D_ROPE ** 2
print(f"    dw = {DW_COEF} x {D_ROPE:.0f} = {dw:.3f} mm")
print(f"    A  = {A_COEF} d^2 = {A:.2f} mm2")
print(f"    rope weight = {WT_COEF} d^2 per metre x {ROPE_LEN:.0f} m = {w_rope:.1f} N")
print(f"      ({H_LIFT} m lift plus reeving allowance)")
print(f"    breaking load = {TENSILE_COEF:.0f} d^2 = {F_break:,.0f} N")
print()

# ═══ PASS 4.  Step 5, the stresses, and bending dominates ═════════════════
print("4. THE STRESSES, AND BENDING IS THE WHOLE PROBLEM   step 5, slides 13 to 16")
print("-" * 74)
print("    Type of rope   Minimum sheave   Preferred   Uses")
for t, mn, pf, use, mark in (
        ("6 x 7", "42 d", "72 d", "Mines, haulage tramways", ""),
        ("6 x 19", "30 d", "45 d", "Hoisting rope", "  <- our row"),
        ("6 x 19", "60 d", "100 d", "Cargo cranes, mine hoists", "  <- adopted"),
        ("6 x 19", "20 d", "30 d", "Derricks, dredges, elevators", ""),
        ("6 x 37", "18 d", "27 d", "Cranes, high speed elevators", "")):
    print(f"    {t:<14} {mn:<16} {pf:<11} {use}{mark}")
print("    Khurmi Table 20.12 p.748")
print()
results = {}
for mult in (30, 45, 60):
    D_sh = mult * D_ROPE
    Sb = ER * dw / D_sh
    Wb = Sb * A
    a = V_HOIST / T_ACCEL
    Wa = (W + w_rope) / G * a
    Wst = 2 * (W + w_rope)
    eff_norm = W + w_rope + Wb
    eff_start = Wst + Wb
    eff_acc = W + w_rope + Wb + Wa
    worst = max(eff_norm, eff_start, eff_acc)
    results[mult] = (D_sh, Sb, Wb, Wa, Wst, eff_norm, eff_start, eff_acc,
                     F_break / worst)
D_SHEAVE, Sb, Wb, Wa, Wst, eff_norm, eff_start, eff_acc, fos_actual = \
    results[SHEAVE_MULT]
a_hoist = V_HOIST / T_ACCEL
print(f"  a) DIRECT.  W + w = {W:.1f} + {w_rope:.1f} = {W + w_rope:.1f} N,  "
      f"Sd = {(W + w_rope) / A:.1f} N/mm2")
print()
print(f"  b) BENDING.  Sb = Er dw / D, and Wb = Sb A. This is where the element")
print(f"     is decided, so all three sheave options are carried:")
print()
print(f"     sheave      D mm    Sb N/mm2   Wb N    Wb as share of working load")
for mult in (30, 45, 60):
    D_sh, sb, wb, _, _, en, _, _, _ = results[mult]
    print(f"     {mult:>3} d      {D_sh:5.0f}    {sb:7.1f}   {wb:6.0f}   {wb / en * 100:.0f} percent")
print()
print(f"  c) ACCELERATION.  a = v/t = {V_HOIST}/{T_ACCEL} = {a_hoist} m/s2, DECLARED")
print(f"     Wa = ((W + w)/g) a = {Wa:.1f} N")
print()
print(f"  d) STARTING IMPACT, taut rope so slack h = 0, slide 16:")
print(f"     Wst = 2(W + w) = {Wst:.1f} N")
print()

# ═══ PASS 5.  Steps 6 and 7 ═══════════════════════════════════════════════
print("5. EFFECTIVE LOADS AND THE ACTUAL FACTOR OF SAFETY   steps 6 and 7")
print("-" * 74)
print(f"  Sheave adopted: {SHEAVE_MULT} d = {D_SHEAVE:.0f} mm.")
print(f"  Table 20.12's own row for a hoisting rope is 30d minimum, 45d")
print(f"  preferred. At 45d the starting case gives FoS {results[45][8]:.2f} against the {FOS_TABLE}")
print(f"  the table requires, which passes by {(results[45][8] / FOS_TABLE - 1) * 100:.0f} percent and is a coin toss.")
print(f"  Khurmi's own sentence under the table settles it: 'if the space")
print(f"  allows, then the large diameters should be employed which give better")
print(f"  and more economical service'. Space allows, and 60d is a diameter the")
print(f"  same table already lists for 6 x 19.")
print()
print(f"    condition                        effective load    actual FoS")
for label, load in (("normal working, Sd + Sb", eff_norm),
                    ("starting, Sst + Sb", eff_start),
                    ("accelerating, Sd + Sb + Sa", eff_acc)):
    fos = F_break / load
    print(f"    {label:<32} {load:8.0f} N      {fos:5.2f}   "
          f"{'PASS' if fos >= FOS_TABLE else 'FAIL'}")
print(f"    against the Table 20.11 requirement of {FOS_TABLE}")
print()
print(f"  THE GOVERNING CASE IS STARTING, not normal working, because the")
print(f"  starting impact doubles the direct load while the bending term stays")
print(f"  where it is. That ordering is worth reporting: a hoist this lightly")
print(f"  loaded is limited by the two things that have nothing to do with the")
print(f"  mass being lifted.")
print()
print(f"  AND THE DECLARED INPUTS DO NOT MATTER, which is the point of declaring")
print(f"  them and then testing them:")
sens_carrier = (W + w_rope + Wb) / (M_SACK * G + w_rope + Wb)
print(f"    the {M_CARRIER:.0f} kg carrier allowance moves the working load by "
      f"{(sens_carrier - 1) * 100:.1f} percent")
print(f"    doubling the hoist speed to {2 * V_HOIST} m/s moves it by "
      f"{Wa / eff_norm * 100:.2f} percent, because")
print(f"      Wa is {Wa:.1f} N against a {Wb:.0f} N bending load")
print(f"    Neither can change a verdict. The sheave diameter can, and does.")
print()

# ═══ PASS 6.  The rope end ════════════════════════════════════════════════
print("6. THE ROPE END   Khurmi Table 20.13 p.749")
print("-" * 74)
print("    Type of fastening                                 Efficiency")
for f, e, mark in (("Wire rope socket with zinc", "100 percent", "  <-"),
                   ("Thimble with four or five wire tucks", "90 percent", ""),
                   ("Special offset thimble with clips", "90 percent", ""),
                   ("Regular thimble with clips", "85 percent", ""),
                   ("Three bolt wire clamps", "75 percent", "")):
    print(f"    {f:<50}{e}{mark}")
print()
fos_75 = F_break * 0.75 / eff_start
fos_85 = F_break * 0.85 / eff_start
print(f"  THE FASTENER IS LOAD BEARING HERE, WHICH WAS NOT EXPECTED. On an")
print(f"  {F_break / eff_start:.2f} margin it looked like a free choice, and it is not:")
print()
for name, eff in (("regular thimble with clips", 0.85),
                  ("three bolt wire clamps", 0.75)):
    f = F_break * eff / eff_start
    print(f"    {name:<30} {eff:.0%}   FoS {f:5.2f}   "
          f"{'PASS' if f >= FOS_TABLE else 'FAIL'}")
print(f"    against the Table 20.11 requirement of {FOS_TABLE}")
print()
print(f"  So three bolt wire clamps are EXCLUDED, at {fos_75:.2f}, and the cheapest")
print(f"  fastening that works is the regular thimble with clips at {fos_85:.2f}.")
print(f"  That is specified rather than the zinc socket because it is")
print(f"  inspectable and re-makeable on site, and this is a machine whose")
print(f"  hoist rope is a wear item. But it is now a REQUIREMENT rather than a")
print(f"  preference, and the drawing has to say so: the 75 percent option is")
print(f"  the one a workshop reaches for by default.")
print()
print(f"  Khurmi's warning under the same table is carried too: SPLICES ARE")
print(f"  AVOIDED, because a splice costs 25 to 30 percent of ultimate strength")
print(f"  and that is more than the fastener choice above.")
print()

# ═══ VERDICT ═══════════════════════════════════════════════════════════════
print("=" * 74)
# The table-named application is a literal True, an attestation, and the
# available nominal size and the excluded fastener are facts. The carrier
# allowance is a two-sided band around 1. Strength, sheave ratio and every
# factor of safety carry real margins against Table 20.11 and 20.12.
check_true("rope type matches Table 20.5's named application", True)
check_true("rope diameter is an available nominal size", D_ROPE >= 6, f"{D_ROPE:.0f} mm")
check("strength requirement is met with margin", D_ROPE, d_req,
      higher_is_better=True, unit="mm")
check("sheave at or above Table 20.12 minimum for 6 x 19", D_SHEAVE, 30 * D_ROPE,
      higher_is_better=True, unit="mm")
check("normal working FoS meets Table 20.11", F_break / eff_norm, FOS_TABLE,
      higher_is_better=True)
check("starting FoS meets Table 20.11", F_break / eff_start, FOS_TABLE,
      higher_is_better=True, note="governing case")
check("accelerating FoS meets Table 20.11", F_break / eff_acc, FOS_TABLE,
      higher_is_better=True)
check("specified 85 percent fastener clears the required FoS", fos_85, FOS_TABLE,
      higher_is_better=True)
check_true("the excluded 75 percent fastener is correctly excluded", fos_75 < FOS_TABLE,
           f"FoS {fos_75:.2f} against {FOS_TABLE}")
check_true("declared carrier allowance cannot change a verdict",
           abs(sens_carrier - 1) < 0.05, f"sensitivity {sens_carrier:.3f}")
print()
print("  FOR params.json hoist:")
for k, v in (("rope_designation", "6 x 19"),
             ("rope_diameter_mm", f"{D_ROPE:.0f}"),
             ("rope_selected_by", "smallest available nominal, not strength"),
             ("wire_diameter_mm", f"{dw:.3f}"),
             ("rope_area_mm2", f"{A:.2f}"),
             ("breaking_load_N", f"{F_break:,.0f}"),
             ("sheave_diameter_mm", f"{D_SHEAVE:.0f}"),
             ("sheave_basis", f"{SHEAVE_MULT}d, Table 20.12"),
             ("bending_load_N", f"{Wb:.0f}"),
             ("bending_share_of_working_load", f"{Wb / eff_norm * 100:.0f} percent"),
             ("starting_impact_load_N", f"{Wst:.0f}"),
             ("governing_case", "starting"),
             ("factor_of_safety_required", FOS_TABLE),
             ("factor_of_safety_actual", f"{F_break / eff_start:.2f}"),
             ("fastener", "regular thimble with clips, 85 percent, REQUIRED"),
             ("fastener_excluded", "three bolt wire clamps, 75 percent, FoS 6.50"),
             ("hoist_speed_m_per_s", V_HOIST)):
    print(f"    {k:<36} {v}")

gate("wire_rope", section="H", title="Wire rope sack hoist")
