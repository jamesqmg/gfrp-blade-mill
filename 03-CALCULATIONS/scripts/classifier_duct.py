"""Classifier ducting: bore from a cited transport velocity, and its pressure drop.  SPRINT-PLAN B5.

WRITTEN 2026-09-15. chute.py left the duct from the chute to the classifier NOT
DESIGNED, and SPRINT-PLAN section 4 said why it could not be done in-house: the
bore is set by a minimum transport velocity, and Khurmi does not do air ducts.
That velocity is now CITED, declared outside the course material:

  HSE HSG258, Controlling airborne contaminants at work, third edition 2017,
  Table 12, Recommended minimum duct velocities:
      Gases and non-condensing vapours                              5 m/s
      Condensing vapours, fume and smoke                           10 m/s
      Low or medium density, low moisture dusts (plastic dust),
        fine dusts and mists                                       15 m/s
    > Process dust (cement dust, brick dust, wood shavings,
        grinding dust)                                        around 20 m/s
      Large particles, aggregating and damp dusts                around 25 m/s

Milled GFRP leaving a hammer mill through an 8 mm screen is GRINDING DUST, and
the 15 m/s plastic-dust row is not taken: the stream carries fibre bundles up
to the screen aperture, not only fines.

THE AIR IS THE CLASSIFIER'S OWN. flat-belt.md C.8 sets 0.0579 m3/s through the
763 mm throat; all of it enters with the feed through the pickup duct and
leaves with the fines through the duct to the fan, so both ducts carry the same
volume and take the same bore.

Declared outside the course material, besides HSG258: air at 1.2 kg/m3 and
1.8e-5 Pa.s (the values flat-belt.md already uses), galvanised steel roughness
0.15 mm, the Swamee-Jain explicit friction factor, fitting loss coefficients,
and the duct route lengths, which are bounds on the concept routing rather than
measurements of it. The solids-acceleration term is first principles, momentum.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/classifier_duct.py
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


Q = spec("classifier.air_flow_m3_s")
M_SOLIDS = spec("duty.throughput_kg_per_h") / 3600
DP_ALLOW = 3000.0                     # Pa, the static pressure flat-belt.md sized the fan on
V_MIN = 20.0                          # m/s, HSG258 Table 12, process and grinding dust
RHO, MU = 1.2, 1.8e-5
ROUGH = 0.15e-3                       # m, galvanised steel, declared
BORE_STEP = 5.0                       # mm, bores considered in whole 5 mm steps
ROUTE = {"pickup duct, chute to classifier": (4.0, 0.5 + 4 * 0.3),    # (length m, sum K: entry + 4 bends)
         "fines duct, classifier to fan": (2.5, 3 * 0.3 + 1.0)}       # (3 bends + exit)

checks = []


def check(label, ok, value="", allow=""):
    checks.append(ok)
    print(f"  {'PASS' if ok else 'FAIL'}  {label:56} {value:>12} {allow:>10}")


print("CLASSIFIER DUCTING   HSG258 Table 12, declared outside the course material")
print("=" * 82)
D_max = math.sqrt(4 * Q / (math.pi * V_MIN)) * 1000                     # largest bore at 20 m/s
D = math.floor(D_max / BORE_STEP) * BORE_STEP
A = math.pi / 4 * (D / 1000) ** 2
v = Q / A
Re = RHO * v * (D / 1000) / MU
f = 0.25 / math.log10(ROUGH / (3.7 * D / 1000) + 5.74 / Re ** 0.9) ** 2
q_dyn = RHO * v ** 2 / 2
loading = M_SOLIDS / (Q * RHO)
dp_acc = M_SOLIDS * v / A                                               # accelerating the feed from rest
print(f"  largest bore holding {V_MIN:.0f} m/s at Q = {Q} m3/s     D = sqrt(4Q / pi v) = {D_max:.1f} mm")
print(f"  bore taken, next whole {BORE_STEP:.0f} mm below      D = {D:.0f} mm, A = {A * 1e6:.0f} mm2")
print(f"  duct velocity                              v = Q / A = {v:.2f} m/s")
print(f"  Reynolds number                            Re = {Re:,.0f}, turbulent")
print(f"  Swamee-Jain friction factor                f = {f:.4f}")
print(f"  dynamic pressure                           rho v2 / 2 = {q_dyn:.1f} Pa")
print(f"  solids loading                             {M_SOLIDS:.4f} / {Q * RHO:.4f} = {loading:.2f} kg solids per kg air")
print(f"  solids acceleration, momentum              m_s v / A = {dp_acc:.0f} Pa")
print()
dp_total = dp_acc
for name, (L, K) in ROUTE.items():
    dp = (f * L / (D / 1000) + K) * q_dyn
    dp_total += dp
    print(f"  {name:36} L {L:.1f} m, sum K {K:.1f}   dp = (fL/D + K) q = {dp:.0f} Pa")
print(f"  {'total, air friction plus acceleration':36} {dp_total:>30.0f} Pa")
print()

# ── SOLIDS FRICTION AND LIFT, OPEN-QUESTIONS 70, added 2026-09-16 ──────────
# DECLARED OUTSIDE THE COURSE MATERIAL. Yang (1978) horizontal solid friction
# factor, as given in Gomes, Mesquita, Mesquita and Silva, COBEM 2009, eq. (7),
# with the wall friction force per unit volume of eq. (11). Equation read off
# the rendered PDF page, bib key gomes2009cobem:
#     f_s = 0.02925 (1 - e)/e^3 [ (1 - e) v_g / sqrt(g D) ]^-1.15
#     F_p = f_s rho_s (1 - e) v_s^2 / (2 D)          Pa per metre of duct
# Two inputs are not known and are SWEPT, the worst corner taken:
#   solids velocity v_s, 0.5 to 1.0 of the air velocity (slip is not modelled)
#   particle density, resin 1,200 to E-glass 2,550 kg/m3 (flat-belt.md)
# The lift of the solids is added as rho_s (1 - e) g dH over a DECLARED 2.0 m
# total rise bound (pickup under the frame up to the classifier inlet, then up
# to the fan), which also does not depend on the density: m_s g dH / (v_s A).
G = 9.81
L_ROUTE = sum(L for L, _ in ROUTE.values())
DH_BOUND = 2.0
dp_fric_worst, worst_at = 0.0, None
for rho_s in (1200.0, 1850.0, 2550.0):
    for slip in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        v_s = slip * v
        one_minus_e = M_SOLIDS / (rho_s * v_s * A)
        e = 1 - one_minus_e
        f_s = 0.02925 * one_minus_e / e ** 3 * (one_minus_e * v / math.sqrt(G * D / 1000)) ** -1.15
        F_p = f_s * rho_s * one_minus_e * v_s ** 2 / (2 * D / 1000)
        if F_p * L_ROUTE > dp_fric_worst:
            dp_fric_worst, worst_at = F_p * L_ROUTE, (rho_s, slip, f_s, one_minus_e)
dp_lift = M_SOLIDS * G * DH_BOUND / (0.5 * v * A)          # slowest solids, the worst case
rho_w, slip_w, f_w, phi_w = worst_at
print("  SOLIDS FRICTION AND LIFT, Yang (1978) via COBEM 2009 eq. (7) and (11), OQ70")
print(f"    worst corner: particle {rho_w:.0f} kg/m3, v_s = {slip_w:.1f} v_g, solids fraction {phi_w:.2e},"
      f" f_s = {f_w:.4f}")
print(f"    solids wall friction over {L_ROUTE:.1f} m of duct          {dp_fric_worst:>8.0f} Pa")
print(f"    solids lift, {DH_BOUND:.1f} m declared rise, v_s = 0.5 v_g    {dp_lift:>8.0f} Pa")
dp_total += dp_fric_worst + dp_lift
print(f"  {'TOTAL, air, acceleration, solids friction, lift':48} {dp_total:>18.0f} Pa")
print()
print("CHECKS")
print("-" * 82)
check("duct velocity at or above HSG258 grinding dust minimum", v >= V_MIN, f"{v:.2f}", f"{V_MIN:.0f}")
check("bore passes the largest screened piece with room", D >= 5 * spec("classifier.screen_aperture_mm"),
      f"{D:.0f}", f"{5 * spec('classifier.screen_aperture_mm'):.0f}")
check("duct loss inside the fan's 3 kPa static allowance", dp_total < DP_ALLOW, f"{dp_total:.0f}", f"{DP_ALLOW:.0f}")
margin("duct velocity at or above HSG258 grinding dust minimum", v, V_MIN, True, "m/s", "HSG258 Table 12")
margin("bore passes the largest screened piece with room", D, 5 * spec("classifier.screen_aperture_mm"),
       True, "mm", "5 x screen aperture")
margin("duct loss inside the fan's 3 kPa static allowance", dp_total, DP_ALLOW, False, "Pa")
print()
print(f"  LEFT IN THE ALLOWANCE, {DP_ALLOW - dp_total:.0f} Pa, for the classifier body and whatever")
print(f"  collector follows the fan. Solids friction is now carried (OQ70 closed).")
print()
print(f"  PUBLISHES classifier.duct_bore_mm {D:.0f}, classifier.duct_velocity_m_s {v:.2f},")
print(f"  classifier.duct_pressure_drop_Pa {dp_total:.0f}")
gate("classifier_duct", section="C", title="Classifier ducting")
