"""Helical gears, countershaft to auger reduction. Element 12, lecture 12.

CLOSES the ANSI/CEMA 350 blocker recorded in SPRINT-PLAN.md section 3.
Unowned work, resolvable from a named outside source, done 2026-09-09.

WHAT THIS IS. A single helical pair, ratio 4.889 target, carrying the
countershaft's whole downstream branch (drives.roller_chain, 0.9 kW at 440
rev/min) down to the screw auger at 90 rev/min. Helical rather than spur
because this stage runs continuously under load (lecture 12 section 01), and
the price of the quieter engagement is an axial thrust WA this file has to
size and hand to whoever designs the auger shaft bearing.

SOURCES.
  Lec 12 slides 6, 8      AGMA proportions: helix angle 20-45 deg (single
                          helical kept to 20-35), pressure angle 15-25 deg,
                          addendum 0.8m max, dedendum 1m min, min total
                          depth 1.8m, min clearance 0.2m, tooth thickness
                          1.5708m. Verified against the source PDF 2026-09-09.
  Lec 12 slide 5          overlap = b tan(alpha) >= Pc, 1.15x recommended
  Lec 12 slide 7          formative teeth TE = T / cos^3(alpha)
  Lec 12 slides 9-12      Lewis y', velocity factor cv, Buckingham WD, wear Ww
  Lec 11 slide 32         minimum pinion teeth, 18 for 20 deg full depth,
                          checked on TE not T (helical gears clear this easily)
  Lec 11 slide 60         service factor Cs = 1.80, heavy shock, 8-10 h/day.
                          8-10 h/day matches bearings.md section 3.2's own
                          15,000 h design-life assumption (8 h/day x 250
                          days/yr). Verified against the source PDF: this is
                          a two-way table (load type x duty cycle), not the
                          single-axis 0.8-to-2.0 range an earlier brief
                          summarised it as.
  Khurmi Table 28.4       allowable static stress, forged carbon steel, heat
                          treated: 210 to 245 MPa. Taking 230 MPa.
  Khurmi Table 28.8       flexural endurance limit, steel BHN 300: 525 MPa
  Khurmi Table 28.9       surface endurance limit, steel BHN 300: 770 MPa
  Khurmi Table 28.7       tooth error in action e vs module, first-class
                          commercial gears (matches the "ordinary cut" Cv
                          band already chosen)

DECLARED OUTSIDE THE LECTURES AND KHURMI, the ANSI/CEMA 350 blocker itself:
  Bulk density, material factor MF, and the screw conveyor horsepower
  formulas. ANSI/CEMA 350, "Screw Conveyors for Bulk Materials," 6th ed.,
  ANSI/CEMA 350-2021. The formulas and the bulk material table below are
  reproduced as published in KWS Manufacturing's Screw Conveyor Engineering
  Guide, which states it follows this standard's method; KWS is a CEMA member
  manufacturer and the formulas match the standard's own published structure
  (Friction HP + Material HP, divided by drive efficiency). No published
  material entry exists for GFRP. The closest documented analogue is
  "Asbestos, Shredded" (fibrous, shredded, moderate density): 20 to 40 lb/ft3,
  MF 1.0. That range OVERLAPS the 270-640 kg/m3 (16.9-40.0 lb/ft3) bracket the
  superseded spur-gear brief drew from an unrelated source, the Dynamic Air
  Bulk Material Density Property Chart, which is a genuine cross-check between
  two independent sources rather than a coincidence.

  Velocity factor below 5 m/s is NOT tabulated for helical gears (lecture 12's
  lowest band starts at 5 m/s). Extended the lowest band's own form,
  cv = 6/(6+v), down to this drive's actual speed, the same move the spur gear
  file makes for its own low-speed extension of the ordinary-cut spur formula.
  Declared here rather than silently applied.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/helical_gear.py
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


# ── inputs, already closed in the spec ──────────────────────────────────────
N_COUNTERSHAFT = spec("drives.roller_chain.output_rpm")          # 440
N_AUGER = 90.0                                                    # SPEC 31
RATIO_TARGET = 4.889                                              # SPEC 32
P_BRANCH_KW = P["power"]["auxiliary_power_kW"]["breakdown_kW"]["auger_and_feed_rolls"]
D_AUGER_MM = spec("feed_auger.diameter_mm")                       # 200

# ── ANSI/CEMA 350 material data (via KWS Engineering Guide), declared ───────
RHO_B_LB_FT3 = 30.0            # midpoint, "Asbestos, Shredded" 20-40 lb/ft3
MF = 1.0                       # same row
DF_6IN, DF_9IN = 18.0, 31.0    # Diameter Factor table, bracketing 7.874 in
HBF = 1.0                      # ball/roller hanger bearings
E_DRIVE = 0.88                 # typical shaft-mount reducer/motor

# ── auger geometry, this file's own design choice, short connecting run ─────
D_SCREW_IN = D_AUGER_MM / 25.4
L_FT = 0.3 / 0.3048            # 0.3 m conveying length, horizontal
THROUGHPUT_KG_H = 200.0        # SPEC 01

from _checks import check, gate                                  # noqa: E402

# ── gear design choices ──────────────────────────────────────────────────
ALPHA_DEG = 20.0        # helix angle, lower half of the single-helical 20-35
PHI_DEG = 20.0          # transverse pressure angle, full depth
TP = 18                 # pinion teeth, the slide 32 minimum for 20 deg FD
CS = 1.80               # Lec 11 slide 60, heavy shock, 8-10 h/day
SIGMA_O = 230.0         # MPa, Khurmi Table 28.4, forged carbon steel HT
SIGMA_E = 525.0         # MPa, Khurmi Table 28.8, steel BHN 300
SIGMA_ES = 770.0        # MPa, Khurmi Table 28.9, steel BHN 300
E_P = E_G = 200_000.0   # MPa, steel both members
K_FACTOR = 0.111        # 20 deg full depth, Lec 12 slide 10
MODULE_MM = 6.0
FACE_WIDTH_MM = 75.0    # 12.5m, AGMA max-width multiple
ETA_MESH = 0.97         # declared with drives.roller_chain, two stages = 0.94

print("HELICAL GEARS, COUNTERSHAFT TO AUGER REDUCTION")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print()

# ═══ PASS 1. Auger power, CEMA Friction HP + Material HP ══════════════════
print("1. AUGER SHAFT POWER, ANSI/CEMA 350 METHOD")
print("-" * 74)
alpha = math.radians(ALPHA_DEG)
phi = math.radians(PHI_DEG)
DF = DF_6IN + (DF_9IN - DF_6IN) * (D_SCREW_IN - 6) / (9 - 6)
print(f"  Screw diameter {D_AUGER_MM:.0f} mm = {D_SCREW_IN:.3f} in, between the 6 in and")
print(f"  9 in rows of the Diameter Factor table: DF = {DF_6IN:.0f} + ({DF_9IN:.0f}-{DF_6IN:.0f})"
      f"*({D_SCREW_IN:.3f}-6)/3 = {DF:.2f}")
FHP = (DF * HBF * L_FT * N_AUGER) / 1_000_000
print(f"  FHP = DF x HBF x L x S / 1e6 = {DF:.2f} x {HBF:.1f} x {L_FT:.3f} ft x {N_AUGER:.0f} rpm "
      f"/ 1e6 = {FHP:.6f} hp")

rho_b_kg_m3 = RHO_B_LB_FT3 * 16.0185
throughput_lb_h = THROUGHPUT_KG_H * 2.20462
cfh = throughput_lb_h / RHO_B_LB_FT3
MHP = (cfh * RHO_B_LB_FT3 * MF) / 1_000_000
print(f"  Bulk density {RHO_B_LB_FT3:.0f} lb/ft3 = {rho_b_kg_m3:.0f} kg/m3 (CEMA analogue),"
      f" cross-checks the 270-640 kg/m3 bracket the earlier brief used from a")
print(f"  different source")
print(f"  Capacity CFH = {throughput_lb_h:.1f} lb/h / {RHO_B_LB_FT3:.0f} lb/ft3 = {cfh:.2f} ft3/h")
print(f"  MHP = CFH x W x MF / 1e6 = {cfh:.2f} x {RHO_B_LB_FT3:.0f} x {MF:.1f} / 1e6 = {MHP:.6f} hp")

TSHP_auger_own = (FHP + MHP) / E_DRIVE
P_auger_own_kW = TSHP_auger_own * 0.7457
print(f"  TSHP = (FHP+MHP)/e = ({FHP:.6f}+{MHP:.6f})/{E_DRIVE} = {TSHP_auger_own:.6f} hp"
      f" = {P_auger_own_kW * 1000:.2f} W")
print()
print("  The CEMA 'corrected material HP' chart, since MHP << 5 hp, is a")
print("  packaged-drive selection convention (protects a bought motor against")
print("  a jam or a lump). This project carries shock/jam allowance through")
print("  the lecture's own service factor Cs on the gear tooth check instead,")
print("  the same mechanism v-belt.md's Ks and bearings.md's Ks already use,")
print("  so it is not applied twice here.")
print()
print(f"  Sanity anchor only: {THROUGHPUT_KG_H:.0f} kg/h over a {L_FT * 0.3048:.1f} m run should draw")
print(f"  well under a kilowatt (spur-gear brief section 04). {P_auger_own_kW * 1000:.1f} W clears that")
print(f"  by three orders of magnitude, which is expected: this is a short")
print(f"  connecting auger, not a conveying run.")
print()

# ═══ PASS 2. Power arriving at the auger shaft, from the countershaft ══════
print("2. POWER AT THE AUGER SHAFT, FROM THE ESTABLISHED 0.9 kW BRANCH")
print("-" * 74)
T_countershaft = 60 * (P_BRANCH_KW * 1000) / (2 * math.pi * N_COUNTERSHAFT)
print(f"  power.auxiliary_power_kW.breakdown_kW.auger_and_feed_rolls = {P_BRANCH_KW} kW at "
      f"{N_COUNTERSHAFT:.0f} rev/min")
print(f"  T_countershaft = 60 x {P_BRANCH_KW * 1000:.0f} / (2 pi x {N_COUNTERSHAFT:.0f}) = "
      f"{T_countershaft:.2f} N.m")
P_after_helical_kW = P_BRANCH_KW * ETA_MESH
T_auger_shaft_total = 60 * (P_after_helical_kW * 1000) / (2 * math.pi * N_AUGER)
print(f"  P after ONE mesh loss (eta {ETA_MESH}), the helical pair: {P_after_helical_kW:.4f} kW")
print(f"  T_auger_shaft_total = {T_auger_shaft_total:.2f} N.m at {N_AUGER:.0f} rev/min")
print(f"  This is what the auger shaft carries in total: its own conveying duty")
print(f"  ({P_auger_own_kW * 1000:.1f} W, negligible) plus whatever continues to the spur")
print(f"  gear train. The auger's own draw is {P_auger_own_kW / P_after_helical_kW * 100:.2f} percent of the total,")
print(f"  which is why feed roll gripping, not conveying, is the real torque")
print(f"  sink in this branch, exactly as power.auxiliary_power_kW's")
print(f"  WHO_OWNS_THE_REMAINDER note anticipated.")
print()

# ═══ PASS 3. Tooth counts and the realised ratio ═══════════════════════════
print("3. TOOTH COUNTS AND THE REALISED RATIO")
print("-" * 74)
TG = round(TP * RATIO_TARGET)
ratio_realised = TG / TP
print(f"  Pinion {TP} teeth, the Lec 11 slide 32 minimum for 20 deg full depth.")
print(f"  Gear {TP} x {RATIO_TARGET} = {TP * RATIO_TARGET:.3f} -> {TG} teeth.")
print(f"  Realised ratio {TG}/{TP} = {ratio_realised:.4f} against the {RATIO_TARGET} target,"
      f" {abs(ratio_realised - RATIO_TARGET) / RATIO_TARGET * 100:.3f} percent off.")
N_auger_realised = N_COUNTERSHAFT / ratio_realised
print(f"  Realised auger speed: {N_COUNTERSHAFT:.0f} / {ratio_realised:.4f} = "
      f"{N_auger_realised:.2f} rev/min against the 90 target.")
print()

TE_pinion = TP / math.cos(alpha) ** 3
print(f"  Formative teeth, pinion: TE = T/cos^3(alpha) = {TP}/cos^3({ALPHA_DEG:.0f} deg) "
      f"= {TE_pinion:.2f}")
interference_ok = TE_pinion >= 18
print(f"  Against the slide 32 minimum of 18 (20 deg full depth): "
      f"{'PASS' if interference_ok else 'FAIL'}, {TE_pinion:.2f} >= 18")
print()

# ═══ PASS 4. Torque, tangential/axial/radial loads at each member ══════════
print("4. FORCE COMPONENTS AT THE PINION")
print("-" * 74)
T_pinion = T_countershaft
T_gear = T_auger_shaft_total
print(f"  T_pinion (countershaft, {N_COUNTERSHAFT:.0f} rpm)   {T_pinion:.2f} N.m")
print(f"  T_gear (auger shaft, {N_auger_realised:.1f} rpm)     {T_gear:.2f} N.m")
D_pinion = TP * MODULE_MM
D_gear = TG * MODULE_MM
WT = 2000 * T_pinion / D_pinion
WA = WT * math.tan(alpha)
WR = WT * math.tan(phi)
print(f"  D_pinion = {TP} x {MODULE_MM:.0f} = {D_pinion:.0f} mm (transverse module)")
print(f"  WT = 2000 T / D = 2000 x {T_pinion:.2f} / {D_pinion:.0f} = {WT:.1f} N")
print(f"  WA = WT tan(alpha) = {WT:.1f} x tan({ALPHA_DEG:.0f}) = {WA:.1f} N   "
      f"(the axial thrust this element exists to justify)")
print(f"  WR = WT tan(phi)   = {WT:.1f} x tan({PHI_DEG:.0f}) = {WR:.1f} N   "
      f"(Lec 11 slide 19's force triangle, carried over per Lec 12 section 03)")
print()
print("  WA is a published result of this file. It is the load the bearing on")
print("  the auger shaft has to take, and that bearing calculation is not")
print("  this one, per the lecture-12 warning against skipping this step.")
print()

# ═══ PASS 5. Overlap condition, face width ═════════════════════════════════
print("5. OVERLAP CONDITION, LEC 12 SLIDE 5")
print("-" * 74)
Pc = math.pi * MODULE_MM
b_min = 1.15 * Pc / math.tan(alpha)
overlap_ok = FACE_WIDTH_MM >= b_min
print(f"  b_min = 1.15 x pi x m / tan(alpha) = 1.15 x pi x {MODULE_MM:.0f} / "
      f"tan({ALPHA_DEG:.0f}) = {b_min:.1f} mm")
print(f"  Chosen face width {FACE_WIDTH_MM:.0f} mm (12.5m, AGMA max-width multiple): "
      f"{'PASS' if overlap_ok else 'FAIL'}, {FACE_WIDTH_MM / b_min:.2f}x")
print()

# ═══ PASS 6. Lewis, dynamic, wear, all on the pinion (weaker member) ═══════
print("6. STRENGTH: LEWIS, BUCKINGHAM DYNAMIC, BUCKINGHAM WEAR")
print("-" * 74)
y_prime = 0.154 - 0.912 / TE_pinion
WT_design = WT * CS
v_pinion = math.pi * (D_pinion / 1000) * N_COUNTERSHAFT / 60
if v_pinion < 5:
    cv = 6 / (6 + v_pinion)
    cv_note = "extended below 5 m/s, see file header"
elif v_pinion < 10:
    cv = 6 / (6 + v_pinion)
    cv_note = "5-10 m/s band"
elif v_pinion < 20:
    cv = 15 / (16 + v_pinion)
    cv_note = "10-20 m/s band"
else:
    cv = 0.75 / (1 + v_pinion)
    cv_note = ">20 m/s band"
print(f"  y' (20 deg FD, TE={TE_pinion:.2f}) = 0.154 - 0.912/{TE_pinion:.2f} = {y_prime:.4f}")
print(f"  v = pi D N / 60 = {v_pinion:.3f} m/s, cv = 6/(6+v) = {cv:.4f}  ({cv_note})")
print(f"  WT_design = WT x Cs = {WT:.1f} x {CS} = {WT_design:.1f} N")
# W_T = S_o c_v b pi m y' (Lec 12 slide 9). The pi was dropped until 2026-09-26,
# the same transcription fault as spur_gear.py; G1's tooth FEA caught it.
lewis_capacity = SIGMA_O * cv * FACE_WIDTH_MM * math.pi * MODULE_MM * y_prime
lewis_margin = lewis_capacity / WT_design
print(f"  Lewis capacity = So cv b pi m y' = {SIGMA_O:.0f} x {cv:.4f} x {FACE_WIDTH_MM:.0f} x pi x "
      f"{MODULE_MM:.0f} x {y_prime:.4f} = {lewis_capacity:.1f} N")
print(f"  {'PASS' if lewis_margin >= 1 else 'FAIL'}, margin {lewis_margin:.2f}x")
print()

e_table = {4: 0.051, 5: 0.055, 6: 0.065, 7: 0.071, 8: 0.078}
e_tooth = e_table[int(MODULE_MM)]
C_deform = K_FACTOR * e_tooth * (E_P * E_G) / (E_P + E_G)
bC = FACE_WIDTH_MM * C_deform
cos2a = math.cos(alpha) ** 2
inner = bC * cos2a + WT
sqrt_inner = math.sqrt(inner)
num = 21 * v_pinion * inner * math.cos(alpha)
den = 21 * v_pinion + sqrt_inner
WD = WT + num / den
print(f"  Table 28.7, first-class commercial, module {MODULE_MM:.0f}: e = {e_tooth} mm")
print(f"  C = k e Ep Eg/(Ep+Eg) = {K_FACTOR} x {e_tooth} x {E_P * E_G / (E_P + E_G):.0f} = {C_deform:.1f} N/mm")
print(f"  WD = WT + 21v(bC cos^2(a)+WT)cos(a) / (21v+sqrt(bC cos^2(a)+WT))")
print(f"     = {WT:.1f} + {num:.0f}/{den:.2f} = {WD:.1f} N   (RAW WT, not Cs-loaded: WD is a")
print(f"     manufacturing-precision effect, not a service-shock one)")
print()

WS = SIGMA_E * FACE_WIDTH_MM * math.pi * MODULE_MM * y_prime    # S_e b pi m y'
buckingham_margin_needed = 1.5  # shock loads, Lec 11 slide 53 / Khurmi 28.8
static_ok = WS >= buckingham_margin_needed * WD
print(f"  WS = Se b pi m y' = {SIGMA_E:.0f} x {FACE_WIDTH_MM:.0f} x pi x {MODULE_MM:.0f} x {y_prime:.4f} = {WS:.1f} N")
print(f"  Required WS >= {buckingham_margin_needed} x WD = {buckingham_margin_needed * WD:.1f} N (shock load margin)")
print(f"  {'PASS' if static_ok else 'FAIL'}, margin {WS / (buckingham_margin_needed * WD):.2f}x")
print()

phi_N = math.atan(math.cos(alpha) * math.tan(phi))
Q = 2 * TG / (TG + TP)
K_wear = (SIGMA_ES ** 2 * math.sin(phi_N) / 1.4) * (1 / E_P + 1 / E_G)
Ww = D_pinion * FACE_WIDTH_MM * Q * K_wear
wear_ok = Ww >= WD
print(f"  phi_N (normal PA): cos(a)tan(phi) = tan(phi_N) -> phi_N = {math.degrees(phi_N):.2f} deg")
print(f"  Q = 2 Tg/(Tg+Tp) = 2x{TG}/{TG + TP} = {Q:.3f}")
print(f"  K = (Ses^2 sin(phi_N)/1.4)(1/Ep+1/Eg) = {K_wear:.4f} N/mm2")
print(f"  Ww = Dp b Q K = {D_pinion:.0f} x {FACE_WIDTH_MM:.0f} x {Q:.3f} x {K_wear:.4f} = {Ww:.1f} N")
print(f"  {'PASS' if wear_ok else 'FAIL'}, margin {Ww / WD:.2f}x against WD")
print()

# ═══ VERDICT ════════════════════════════════════════════════════════════
print("=" * 74)
check("formative pinion teeth clear interference", TE_pinion, 18.0,
      higher_is_better=True, unit="teeth", note="lec 12 slide 32, 20 deg full depth")
check("face width clears the overlap condition", FACE_WIDTH_MM, b_min,
      higher_is_better=True, unit="mm", note="lec 12 slide 5")
check("Lewis strength, pinion, Cs-loaded", lewis_capacity, WT_design,
      higher_is_better=True, unit="N", note="weaker member; capacity against Cs-loaded WT")
check("static/endurance load against 1.5x dynamic (shock)", WS,
      buckingham_margin_needed * WD, higher_is_better=True, unit="N",
      note="Buckingham dynamic, 1.5x shock per lec 11 slide 53")
check("wear load against dynamic load", Ww, WD,
      higher_is_better=True, unit="N", note="Buckingham wear")
print()
print("  FOR params.json helical_gear:")
for k, v in (
    ("pinion_teeth", TP),
    ("gear_teeth", TG),
    ("ratio_realised", f"{ratio_realised:.4f}"),
    ("auger_speed_realised_rpm", f"{N_auger_realised:.2f}"),
    ("transverse_module_mm", MODULE_MM),
    ("helix_angle_deg", ALPHA_DEG),
    ("transverse_pressure_angle_deg", PHI_DEG),
    ("face_width_mm", FACE_WIDTH_MM),
    ("pinion_pitch_dia_mm", f"{D_pinion:.1f}"),
    ("gear_pitch_dia_mm", f"{D_gear:.1f}"),
    ("pinion_torque_Nm", f"{T_pinion:.2f}"),
    ("gear_torque_Nm", f"{T_gear:.2f}"),
    ("tangential_load_N", f"{WT:.1f}"),
    ("axial_thrust_N", f"{WA:.1f}"),
    ("radial_load_N", f"{WR:.1f}"),
    ("material", "forged carbon steel, heat treated, BHN 300"),
    ("service_factor_Cs", CS),
    ("auger_own_power_W", f"{P_auger_own_kW * 1000:.2f}"),
    ("auger_shaft_total_power_kW", f"{P_after_helical_kW:.4f}"),
    ("bulk_density_kg_m3_CEMA", f"{rho_b_kg_m3:.0f}"),
    ("bulk_density_material_factor_MF", MF),
):
    print(f"    {k:<32} {v}")

gate("helical_gear", section="G", title="Helical gear drive, countershaft to auger shaft")
