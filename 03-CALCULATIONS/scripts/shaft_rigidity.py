"""Rotor shaft, rigidity checks.  The two things shafting.md still owed.

shafting.md closed the STRENGTH case (ASME code at 45 mm, plus a Soderberg
fatigue second route) and recorded two outstanding items:

  1. a deflection and slope check at the bearing seats
  2. a stress concentration check at any shoulder fillet

This file does both, and it separates them honestly, because Khurmi does not
treat them the same way.

WHAT KHURMI GIVES, AND WHAT HE DOES NOT (Art. 14.14, read from the book on
2026-09-05 rather than recalled):

  TORSIONAL rigidity: he gives a METHOD, theta = T L / (J G), AND a LIMIT.
  Three limits in fact, and he names which is which. 0.25 degree per metre for
  a camshaft, where valve timing is at stake. 2.5 to 3 degrees per metre for
  line or transmission shafting. And the one he calls "the widely used"
  figure, 1 degree in a length equal to twenty times the shaft diameter. We
  hold the widely used one. This check is therefore fully inside course
  material, limit included.

  LATERAL rigidity: he gives only the METHOD. His words are that for a shaft
  of uniform cross-section "the lateral deflection may be obtained by using
  the deflection formulae as in Strength of Materials", and for a variable
  section, from d2y/dx2 = M/EI. HE TABLES NO PERMISSIBLE DEFLECTION AND NO
  PERMISSIBLE SLOPE. So the method below is his and the acceptance limits are
  NOT, and they are declared as outside sources rather than slipped in. This
  is the same gap as the 0.01C bearing minimum load rule: the course material
  simply stops before the number.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/shaft_rigidity.py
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


# ── inputs, all from the spec ───────────────────────────────────────────────
D = spec("rotor_shaft.diameter_mm")
A = spec("rotor_shaft.overhang_mm")          # sheave centre to bearing A
L = spec("rotor_shaft.span_mm")              # bearing A to bearing B
XR = spec("rotor_shaft.rotor_from_A_mm")     # bearing A to rotor centre
FB = spec("vbelt.overhung_pull_N")           # horizontal, motor beside the rotor
T = spec("rotor.torque_Nm") * 1000.0         # N.mm
KEY_L = spec("keys.rotor_key_length_mm")

# Rotor column mass, measured off the assembly rather than estimated.
M_ROTOR = 49.4      # kg, modelled rotor train, as rotor_shaft_reactions.py
G_ACC = 9.81
W = M_ROTOR * G_ACC                          # N, vertical

# Material constants. NOT from Khurmi's tables: E and G for steel are physical
# constants of the material rather than design allowables, and he uses them as
# givens in his own examples (Example 14.21 is handed G = 84 GPa in its
# statement). Standard values for structural and machinery steel.
E = 200_000.0                                # N/mm2
G_MOD = 80_000.0                             # N/mm2

I = math.pi * D ** 4 / 64                    # mm4, second moment of area
J = math.pi * D ** 4 / 32                    # mm4, polar

print("ROTOR SHAFT, RIGIDITY CHECKS")
print("=" * 74)
print(f"  d = {D:.0f} mm, overhang a = {A:.0f} mm, span L = {L:.0f} mm, "
      f"rotor at {XR:.0f} mm from A")
print(f"  I = {I:,.0f} mm4,  J = {J:,.0f} mm4")
print(f"  belt pull FB = {FB:,.1f} N HORIZONTAL, rotor weight W = {W:,.1f} N "
      f"VERTICAL ({M_ROTOR:.2f} kg modelled)")
print()

# ── 1. TORSIONAL RIGIDITY, method AND limit from Khurmi Art. 14.14 ──────────
print("1. TORSIONAL RIGIDITY   Khurmi Art. 14.14, method and limit both his")
print("-" * 74)
# The torque is carried from the sheave to the rotor, so the twisted length is
# sheave centre to rotor centre, not the whole shaft.
L_TWIST = A + XR
theta_rad = T * L_TWIST / (J * G_MOD)
theta_deg = math.degrees(theta_rad)
# "1 degree in a length equal to twenty times the diameter"
allow_deg = 1.0 * L_TWIST / (20 * D)
print(f"  torque path is sheave to rotor, L = {A:.0f} + {XR:.0f} = {L_TWIST:.0f} mm")
print(f"  theta = T L / (J G) = {theta_deg:.5f} deg over that length")
print(f"  allowable at 1 deg per 20d = 1 x {L_TWIST:.0f} / (20 x {D:.0f}) "
      f"= {allow_deg:.4f} deg")
ok_t = theta_deg <= allow_deg
print(f"  {theta_deg:.5f} against {allow_deg:.4f}  ->  "
      f"{'PASS' if ok_t else 'FAIL'}, margin {allow_deg / theta_deg:,.0f}x")
print(f"  Also against his per-metre figures: {theta_deg / (L_TWIST / 1000):.4f} "
      f"deg/m, against 2.5 to 3 for transmission shafting  ->  "
      f"{'PASS' if theta_deg / (L_TWIST / 1000) <= 2.5 else 'FAIL'}")
print("  Not close, and that is expected: this shaft is sized by BENDING, at")
print("  M/T = 10.9. A bending-limited shaft is enormously stiff in torsion.")
print()

# ── 2. LATERAL RIGIDITY, method from Khurmi, limits from OUTSIDE ────────────
print("2. LATERAL RIGIDITY   Khurmi Art. 14.14 gives the METHOD only")
print("-" * 74)
print("  Standard results for a simply supported beam, superposed. The two")
print("  loads are PERPENDICULAR (belt pull horizontal, rotor weight vertical)")
print("  because the motor sits beside the rotor, so they are combined in")
print("  quadrature at the end rather than added.")
print()

# (a) overhung load FB at distance A beyond support A, horizontal plane
#     tip deflection  = P a^2 (L + a) / (3 E I)
#     slope at A      = P a L / (3 E I)
#     slope at B      = P a L / (6 E I)
d_tip_h = FB * A ** 2 * (L + A) / (3 * E * I)
sl_a_h = FB * A * L / (3 * E * I)
sl_b_h = FB * A * L / (6 * E * I)

# (b) central load W on the span, vertical plane
#     mid deflection  = W L^3 / (48 E I)
#     slope at ends   = W L^2 / (16 E I)
d_mid_v = W * L ** 3 / (48 * E * I)
sl_a_v = W * L ** 2 / (16 * E * I)
sl_b_v = sl_a_v

print(f"  (a) overhung belt pull, horizontal plane")
print(f"      sheave tip deflection  = FB a^2 (L+a) / 3EI = {d_tip_h:.4f} mm")
print(f"      slope at A = {sl_a_h * 1000:.4f} mrad, at B = {sl_b_h * 1000:.4f} mrad")
print(f"  (b) rotor weight at mid-span, vertical plane")
print(f"      mid-span deflection    = W L^3 / 48EI = {d_mid_v:.4f} mm")
print(f"      slope at A = B = {sl_a_v * 1000:.4f} mrad")
print()

sl_a = math.hypot(sl_a_h, sl_a_v)
sl_b = math.hypot(sl_b_h, sl_b_v)
print(f"  resultant slope at bearing A = {sl_a * 1000:.4f} mrad "
      f"({math.degrees(sl_a) * 60:.2f} minutes of arc)")
print(f"  resultant slope at bearing B = {sl_b * 1000:.4f} mrad "
      f"({math.degrees(sl_b) * 60:.2f} minutes of arc)")
print(f"  sheave tip deflection {d_tip_h:.4f} mm, rotor mid-span "
      f"{d_mid_v:.4f} mm")
print()

# ── acceptance, and where each limit comes from ─────────────────────────────
print("  ACCEPTANCE LIMITS, AND THIS IS WHERE THE COURSE MATERIAL STOPS")
print("  " + "-" * 70)
LIM_SLOPE_MRAD = 1.75          # deep groove ball bearing misalignment allowance
LIM_DEFL_PER_L = 1 / 3000.0    # common machinery limit, deflection per span

print(f"  slope at a deep groove ball bearing: taken as {LIM_SLOPE_MRAD} mrad")
print(f"    ({math.degrees(LIM_SLOPE_MRAD / 1000) * 60:.1f} minutes of arc). "
      f"NOT IN LEC 10 AND NOT IN KHURMI.")
print(f"    Lecture 10 was searched on 2026-09-05: it never mentions permissible")
print(f"    misalignment, exactly as it never mentions minimum load. This needs")
print(f"    the SAME manufacturer catalogue citation as the 0.01C rule, and it")
print(f"    is logged with it at OPEN-QUESTIONS.md item 15.")
for label, sl in (("bearing A", sl_a), ("bearing B", sl_b)):
    ok = sl * 1000 <= LIM_SLOPE_MRAD
    print(f"    {label}: {sl * 1000:.4f} mrad against {LIM_SLOPE_MRAD} -> "
          f"{'PASS' if ok else 'FAIL'}, margin {LIM_SLOPE_MRAD / (sl * 1000):.1f}x")

print()
lim_span = L * LIM_DEFL_PER_L
ok_d = d_mid_v <= lim_span
print(f"  span deflection limit L/3000 = {lim_span:.4f} mm. ALSO NOT IN KHURMI.")
print(f"    A general machinery rule of thumb, declared as such. Khurmi tables")
print(f"    no permissible lateral deflection at all.")
print(f"    mid-span {d_mid_v:.4f} mm against {lim_span:.4f} -> "
      f"{'PASS' if ok_d else 'FAIL'}, margin {lim_span / d_mid_v:.1f}x")
print()
print("  READ THE RESULT HONESTLY. Both checks pass by wide margins, and the")
print("  reason is not that the shaft was designed for stiffness. It is that a")
print("  shaft sized on the ASME code at the WORST corner of Khurmi's heavy")
print("  shock band, for a bending moment 10.9 times its torque, comes out so")
print("  much larger than rigidity needs that rigidity was never going to")
print("  bind. That is worth one sentence in the paper: the check is reported")
print("  because it was owed, and it confirms strength governs, which is the")
print("  useful finding rather than the margins themselves.")
print()

# ── 3. SHOULDER FILLET STRESS CONCENTRATION ────────────────────────────────
print("3. SHOULDER FILLET STRESS CONCENTRATION")
print("-" * 74)
print(f"  THERE IS NO SHOULDER ON THIS SHAFT. It runs {D:.0f} mm end to end.")
print("  bearings.NO_SHAFT_STEP settled why: a bearing's last two digits set")
print("  the BORE and its series digit sets the OD and width, so 6409 and 6209")
print("  both bore 45 mm and dropping a series changes the outside of the")
print("  bearing, not the inside. An earlier note claiming a step was REQUIRED")
print("  was wrong and is corrected.")
print()
print("  So the item shafting.md owed is answered by there being nothing to")
print("  check, and that answer is only worth anything if the reason is stated.")
print("  The stress raiser that DOES exist is the keyway, and shaft_fatigue.py")
print("  already carries it at Kfb = 1.6 in bending and 1.3 in torsion, which")
print("  is Khurmi's own figure for a keyway at a pulley (his Example at")
print("  Art. 6, 'the stress concentration factors for the keyway at the")
print("  pulley in bending and in torsion are 1.6 and 1.3 respectively').")
print()
print("  WHAT IS STILL OPEN, and it is a fastening question not a stress one:")
print("  the bearings need AXIAL location. On a plain shaft that is a circlip")
print("  groove, a locknut and tab washer, or an adapter sleeve. A circlip")
print("  groove is itself a sharp stress raiser, worse than a generous")
print("  shoulder fillet, so if that route is taken this check comes back.")
print(f"  The rotor keyway already runs {KEY_L:.0f} mm under the disc stack and")
print(f"  the sheave keyway {spec('keys.sheave_key_length_mm'):.0f} mm, so two of")
print("  the three hubs are already located against the key in rotation. Axial")
print("  location is the remaining half of the job.")
print()

print("=" * 74)
print("PUBLISHES TO params.json")
print(f"  rotor_shaft.torsional_deflection_deg      {theta_deg:.5f}")
print(f"  rotor_shaft.slope_at_A_mrad               {sl_a * 1000:.4f}")
print(f"  rotor_shaft.slope_at_B_mrad               {sl_b * 1000:.4f}")
print(f"  rotor_shaft.sheave_tip_deflection_mm      {d_tip_h:.4f}")
print(f"  rotor_shaft.rotor_deflection_mm           {d_mid_v:.4f}")
print("  Closes the two items shafting.md listed as outstanding.")

# ── GATE, added 2026-09-15 so run_all.py can fail on this file ─────────────
_ok_slopes = all(s * 1000 <= LIM_SLOPE_MRAD for s in (sl_a, sl_b))
print()
for _label, _ok in (("torsion within 1 deg per 20d", ok_t), ("bearing slopes within 1.75 mrad", _ok_slopes),
                    ("mid-span deflection within L/3000", ok_d)):
    print(f"  {'PASS' if _ok else 'FAIL'}  {_label}")
# Recorded silently beside the printed lines, so the transcript is unchanged.
margin("torsion within 1 deg per 20d", theta_deg, allow_deg,
       higher_is_better=False, unit="deg", note="Khurmi, sheave to rotor length")
margin("bearing slopes within 1.75 mrad", max(sl_a, sl_b) * 1000, LIM_SLOPE_MRAD,
       higher_is_better=False, unit="mrad", note="limit outside lecture and Khurmi")
margin("mid-span deflection within L/3000", d_mid_v, lim_span,
       higher_is_better=False, unit="mm", note="machinery rule of thumb, declared")
gate("shaft_rigidity", section="I", title="Rotor shaft rigidity")
