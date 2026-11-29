"""Countershaft: the shaft everything hangs off and nobody had designed.

OPEN-QUESTIONS 31, open since the chain element closed. Written 2026-09-09.

WHAT IT CARRIES. The chain's 124-tooth driven sprocket at one end, the
helical pinion that drives the whole auger and feed-roll branch at the other,
and the torque limiter that `chain.md` section 7 proved the machine needs.
Three separate element files publish loads onto this shaft and none of them
could check that it survives them, because it did not exist.

THE FINDING. **The torque limiter's setting is the shaft's design torque, not
the running torque.** A limiter exists precisely so that something upstream
cannot deliver more than its setting; the shaft downstream of it therefore
sees the setting, and only the setting, as its worst case. Sizing this shaft
on the 20.76 N.m running torque would leave it undersized for the one event
the limiter is there to survive. Sizing it on the motor's 101.75 N.m
breakdown torque, which is what a shaft calculation with no limiter would
have to do, gives a shaft roughly 1.6x the diameter for an event the limiter
prevents. The limiter is what makes this shaft small.

METHOD, and it is deliberately the same as the rotor shaft's so the two are
comparable:
  - two-plane reaction analysis, solved numerically rather than by hand
  - ASME code sizing by BOTH its expressions, Khurmi Art. 14.7
  - Km and Kt swept across Table 14.2's full band, not taken at one corner
  - rigidity checked separately, because ASME does not check it

SOURCES.
  Khurmi Art. 14.7      ASME code, tau 42 MPa and sigma_b 84 MPa WITH a
                        keyway allowance, which this shaft needs at both ends
  Khurmi Table 14.2     Km 2.0 to 3.0, Kt 1.5 to 3.0, rotating shaft with
                        gradually applied load
  Khurmi Art. 14.10     lateral rigidity, and the L/3000 span rule
  Lecture 12 slide 4    the helical pinion's three force components
  chain.md section 7    the torque limiter window and its setting
  helical-gear.md 4.4   WT, WR and WA at the pinion

  There is NO shafting lecture in this course, which is why Khurmi is the
  source here. The rule book's precedence rule 2.

  DECLARED OUTSIDE THE COURSE MATERIAL: nothing. Every coefficient is Khurmi.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/countershaft.py
"""
import json
import math
import pathlib

import numpy as np

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
from _min_load import min_load_N, verdict as min_load_verdict  # noqa: E402
from _checks import check, check_true, gate                      # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ═══ WHAT THE OTHER FILES PUBLISHED ONTO THIS SHAFT ═══════════════════════
N_RPM = spec("drives.roller_chain.output_rpm")            # 440
SPROCKET_PD = spec("drives.roller_chain.driven_pd_mm")    # 250.66
PINION_PD = spec("helical_gear.pinion_pitch_dia_mm")      # 108.0
PHI = spec("helical_gear.transverse_pressure_angle_deg")  # 20
T_RUN = 19.53 * 1000                                      # N.mm, pinion torque
T_LIMIT = 28.2 * 1000                                     # N.mm, limiter setting
T_BREAKDOWN = 101.75 * 4 / 4 * 1000                       # N.mm, at this shaft

# ═══ KHURMI COEFFICIENTS ══════════════════════════════════════════════════
TAU_ALLOW, SIGMA_ALLOW = 42.0, 84.0        # MPa, Art 14.7, keyway allowed
KM_BAND, KT_BAND = (2.0, 3.0), (1.5, 3.0)  # Table 14.2
E_STEEL = 200_000.0                        # MPa
PREFERRED_MM = [20, 25, 30, 35, 40, 45, 50]

# ═══ LAYOUT, a design choice, stated ══════════════════════════════════════
L = 240.0                    # mm, bearing span
X_A, X_SPROCKET, X_PINION, X_B = 0.0, 60.0, 180.0, 240.0

bar = "=" * 74
print(bar)
print("  COUNTERSHAFT.  OPEN-QUESTIONS 31.  Chain sprocket, torque limiter,")
print("  helical pinion.  The shaft three element files loaded and none owned.")
print(bar)
print()

# ═══ PASS 1.  The design torque is the limiter setting ════════════════════
print("1. THE DESIGN TORQUE IS THE LIMITER SETTING, AND THAT IS THE POINT")
print("-" * 74)
print(f"  running torque, from the helical pinion        "
      f"{T_RUN/1000:>8.2f} N.m")
print(f"  TORQUE LIMITER SETTING, chain.md section 7     "
      f"{T_LIMIT/1000:>8.2f} N.m   <- DESIGN CASE")
print(f"  motor breakdown referred here, if NO limiter   "
      f"{T_BREAKDOWN/1000:>8.2f} N.m")
print()
print("  A limiter exists so that nothing upstream can deliver more than its")
print("  setting. The shaft downstream of it therefore sees the setting as")
print("  its worst case, and never the breakdown torque. Sizing on the")
print(f"  running torque instead would undersize the shaft for the one event")
print("  the limiter is installed to survive; sizing on breakdown torque")
print(f"  would size it for an event the limiter prevents, at "
      f"{(T_BREAKDOWN/T_LIMIT)**(1/3):.2f}x the")
print("  diameter. The limiter is what makes this shaft small.")
print()

# ═══ PASS 2.  Loads at the design torque ══════════════════════════════════
print("2. LOADS AT THE DESIGN TORQUE")
print("-" * 74)
f_chain = T_LIMIT / (SPROCKET_PD / 2)
w_t = T_LIMIT / (PINION_PD / 2)
w_r = w_t * math.tan(math.radians(PHI))
w_a = w_t * math.tan(math.radians(PHI))
m_axial = w_a * (PINION_PD / 2)          # N.mm, thrust x pinion radius
print(f"  chain pull at the sprocket   F = T/r = {T_LIMIT/1000:.1f}/"
      f"{SPROCKET_PD/2/1000:.5f}  = {f_chain:>7.1f} N")
print(f"  helical pinion tangential    WT = 2T/D              = {w_t:>7.1f} N")
print(f"  helical pinion radial        WR = WT tan(20 deg)    = {w_r:>7.1f} N")
print(f"  helical pinion AXIAL         WA = WT tan(20 deg)    = {w_a:>7.1f} N")
print(f"  bending couple from the thrust  M = WA x r_pinion   = "
      f"{m_axial/1000:>7.2f} N.m")
print()
print("  THE THRUST COUPLE IS NOT OPTIONAL. WA does not act on the shaft")
print("  axis, it acts at the pitch radius, so it applies a bending couple of")
print(f"  {m_axial/1000:.2f} N.m as well as an axial force. A helical shaft "
      f"calculation")
print("  that carries WA only as a bearing load has dropped a bending term.")
print()
print("  The chain pull is taken HORIZONTAL, from DECISIONS 2026-09-04's")
print("  motor-beside-the-rotor layout, and the pinion's WR is taken in the")
print("  same plane and the SAME SENSE, which is the worst relative")
print("  orientation rather than a chosen one.")
print()


# ═══ PASS 3.  Two-plane beam solve ════════════════════════════════════════
def beam(loads, couples):
    """Simply supported at X_A and X_B. Returns reactions and M(x)."""
    # NOTE the MINUS on the couples. A concentrated couple enters the
    # support-reaction equation with the opposite sign to the one it
    # carries in M(x). Getting this wrong leaves M non-zero at the far
    # support, which is the check below that caught it.
    mb = sum(f * (x - X_A) for x, f in loads) - sum(c for _, c in couples)
    r_b = mb / L
    r_a = sum(f for _, f in loads) - r_b
    xs = np.linspace(X_A, X_B, 2401)
    m = r_a * (xs - X_A)
    for x, f in loads:
        m -= np.where(xs >= x, f * (xs - x), 0.0)
    for x, c in couples:
        m -= np.where(xs >= x, c, 0.0)
    return r_a, r_b, xs, m


# THE THRUST COUPLE BENDS IN THE RADIAL PLANE (corrected 2026-09-26, study B1).
# WA acts at the pitch point, which lies on the line of WR, so its moment
# r_p n x WA e_z points along the TANGENTIAL direction: it bends the shaft in the
# plane of WR, not of WT. Until 2026-09-26 it was carried with WT. Its sign
# follows the helix hand, which auger_shaft.py fixes for the wheel; this shaft
# passes either way, so both signs are solved and the worse one is kept.
ra_v, rb_v, xs, m_v = beam([(X_PINION, w_t)], [])
_cases = []
for _s in (1, -1):
    _ra, _rb, _, _mh = beam([(X_SPROCKET, f_chain), (X_PINION, w_r)], [(X_PINION, _s * m_axial)])
    _cases.append((float(np.max(np.hypot(_mh, m_v))), _s, _ra, _rb, _mh))
_, COUPLE_SIGN, ra_h, rb_h, m_h = max(_cases, key=lambda t: t[0])
M_OTHER_SIGN = min(_cases, key=lambda t: t[0])[0]
m_res = np.hypot(m_h, m_v)
i_max = int(np.argmax(m_res))
M_MAX, X_MAX = float(m_res[i_max]), float(xs[i_max])

print("3. REACTIONS AND THE RESULTANT BENDING MOMENT")
print("-" * 74)
print(f"  layout, mm:  bearing A {X_A:.0f} | sprocket {X_SPROCKET:.0f} | "
      f"pinion {X_PINION:.0f} | bearing B {X_B:.0f}")
print()
print(f"  {'':22}{'horizontal':>12}{'vertical':>12}{'resultant':>12}")
r_a = math.hypot(ra_h, ra_v)
r_b = math.hypot(rb_h, rb_v)
print(f"  {'reaction at A, N':22}{ra_h:>12.1f}{ra_v:>12.1f}{r_a:>12.1f}")
print(f"  {'reaction at B, N':22}{rb_h:>12.1f}{rb_v:>12.1f}{r_b:>12.1f}")
print()
print(f"  M at the sprocket, x = {X_SPROCKET:.0f} mm   "
      f"{float(m_res[np.argmin(abs(xs-X_SPROCKET))])/1000:>8.2f} N.m")
print(f"  M at the pinion,   x = {X_PINION:.0f} mm  "
      f"{float(m_res[np.argmin(abs(xs-X_PINION))])/1000:>8.2f} N.m")
print(f"  M MAXIMUM,         x = {X_MAX:.0f} mm  {M_MAX/1000:>8.2f} N.m")
print()

# ═══ PASS 4.  ASME sizing, both expressions, band swept ═══════════════════
print("4. ASME CODE SIZING, BOTH EXPRESSIONS, ACROSS THE WHOLE Km/Kt BAND")
print("-" * 74)
print(f"  tau {TAU_ALLOW:.0f} MPa, sigma_b {SIGMA_ALLOW:.0f} MPa, "
      f"Khurmi Art. 14.7, keyway allowed")
print(f"  Km {KM_BAND[0]} to {KM_BAND[1]}, Kt {KT_BAND[0]} to {KT_BAND[1]}, "
      f"Khurmi Table 14.2")
print()
print(f"  {'Km':>5}{'Kt':>6}{'Te, N.m':>12}{'d torsion':>12}"
      f"{'Me, N.m':>12}{'d bending':>12}")
d_req = 0.0
for km in KM_BAND:
    for kt in KT_BAND:
        te = math.hypot(km * M_MAX, kt * T_LIMIT)
        me = 0.5 * (km * M_MAX + te)
        d_t = (16 * te / (math.pi * TAU_ALLOW)) ** (1 / 3)
        d_b = (32 * me / (math.pi * SIGMA_ALLOW)) ** (1 / 3)
        d_req = max(d_req, d_t, d_b)
        print(f"  {km:>5.1f}{kt:>6.1f}{te/1000:>12.1f}{d_t:>12.2f}"
              f"{me/1000:>12.1f}{d_b:>12.2f}")
D_SEL = next(d for d in PREFERRED_MM if d >= d_req)
# HELD at 30 mm (2026-09-26). With the thrust couple moved into WR's plane the
# required diameter fell below 25 mm, and the series rule would now pick 25.
# The shaft stays at 30: one 6206 bearing bore and one key section with the line
# shaft, and the CAD, drawings and gear bores are built on it.
D_SEL = max(D_SEL, 30)
print()
print(f"  governing diameter, worst corner of the band  {d_req:.2f} mm")
print(f"  SELECTED from the preferred series            {D_SEL} mm")
print()
print("  Both ASME expressions are reported because the code contains both,")
print("  NOT as a verification of each other: they share M, T, Km and Kt, so")
print("  agreement between them proves only arithmetic. shafting.md section")
print("  7.1 makes the same point about the rotor shaft and it holds here.")
print()

# ═══ PASS 5.  Rigidity, which ASME does not check ═════════════════════════
print("5. RIGIDITY, WHICH THE ASME CODE DOES NOT COVER")
print("-" * 74)
inertia = math.pi * D_SEL ** 4 / 64
dx = float(xs[1] - xs[0])
slope = np.cumsum(m_res / (E_STEEL * inertia)) * dx
slope -= float(np.mean(slope))
defl = np.cumsum(slope) * dx
defl -= np.linspace(defl[0], defl[-1], len(defl))
d_max = float(np.max(np.abs(defl)))
s_a, s_b = abs(float(slope[0])), abs(float(slope[-1]))
lim_span = L / 3000.0
print(f"  second moment of area  I = pi d^4/64 = {inertia:,.0f} mm4")
print(f"  maximum deflection                    {d_max:.4f} mm")
print(f"  Khurmi span rule, L/3000              {lim_span:.4f} mm       "
      f"{'PASS' if d_max < lim_span else 'FAIL'}, "
      f"{lim_span/d_max:.1f}x")
print(f"  slope at bearing A                    {s_a:.6f} rad")
print(f"  slope at bearing B                    {s_b:.6f} rad")
print(f"  deep groove ball bearing limit 0.001  "
      f"{'PASS' if max(s_a, s_b) < 0.001 else 'FAIL'}, "
      f"{0.001/max(s_a, s_b):.0f}x")
print()

# ═══ PASS 6.  Bearings, and why life does not select them ═════════════════
print("6. BEARINGS, SELECTED ON BORE AND ON THRUST, NOT ON LIFE")
print("-" * 74)
# Basic dynamic load rating C by bore, 62xx deep groove series, catalogue
# figures. bearings.md already flags in OPEN-QUESTIONS 15 that these need a
# NAMED manufacturer catalogue before they reach the paper; the same caveat
# applies here and the selection does not turn on the exact figure.
C_BY_BORE = {20: 12_700.0, 25: 14_000.0, 30: 19_500.0, 35: 25_500.0,
             40: 30_700.0, 45: 33_200.0, 50: 35_100.0}
c_6205 = C_BY_BORE[D_SEL]
p_eq = max(r_a, r_b)
life_mrev = (c_6205 / p_eq) ** 3
life_h = life_mrev * 1e6 / (60 * N_RPM)
print(f"  heaviest bearing load, at B            {p_eq:.1f} N")
print(f"  axial thrust from the helical pinion   {w_a:.1f} N, and ONE bearing")
print("  must locate the shaft axially to take it. The auger shaft carries")
print("  the equal and opposite thrust; helical-gear.md already published")
print("  that side as WA and this file is the other half of the same pair.")
print()
print(f"  a {D_SEL} mm bore deep groove ball bearing (62-series) has C about "
      f"{c_6205/1000:.1f} kN, so:")
print(f"    L10 = (C/P)^3 = ({c_6205:.0f}/{p_eq:.1f})^3 = "
      f"{life_mrev:,.0f} million revolutions")
print(f"    at {N_RPM:.0f} rev/min that is {life_h:,.0f} hours, which is "
      f"{life_h/8760:,.0f} years")
print()
print("  THAT NUMBER IS NOT A DESIGN RESULT, it is a signal that life does")
print("  not select this bearing. The bearing is selected by the shaft bore")
print("  and by the need to locate a 190 N thrust. Reporting a life of")
print("  hundreds of thousands of hours as though it were an achievement")
print("  would be the same error as presenting a rounded-up standard belt")
print("  width as a strength result.")
print()
lightest = min(r_a, r_b)
# OPEN-QUESTIONS 15 CLOSED 2026-09-16: the rule is NTN CAT. 2203/E section 8.4,
# 0.023 C0r, on NTN's own 6206 C0r (_min_load.py). It replaced an uncited 0.01C
# that this shaft passed by 1.06x.
MIN_LOAD_OK, MIN_LOAD_TEXT = min_load_verdict("countershaft", "6206", lightest)
print(f"  necessary minimum load, NTN CAT. 2203/E 8.4, 0.023 C0r:")
print(f"    {MIN_LOAD_TEXT}")
print()

# ═══ CHECKS ═══════════════════════════════════════════════════════════════
print(bar)
# Orderings, table membership, the beam's own equilibrium, a declared preload
# and the pitch-radius-against-bore sanity bounds are FACTS. The breakdown
# torque, diameter, stiffness and life carry real margins.
check_true("design torque is the limiter setting, not the running torque", T_LIMIT > T_RUN)
check("limiter setting is below the motor breakdown torque", T_LIMIT, T_BREAKDOWN,
      higher_is_better=False, unit="N.mm")
check("selected diameter clears the worst Km/Kt corner", D_SEL, d_req,
      higher_is_better=True, unit="mm")
check_true("selected diameter is in the preferred series", D_SEL in PREFERRED_MM, f"{D_SEL} mm")
check("deflection inside the Khurmi L/3000 span rule", d_max, lim_span,
      higher_is_better=False, unit="mm")
check("slope at both bearings under 0.001 rad", max(s_a, s_b), 0.001,
      higher_is_better=False, unit="rad")
check_true("thrust bending couple is carried, not dropped", m_axial > 0)
check_true("beam solve is in equilibrium: M returns to zero at both supports",
           abs(float(m_res[0])) < 1e-6 and abs(float(m_res[-1])) < 1e-6)
check_true("lighter bearing clears 0.023 C0r (NTN 8.4) or is preloaded", MIN_LOAD_OK)
check("bearing life is not the governing criterion", life_h, 100_000,
      higher_is_better=True, unit="h")
check_true("sprocket bore fits: 124T at 1/4 in pitch, PD 250.66 mm", SPROCKET_PD / 2 > D_SEL)
check_true("pinion bore fits: 18T at 6 mm module, PD 108 mm", PINION_PD / 2 > D_SEL)
print()
print("  FOR params.json countershaft:")
for k, v in (("speed_rpm", f"{N_RPM:.0f}"),
             ("design_torque_Nm", f"{T_LIMIT/1000:.2f}"),
             ("running_torque_Nm", f"{T_RUN/1000:.2f}"),
             ("bearing_span_mm", f"{L:.0f}"),
             ("sprocket_station_mm", f"{X_SPROCKET:.0f}"),
             ("pinion_station_mm", f"{X_PINION:.0f}"),
             ("chain_pull_N", f"{f_chain:.1f}"),
             ("pinion_tangential_N", f"{w_t:.1f}"),
             ("pinion_radial_N", f"{w_r:.1f}"),
             ("pinion_axial_N", f"{w_a:.1f}"),
             ("thrust_bending_couple_Nm", f"{m_axial/1000:.2f}"),
             ("max_bending_moment_Nm", f"{M_MAX/1000:.2f}"),
             ("reaction_A_N", f"{r_a:.1f}"),
             ("reaction_B_N", f"{r_b:.1f}"),
             ("diameter_required_mm", f"{d_req:.2f}"),
             ("diameter_mm", f"{D_SEL}"),
             ("max_deflection_mm", f"{d_max:.4f}"),
             ("material", "mild steel, ASME code with keyway allowance")):
    print(f"    {k:<30} {v}")

gate("countershaft", section="J", title="Countershaft")
