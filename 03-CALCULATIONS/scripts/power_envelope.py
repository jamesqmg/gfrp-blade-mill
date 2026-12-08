"""Design energy envelope at 200 kg/h and the case that sizes the motor.  

The grinding energy of Cheng et al. 2021 (83 kJ/kg, doi 10.1088/1742-6596/1765/1/012015)
is NET: their shredder's idle power was subtracted. The motor also has to turn the
rotor in air, its bearings and the feed branch, so they are added here.

NO-LOAD, estimated and not measured (same model as 10-ICMEM-2027/calc/no_load.py):
  hammers   strip drag on the 6 mm leading edge, disc rim to tip, CD = 1.0 stand-in
            from a 5:1 rectangle (Bruno et al. 2014, doi 10.1016/j.jweia.2014.01.005).
            s is the air speed over rotor speed. s = 0 (still air) is the BOUND used.
  discs     both outer faces, Cm = 0.146 Re^-0.2
  bearings  M = 0.5 mu P d, mu = 0.0015, running loads
  feed      chain branch with gear losses, 0.957 kW (chain.py)
  belt      one V-belt stage at 95 percent (DOE Motor Systems Tip Sheet 5, 2012)

LINE-UP. Howarth et al. 2014, quoted by Shuaib and Mativenga 2016
(06-PAPER/sources/classifier/shuaib-mativenga-2016-gfrp-energy.pdf): TOTAL
electrical energy of mechanical recycling of CARBON composite, 2.03 MJ/kg at 10 kg/h
and 0.27 MJ/kg at 150 kg/h. It includes idle power. A power law through the two
points gives the figure at 200 kg/h. Carbon, not glass, and a different machine.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/power_envelope.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import check, fact, gate                            # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


RHO, NU, CD, MU, ETA = 1.2, 1.5e-5, 1.0, 0.0015, 0.95
FEED_KW = 0.957
OMEGA = 2 * math.pi * spec("rotor.speed_rpm") / 60
R_TIP = spec("rotor.diameter_mm") / 2000
R_DISC = spec("rotor.disc_diameter_mm") / 2000
T_HAM = spec("rotor.hammer_thickness_mm") / 1000
N_HAM = spec("rotor.hammer_count")
M_DOT = spec("duty.throughput_kg_per_h") / 3600          # kg/s
E_NET = spec("power.specific_grinding_energy_kWh_per_t") * 3.6   # kJ/kg
GRIND = E_NET * M_DOT                                    # from energy and throughput, so sensitivity carries
FAN = P["power"]["auxiliary_power_kW"]["breakdown_kW"]["classifier_fan"]
MOTOR = spec("power.motor.rated_kW")
BORE = spec("rotor_shaft.diameter_mm")
LOADS = (P["rotor_shaft"]["bearing_A_radial_load_N"]["running_N"]
         + P["rotor_shaft"]["bearing_B_radial_load_N"]["running_N"])


def hammers_kw(s):
    return N_HAM * 0.5 * RHO * CD * T_HAM * OMEGA ** 3 * (R_TIP ** 4 - R_DISC ** 4) / 4 * (1 - s) ** 2 / 1000


def discs_kw():
    cm = 0.146 * (OMEGA * R_DISC ** 2 / NU) ** -0.2
    return 0.5 * RHO * cm * OMEGA ** 3 * R_DISC ** 5 / 1000


def bearings_kw():
    return 0.5 * MU * LOADS * BORE / 1000 * OMEGA / 1000


def motor_kw(s, grind=GRIND):
    return (grind + hammers_kw(s) + discs_kw() + bearings_kw() + FAN + FEED_KW) / ETA


def energy_limit_kj(s, rating=MOTOR):
    """Largest net specific energy the rating covers at the design throughput."""
    spare = rating * ETA - (hammers_kw(s) + discs_kw() + bearings_kw() + FAN + FEED_KW)
    return spare / M_DOT


def throughput_limit(e_kj, s=0.0, rating=MOTOR):
    """kg/h the rating can grind at net energy e."""
    spare = rating * ETA - (hammers_kw(s) + discs_kw() + bearings_kw() + FAN + FEED_KW)
    return spare / e_kj * 3600


DEMAND = motor_kw(0.0)                      # THE SIZING CASE: still air, 83 kJ/kg

print("DESIGN ENERGY ENVELOPE AT THE DESIGN THROUGHPUT")
print("=" * 78)
print(f"  net grinding {E_NET:.0f} kJ/kg -> {GRIND:.2f} kW; fan allowance {FAN} kW; feed branch {FEED_KW} kW")
print(f"  hammers {hammers_kw(0):.2f} kW in still air, {hammers_kw(0.5):.2f} kW at s = 0.5; "
      f"discs {discs_kw():.3f}; bearings {bearings_kw():.3f}")
print(f"  motor demand: {motor_kw(0.5):.2f} kW at s = 0.5, {DEMAND:.2f} kW in still air (SIZING CASE)")
print(f"  motor rating {MOTOR} kW")
print()
print("  WHAT THE RATING COVERS")
for s in (0.0, 0.5):
    print(f"    s = {s}: net energy up to {energy_limit_kj(s):.0f} kJ/kg at {M_DOT * 3600:.0f} kg/h")
# Cheng's rise with feed rate (2.2 times from 10 to 60 kg/h), continued as a power law:
# an illustration, not a prediction.
E_TREND = E_NET * 2.2 ** (math.log(200 / 60) / math.log(6))
print(f"    if Cheng's 2.2-fold rise from 10 to 60 kg/h continued to 200 kg/h: {E_TREND:.0f} kJ/kg, "
      f"and the rating then grinds {throughput_limit(E_TREND):.0f} kg/h (still air), "
      f"{throughput_limit(E_TREND, 0.5):.0f} kg/h (s = 0.5)")
print()
slope = math.log(2.03 / 0.27) / math.log(10 / 150)
e_howarth = 0.27 * (200 / 150) ** slope
kw_howarth = e_howarth * 1000 * M_DOT
print("  LINE-UP, Howarth et al. 2014 (carbon composite, total electrical energy)")
print(f"    power law exponent {slope:.3f}; at 200 kg/h {e_howarth:.3f} MJ/kg = {kw_howarth:.1f} kW electrical")
print(f"    ours: {DEMAND:.1f} kW at the motor shaft; ratio ours/theirs {DEMAND / kw_howarth:.2f}")
print(f"    installed {MOTOR / spec('duty.throughput_kg_per_h') * 1000:.0f} W per kg/h")
print()
check("motor rating covers the still-air demand", MOTOR, DEMAND, unit="kW")
fact("design demand published", abs(spec("power.design_demand_kW") - DEMAND) < 0.05)
if abs(spec("power.design_demand_kW") - DEMAND) >= 0.05:
    print(f"  FAIL  power.design_demand_kW {spec('power.design_demand_kW')} against {DEMAND:.2f}")
gate("power_envelope", section="A", title="Design energy envelope and motor sizing case")
