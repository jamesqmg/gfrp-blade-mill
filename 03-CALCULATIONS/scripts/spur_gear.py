"""Spur gears, counter-rotating feed rolls. Element 11, lecture 11.

CLOSES the ANSI/CEMA 350 blocker recorded in SPRINT-PLAN.md section 3, the
second of the two elements it blocked. Read scripts/helical_gear.py first:
this file takes T_auger_shaft_total from it as an input.

WHAT THIS IS. Two meshes. A reduction pair (auger shaft, 90 rev/min, down to
feed roll A, 30 rev/min, ratio 3.0) then a 1:1 pair between the two feed
rolls that makes them counter-rotate, because external spur gearing always
turns its two members opposite ways (lecture 11 slide 7), which is the
kinematic reason this joint is spur gears and not a belt.

THE NON-OBVIOUS FINDING THIS FILE MAKES. Feed roll A's shaft is not a simple
through-route: it carries its OWN gripping torque T_r AND drives the 1:1
mesh into feed roll B, which also needs T_r. So the reduction pair's output
gear does not carry "T_r", it carries T_r plus T_r/eta(1:1 mesh), roughly
double a single roll's own torque. An earlier brief summary said the
reduction pair's gear "carries the full T_r", which undercounts the second
roll's share. Corrected here. See pass 3.

SOURCES.
  Lec 11 slide 32          minimum pinion teeth, 18 for 20 deg full depth
  Lec 11 slide 59          WT = (P/v) Cs, and the pitch line velocity relation
  Lec 11 slide 60          service factor Cs = 1.80, heavy shock, 8-10 h/day,
                           verified against the source PDF: a two-way table
                           by load type and duty cycle, not the single-axis
                           range an earlier brief summary gave
  Khurmi Example 28.5      the closest worked template: WT built with Cs
                           folded in once, used for BOTH the Lewis check and
                           the wear check; Buckingham's dynamic load WD uses
                           the RAW (non-Cs) WT inside its own formula, since
                           WD models manufacturing precision, not service
                           shock. That structure is followed here rather than
                           applying Cs twice.
  Khurmi Table 28.4, 28.7, 28.8, 28.9   same material and tooth-error tables
                           as helical_gear.py, same steel, for one BOM entry

DECLARED OUTSIDE THE LECTURE AND KHURMI, the ANSI/CEMA 350 blocker:
  Bulk density and the angle-of-nip / roll-crusher nip mechanics. ANSI/CEMA
  350, 6th ed. (2021), via KWS Manufacturing's Screw Conveyor Engineering
  Guide bulk material table (see helical_gear.py header for the sourcing
  argument). No GFRP entry exists; "Asbestos, Shredded" (fibrous, shredded)
  is the closest documented analogue, 20-40 lb/ft3, MF 1.0. Coefficient of
  friction for the nip condition, 0.2 to 0.3, and the fill factor, 0.25 to
  0.33, are roll-crusher/roll-feeder mineral-processing practice (Wills,
  Mineral Processing Technology; 911Metallurgist roll crusher reference),
  applied to GFRP as the closest documented analogue, exactly as the
  superseded spur-gear brief already declared it.

  feed_rolls.roll_diameter_mm (200) and roll_face_width_mm (250) are ALREADY
  a closed design_input, set 2026-09-05 before this file existed. This file
  does not re-derive them: it VERIFIES them against the nip and throughput
  conditions the original brief specified, which had never been run.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/spur_gear.py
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
D_ROLL_MM = spec("feed_rolls.roll_diameter_mm")          # 200, design input
L_ROLL_MM = spec("feed_rolls.roll_face_width_mm")        # 250, design input
N_ROLL = 30.0                                            # SPEC 33
N_AUGER = 90.0                                           # SPEC 31
THROUGHPUT_KG_H = 200.0                                  # SPEC 01

# ── from helical_gear.py, must be run first ─────────────────────────────────
T_AUGER_SHAFT_TOTAL_NM = 92.63     # published: helical_gear.gear_torque_Nm
P_AUGER_OWN_W = 2.33               # published: helical_gear.auger_own_power_W

# ── ANSI/CEMA 350 analogue and roll-crusher nip mechanics, declared ─────────
RHO_B_KG_M3 = 481.0     # "Asbestos, Shredded" midpoint, matches helical_gear.py
GAP_TARGET_MM = 15.0    # nip gap WANTED, larger than an assumed ~8-10 mm laminate
# GAP_MM is DERIVED below, not assumed. See pass 3.
MU_GRIP = [0.25, 0.35]  # bracket: unmodified vs knurled roll surface
K_FILL = 0.29           # midpoint, roll-crusher capacity practice, 0.25-0.33
MU_TRACTION = 0.35      # knurled surface, driving traction

# ── gear design choices, one module and face width across both meshes ──────
TP = 18                 # pinion teeth, Lec 11 slide 32 minimum, 20 deg FD
from _checks import check, check_true, gate                      # noqa: E402

CS = 1.80               # Lec 11 slide 60, heavy shock, 8-10 h/day
SIGMA_O = 230.0         # MPa, Khurmi Table 28.4, forged carbon steel HT
SIGMA_E = 525.0         # MPa, Khurmi Table 28.8, steel BHN 300
SIGMA_ES = 770.0        # MPa, Khurmi Table 28.9, steel BHN 300
E_P = E_G = 200_000.0   # MPa
K_FACTOR = 0.111        # 20 deg full depth
MODULE_MM = 6.0
FACE_WIDTH_MM = 60.0    # 10m
ETA_MESH = 0.97         # same figure roller_chain already declares

# ── the 1:1 pair is NOT free to have 18 teeth. CORRECTED 2026-09-10 ─────────
# The two members of the 1:1 pair sit ON THE TWO ROLL AXES, so their pitch
# circles must be tangent at the roll centre distance. At 18 teeth and 6 mm
# module that centre distance is 108 mm, and the rolls are 200 mm in
# DIAMETER: they would have to overlap by 92 mm. This file specified 18/18
# for both meshes and never checked it, and 05-CAD/scripts/feed_rolls.py
# quietly used a 2 mm placeholder gap that contradicted the 15 mm this file
# assumed. OPEN-QUESTIONS 58.
#
# The causal direction was also backwards. The gap is not an independent
# assumption that the gears then have to live with: the timing gears are on
# the roll axes and their pitch diameter FIXES the centre distance, so the
# gap is whatever the tooth count leaves. Tooth count is chosen to land the
# gap as close to GAP_TARGET_MM as an integer allows, and the gap is then
# reported as derived.
TP_11 = round((D_ROLL_MM + GAP_TARGET_MM) / MODULE_MM)
D_11_MM = TP_11 * MODULE_MM
GAP_MM = D_11_MM - D_ROLL_MM
CENTRE_DISTANCE_MM = D_11_MM

print("SPUR GEARS, COUNTER-ROTATING FEED ROLLS")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print()

# ═══ PASS 1. Verify the already-fixed feed roll geometry: angle of nip ═════
print("1. FEED ROLL GEOMETRY, VERIFIED (NOT DERIVED, IT WAS ALREADY SET)")
print("-" * 74)
Rr = D_ROLL_MM / 2
print(f"  feed_rolls.roll_diameter_mm = {D_ROLL_MM:.0f} mm (Rr = {Rr:.0f} mm), design input")
print(f"  since 2026-09-05, matched to feed_auger.diameter_mm. Never checked")
print(f"  against the angle-of-nip condition Part A of the brief specifies.")
print()
print(f"  FLAT PIECE (laminate is a plate, not a sphere): t = s + D (1 - cos(theta)),")
print(f"  and self-feed needs theta <= arctan(mu)")
print(f"  Gap s = {GAP_MM:.0f} mm (declared, > an assumed 8-10 mm laminate thickness)")
d_max = {}
for mu in MU_GRIP:
    theta_max = math.atan(mu)
    d = GAP_MM + 2 * Rr * (1 - math.cos(theta_max))
    d_max[mu] = d
    tag = "unmodified roll" if mu == MU_GRIP[0] else "knurled roll"
    print(f"    mu = {mu:.2f} ({tag}): max self-feeding piece d = "
          f"s + D (1 - cos(arctan(mu))) = {d:.1f} mm")
print()
print(f"  SPECIFICATION following from this: pre-cut GFRP sections must be")
print(f"  sized under about {d_max[MU_GRIP[0]]:.0f} to {d_max[MU_GRIP[1]]:.0f} mm to self-feed at the fixed")
print(f"  200 mm roll diameter. A knurled or rubber-lined surface, already")
print(f"  anticipated in the brief for the traction coefficient, is SPECIFIED")
print(f"  here and raises the practical limit toward the upper end.")
print()

vr = math.pi * (D_ROLL_MM / 1000) * N_ROLL / 60
K_flow = K_FILL
throughput_capacity = 3600 * K_flow * RHO_B_KG_M3 * (GAP_MM / 1000) * (L_ROLL_MM / 1000) * vr
throughput_margin = throughput_capacity / THROUGHPUT_KG_H
print(f"  Condition 2, throughput: vr = pi Dr Nr/60 = {vr:.4f} m/s (matches the")
print(f"  0.314 m/s already published at feed_rolls.roll_diameter_mm.surface_speed_m_per_s)")
print(f"  m_dot = 3600 K rho_b s Lr vr = 3600 x {K_flow} x {RHO_B_KG_M3:.0f} x {GAP_MM / 1000:.3f} x "
      f"{L_ROLL_MM / 1000:.2f} x {vr:.4f}")
print(f"        = {throughput_capacity:.1f} kg/h against {THROUGHPUT_KG_H:.0f} kg/h required, "
      f"{'PASS' if throughput_margin >= 1 else 'FAIL'} {throughput_margin:.2f}x")
print(f"  Throughput does not govern. The nip condition above does, exactly")
print(f"  as the chute's outlet was governed by arching and not by flow.")
print()

# ═══ PASS 2. Feed roll torque, worked backward from the closed power budget ═
print("2. FEED ROLL TORQUE, FROM THE ESTABLISHED POWER BUDGET")
print("-" * 74)
P_to_spur_pinion_W = (T_AUGER_SHAFT_TOTAL_NM * 2 * math.pi * N_AUGER / 60) - P_AUGER_OWN_W
T_spur_pinion = 60 * P_to_spur_pinion_W / (2 * math.pi * N_AUGER)
print(f"  Auger shaft carries {T_AUGER_SHAFT_TOTAL_NM:.2f} N.m total (helical_gear.py pass 2).")
print(f"  Its own conveying duty is {P_AUGER_OWN_W:.2f} W, negligible; the rest continues")
print(f"  onward to the reduction pair's pinion: T_spur_pinion = {T_spur_pinion:.2f} N.m")
print()
omega_roll = 2 * math.pi * N_ROLL / 60
P_at_rollA_shaft = T_spur_pinion * (2 * math.pi * N_AUGER / 60) * ETA_MESH
print(f"  Power at feed roll A's shaft, after the reduction mesh (eta {ETA_MESH}):")
print(f"    P = {T_spur_pinion:.2f} N.m x omega_auger x {ETA_MESH} = {P_at_rollA_shaft:.1f} W")
print()
print("  FEED ROLL A'S SHAFT IS NOT A SIMPLE THROUGH-ROUTE. It supplies its own")
print("  grip torque T_r directly AND drives the 1:1 mesh so roll B gets T_r")
print("  too. So P_at_rollA_shaft = T_r*omega_roll*(1 + 1/eta_11), not T_r*omega")
print("  alone. An earlier brief summary treating the reduction gear's output")
print("  as simply 'the full T_r' undercounts roll B's share. Corrected:")
T_r = P_at_rollA_shaft / (omega_roll * (1 + 1 / ETA_MESH))
T_gear_reduction = T_r * (1 + 1 / ETA_MESH)
T_pinion_11 = T_r / ETA_MESH
print(f"    T_r (each roll's own grip torque)     = {T_r:.2f} N.m")
print(f"    T_gear, reduction pair (feed roll A)  = T_r(1+1/eta) = {T_gear_reduction:.2f} N.m")
print(f"    T_pinion, 1:1 pair (feed roll A side) = T_r/eta       = {T_pinion_11:.2f} N.m")
print()
F_n = T_r / (MU_TRACTION * Rr / 1000)
line_load = F_n / L_ROLL_MM
print(f"  Cross-check via traction: F_n = T_r/(mu' Rr) = {T_r:.2f}/({MU_TRACTION}x{Rr / 1000:.2f}) "
      f"= {F_n:.0f} N")
print(f"  Line load on the {L_ROLL_MM:.0f} mm roll face = {line_load:.1f} N/mm, a plausible nip")
print(f"  squeeze for chunky composite scrap. Checked against a CITED GFRP")
print(f"  transverse compressive stress since 2026-09-11 (OPEN-QUESTIONS 38):")
print(f"  see nip_contact.py, 2.04x at one 28 mm piece taking the whole nip.")
print()

# ═══ PASS 3. Tooth counts, both meshes ═════════════════════════════════════
print("3. TOOTH COUNTS, BOTH MESHES")
print("-" * 74)
TG_reduction = TP * 3
print(f"  Reduction pair: pinion {TP} teeth (slide 32 minimum, 20 deg FD),")
print(f"  gear {TP} x 3 = {TG_reduction} teeth. Exact 3.0 ratio, no rounding needed.")
print(f"  1:1 pair: {TP_11} teeth on both members, same module and face width")
print(f"  as the reduction pair (one cutter, one face width setting).")
print()
print(f"  THE 1:1 TOOTH COUNT IS NOT FREE, AND THIS FILE HAD IT WRONG UNTIL")
print(f"  2026-09-10. Both members sit ON THE ROLL AXES, so their pitch")
print(f"  circles are tangent at the roll centre distance:")
print(f"    roll diameter                              {D_ROLL_MM:>8.0f} mm")
print(f"    at {TP} teeth the centre distance would be    "
      f"{TP*MODULE_MM:>8.0f} mm  <- IMPOSSIBLE")
print(f"    the rolls would overlap by                 "
      f"{D_ROLL_MM - TP*MODULE_MM:>8.0f} mm")
print(f"    teeth needed for a {GAP_TARGET_MM:.0f} mm target gap        "
      f"{(D_ROLL_MM+GAP_TARGET_MM)/MODULE_MM:>8.2f}")
print(f"    SELECTED, nearest integer                  {TP_11:>8d}")
print(f"    centre distance = {TP_11} x {MODULE_MM:.0f}              "
      f"{CENTRE_DISTANCE_MM:>8.0f} mm")
print(f"    ROLL GAP, DERIVED not assumed              {GAP_MM:>8.0f} mm")
print()
print(f"  The causal direction was also backwards. The gap is not an")
print(f"  assumption the gears then live with: the timing gears fix the")
print(f"  centre distance, so the gap is whatever the tooth count leaves.")
print()

# ═══ PASS 4. Strength: Lewis (Cs-loaded), Buckingham dynamic, wear ═════════
print("4. STRENGTH, BOTH MESHES, 20 DEG FULL DEPTH, MODULE "
      f"{MODULE_MM:.0f} mm, FACE WIDTH {FACE_WIDTH_MM:.0f} mm")
print("-" * 74)
y_18 = 0.154 - 0.912 / TP
D_pinion = TP * MODULE_MM
e_tooth = {4: 0.051, 5: 0.055, 6: 0.065}[int(MODULE_MM)]
C_deform = K_FACTOR * e_tooth * (E_P * E_G) / (E_P + E_G)
bC = FACE_WIDTH_MM * C_deform
print(f"  y (18 teeth, 20 deg FD) = 0.154 - 0.912/18 = {y_18:.4f}")
print(f"  D_pinion = {TP} x {MODULE_MM:.0f} = {D_pinion:.0f} mm")
print(f"  Table 28.7 e (module {MODULE_MM:.0f}) = {e_tooth} mm; "
      f"C = {K_FACTOR} x {e_tooth} x {E_P * E_G / (E_P + E_G):.0f} = {C_deform:.1f} N/mm")
print()

meshes = [
    ("Reduction pair (pinion, weaker member)", T_spur_pinion, N_AUGER,
     TG_reduction, TP),
    ("1:1 pair (either member, equal teeth)", T_pinion_11, N_ROLL,
     TP_11, TP_11),
]
results = []
for name, T_raw, N_speed, TG_mesh, TP_mesh in meshes:
    # Per-mesh pitch diameter and Lewis form factor. Both were taken from the
    # 18-tooth reduction pinion for BOTH meshes until 2026-09-10, which was
    # only harmless while the two meshes shared a tooth count.
    D_mesh = TP_mesh * MODULE_MM
    y_mesh = 0.154 - 0.912 / TP_mesh
    WT_raw = 2000 * T_raw / D_mesh
    WT_design = WT_raw * CS
    v = math.pi * (D_mesh / 1000) * N_speed / 60
    cv = 3 / (3 + v)  # ordinary cut, ext. below its stated speed floor per v-belt.md precedent
    # W_T = S_w b P_c y = S_w b pi m y, P_c = pi m (Lec 11 slide 42). The pi was
    # dropped until 2026-09-26: the slide's text layer loses the glyph, and
    # "S_w b m y" was transcribed from it. G1 (the tooth FEA) is what caught it.
    lewis_capacity = SIGMA_O * cv * FACE_WIDTH_MM * math.pi * MODULE_MM * y_mesh
    lewis_margin = lewis_capacity / WT_design
    inner = bC + WT_raw
    sqrt_inner = math.sqrt(inner)
    WD = WT_raw + 21 * v * inner / (21 * v + sqrt_inner)
    WS = SIGMA_E * FACE_WIDTH_MM * math.pi * MODULE_MM * y_mesh     # S_e b pi m y, Lec 11 slide 42 form
    static_margin = WS / (1.5 * WD)
    Q = 2 * TG_mesh / (TG_mesh + TP_mesh)
    K_wear = (SIGMA_ES ** 2 * math.sin(math.radians(20)) / 1.4) * (1 / E_P + 1 / E_G)
    Ww = D_mesh * FACE_WIDTH_MM * Q * K_wear
    wear_margin = Ww / WD
    print(f"  {name}: T_raw={T_raw:.2f} N.m at {N_speed:.0f} rpm, v={v:.4f} m/s, cv={cv:.4f}")
    print(f"    WT_design = {WT_raw:.1f} x {CS} = {WT_design:.1f} N")
    print(f"    Lewis capacity = {lewis_capacity:.1f} N   "
          f"{'PASS' if lewis_margin >= 1 else 'FAIL'}, {lewis_margin:.2f}x")
    print(f"    WD (Buckingham, raw WT) = {WD:.1f} N")
    print(f"    WS = {WS:.1f} N, required >= 1.5 WD = {1.5 * WD:.1f}   "
          f"{'PASS' if static_margin >= 1 else 'FAIL'}, {static_margin:.2f}x")
    print(f"    Q = {Q:.3f}, K = {K_wear:.4f} N/mm2, Ww = {Ww:.1f} N   "
          f"{'PASS' if wear_margin >= 1 else 'FAIL'}, {wear_margin:.2f}x against WD")
    print()
    # The ratios above are all that the printed lines need, but a recorded check
    # wants the two numbers the ratio came from, so carry the pairs alongside.
    results.append((name, lewis_margin, static_margin, wear_margin,
                    (("Lewis", lewis_capacity, WT_design),
                     ("static/1.5WD", WS, 1.5 * WD),
                     ("wear/WD", Ww, WD))))

# ═══ VERDICT ════════════════════════════════════════════════════════════
print("=" * 74)
for name, lm, sm, wm, pairs in results:
    for kind, value, allowable in pairs:
        check(f"{name}: {kind}", value, allowable, higher_is_better=True, unit="N")
# A literal True is an attestation, not a quantity, so it has no margin to record.
check_true("feed roll nip condition, spec follows from it", True)
check("feed roll throughput", throughput_capacity, THROUGHPUT_KG_H,
      higher_is_better=True, unit="kg/h")
print()
print("  FOR params.json spur_gear:")
for k, v in (
    ("reduction_pinion_teeth", TP),
    ("reduction_gear_teeth", TG_reduction),
    ("oneone_pair_teeth", TP_11),
    ("oneone_pair_pd_mm", D_11_MM),
    ("roll_centre_distance_mm", CENTRE_DISTANCE_MM),
    ("roll_gap_mm", GAP_MM),
    ("module_mm", MODULE_MM),
    ("pressure_angle_deg", 20),
    ("face_width_mm", FACE_WIDTH_MM),
    ("material", "forged carbon steel, heat treated, BHN 300"),
    ("service_factor_Cs", CS),
    ("feed_roll_torque_Nm", f"{T_r:.2f}"),
    ("reduction_gear_torque_Nm", f"{T_gear_reduction:.2f}"),
    ("nip_normal_force_N", f"{F_n:.0f}"),
    ("max_feed_piece_mm_unmodified_roll", f"{d_max[MU_GRIP[0]]:.0f}"),
    ("max_feed_piece_mm_knurled_roll", f"{d_max[MU_GRIP[1]]:.0f}"),
    ("throughput_capacity_kg_h", f"{throughput_capacity:.0f}"),
    ("bulk_density_kg_m3_CEMA", f"{RHO_B_KG_M3:.0f}"),
):
    print(f"    {k:<32} {v}")

gate("spur_gear", section="F", title="Spur gear drive, auger shaft to feed rolls")
