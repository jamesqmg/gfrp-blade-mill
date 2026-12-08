"""V-belt drive, motor to rotor. Lecture 3. Paper section B, equations B.1 to B.28.

WRITTEN 2026-09-15 BECAUSE THE HEAD OF THE DRIVETRAIN HAD NO SCRIPT. `v-belt.md`
was worked by hand and published straight into params.json `vbelt`. Everything
downstream (rotor speed, rotor torque, the overhung pull section I sizes the
shaft on) starts here, so this script re-derives each published value from the
lecture 3 tables and raises if any published value has drifted from it.

Lecture 3 tables, transcribed in v-belt.md and paper section B:
  slide 5, section B row: 2 to 15 kW, min pitch dia 125, b 17, t 11, w 1.89 N/m
  slide 5, grooved pulley, section B: a 4.2, f 12.5, e 19, groove 34 deg (mid)
  slide 6, standard inside lengths: ... 1422, 1473, 1524, 1600 ...
  slide 7, section B inside length allowance 43 mm
  slide 10, efficient belt speed band 5 to 50 m/s
Declared outside the course material: Ks = 1.5 (Khurmi Example 20.4), belt
stress 2 MPa (Khurmi Example 20.4), f = 0.30 rubber on cast iron.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/v_belt.py
"""
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ── lecture 3 table values, section B ─────────────────────────────────────
B_TOP, T_BELT, W_BELT, D_MIN = 17.0, 11.0, 1.89, 125.0
A_GROOVE, F_EDGE, E_PITCH, GROOVE_DEG = 4.2, 12.5, 19.0, 34.0
STANDARD_INSIDE = (1422, 1473, 1524, 1600)
ALLOWANCE_B = 43.0
V_BAND = (5.0, 50.0)
# ── declared outside the course material ──────────────────────────────────
KS, SIGMA_ALLOW, F_FRICTION, G = 1.5, 2.0, 0.30, 9.81

P_MOTOR = spec("power.motor.rated_kW")
N_MOTOR = spec("power.motor.speed_rpm")
D1 = spec("vbelt.driver_sheave_pd_mm")           # motor sheave, stock size
D2 = spec("vbelt.driven_sheave_pd_mm")           # rotor sheave
C = spec("vbelt.centre_distance_mm")

from _checks import check, check_true, gate                      # noqa: E402


print("V-BELT DRIVE, MOTOR TO ROTOR   lecture 3")
print("=" * 78)
P_d = KS * P_MOTOR                                                   # B.1
D_target = D_MIN * 3600 / N_MOTOR                                    # B.2
N_rotor = N_MOTOR * D1 / D2                                          # B.3
OD1, OD2 = D1 + 2 * A_GROOVE, D2 + 2 * A_GROOVE                      # B.4
v = math.pi * D1 / 1000 * N_MOTOR / 60                               # B.5
v_check = math.pi * D2 / 1000 * N_rotor / 60
beta = math.radians(GROOVE_DEG / 2)
b_bot = B_TOP - 2 * T_BELT * math.tan(beta)                          # B.7
A = 0.5 * (B_TOP + b_bot) * T_BELT                                   # B.8
m = W_BELT / G                                                       # B.9
F_C = m * v ** 2                                                     # B.10
F_T1 = SIGMA_ALLOW * A                                               # B.11
F_1 = F_T1 - F_C                                                     # B.12
L = math.pi / 2 * (D1 + D2) + 2 * C + (D1 - D2) ** 2 / (4 * C)       # B.14
L_i = L - ALLOWANCE_B                                                # B.15
alpha = math.asin((D1 - D2) / (2 * C))                               # B.16
theta = math.pi - 2 * alpha                                          # B.17
ratio = math.exp(F_FRICTION * theta / math.sin(beta))                # B.19
F_2 = F_1 / ratio                                                    # B.20
P_belt = (F_1 - F_2) * v                                             # B.21
n_raw = P_d * 1000 / P_belt                                          # B.22
n = math.ceil(n_raw)
B_face = (n - 1) * E_PITCH + 2 * F_EDGE                              # B.23
F_B = (F_1 + F_2 + 2 * F_C) * math.cos(alpha)                        # B.24
F_B_total = F_B * n * KS                                             # B.25
T_rotor = P_MOTOR * 1000 * 60 / (2 * math.pi * N_rotor)              # B.26
v_max = math.sqrt(F_T1 / (3 * m))                                    # B.27
ratio_flat = math.exp(F_FRICTION * theta)                            # B.28

rows = [
    ("B.1  design power, kW", P_d), ("B.2  motor sheave for 3600 rev/min, mm", D_target),
    ("B.3  rotor speed, rev/min", N_rotor), ("B.4  OD motor / rotor, mm", f"{OD1:.1f} / {OD2:.1f}"),
    ("B.5  belt speed, m/s", v), ("B.8  belt area, mm2", A), ("B.10 centrifugal tension F_C, N", F_C),
    ("B.12 tight side F_1, N", F_1), ("B.14 pitch length, m", L / 1000), ("B.15 inside length, mm", L_i),
    ("B.17 wrap angle, rad", theta), ("B.19 tension ratio", ratio), ("B.20 slack side F_2, N", F_2),
    ("B.21 power per belt, W", P_belt), ("B.22 belts required", n_raw), ("B.23 face width, mm", B_face),
    ("B.24 pull per belt, N", F_B), ("B.25 overhung pull, N", F_B_total), ("B.26 rotor torque, N.m", T_rotor),
    ("B.27 max-power belt speed, m/s", v_max), ("B.28 flat-belt limit ratio", ratio_flat),
]
for label, val in rows:
    print(f"  {label:44} {val if isinstance(val, str) else f'{val:,.4f}'}")
print()

print("CHECKS")
print("-" * 78)
# OPEN-QUESTIONS 50: every check that HAS a margin now carries its value and its
# allowable, so figure 37 can plot the distribution instead of scraping prose.
# The ones that genuinely have no scale, band membership and standard-size
# existence, stay yes/no rather than being given an invented 1.0.
# The section is chosen on the power TRANSMITTED (Khurmi Table 20.1 rates a drive by
# the power it transmits); Ks then sets the belt count. DECISIONS 2026-12-02.
check_true("transmitted power inside section B's 2 to 15 kW row", 2 <= P_MOTOR <= 15,
           f"{P_MOTOR:.2f} kW in 2 to 15")
check("rotor sheave at or above section B minimum pitch dia", D2, D_MIN, unit="mm")
check_true("both sheaves give one belt speed", abs(v - v_check) < 1e-9,
           f"{v:.3f} against {v_check:.3f} m/s")
check_true("belt speed inside slide 10's 5 to 50 m/s band", V_BAND[0] < v < V_BAND[1],
           f"{v:.2f} m/s in {V_BAND[0]:.0f} to {V_BAND[1]:.0f}")
check_true("inside length lands on a slide 6 standard length", round(L_i) in STANDARD_INSIDE,
           f"{L_i:.1f} mm")
check("belts selected cover design power", n * P_belt, P_d * 1000, unit="W")
check("drive within 5 percent of the max-power belt speed", abs(v / v_max - 1), 0.05,
      higher_is_better=False, note="deviation from the max-power speed")
check_true("V-belt ratio collapses to flat belt at beta 90 deg", ratio > ratio_flat > 1,
           f"{ratio:.3f} > {ratio_flat:.3f} > 1")

print()
print("PUBLISHED IN params.json AGAINST THIS DERIVATION")
print("-" * 78)
PUBLISHED = [
    ("rotor.speed_rpm", N_rotor, 0.5), ("rotor.torque_Nm", T_rotor, 0.01),
    ("vbelt.n_belts", n, 0), ("vbelt.driver_sheave_od_mm", OD1, 0.05),
    ("vbelt.driven_sheave_od_mm", OD2, 0.05), ("vbelt.sheave_width_mm", B_face, 0.5),
    ("vbelt.belt_speed_m_per_s", v, 0.005), ("vbelt.overhung_pull_N", F_B_total, 0.05),
]
for key, derived, tol in PUBLISHED:
    pub = spec(key)
    # Spec agreement is a verification identity, not a safety margin: a zero
    # difference is perfect, so a ratio would read as infinity and swamp the
    # margin plot. Counted and named, not plotted.
    check_true(f"published {key}", abs(pub - derived) <= tol + 1e-9,
               f"{pub} against {derived:.3f}")

gate("v_belt", section="B", title="V-belt drive, motor to rotor")
