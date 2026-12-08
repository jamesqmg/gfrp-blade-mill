"""Run the whole calculation chain, end to end, and write CALC-BOOK.md.

Every element script reads 02-SPEC/params.json and exits non-zero when one of
its gates fails. On its own each one shows a single link. This runs them in the
order the power flows through the machine (the same order as the paper's
Equations and Computations chapter), then the validated studies, and writes one
generated book: a gate table, the drivetrain stations, and every script's full
output under its paper section.

CALC-BOOK.md is GENERATED. Never edit it; re-run this.

A script's EXIT CODE is its verdict. The PASS and FAIL lines are counted from
each script's own output for the table, but several scripts print FAIL on
purpose for an alternative they reject (the chamber mount as first drawn, the
bushing at the footstep allowable), so a FAIL line is not a failure. A non-zero
exit is.

Run:  .venv/bin/python 03-CALCULATIONS/run_all.py            calculations only
      .venv/bin/python 03-CALCULATIONS/run_all.py --studies  plus S0, S0b, S1 to S4, H1, R1, G1, M2, K1, P1, B1, J1, T1, L1 (about 70 minutes)
"""
import datetime
import json
import math
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
PY = ROOT / ".venv" / "bin" / "python"
if not PY.exists():
    PY = pathlib.Path(sys.executable)
CALC = ROOT / "03-CALCULATIONS" / "scripts"
STUDIES = ROOT / "05-CAD" / "studies"
BOOK = ROOT / "03-CALCULATIONS" / "CALC-BOOK.md"
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

# (paper section, title, [scripts]). Order is the paper's, which is the power flow.
STAGES = [
    ("A", "Design Inputs and Power Budget", ["design_inputs", "power_envelope"]),
    ("B", "V-Belt Drive, Motor to Rotor", ["v_belt"]),
    ("C", "Flat Belt Drive, Line Shaft to Classifier Fan", ["classifier_lineup", "classifier_partition", "flat_belt", "classifier_duct"]),
    ("D", "Pulley and Sheave Bodies", ["pulleys", "flat_pulleys"]),
    ("E", "Roller Chain Drive, Line Shaft to Countershaft", ["chain"]),
    ("F", "Spur Gear Drive, Auger Shaft to Feed Rolls", ["spur_gear", "nip_contact"]),
    ("G", "Helical Gear Drive, Countershaft to Auger Shaft", ["helical_gear"]),
    ("H", "Wire Rope Sack Hoist, Rope and Drum", ["wire_rope", "hoist_drum", "concept_stands"]),
    ("I", "Rotor Shafting", ["rotor_shaft_reactions", "shaft_sizing", "shaft_fatigue",
                             "shaft_rigidity", "modal_M1"]),
    ("J", "Transmission Shafts", ["lineshaft", "motor_shaft_loads", "countershaft", "auger_shaft", "auger_flight_core",
                                  "feed_roll_shaft"]),
    ("K", "Keys", ["key_sizing", "key_sizing_drivetrain"]),
    ("L", "Rolling Contact Bearings", ["bearing_selection"]),
    ("M", "Sliding Contact Bearing, Hammer Pivot Bushing", ["sliding_bearing",
                                                           "journal_bearing_reconciliation"]),
    ("N", "Centrifugal Clutch", ["clutch"]),
    ("O", "Band Brake", ["brake"]),
    ("P", "Flywheel", ["flywheel"]),
    ("Q", "Chamber Mounting and Containment", ["chamber_mount", "containment"]),
]
# H1, R1, G1 and M2 added 2026-09-26 when the five-study cap was lifted. R1 and
# G1 are the slow ones, about 15 and 20 minutes on this machine.
STUDY_STAGE = ("R", "Studies: solver validation, then S1 to S4, H1, R1, G1, M2, K1, P1, B1, J1, T1, L1",
               ["S0_validation", "S0b_frame_validation", "S1_rotor_shaft", "S2_hammer",
                "S3_chamber_wall", "S4_frame", "H1_frame_response", "R1_rotor_disc",
                "G1_spur_tooth", "M2_shaft_critical_speeds", "K1_keyway", "K1_zoom", "P1_flat_pulley", "B1_transmission_shafts",
                "J1_hoist_jib", "T1_brake_drum", "L1_frame_buckling",
                "C1_classifier_trajectories"])
MODULES = {"_gear_blank", "_min_load", "_checks", "_classifier_model", "_classifier_population",
           "_classifier_trajectory"}   # imported by other scripts, print nothing on their own

GATE = re.compile(r"^ {2,4}(PASS|FAIL)\b|->\s*(PASS|FAIL)\b")


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


def anchor(sec, name):
    return f"{sec}-{name}".lower().replace("_", "-")


def run(path):
    t0 = time.time()
    proc = subprocess.run([str(PY), str(path)], cwd=ROOT, capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).replace("\u2014", ", ")
    gates = [m.group(1) or m.group(2) for m in (GATE.search(ln) for ln in out.splitlines()) if m]
    return {"exit": proc.returncode, "secs": time.time() - t0, "out": out,
            "passes": gates.count("PASS"), "fails": gates.count("FAIL")}


def stations():
    """Speed and torque at each station, straight from params.json."""
    n_m, n_r = spec("power.motor.speed_rpm"), spec("rotor.speed_rpm")
    n_fan, n_cs = spec("drives.flat_belt.achieved_fan_rpm"), spec("drives.roller_chain.output_rpm")
    rows = [
        ("Motor", n_m, spec("power.motor.torque_Nm"), spec("power.motor.rated_kW"), "rated"),
        ("Hammer rotor", n_r, spec("rotor.torque_Nm"), spec("power.grinding_power_kW"),
         "torque on the motor rating; power is grinding demand"),
        ("Classifier fan", n_fan, None, spec("power.auxiliary_power_kW.breakdown_kW.classifier_fan"),
         "flat belt from the line shaft"),
        ("Countershaft", n_cs, spec("countershaft.running_torque_Nm"),
         spec("power.auxiliary_power_kW.breakdown_kW.auger_and_feed_rolls"), "roller chain"),
        ("Feed auger", 90.0, spec("helical_gear.gear_torque_Nm"), None, "helical pair"),
        ("Feed rolls", 30.0, spec("spur_gear.feed_roll_torque_Nm"), None, "spur train"),
    ]
    out = ["| Station | rev/min | Torque, N·m | Power, kW | Note |", "|---|---:|---:|---:|---|"]
    for name, n, t, p, note in rows:
        if t is None and p is not None:
            t = p * 1000 * 60 / (2 * math.pi * n)
        out.append(f"| {name} | {n:,.1f} | {t:,.2f} | {'' if p is None else p} | {note} |")
    return "\n".join(out)


def main():
    stages = STAGES + ([STUDY_STAGE] if "--studies" in sys.argv else [])
    listed = {s for _, _, scripts in STAGES for s in scripts}
    unlisted = sorted(p.stem for p in CALC.glob("*.py") if p.stem not in listed | MODULES)

    results = []
    for sec, title, scripts in stages:
        for name in scripts:
            path = (STUDIES if sec == "R" else CALC) / f"{name}.py"
            r = run(path)
            results.append((sec, title, name, r))
            flag = "ok  " if r["exit"] == 0 else "EXIT"
            print(f"  {flag} {sec}  {name:32} {r['passes']:>3} PASS  {r['secs']:5.1f} s")

    failed = [(s, n) for s, _, n, r in results if r["exit"] != 0]
    total_pass = sum(r["passes"] for *_, r in results)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    md = [
        "# Calculation book", "",
        "<!-- GENERATED by 03-CALCULATIONS/run_all.py. Do not edit. Re-run it. -->", "",
        f"Generated {stamp} against `params.json` revision {P['meta']['revision']}. "
        f"{len(results)} scripts in power-flow order, {total_pass} gate lines passing, "
        f"**{len(failed)} script(s) exiting non-zero**.", "",
        "A script's exit code is its verdict. FAIL lines inside a script's output are "
        "alternatives it rejects on purpose; only a non-zero exit is a failure.", "",
    ]
    if unlisted:
        md += [f"**Scripts not placed in a stage:** {', '.join(unlisted)}. Add them to `STAGES`.", ""]
    md += ["## Gate table", "", "| § | Script | Exit | PASS lines | FAIL lines | s |",
           "|---|---|---:|---:|---:|---:|"]
    for sec, _, name, r in results:
        md.append(f"| {sec} | [`{name}`](#{anchor(sec, name)}) | "
                  f"{'**' + str(r['exit']) + '**' if r['exit'] else 0} | {r['passes']} | {r['fails']} | "
                  f"{r['secs']:.1f} |")
    md += ["", "## Drivetrain stations", "", stations(), ""]
    current = None
    for sec, title, name, r in results:
        if sec != current:
            md += [f"## {sec}. {title}", ""]
            current = sec
        md += [f'<a id="{anchor(sec, name)}"></a>', "",
               f"### `{name}.py`, exit {r['exit']}", "", "```text", r["out"].rstrip(), "```", ""]
    BOOK.write_text("\n".join(md) + "\n")

    print(f"\n  {len(results)} scripts, {total_pass} PASS lines, {len(failed)} non-zero exits")
    if unlisted:
        print(f"  NOT IN ANY STAGE: {', '.join(unlisted)}")
    print(f"  wrote {BOOK.relative_to(ROOT)}")

    # STEP 4, 2026-09-16: the paper against what was just computed. Run last so
    # it reads the study summaries this run wrote. A drift fails the run: a green
    # calculation chain under a paper quoting superseded numbers is not green.
    print()
    drift_py = ROOT / "06-PAPER" / "drift_check.py"
    drift_rc = 0
    if drift_py.exists():
        drift = subprocess.run([sys.executable, str(drift_py)],
                               capture_output=True, text=True)
        print(drift.stdout.rstrip())
        drift_rc = drift.returncode
    sys.exit(1 if failed or unlisted or drift_rc else 0)


if __name__ == "__main__":
    main()
