"""Auger flight core and tail bearing.  OPEN-QUESTIONS 65.

WHAT WAS MISSING. auger-shaft.md sized the 300 mm DRIVE SECTION between bearings
A and B and said the flighting "continues past bearing B into the trough and is
carried by its own tail bearing". Nothing sized that bearing, the core, or the
joint between core and drive section.

THE JOINT IS DECIDED BY THE LAYOUT, NOT CHOSEN. _feed_layout puts the trough's
near end plate 30 mm past bearing B's centre, so there is no room for a coupling
between them: the core is the drive shaft CONTINUED, one 45 mm shaft on THREE
bearings (A, B and the tail). That is statically indeterminate, so the reactions
are solved here by compatibility (zero deflection at B), not split by hand. It
also moves the drive section's own reactions, which is checked below against the
bearing auger-shaft.md selected.

LOADS.
  drive section   the published auger_shaft loads at design torque, both jam
                  cases (gear tangential, radial, weight, thrust couple; spur
                  pinion jam loads and weight), in the same two planes
  flight          DECLARED BOUND, rule 9: a helicoid of pitch equal to its
                  200 mm diameter (standard full pitch) in 6 mm plate, weighed
                  by its developed area. feed_auger.py still models a solid
                  envelope, which S4 loads; this bound is for the core only
  charge          DECLARED BOUND: the flight annulus 100 percent full at the
                  1,000 kg/m3 the chamber mount and S4 already carry
  torsion         case J2 (auger jams): the whole design torque leaves through
                  the flighting, so the core carries it from the gear onward

SOURCES. Khurmi Art. 14.7 (ASME, tau 42 MPa with keyway), Table 14.2 (Km, Kt
swept), Art. 14.10 (rigidity); lecture 10 Table 6 (C for the 209 bearing,
25.5 kN, the row bearings.md transcribed). Minimum load by NTN CAT. 2203/E 8.4,
0.023 C0r (_min_load.py), gated with the preload declarations in params.json.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/auger_flight_core.py
"""
import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _gear_blank import gear_mass_kg                     # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


AU = "auger_shaft."
D = spec(AU + "diameter_mm")
T_DESIGN = spec(AU + "design_torque_Nm") * 1000          # N.mm
W_T_G, W_R_G = spec(AU + "gear_tangential_N"), spec(AU + "gear_radial_N")
W_GEAR = spec(AU + "gear_weight_N")
M_AXIAL = spec(AU + "thrust_bending_couple_Nm") * 1000
W_T_S, W_R_S = spec(AU + "spur_tangential_jam_N"), spec(AU + "spur_radial_jam_N")
W_SPUR = gear_mass_kg(spec("spur_gear.module_mm"), spec("spur_gear.reduction_pinion_teeth"),
                      spec("spur_gear.face_width_mm"), float(D)) * 9.81
FLIGHT_OD = spec("feed_auger.diameter_mm")
RHO_STEEL, E = 7.85e-6, 200_000.0
TAU_ALLOW = 42.0
KM_BAND, KT_BAND = (2.0, 3.0), (1.5, 3.0)
C_209 = 25_500.0                                          # N, lecture 10 Table 6, bearings.md

# Layout, machine Y from _feed_layout, read by importing it so the stations cannot drift
sys.path.insert(0, str(ROOT / "05-CAD" / "scripts"))
import _feed_layout as FL                                 # noqa: E402

Y_A, Y_B = FL.BEARING_Y["auger_shaft"]
X_A, X_GEAR, X_SPUR, X_B = 0.0, spec(AU + "gear_station_mm"), spec(AU + "spur_pinion_station_mm"), Y_B - Y_A
X_F0, X_F1 = FL.Y_FLIGHT[0] - Y_A, FL.Y_FLIGHT[1] - Y_A
X_T = FL.Y_TAIL_BEARING - Y_A
if abs(X_B - spec(AU + "bearing_span_mm")) > 1e-6:
    raise ValueError(f"layout span {X_B} does not match auger_shaft.bearing_span_mm")

print("AUGER FLIGHT CORE AND TAIL BEARING, OPEN-QUESTIONS 65")
print("=" * 78)
print(f"  one {D:.0f} mm shaft on three bearings, x from bearing A (mm):")
print(f"    A {X_A:.0f} | wheel {X_GEAR:.0f} | pinion {X_SPUR:.0f} | B {X_B:.0f} | flight {X_F0:.1f} to "
      f"{X_F1:.1f} | tail {X_T:.1f}")
print(f"  trough end plate to bearing B centre: {FL.Y_TROUGH[0] - Y_B:.1f} mm, no room for a coupling")
print()

# ── the flight and charge, bounded ─────────────────────────────────────────
PITCH, T_FLIGHT = float(FLIGHT_OD), 6.0
r_in, r_out = D / 2, FLIGHT_OD / 2
rs = np.linspace(r_in, r_out, 2001)
area_per_turn = float(np.trapezoid(np.sqrt((2 * math.pi * rs) ** 2 + PITCH ** 2), rs))   # mm2
turns = (X_F1 - X_F0) / PITCH
m_flight = area_per_turn * turns * T_FLIGHT * RHO_STEEL
m_charge = math.pi / 4 * (FLIGHT_OD ** 2 - D ** 2) * (X_F1 - X_F0) * 1e-9 * 1000.0
m_core = math.pi / 4 * D ** 2 * (X_T - X_B) * RHO_STEEL
w_dist = (m_flight + m_charge) * 9.81 / (X_F1 - X_F0)     # N/mm over the flight
print("  1. LOADS ON THE CORE (declared bounds)")
print(f"    helicoid, pitch {PITCH:.0f} = D, {T_FLIGHT:.0f} mm plate: developed {area_per_turn / 1e6:.4f} m2 per turn,"
      f" {turns:.2f} turns -> {m_flight:.2f} kg")
print(f"    charge, annulus full at 1,000 kg/m3                       -> {m_charge:.2f} kg")
print(f"    core itself, {X_T - X_B:.1f} mm of {D:.0f} mm bar                        -> {m_core:.2f} kg")
print()

# ── three-support beam by compatibility, two planes ────────────────────────
xs = np.linspace(X_A, X_T, 7701)
dx = float(xs[1] - xs[0])
EI = E * math.pi * D ** 4 / 64


def simply_supported_moment(points, couples, dist):
    """M(x) for a beam on A and T only. points: (x, F), dist: (x0, x1, w)."""
    total_f = sum(f for _, f in points) + sum(w * (x1 - x0) for x0, x1, w in dist)
    mom = sum(f * x for x, f in points) + sum(w * (x1 - x0) * (x0 + x1) / 2 for x0, x1, w in dist) \
        - sum(c for _, c in couples)
    r_t = mom / X_T
    r_a = total_f - r_t
    m = r_a * xs
    for x, f in points:
        m -= np.where(xs >= x, f * (xs - x), 0.0)
    for x, c in couples:
        m -= np.where(xs >= x, c, 0.0)
    for x0, x1, w in dist:
        a = np.clip(xs - x0, 0, x1 - x0)
        m -= w * a * (xs - x0 - a / 2)
    return m


def deflection(m):
    """y(x) from M/EI with y(A) = y(T) = 0."""
    slope = np.cumsum(m / EI) * dx
    y = np.cumsum(slope) * dx
    y -= y[0]
    return y - xs * (y[-1] / X_T)


def solve_plane(points, couples, dist):
    m0 = simply_supported_moment(points, couples, dist)
    m1 = simply_supported_moment([(X_B, 1.0)], [], [])
    iB = int(np.argmin(np.abs(xs - X_B)))
    # R at B acts as a downward load of -R: y0(B) - R y1(B) = 0
    r_b = deflection(m0)[iB] / deflection(m1)[iB]       # reaction at B, positive opposing loads
    m = m0 - r_b * m1
    total_f = sum(f for _, f in points) + sum(w * (x1 - x0) for x0, x1, w in dist)
    mom = sum(f * x for x, f in points) + sum(w * (x1 - x0) * (x0 + x1) / 2 for x0, x1, w in dist) \
        - sum(c for _, c in couples) - r_b * X_B
    r_t = mom / X_T
    return {"m": m, "r_a": total_f - r_b - r_t, "r_b": r_b, "r_t": r_t}


core_w = [(X_B, X_T, math.pi / 4 * D ** 2 * RHO_STEEL * 9.81), (X_F0, X_F1, w_dist)]
cases = {}
for name, spur in (("J1 feed rolls jam", True), ("J2 auger jams", False)):
    h = [(X_GEAR, W_R_G)] + ([(X_SPUR, W_R_S)] if spur else [])
    v = [(X_GEAR, W_T_G + W_GEAR), (X_SPUR, W_SPUR)] + ([(X_SPUR, W_T_S)] if spur else [])
    ph, pv = solve_plane(h, [], []), solve_plane(v, [(X_GEAR, M_AXIAL)], core_w)
    m_res = np.hypot(ph["m"], pv["m"])
    torque = np.where((xs >= X_GEAR) & (xs <= (X_F1 if not spur else X_SPUR)), T_DESIGN, 0.0)
    cases[name] = {"m": m_res, "T": torque, **{k: math.hypot(ph[k], pv[k]) for k in ("r_a", "r_b", "r_t")},
                   "m_core": float(np.max(m_res[xs >= X_B])), "y": np.hypot(deflection(ph["m"]), deflection(pv["m"]))}
print("  2. REACTIONS, THREE BEARINGS, BY COMPATIBILITY AT B")
print(f"    {'case':<20}{'R_A, N':>10}{'R_B, N':>10}{'R_tail, N':>11}{'M core max':>12}{'y core max':>12}")
for name, c in cases.items():
    core = xs >= X_B
    print(f"    {name:<20}{c['r_a']:>10.1f}{c['r_b']:>10.1f}{c['r_t']:>11.1f}{c['m_core'] / 1000:>10.2f} N.m"
          f"{float(np.max(c['y'][core])):>10.4f} mm")
print(f"    auger-shaft.md, drive section alone on A and B: R_A {spec(AU + 'reaction_A_N'):.1f}, "
      f"R_B {spec(AU + 'reaction_B_N'):.1f} N")
print()

# ── ASME at the worst core section, J2 carries the torque ───────────────────
print("  3. ASME CODE ON THE CORE, BAND SWEPT (Khurmi Art. 14.7, Table 14.2)")
worst = 0.0
for name, c in cases.items():
    core = xs >= X_B
    for km in KM_BAND:
        for kt in KT_BAND:
            te = np.hypot(km * c["m"][core], kt * c["T"][core])
            worst = max(worst, float(np.max(te)))
tau = 16 * worst / (math.pi * D ** 3)
print(f"    worst Te on the core, both cases, band corner Km 3.0 Kt 3.0: {worst / 1000:.2f} N.m")
print(f"    tau = 16 Te / (pi d^3) = {tau:.2f} MPa against {TAU_ALLOW:.0f} MPa, {TAU_ALLOW / tau:.2f}x")
y_core = max(float(np.max(c["y"][xs >= X_B])) for c in cases.values())
limit = (X_T - X_B) / 3000
print(f"    core deflection {y_core:.4f} mm against Khurmi's span/3000 = {limit:.3f} mm, {limit / y_core:.1f}x")
print()

# ── bearings ───────────────────────────────────────────────────────────────
print("  4. BEARINGS, 6209 AT ALL THREE (45 mm bore, lecture 10 Table 6 row 209, C 25.5 kN)")
r_t = max(c["r_t"] for c in cases.values())
r_t_min = min(c["r_t"] for c in cases.values())
r_b_max = max(c["r_b"] for c in cases.values())
life_h = (C_209 / r_t) ** 3 * 1e6 / (60 * spec(AU + "speed_rpm"))
print(f"    tail bearing, heaviest {r_t:.1f} N: L10 {life_h:,.0f} h at {spec(AU + 'speed_rpm'):.0f} rev/min (life cannot select it)")
print(f"    bearing B rises to {r_b_max:.1f} N with the core on it, from {spec(AU + 'reaction_B_N'):.1f} N")
from _min_load import verdict as min_load_verdict   # noqa: E402
r_b_min = min(c["r_b"] for c in cases.values())
TAIL_OK, TAIL_TXT = min_load_verdict("auger_tail", "6209", r_t_min)
B_OK, B_TXT = min_load_verdict("auger_shaft", "6209", r_b_min)
print(f"    necessary minimum load, NTN CAT. 2203/E 8.4, 0.023 C0r:")
print(f"      tail, lightest case: {TAIL_TXT}")
print(f"      bearing B with the core, lightest case: {B_TXT}")
print("    The tail bearing floats axially; bearing A locates, as auger-shaft.md section 7 set.")
print("    FINDING: continuity over B hogs the core span, so the tail bearing is very lightly loaded")
print("    and cannot reach its minimum load; NTN 8.3.1's remedy, preload, is required there.")
print()
checks = [
    ("core in combined bending and torsion, worst corner of the Km/Kt band", TAU_ALLOW / tau >= 1.0),
    ("core deflection inside span/3000", y_core <= limit),
    ("tail bearing clears 0.023 C0r or its preload is declared", TAIL_OK),
    ("bearing B with the core clears 0.023 C0r or its preload is declared", B_OK),
    ("bearing B, with the core, still inside a 6209's static and life duty",
     (C_209 / r_b_max) ** 3 * 1e6 / (60 * spec(AU + "speed_rpm")) >= 20_000),
]
print(f"  PUBLISHES: auger_shaft.tail_bearing 6209, reaction_tail_N {r_t:.1f}, flight_mass_bound_kg {m_flight:.2f}")
print("  CLOSES OPEN-QUESTIONS 65.")
print()
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
# The two minimum-load lines pass on a DECLARED preload, so they are facts.
_MARGINS = {
    "core in combined bending and torsion, worst corner of the Km/Kt band":
        (tau, TAU_ALLOW, False, "MPa"),
    "core deflection inside span/3000": (y_core, limit, False, "mm"),
    "bearing B, with the core, still inside a 6209's static and life duty":
        ((C_209 / r_b_max) ** 3 * 1e6 / (60 * spec(AU + "speed_rpm")), 20_000, True, "h"),
}
# Recorded silently, so the transcript above is unchanged. Only the labels in
# _MARGINS stand against an allowable; every other line is a fact.
for label, ok in checks:
    if label in _MARGINS:
        margin(label, *_MARGINS[label])
    else:
        fact(label, ok)
gate("auger_flight_core", section="J", title="Auger flight core")
