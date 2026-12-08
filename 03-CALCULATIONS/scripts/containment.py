"""Hammer containment, hammer loss, dust protection and hammer wear.  

S1. CONTAINMENT, five models of the perforation energy of a mild steel plate:
  plug, full     perimeter x t x tau x t, tau = 0.6 x 410 MPa (the project's own)
  plug, linear   half of it, the shear force falling linearly to zero
  BRL            E = 1.4396e9 (h d)^1.5
  SRI            E = (su d / 10.29)(42.7 h^2 + l h)
  Neilson        E = C su d^3 (h/d)^1.7 (l/d)^0.6, C = 1.0 (minimum energy)
The three empirical forms (SI) as collected by Aliyu 2019, J. Eng. Res. (Lagos) 24(1),
11-28, after Corbett, Reid and Johnson 1996 (doi 10.1016/0734-743X(95)00023-4) and
Neilson 1985 (doi 10.1016/0734-743X(85)90031-4). They come from compact missiles
striking flat plates, not a hammer; d is the AREA-equivalent diameter of the
hammer's end, the smaller choice, and l the 250 mm panel width. The plug-linear
model is the most severe and is the one the wall is chosen on.

S2. A LOST HAMMER leaves m w^2 r unbalanced until the machine stops.
S3. Dust collection and explosion protection are SPECIFIED, not designed.
S5. Wear is a hardness ratio, not a life.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/containment.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
STUDIES = ROOT / "05-CAD" / "exports" / "studies"
MANIFEST = ROOT / "05-CAD" / "exports" / "parts" / "machine_manifest.json"

from _checks import check, check_true, gate                      # noqa: E402
from _min_load import NTN                                        # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


SU = 410e6                                   # Pa, mild steel plate
TAU = 0.6 * SU
W_H, T_H = spec("rotor.hammer_width_mm") / 1000, spec("rotor.hammer_thickness_mm") / 1000
M_H = spec("rotor.hammer_mass_kg")
OMEGA = 2 * math.pi * spec("rotor.speed_rpm") / 60
R_CG = spec("rotor.pivot_cg_radius_mm") / 1000
R_TIP = spec("rotor.diameter_mm") / 2000
WALL = spec("chamber.wall_thickness_mm") / 1000
SPAN = spec("chamber.internal_width_mm") / 1000
D_EQ = math.sqrt(4 * W_H * T_H / math.pi)
E_CASE = 869.3                               # J, translation plus spin, study S3
E_BOUND = 0.5 * M_H * (OMEGA * R_TIP) ** 2   # J, whole hammer at tip speed


def models(h):
    plug = 2 * (W_H + T_H) * h * TAU * h
    return {"plug, full": plug, "plug, linear": plug / 2,
            "BRL": 1.4396e9 * (h * D_EQ) ** 1.5,
            "SRI": SU * D_EQ / 10.29 * (42.7 * h ** 2 + SPAN * h),
            "Neilson, min": SU * D_EQ ** 3 * (h / D_EQ) ** 1.7 * (SPAN / D_EQ) ** 0.6}


print("S1. CONTAINMENT")
print("=" * 78)
print(f"  case {E_CASE:.0f} J, bound {E_BOUND:.0f} J; d = {D_EQ * 1000:.1f} mm, span {SPAN * 1000:.0f} mm")
print(f"  {'model':<14}" + "".join(f"{'  %d mm J' % t:>10}{'case x':>8}{'bound x':>8}" for t in (6, WALL * 1000)))
m6, mw = models(0.006), models(WALL)
for k in mw:
    print(f"  {k:<14}" + "".join(f"{m[k]:>10.0f}{m[k] / E_CASE:>8.2f}{m[k] / E_BOUND:>8.2f}" for m in (m6, mw)))
worst = min(mw, key=mw.get)
check(f"shoulder wall holds the {E_BOUND:.0f} J bound, worst model ({worst})", mw[worst], E_BOUND, unit="J")
low = models(spec("chamber.screen_thickness_mm") / 1000)["plug, linear"]
print(f"  NOT COVERED: the screen window (180 deg) and the crown throat. A hammer released")
print(f"  downward meets the {spec('chamber.screen_thickness_mm')} mm screen ({low / E_BOUND:.2f}x on plug, linear, before")
print(f"  its holes) and the 3 mm chute. Containment is claimed for the shoulders only.")

print()
print("S2. HAMMER LOSS")
print("=" * 78)
F = M_H * OMEGA ** 2 * R_CG
print(f"  unbalance F = m w^2 r = {F:.0f} N, rotating at {OMEGA / 2 / math.pi:.1f} Hz")
rs = P["rotor_shaft"]
Ra = rs["bearing_A_radial_load_N"]["value"] + F / 2
Rb = rs["bearing_B_radial_load_N"]["value"] + F / 2
check("bearing A static, design load plus F/2", Ra, NTN["6409"][4] * 1000, False, "N", "6409 C0r")
check("bearing B static, design load plus F/2", Rb, NTN["6209"][4] * 1000, False, "N", "6209 C0r")
D = spec("rotor_shaft.diameter_mm") / 1000
M = F * spec("rotor_shaft.span_mm") / 4000 + spec("rotor_shaft.bending_moment_at_A_Nm")
sig = 32 * M / (math.pi * D ** 3) / 1e6
check("shaft bending, F L/4 plus the belt moment, against Re/1.5", sig, 650 / 1.5, False, "MPa", "42CrMo4 QT")
h1 = json.loads((STUDIES / "H1_frame_response.json").read_text())
scale = F / h1["F_unbal_N"]
v = h1["v_rms_1x_mm_s"] * scale
dmf = h1["magnification"]
# only what the frame carries or is: the fan, classifier, collector, ducts and hoist stand on the floor
_parts = json.loads(MANIFEST.read_text())["parts"]
_OFF = ("fan", "classifier", "duct_", "dust_", "hoist_", "flat_pulley_fan", "belt_flat")
mass = sum(v.get("mass_kg") or 0 for k, v in _parts.items() if not k.startswith(_OFF))
fp = spec("frame.footprint_mm")
b = min(fp["x"], fp["y"]) / 1000
H_ROT = spec("frame.rotor_centreline_height_mm") / 1000
M_over = F * dmf * H_ROT
M_hold = mass * 9.81 * b / 2
N_SIDE, N_ANCH = 2, 4
T_bolt = max(0.0, M_over - M_hold) / b / N_SIDE
V_bolt = F * dmf / N_ANCH
AS, PROOF = 157.0, 225.0                     # M16 coarse, class 4.6
sig_b = math.hypot(T_bolt / AS, math.sqrt(3) * V_bolt / AS)
print(f"  frame (H1 scaled by F): {v:.1f} mm/s rms at the pedestals, normal running {h1['v_rms_1x_mm_s']:.3f}")
print(f"  overturning {M_over / 1000:.1f} kN.m (x {dmf:.2f}) against dead weight {M_hold / 1000:.1f} kN.m "
      f"({mass:.0f} kg): the machine MUST be anchored")
print(f"  {N_ANCH} x M16 class 4.6: tension {T_bolt:.0f} N, shear {V_bolt:.0f} N per bolt")
check("foundation anchors, M16 4.6, combined stress against proof", sig_b, PROOF, False, "MPa")
TRIP = 2.0                                   # mm/s rms
check("a vibration trip separates running from a lost hammer", v, TRIP, True, "mm/s")
t_stop = spec("brake.target_stopping_time_s")
revs = OMEGA / 2 / math.pi * (1.0 + t_stop / 2)
print(f"  TRIP: vibration switch at {TRIP} mm/s rms, 1 s delay, motor off, SPRING-APPLIED brake")
print(f"  (solenoid released, fail safe). Run-on about {1 + t_stop:.0f} s, {revs:.0f} revolutions.")

print()
print("S3. TRAMP METAL, DUST AND EXPLOSION PROTECTION (specified, not designed)")
print("=" * 78)
Q = spec("classifier.air_flow_m3_s")
V_IN, AFC = 18.0, 1.2                        # m/s cyclone inlet; m/min filter face velocity
D_CYC = math.sqrt(Q / V_IN / 0.1)            # Stairmand high efficiency, a = 0.5 D, b = 0.2 D
A_F = Q * 60 / AFC
dp = 2500.0                                 # Pa, cyclone 1 kPa plus filter 1.5 kPa
# The fan duty classifier_partition.py publishes already carries a dust-system drop of
# 10 in. w.c. (design) and 20 in. (worst), so the collector is checked against that
# allowance, not added on top of the fan power (corrected 2026-12-08; it was counted twice).
IN_WC = 249.08
fan = P["classifier"]["fan_power_derived_kW"]["value"]
FAN_WORST = P["classifier"]["zigzag"]["fan_power_at_20in_kW"]["value"]
ALLOW = P["power"]["auxiliary_power_kW"]["breakdown_kW"]["classifier_fan"]
print(f"  feed: permanent magnet over the hopper chute and a metal detector before the rolls,")
print(f"        either one stopping the motor (stainless and non-ferrous need the detector)")
print(f"  cyclone: high efficiency, body {D_CYC * 1000:.0f} mm for {Q} m3/s at {V_IN:.0f} m/s inlet")
print(f"  bag filter: pulse jet, {A_F:.1f} m2 cloth at {AFC} m/min")
print(f"  explosion: Kst of the dust to be tested (ISO/IEC 80079-20-2); filter vented to")
print(f"        EN 14491 or NFPA 68, isolated to EN 15089; earthing; hazard analysis to NFPA 660")
print(f"  collector drop {dp:.0f} Pa against the fan's dust-system allowance, {10 * IN_WC:.0f} Pa design,"
      f" {20 * IN_WC:.0f} Pa worst")
print(f"  fan: {fan} kW at the design allowance, {FAN_WORST} kW at the worst, both including the collector")
check("collector drop inside the fan's 20 in. w.c. dust-system allowance", dp, 20 * IN_WC, False, "Pa")
check("fan at the worst dust-system drop inside its allowance", FAN_WORST, ALLOW, False, "kW")

print()
print("S5. HAMMER WEAR AND THE HARDENED HAMMER")
print("=" * 78)
HV_GLASS = (5.5, 6.5)                        # GPa, E-glass, declared
FACE = {"Fe E 400 (157 BHN)": 157, "5% Ni case hardened (600 BHN, Khurmi Table 28.3)": 600}
for name, bhn in FACE.items():
    g = bhn * 9.81 / 1000
    print(f"  {name:<52} {g:.1f} GPa, {g / HV_GLASS[1]:.2f} to {g / HV_GLASS[0]:.2f} of glass")
print(f"  face hardness ratio {600 / 157:.1f}; a ratio, not a life: no wear coefficient is measured")
s2 = json.loads((STUDIES / "S2_hammer.json").read_text())
sy = s2["sigma_y_MPa"]
need = sy / s2["fos_boss_hand"]
print(f"  structural check: S2's governing boss stress is {need:.0f} MPa. Khurmi gives the case-hardened")
print(f"  core 866 MPa tensile against Fe E 400's 540 but no yield; the core must be certified")
print(f"  to a yield of at least {sy:.0f} MPa, which keeps S2's margins unchanged.")
check_true("case-hardened core is stronger in tension than Fe E 400", 866 > 540, "866 > 540 MPa")
check_true("hammer service material is specified",
           "5% Ni" in str(P["rotor"].get("hammer_service_material", {}).get("value", "")))
gate("containment", section="Q", title="Containment, hammer loss, dust and wear")
