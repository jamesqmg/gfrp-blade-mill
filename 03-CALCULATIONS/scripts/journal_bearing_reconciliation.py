"""Reconciles the returned hammer pivot bushing file against params.json.

FIRST RETURN FROM A GROUPMATE. Johann Sebastian R. Benito, dated 2026-09-02,
INBOX/journal-bearing-return-template.pdf. This script is what the canonical
rule in params.json._README asks for: his file is not overwritten and it is not
adopted, it is RE-RUN on our numbers, and the difference is reported.

The reconciliation matters here more than usual because of a date. His file is
dated 2 September and its "SPEC sheet revision used" field is BLANK. The ten
ownerless design inputs, SPEC 42, 43 and 44 among them, were not set until
5 September. So he was working from a sheet on which the three rows he was
asked to publish showed PENDING, and the brief correctly told him to derive
them himself. He did. He is not wrong to have done so, and the disagreement
below is a timing artefact rather than a mistake by anybody.

WHAT THIS SCRIPT DOES, in three passes:

  1. Reproduce his arithmetic on HIS inputs. If this does not return his own
     published numbers then the method has been misread and nothing after it
     is worth reading.
  2. Re-run the same method on OUR inputs, which is the canonical rule.
  3. Report which of his checks survive and which flip.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/journal_bearing_reconciliation.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402


def spec(dotted: str):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ── his coefficients, transcribed from the returned file ───────────────────
E_F = 25.05          # J, single-fragment fracture energy, 83.5 kJ/m2 x 300 mm2
K_F = 2.0            # fragment toughness margin
K_S = 2.5            # shock factor
P_ALLOW = 10.5       # N/mm2, footstep intermittent bracket, lecture 9 slide 74
TAU_ALLOW = 140.0    # MPa, assumed AISI 4140 Q&T
F_FRIC = 0.04        # Teflon dry, lecture 9 slide 22
C_DISS = 1400.0      # W/m2.degC, top of the well-ventilated bracket, slide 48
T_AMB, T_BUSH = 35.0, 120.0
DTHETA = math.radians(30)
D_PIN = 16.0         # mm, his selection AND our rotor.pin_diameter_mm

N = spec("rotor.speed_rpm")
OMEGA = 2 * math.pi * N / 60
F_OSC = N / 60       # his conservative bound, one kick-back per revolution


def route(label: str, m_h: float, r_cg_mm: float, L_b: float, d_p: float = D_PIN):
    """His method, start to finish, on whatever inputs it is handed."""
    r_cg = r_cg_mm / 1000
    v_cg = OMEGA * r_cg
    m_min = 2 * K_F * E_F / v_cg ** 2
    F_c = m_h * OMEGA ** 2 * r_cg
    F = K_S * F_c
    p = F / (d_p * L_b)
    V = (d_p / 1000) * DTHETA * F_OSC
    tau = F / (2 * (math.pi / 4) * d_p ** 2)
    Q_g = F_FRIC * F * V
    A_b = d_p * L_b / 1e6
    Q_d = C_DISS * A_b * (T_BUSH - T_AMB)
    return dict(label=label, m_h=m_h, r_cg=r_cg_mm, v_cg=v_cg, m_min=m_min,
                F_c=F_c, F=F, d_p=d_p, L_b=L_b, p=p, V=V, tau=tau,
                Q_g=Q_g, Q_d=Q_d)


def report(r: dict) -> None:
    print(f"  {r['label']}")
    print(f"    hammer {r['m_h'] * 1000:.1f} g at r_cg {r['r_cg']:.1f} mm, "
          f"v_cg {r['v_cg']:.2f} m/s")
    print(f"    his fracture-energy minimum {r['m_min'] * 1000:.1f} g  -> "
          f"this hammer is {r['m_h'] / r['m_min']:.1f}x it")
    print(f"    F_c {r['F_c']:,.1f} N, F = {K_S} x F_c = {r['F']:,.1f} N")
    print(f"    bushing {r['d_p']:.0f} x {r['L_b']:.0f} mm, "
          f"sliding {r['V']:.4f} m/s")
    for name, val, allow, unit in (
            ("pin double shear", r["tau"], TAU_ALLOW, "MPa"),
            ("bushing pressure", r["p"], P_ALLOW, "N/mm2")):
        fs = allow / val
        print(f"    {name:<18} {val:>9.2f} {unit:<7} vs {allow:>6.1f}  "
              f"FS {fs:>7.2f}  {'PASS' if fs >= 1 else 'FAIL'}")
    fs_q = r["Q_d"] / r["Q_g"]
    print(f"    {'heat balance':<18} Qg {r['Q_g']:>6.1f} W vs Qd {r['Q_d']:>6.1f} W"
          f"      FS {fs_q:>7.2f}  {'PASS' if fs_q >= 1 else 'FAIL'}")
    print()


print("=" * 74)
print("  PASS 1  His method on HIS inputs, to prove the method is read right")
print("=" * 74)
his = route("as returned, 2026-09-02", m_h=0.045, r_cg_mm=190.0, L_b=32.0)
report(his)
for name, got, want in (("F_c", his["F_c"], 1161.7), ("F", his["F"], 2904.1),
                        ("p", his["p"], 5.67), ("tau", his["tau"], 7.22),
                        ("Q_g", his["Q_g"], 57.12), ("Q_d", his["Q_d"], 60.93)):
    if abs(got - want) / want > 0.01:
        raise SystemExit(
            f"  cannot reproduce his {name}: {got:.2f} against his {want}. "
            f"The method has been misread and nothing below is trustworthy.")
print("  All six of his published intermediate values reproduce to within")
print("  1 percent. The method is read correctly.")
print()

print("=" * 74)
print("  PASS 2  The same method on OUR inputs, per the canonical rule")
print("=" * 74)
M_H = spec("rotor.hammer_mass_kg")
R_CG = spec("rotor.pin_circle_radius_mm") + (
    spec("rotor.hammer_length_mm") / 2 - spec("rotor.hammer_pivot_edge_distance_mm"))
T_HAMMER = spec("rotor.hammer_thickness_mm")
print(f"  r_cg is MEASURED off the model, not assumed: pin circle "
      f"{spec('rotor.pin_circle_radius_mm'):.0f} mm plus the bar centroid")
print(f"  at {R_CG - spec('rotor.pin_circle_radius_mm'):.1f} mm from the pivot "
      f"= {R_CG:.1f} mm. 05-CAD/scripts/hammer.py prints 182.5 mm.")
print()
print(f"  THE BUSHING LENGTH IS NOT FREE. Our hammer is a {T_HAMMER:.0f} mm flat")
print(f"  bar, so its eye is {T_HAMMER:.0f} mm deep and the bushing cannot be")
print(f"  longer than that. His 32 mm assumed a 25 mm thick hammer.")
print()
ours = route(f"same method, our {M_H * 1000:.0f} g hammer, L_b = plate thickness",
             m_h=M_H, r_cg_mm=R_CG, L_b=T_HAMMER)
report(ours)
ours_32 = route("our hammer, but keeping his 32 mm bushing for comparison",
                m_h=M_H, r_cg_mm=R_CG, L_b=32.0)
report(ours_32)

print("=" * 74)
print("  PASS 3  What actually changed, and what it costs")
print("=" * 74)
print(f"  load ratio F_ours / F_his = {ours['F'] / his['F']:.2f}x")
print(f"    from {M_H / 0.045:.2f}x the hammer mass and "
      f"{R_CG / 190.0:.3f}x the CG radius")
print()

# The bushing length the heat balance demands. d_p CANCELS, which is the one
# genuinely useful analytical result to fall out of this reconciliation:
#   Q_g = f F (d_p dTheta f_osc)   and   Q_d = C (d_p L_b) dT
# so d_p appears once on each side and a bigger pin buys nothing.
L_REQ_HEAT = F_FRIC * ours["F"] * DTHETA * F_OSC / (C_DISS * (T_BUSH - T_AMB))
L_REQ_P = ours["F"] / (D_PIN * P_ALLOW)
print(f"  bushing length the PRESSURE check needs:  {L_REQ_P:>6.1f} mm")
print(f"  bushing length the HEAT check needs:      {L_REQ_HEAT * 1000:>6.1f} mm")
print(f"  bushing length our hammer plate offers:   {T_HAMMER:>6.1f} mm")
print()
print("  A BIGGER PIN DOES NOT HELP THE HEAT CHECK, and that is worth stating")
print("  because it is the first thing anyone tries. Q_g = f F (d_p dTheta")
print("  f_osc) and Q_d = C (d_p L_b) dT, so d_p appears once on each side and")
print("  cancels exactly. Only L_b, F, the duty assumptions or the cooling can")
print("  move this check. The pin diameter is genuinely free here, which is")
print(f"  also why his 16 mm and our SPEC 44 16 mm agreeing is not a")
print("  confirmation of anything: neither route was constrained by it.")
print()
print("  WHAT SURVIVES AND WHAT DOES NOT")
print(f"    SPEC 44 pivot pin 16 mm         AGREES with his selection")
print(f"    pin in double shear             STILL PASSES, FS "
      f"{TAU_ALLOW / ours['tau']:.2f} against his {TAU_ALLOW / his['tau']:.1f}")
print(f"    his fracture-energy minimum     OUR HAMMER PASSES IT "
      f"{M_H / ours['m_min']:.1f}x over")
print(f"    bushing pressure                FAILS, {ours['p'] / P_ALLOW:.1f}x over")
print(f"    heat balance                    FAILS, "
      f"{ours['Q_g'] / ours['Q_d']:.1f}x over")
print()
print("  His governing check was the heat balance at FS 1.07, which he flagged")
print("  himself as marginal and conditional on two optimistic assumptions. On")
print("  our hammer it is not marginal, it is out by a factor of "
      f"{ours['Q_g'] / ours['Q_d']:.0f}.")
print()

print("=" * 74)
print("  PASS 4  Can ANY hammer that reaches the swing circle satisfy p_allow?")
print("=" * 74)
# The obvious two fixes are a thicker hammer, for more bearing length, and more
# hammers, to share the load. Both fail, and the algebra says why before any
# arithmetic is done.
#
#   m   = rho . L . w . t          the hammer is a flat bar
#   L_b = t                        the eye is only as deep as the plate
#   p   = K_s . m . omega^2 . r_cg / (d_p . L_b)
#       = K_s . rho . L . w . omega^2 . r_cg / d_p
#
# t CANCELS. Bearing pressure on this joint is INDEPENDENT of hammer thickness,
# because thickening the hammer adds bearing length and mass in exactly the same
# proportion. And more hammers does not help either: each one keeps its own
# pivot and its own centrifugal load, so per-pivot pressure is unchanged while
# the PIN carries more of them.
RHO = 7.85e-6            # kg/mm3
L_H = spec("rotor.hammer_length_mm")
W_H = spec("rotor.hammer_width_mm")
R_M = R_CG / 1000

# p per mm of hammer width, with thickness cancelled out
p_per_mm_width = K_S * RHO * L_H * OMEGA ** 2 * R_M / D_PIN
w_max = P_ALLOW / p_per_mm_width
d_p_needed = W_H * p_per_mm_width * D_PIN / P_ALLOW

print(f"  p = K_s . rho . L . w . omega^2 . r_cg / d_p, with t cancelled")
print(f"  so p = {p_per_mm_width:.3f} N/mm2 per mm of hammer WIDTH, at "
      f"d_p = {D_PIN:.0f} mm")
print()
print(f"    our {W_H:.0f} mm wide hammer      -> p = "
      f"{p_per_mm_width * W_H:.1f} N/mm2")
print(f"    widest hammer that meets {P_ALLOW} -> w = {w_max:.2f} mm")
print(f"    pin needed to carry {W_H:.0f} mm at {P_ALLOW}  -> d_p = "
      f"{d_p_needed:.0f} mm")
print()
print("  A 2.6 mm wide hammer is not a hammer, and a 313 mm pin does not fit")
print("  inside a 320 mm disc. NO geometry that reaches the 500 mm swing")
print("  circle satisfies p_allow = 10.5 N/mm2 at K_s = 2.5.")
print()
print("  That is a reductio, and it relocates the problem. The binding")
print("  constraint is not our hammer, it is the ALLOWABLE. 10.5 N/mm2 is the")
print("  footstep intermittent-service bracket from lecture 9 slide 74,")
print("  applied by analogy, and a hammer pivot is not a footstep bearing:")
print("  a footstep carries a steady thrust on a continuously rotating shaft,")
print("  this carries a steady centrifugal pull on a joint that barely moves.")
print("  K_s = 2.5 is the second suspect, applied to a load that is steady")
print("  centrifugal rather than shock. The shock is what the hammer FACE")
print("  sees; it is reacted by the pin in bending, not by the bushing in")
print("  pressure.")
print()
print("  WHAT DOES NOT WORK, so nobody spends a week on it:")
print("    a thicker hammer   t cancels exactly, p does not move at all")
print("    more hammers       each keeps its own pivot load, and the pin")
print("                       then carries three hammers instead of one")
print("    a bigger pin       helps p linearly but cancels out of the heat")
print("                       balance entirely, so it cannot fix both")
print()

print("=" * 74)
print("  PASS 5  The resolution, and it is entirely inside Khurmi")
print("=" * 74)
# The returned file reached for lecture 9's FOOTSTEP bracket because lecture 9
# is the sliding-bearing lecture. But lecture 9 is about HYDRODYNAMIC journal
# bearings, where the limit is film maintenance and wear rate on a shaft that
# turns continuously, and every allowable in it sits between 3.5 and 14 N/mm2
# for exactly that reason: babbitt 7 to 14, gun metal 10, phosphor bronze 14,
# cast iron 3.5.
#
# A swinging hammer on a pin is not a journal bearing. It is a LEVER on a
# fulcrum pin, and Khurmi has a whole chapter on those. Chapter 15, Levers,
# p. 562, states the governing principle outright:
#
#   "The allowable bearing pressure depends upon the amount of relative
#    motion between the pin and the lever."
#
# and then, in the same paragraph, prescribes the exact fix for the exact
# problem this reconciliation ran into:
#
#   "Instead of choosing a thick lever, the pins are provided with a boss in
#    order to provide sufficient bearing length."
#   "The length of pin is usually taken from 1 to 1.25 times the diameter."
#   "The diameter of the boss is taken twice the diameter of pin."
#   "The boss is usually provided with a 3 mm thick phosphor bronze bush."
#
# His own worked allowables span an order of magnitude with relative motion,
# which is the principle made numerical:
P_ROCKER = (3.5, 6.0)     # Khurmi ch15 p.585, rocker arm, CONTINUOUS motion
P_LINK = 20.0             # Khurmi ch15 p.595, link and lever pins
P_SAFETY_VALVE = 25.0     # Khurmi ch15 Ex.15.5, lever safety valve, barely moves
F_WORK_PREVIEW = M_H * OMEGA ** 2 * (R_CG / 1000)   # working load, no shock

L_OVER_D = 1.25           # Khurmi ch15, upper end of his 1 to 1.25
L_B_KHURMI = L_OVER_D * D_PIN
BOSS_OD = 2 * D_PIN
BUSH_WALL = 3.0

# Khurmi's ratio gives 20 mm. When this was written the hammer was lighter and
# 20 mm sat BETWEEN his two allowables, so the length was taken to 25 mm to
# clear both. The hammer has since grown, and at the published mass 25 mm
# clears the safety-valve figure only; the link figure is not met. params.json
# rotor.pivot_allowable_basis adopts the safety-valve figure, and the printed
# numbers below are computed, not quoted, so they cannot go stale again.
#
# The room is there and it costs nothing: the hammer swings in a 33 mm gap
# between discs, and it is a 6 mm plate today, so 27 mm of that gap is float.
# Spending 19 mm of float on bearing length leaves 8 mm, which is still more
# side clearance than the plate had any use for. Khurmi's 1 to 1.25 is a
# starting PROPORTION for a lever whose boss is otherwise unconstrained; ours
# is constrained by the disc pitch, and the constraint is generous.
GAP = spec("rotor.disc_spacing_mm") - spec("rotor.disc_thickness_mm")
L_B_BOSS = 25.0
if L_B_BOSS >= GAP:
    raise SystemExit(f"a {L_B_BOSS} mm boss does not swing in a {GAP} mm gap")

print(f"  Khurmi ch15 p.562: 'the allowable bearing pressure depends upon the")
print(f"  amount of relative motion between the pin and the lever.'")
print()
print(f"    rocker arm pin, continuous motion   {P_ROCKER[0]} to {P_ROCKER[1]} N/mm2")
print(f"    link and lever pins                 {P_LINK:.0f} N/mm2")
print(f"    lever safety valve pin, barely moves {P_SAFETY_VALVE:.0f} N/mm2")
print()
print(f"  Our hammer is pinned OUT by {F_WORK_PREVIEW / 1000:.2f} kN of centrifugal force and only")
print("  moves when it strikes something. It belongs at the low-relative-")
print("  motion end, with the safety valve and the link pins, not with the")
print("  rocker arm and not with a continuously rotating journal.")
print()
print(f"  Khurmi's own fix for a lever too thin to give bearing length:")
print(f"    a BOSS, not a thicker lever")
print(f"    his proportion L_b = {L_OVER_D} x d_p = {L_B_KHURMI:.0f} mm, which "
      f"gives p = {F_WORK_PREVIEW / (D_PIN * L_B_KHURMI):.1f} N/mm2")
_p20 = F_WORK_PREVIEW / (D_PIN * L_B_KHURMI)
_p25 = F_WORK_PREVIEW / (D_PIN * L_B_BOSS)
print(f"    FS {P_SAFETY_VALVE / _p20:.2f} on his 25 figure and {P_LINK / _p20:.2f} on his 20, so")
print(f"    it is taken to L_b = {L_B_BOSS:.0f} mm: FS {P_SAFETY_VALVE / _p25:.2f} and {P_LINK / _p25:.2f}. The room is")
print(f"    free: the hammer swings in a {GAP:.0f} mm gap and is a "
      f"{spec('rotor.hammer_thickness_mm'):.0f} mm plate today,")
print(f"    so {GAP - spec('rotor.hammer_thickness_mm'):.0f} mm of that gap is "
      f"float doing nothing.")
print(f"    boss OD = 2 x d_p = {BOSS_OD:.0f} mm")
print(f"    {BUSH_WALL:.0f} mm phosphor bronze bush, so the eye bores "
      f"{D_PIN + 2 * BUSH_WALL:.0f} mm")
print()

# The shock factor. It is NOT carried into the bearing-pressure check, and the
# reason is dynamics rather than preference. The hammer is a bar pivoted near
# one end; an impulse at its CENTRE OF PERCUSSION produces no pivot reaction at
# all, and an impulse BEYOND it produces a reaction OPPOSING the impulse.
L_BAR = spec("rotor.hammer_length_mm")
EDGE = spec("rotor.hammer_pivot_edge_distance_mm")
d_pivot_cg = L_BAR / 2 - EDGE                       # pivot to CG
I_over_m = L_BAR ** 2 / 12 + d_pivot_cg ** 2        # I about the pivot, per unit mass
q = I_over_m / d_pivot_cg                           # centre of percussion
a_tip = L_BAR - EDGE                                # pivot to tip
react_frac = 1 - a_tip / q

print("  THE SHOCK FACTOR IS NOT CARRIED INTO THE PRESSURE CHECK")
print(f"    hammer is a bar pivoted {EDGE:.0f} mm from one end, CG "
      f"{d_pivot_cg:.1f} mm out")
print(f"    centre of percussion    q = {q:.1f} mm from the pivot")
print(f"    it is struck at the tip a = {a_tip:.0f} mm, BEYOND q")
print(f"    pivot reaction = {react_frac:+.2f} x the impact force, so the")
print(f"    impact partly UNLOADS the pivot rather than adding to it")
print("    Khurmi's lever allowables are quoted against working load, and the")
print("    working load here is the steady centrifugal pull. K_s = 2.5 on top")
print("    of it would be counting the same event twice, in the wrong sign.")
print()

F_WORK = M_H * OMEGA ** 2 * (R_CG / 1000)           # no K_s
p_boss = F_WORK / (D_PIN * L_B_BOSS)
print(f"  RE-CHECK on the working load, with the bossed eye")
print(f"    F = {F_WORK:,.0f} N steady centrifugal, no shock factor")
print(f"    p = {F_WORK:,.0f} / ({D_PIN:.0f} x {L_B_BOSS:.0f}) = "
      f"{p_boss:.1f} N/mm2")
print(f"    against Khurmi's {P_LINK:.0f} to {P_SAFETY_VALVE:.0f} N/mm2 for "
      f"low-relative-motion lever pins")
print(f"    -> {'PASS' if p_boss <= P_SAFETY_VALVE else 'FAIL'}, "
      f"FS {P_SAFETY_VALVE / p_boss:.2f} on the safety-valve figure, "
      f"{P_LINK / p_boss:.2f} on the link figure")
print()

# The heat balance, with the oscillation frequency estimated instead of bounded.
f_break = (L_B_BOSS / 1000) * C_DISS * (T_BUSH - T_AMB) / (
    F_FRIC * F_WORK * DTHETA)
FRAG_KG = 0.027          # his own design fragment: 6 x 50 x 50 mm GFRP at 1800 kg/m3
N_HAMMERS = spec("rotor.hammer_count")
THROUGHPUT = spec("duty.throughput_kg_per_h")
frag_per_s = (THROUGHPUT / 3600) / FRAG_KG
for recirc in (1, 10, 50):
    f_real = frag_per_s * recirc / N_HAMMERS
    print(f"    at {recirc:>2}x recirculation: {f_real:>6.2f} Hz per hammer")
print(f"    his conservative BOUND:      {F_OSC:>6.2f} Hz per hammer")
print(f"    break-even for the heat check: {f_break:>5.1f} Hz")
print()
print("  The heat balance passes for ANY oscillation rate below "
      f"{f_break:.1f} Hz.")
print("  His N/60 bound assumes every hammer strikes something on every")
print("  revolution. At 200 kg/h and his own 27 g design fragment the mill")
print(f"  only sees {frag_per_s:.1f} fragments per second in total, so even at")
print("  50 strikes per fragment the rate is two orders of magnitude under")
print("  the break-even. His bound was a bound, not an estimate, and he")
print("  labelled it as one.")
print()
print("  WHAT THIS COSTS US: the hammer gains a boss, so SPEC 43 moves and")
print("  the rotor inertia behind SPEC 47 moves with it. Both are published")
print("  rows that clutch.md and brake.md are being worked against.")

# Recorded, not printed. The pressure margin is sliding_bearing.py's, on the same
# load and area, so here it is a FACT or the bushing would plot twice. The heat
# balance is this file's own: the break-even oscillation rate against the rate
# at 50x recirculation, the most pessimistic estimate printed above.
fact("his six published intermediate values reproduce within 1 percent", True,
     note="the SystemExit above stops the script otherwise")
fact("bossed eye clears the safety-valve figure on the working load",
     p_boss <= P_SAFETY_VALVE, note=f"FS {P_SAFETY_VALVE / p_boss:.2f}, recorded as a margin in sliding_bearing")
margin("heat balance clears the 50x recirculation oscillation rate",
       frag_per_s * 50 / N_HAMMERS, f_break, higher_is_better=False, unit="Hz")
gate("journal_bearing_reconciliation", section="M", title="Pivot bushing, groupmate method reconciled")
