"""Design inputs and power budget. Paper section A, equations A.1 to A.12.

WRITTEN 2026-09-15 SO THE CALCULATION CHAIN STARTS FROM A SCRIPT. The power
budget was worked in `design-inputs.md` and the paper by hand and published into
params.json `power` and `rotor`. Every drive downstream is sized from these
numbers, so this script re-derives them and raises if a published value drifts.

Literature values, Cheng et al. 2021 [cheng2021], worst of four GFRP fabrics,
60 kg/h through a 6 mm screen:
  specific shredding energy 83 kJ/kg
  idle power ~3300 VA, shredding peaks ~6300 VA, basic power 3100 VA
  mechanical efficiency eta 0.082 to 0.157, eta = E_s / E_t
Design inputs (status assumed, kind design_input): throughput, auxiliary allowance,
swing diameter, pin circle radius, pivot edge distance, feed roll diameter.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/design_inputs.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import fact, gate, margin as record_margin     # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


E_SPEC_KJ_PER_KG = 83.0
P_IDLE_VA, P_PEAK_VA, P_BASIC_VA = 3300.0, 6300.0, 3100.0
ETA_LOW, ETA_HIGH = 0.082, 0.157
STANDARD_MOTORS_KW = (4.0, 5.5, 7.5, 11.0, 15.0)   # IEC standard ratings bracketing the demand
N_ROLL = 30.0                                        # set by the spur train, section F

THROUGHPUT_T_PER_H = spec("duty.throughput_kg_per_h") / 1000
P_AUX = spec("power.auxiliary_power_kW")
N_MOTOR = spec("power.motor.speed_rpm")
D_SWING = spec("rotor.diameter_mm")
R_PIN = spec("rotor.pin_circle_radius_mm")
E_PIVOT = spec("rotor.hammer_pivot_edge_distance_mm")
D_ROLL = spec("feed_rolls.roll_diameter_mm")
N_ROTOR = spec("rotor.speed_rpm")

checks = []


def check(label, ok, value="", allow=""):
    checks.append((label, ok))
    if label != "motor is the smallest standard rating above demand":
        fact(label, ok)
    print(f"  {'PASS' if ok else 'FAIL'}  {label:58} {value:>10} {allow:>10}")


print("DESIGN INPUTS AND POWER BUDGET")
print("=" * 78)
e_s = E_SPEC_KJ_PER_KG / 3.6                                         # A.1, kWh/t
P_g = THROUGHPUT_T_PER_H * e_s                                       # A.2
P_total = P_g + P_AUX                                                # A.3
P_demand = spec("power.design_demand_kW")      # with no-load losses, power_envelope.py
P_motor = min(k for k in STANDARD_MOTORS_KW if k >= P_demand)
margin = (P_motor - P_demand) / P_motor                              # A.4
T_m = P_motor * 1000 * 60 / (2 * math.pi * N_MOTOR)                  # A.5
peak_idle = P_PEAK_VA / P_IDLE_VA                                    # A.6
mean_lo = ETA_LOW / (1 - ETA_LOW) * P_BASIC_VA                       # A.7, A.8
mean_hi = ETA_HIGH / (1 - ETA_HIGH) * P_BASIC_VA
ratio_lo = P_PEAK_VA / (P_BASIC_VA + mean_hi)                        # A.9
ratio_hi = P_PEAK_VA / (P_BASIC_VA + mean_lo)
peak_mean = (ratio_lo + ratio_hi) / 2
v_tip = math.pi * D_SWING / 1000 * N_ROTOR / 60                      # A.10
L_h = D_SWING / 2 - R_PIN + E_PIVOT                                  # A.11
v_roll = math.pi * D_ROLL / 1000 * N_ROLL / 60                       # A.12

for label, val in [
    ("A.1  specific grinding energy, kWh/t", e_s), ("A.2  grinding power, kW", P_g),
    ("A.3  total demand, kW", P_total), ("     motor, kW", P_motor),
    ("A.4  motor margin", margin), ("A.5  motor torque, N.m", T_m),
    ("A.6  peak to idle", peak_idle), ("A.8  mean active power, VA", f"{mean_lo:.0f} to {mean_hi:.0f}"),
    ("A.9  peak to operating mean", f"{ratio_lo:.2f} to {ratio_hi:.2f}, mid {peak_mean:.2f}"),
    ("A.10 tip speed, m/s", v_tip), ("A.11 hammer length, mm", L_h), ("A.12 feed roll surface speed, m/s", v_roll),
]:
    print(f"  {label:44} {val if isinstance(val, str) else f'{val:,.4f}'}")
print()

print("CHECKS")
print("-" * 78)
check("motor is the smallest standard rating above demand", P_motor >= P_demand, f"{P_motor}", f"{P_demand:.2f}")
record_margin("motor is the smallest standard rating above demand", P_motor, P_demand, True, "kW")
check("tip speed inside the 76 to 117 m/s hammer mill band", 76 <= v_tip <= 117, f"{v_tip:.2f}", "117")
check("peak to mean is below peak to idle, as it must be", peak_mean < peak_idle, f"{peak_mean:.2f}", f"{peak_idle:.2f}")

print()
print("PUBLISHED IN params.json AGAINST THIS DERIVATION")
print("-" * 78)
for key, derived, tol in [
    ("power.specific_grinding_energy_kWh_per_t", e_s, 0.05), ("power.grinding_power_kW", P_g, 0.005),
    ("power.total_demand_kW", P_total, 0.005), ("power.motor.rated_kW", P_motor, 0),
    ("power.motor.margin_percent", margin * 100, 0.05), ("power.motor.torque_Nm", T_m, 0.05),
    ("power.peak_to_idle_ratio", peak_idle, 0.005), ("power.peak_to_mean_ratio", peak_mean, 0.005),
    ("rotor.tip_speed_m_per_s", v_tip, 0.005), ("rotor.hammer_length_mm", L_h, 0),
]:
    pub = spec(key)
    check(f"published {key}", abs(pub - derived) <= tol + 1e-9, f"{pub}", f"{derived:.3f}")

print()
bad = [label for label, ok in checks if not ok]
print(f"  {len(checks) - len(bad)} of {len(checks)} checks pass")
gate("design_inputs", section="A", title="Design inputs and power budget")
