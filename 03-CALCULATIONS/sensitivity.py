"""Sensitivity pass: does any verdict depend on an input nobody can pin down?  OPEN-QUESTIONS 43.

M1 set the pattern: bearing stiffness could not be cited, so it was swept over
three decades and the verdict was shown not to depend on it. This file does the
same for the machine's other soft inputs.

HOW. Each input below is moved to both ends of a DECLARED band, one at a time,
in params.json itself (a backup is taken first and restored in a finally block,
so an interrupted run cannot leave a perturbed spec behind; the check files and
the M1 study the scripts write are restored in the same block). Every calculation
script in run_all.py's STAGES then re-runs, and two things are recorded per
script: its design verdict (FAIL gate lines other than reproduction gates, or a crash) and the smallest "N.NNx" margin it prints on a
PASS line (the tightest margin it reports). The FE studies are not re-run; S4's
charge density was swept separately (SIMULATION.md) and M1's stiffness is swept
inside modal_M1.py.

WHAT IT CAN AND CANNOT SEE. params.json is the interface, so a script that reads
a DERIVED value another script published does not see an upstream perturbation
until that value is republished. The sweep therefore measures each input's
effect on the scripts that read it directly. That is the honest scope, and it is
stated in the output.

Writes 03-CALCULATIONS/SENSITIVITY.md (generated, never edit).

Run:  .venv/bin/python 03-CALCULATIONS/sensitivity.py
"""
import datetime
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PARAMS = ROOT / "02-SPEC" / "params.json"
SCRIPTS = ROOT / "03-CALCULATIONS" / "scripts"
OUT = ROOT / "03-CALCULATIONS" / "SENSITIVITY.md"
PY = ROOT / ".venv" / "bin" / "python"
if not PY.exists():
    PY = pathlib.Path(sys.executable)
# Everything the calculation scripts write besides params.json. Each re-run in the
# sweep overwrites these with the perturbed machine, so they are restored with the
# spec (OPEN-QUESTIONS 80).
OUTPUTS = [*sorted((ROOT / "03-CALCULATIONS" / "checks").glob("*.json")),
           ROOT / "05-CAD" / "exports" / "studies" / "M1_rotor_modal.json"]

sys.path.insert(0, str(ROOT / "03-CALCULATIONS"))
from run_all import STAGES                                       # noqa: E402

# (dotted key, low, high, why the band)
INPUTS = [
    ("power.specific_grinding_energy_kWh_per_t", 18.5, 27.7,
     "plus or minus 20 percent on Cheng et al.'s measured 23.1, a screen and feed they did not test"),
    ("duty.throughput_kg_per_h", 150, 250, "plus or minus 25 percent on the 200 kg/h design duty"),
    ("power.peak_to_mean_ratio", 1.71, 1.95, "the 1.71 to 1.87 band params records, widened upward; it sizes the flywheel"),
    ("feed_auger.bulk_density_kg_m3", 320, 641, "the ANSI/CEMA 350 analogue's full range"),
    ("feedstock.transverse_compressive_stress_MPa", 82.4, 123.6,
     "plus or minus 20 percent on the Strongwell datasheet value"),
    ("flywheel.coefficient_of_fluctuation_Cs", 0.10, 0.30, "halved and one and a half times Khurmi's value"),
    ("rotor.hammer_mass_kg", 0.346, 0.382, "plus or minus 5 percent, hardfacing and wear"),
]
COMBINED = [
    ("energy and throughput high", {"power.specific_grinding_energy_kWh_per_t": 27.7, "duty.throughput_kg_per_h": 250}),
    ("energy high, hammers heavy", {"power.specific_grinding_energy_kWh_per_t": 27.7, "rotor.hammer_mass_kg": 0.382}),
]
# Energy and throughput move the LOADS only through the drive that has to be bought
# for them, so the chain is republished before the scripts run (v_belt.py values).
PULL_PER_BELT, KW_PER_BELT, KS_BELT = 409.095, 4.3195, 1.5
RATINGS = (7.5, 11, 15, 18.5, 22)
CHAIN_KEYS = ("power.specific_grinding_energy_kWh_per_t", "duty.throughput_kg_per_h")


def republish_drive(data, base_demand_kw):
    """Demand, motor, belts, torque, belt pull, shaft moment and bearing loads."""
    import math
    e = data["power"]["specific_grinding_energy_kWh_per_t"]["value"]
    m = data["duty"]["throughput_kg_per_h"]["value"]
    grind = e * m / 1000
    demand = base_demand_kw + (grind - data["power"]["grinding_power_kW"]["value"]) / 0.95
    rating = min(r for r in RATINGS if r >= demand)
    n = math.ceil(KS_BELT * rating / KW_PER_BELT)
    pull = PULL_PER_BELT * n * KS_BELT
    mot = data["power"]["motor"]
    mot["rated_kW"], mot["torque_Nm"] = rating, round(rating * 60000 / (2 * math.pi * mot["speed_rpm"]), 2)
    data["power"]["design_demand_kW"]["value"] = round(demand, 1)
    set_value(data, "power.grinding_power_kW", round(grind, 2))
    set_value(data, "vbelt.n_belts", n)
    set_value(data, "vbelt.overhung_pull_N", round(pull, 1))
    set_value(data, "rotor.torque_Nm", round(mot["torque_Nm"] / 2, 2))
    set_value(data, "rotor_shaft.bending_moment_at_A_Nm", round(pull * 0.12, 1))
    w = 49.4 * 9.81 / 2
    for key, k in (("bearing_A_radial_load_N", 1.3), ("bearing_B_radial_load_N", 0.3)):
        node = data["rotor_shaft"][key]
        node["value"] = round(math.hypot(pull * k, w), 1)
        node["running_N"] = round(math.hypot(pull / 1.5 * k, w), 1)
    return f"demand {demand:.1f} kW, motor {rating} kW, {n} belts, pull {pull:.0f} N"


MARGIN = re.compile(r"PASS.*?([0-9]+\.[0-9]+)x\s*$")
GATE_FAIL = re.compile(r"^\s{2,4}FAIL\s+(.*)$")
# A REPRODUCTION GATE checks that a script reproduces a value already published
# (design_inputs.py) or a historical figure (flywheel.py pass 0). Any input change
# trips it by construction, so it is not a design verdict and is not counted.
REPRODUCTION = re.compile(r"published|reproduc", re.I)


def set_value(data, dotted, value):
    node = data
    parts = dotted.split(".")
    for p in parts[:-1]:
        node = node[p]
    leaf = node[parts[-1]]
    if isinstance(leaf, dict):
        leaf["value"] = value
    else:
        node[parts[-1]] = value


def run_all_scripts():
    res = {}
    for _, _, names in STAGES:
        for name in names:
            out = subprocess.run([str(PY), str(SCRIPTS / f"{name}.py")], capture_output=True, text=True, cwd=ROOT)
            lines = out.stdout.splitlines()
            margins = [float(m.group(1)) for line in lines if (m := MARGIN.search(line))]
            design_fails = [m.group(1).strip() for line in lines
                            if (m := GATE_FAIL.match(line)) and not REPRODUCTION.search(m.group(1))]
            crashed = "Traceback" in out.stderr
            verdict = 1 if (design_fails or crashed) else 0
            res[name] = (verdict, min(margins) if margins else None, design_fails[:2], crashed)
    return res


def main() -> int:
    backup = PARAMS.with_suffix(".json.sensitivity-backup")
    shutil.copy(PARAMS, backup)
    original = json.loads(PARAMS.read_text())
    outputs = {p: p.read_bytes() for p in OUTPUTS}
    table = []
    try:
        print("  baseline ...", flush=True)
        base = run_all_scripts()
        failing = [n for n, r in base.items() if r[0]]
        if failing:
            raise SystemExit(f"baseline is not green, fix first: {failing}")
        cases = [(key, tag, {key: v}, why) for key, lo, hi, why in INPUTS
                 for tag, v in (("low", lo), ("high", hi))]
        cases += [(name, "both", moves, "combined worst case") for name, moves in COMBINED]
        base_demand = original["power"]["design_demand_kW"]["value"]
        for key, tag, moves_in, why in cases:
                data = json.loads(json.dumps(original))
                for k, val_ in moves_in.items():
                    set_value(data, k, val_)
                v = ", ".join(str(x) for x in moves_in.values())
                if any(k in CHAIN_KEYS for k in moves_in):
                    why = f"{why}. Drive republished: {republish_drive(data, base_demand)}"
                PARAMS.write_text(json.dumps(data, indent=1))
                print(f"  {key} = {v} ...", flush=True)
                res = run_all_scripts()
                flips = [f"{n} ({'crash' if res[n][3] else '; '.join(res[n][2])})"
                         for n in res if res[n][0] != base[n][0]]
                moved = []
                for n, (_, m, _, _) in res.items():
                    b = base[n][1]
                    if m is not None and b is not None and abs(m / b - 1) > 0.01:
                        moved.append((n, b, m))
                table.append((key, tag, v, why, flips, moved))
    finally:
        shutil.copy(backup, PARAMS)
        backup.unlink()
        for p, b in outputs.items():
            p.write_bytes(b)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    md = ["# Sensitivity pass", "",
          "<!-- GENERATED by 03-CALCULATIONS/sensitivity.py. Do not edit. Re-run it. -->", "",
          f"Generated {stamp} against params.json revision {original['meta']['revision']}. "
          "Each input is moved to both ends of its declared band, one at a time, and every "
          "calculation script re-runs. A **verdict flip** is a script whose DESIGN checks change: "
          "a FAIL gate line that is not a reproduction gate (a check that a published or "
          "historical number is reproduced, which any input change trips by construction), or a crash. "
          "A **margin move** is a change of more than 1 percent in the smallest `N.NNx` margin "
          "a script prints. Scope: a script that reads a value another script *published* does "
          "not see an upstream change until it is republished, so this measures each input's "
          "effect on the scripts that read it directly.", "",
          "| Input | End | Value | Band, and why | Verdict flips | Tightest margins that moved |",
          "|---|---|---:|---|---|---|"]
    any_flip = False
    for key, tag, v, why, flips, moved in table:
        any_flip |= bool(flips)
        mv = "; ".join(f"`{n}` {b:.2f}x to {m:.2f}x" for n, b, m in moved) or "none"
        md.append(f"| `{key}` | {tag} | {v} | {why} | {', '.join(flips) or '**none**'} | {mv} |")
    md += ["", "**Result:** " + ("at least one verdict depends on a soft input; see the flips column."
                                  if any_flip else "no verdict in the calculation chain flips anywhere "
                                  "inside these bands.")]
    OUT.write_text("\n".join(md) + "\n")
    print(f"  wrote {OUT.relative_to(ROOT)}; verdict flips: {'YES' if any_flip else 'none'}")
    return 1 if any_flip else 0


if __name__ == "__main__":
    sys.exit(main())
