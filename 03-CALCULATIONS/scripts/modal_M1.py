"""Study M1, rotor assembly modal.  Replaces the Dunkerley hand estimate.

05-CAD/SIMULATION.md calls M1 NON-OPTIONAL, and gives the reason: the rotor
turns at 3,520 rev/min, which is 58.7 Hz, and a first bending mode anywhere near
58.7 Hz means the machine runs on a resonance that no amount of strength
calculation will save. The hand estimate in shaft_sizing.py returns 135.3 Hz by
Dunkerley, a 2.31x margin, and it is explicitly a LOWER BOUND on a uniform shaft
that ignores bearing stiffness, the overhung sheave's gyroscopic effect and the
hammer masses. This file does the real job with ross-rotordynamics.

THE HONEST PROBLEM WITH THIS STUDY, STATED UP FRONT.

A rotordynamic model needs BEARING STIFFNESS, and we do not have it. It is not
in lecture 10, which tables capacities and nothing else, and it is not in
Khurmi. It comes from a manufacturer catalogue we have not cited yet, and it is
the same gap as the 0.01C minimum load rule and the misalignment allowance
(OPEN-QUESTIONS.md item 15).

So this script does NOT pick a stiffness and report one frequency. It SWEEPS
the stiffness across the whole plausible range for a 45 mm bore deep groove ball
bearing and reports the resulting envelope. That converts an uncited input into
a bounded result, and the finding then survives whatever the catalogue turns out
to say, as long as the real value lands inside the swept range. A single number
from a guessed stiffness would look more precise and be worth less.

The mass properties come from the MODEL, measured off the generated solids by
05-CAD/scripts/assembly.py, not from hand estimates. Run that first.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/modal_M1.py
"""
import json
import math
import pathlib
import warnings

warnings.filterwarnings("ignore")

import numpy as np
import ross

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
MP_PATH = ROOT / "05-CAD" / "exports" / "parts" / "rotor_mass_properties.json"
if not MP_PATH.exists():
    raise SystemExit(
        "rotor_mass_properties.json is missing. Run 05-CAD/scripts/assembly.py "
        "first: this study reads mass properties off the model rather than "
        "estimating them.")
MP = json.loads(MP_PATH.read_text())

from _checks import margin, fact, gate                           # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


D = spec("rotor_shaft.diameter_mm") / 1000.0            # m
LEN = spec("rotor_shaft.length_mm") / 1000.0
STATIONS = {k: v / 1000.0 for k, v in spec("rotor_shaft.stations_mm").items()}
N_RPM = spec("rotor.speed_rpm")
F_OP = N_RPM / 60.0
DUNKERLEY = spec("rotor_shaft.first_critical_Hz")

STEEL = ross.Material(name="shaft_steel", rho=7850, E=200e9, G_s=80e9)

print("STUDY M1: ROTOR ASSEMBLY MODAL")
print("=" * 74)
print(f"  shaft {D * 1000:.0f} mm dia x {LEN * 1000:.1f} mm, "
      f"material properties E = 200 GPa, rho = 7850 kg/m3")
print(f"  operating {N_RPM:,} rev/min = {F_OP:.1f} Hz")
print(f"  Dunkerley hand estimate to beat: {DUNKERLEY} Hz")
print(f"  mass properties read from the MODEL "
      f"(params revision {MP['params_revision']}):")
for k in ("rotor", "sheave"):
    m = MP[k]
    print(f"    {k:<7} {m['mass_kg']:6.2f} kg  Ip {m['Ip_kg_m2']:.4f}  "
          f"Id {m['Id_kg_m2']:.4f} kg.m2  at z = {m['z_mm']:.1f} mm")
print()


def build_rotor(k_bearing: float) -> ross.Rotor:
    """Assemble the ROSS model at one bearing stiffness, in N/m."""
    # Nodes are forced onto every station so disks and bearings land exactly
    # where params.json puts them, then the gaps are subdivided for accuracy.
    keys = ["sheave_centre", "bearing_A", "rotor_centre", "bearing_B"]
    hard = sorted({0.0, *[STATIONS[k] for k in keys], LEN})
    nodes = []
    for a, b in zip(hard, hard[1:]):
        n_sub = max(1, round((b - a) / 0.020))          # target 20 mm elements
        nodes += [a + (b - a) * i / n_sub for i in range(n_sub)]
    nodes.append(LEN)

    shaft = [ross.ShaftElement(L=b - a, idl=0.0, odl=D, material=STEEL)
             for a, b in zip(nodes, nodes[1:])]

    def node_at(z):
        return min(range(len(nodes)), key=lambda i: abs(nodes[i] - z))

    disks = [
        ross.DiskElement(n=node_at(STATIONS["rotor_centre"]),
                         m=MP["rotor"]["mass_kg"],
                         Id=MP["rotor"]["Id_kg_m2"],
                         Ip=MP["rotor"]["Ip_kg_m2"], tag="rotor_pack"),
        ross.DiskElement(n=node_at(STATIONS["sheave_centre"]),
                         m=MP["sheave"]["mass_kg"],
                         Id=MP["sheave"]["Id_kg_m2"],
                         Ip=MP["sheave"]["Ip_kg_m2"], tag="driven_sheave"),
    ]
    bearings = [
        ross.BearingElement(n=node_at(STATIONS["bearing_A"]),
                            kxx=k_bearing, cxx=0.0, tag="bearing_A_6409"),
        ross.BearingElement(n=node_at(STATIONS["bearing_B"]),
                            kxx=k_bearing, cxx=0.0, tag="bearing_B_6209"),
    ]
    return ross.Rotor(shaft, disks, bearings)


# ── the sweep ───────────────────────────────────────────────────────────────
# Range chosen to bracket anything a 45 mm bore deep groove ball bearing in a
# housing could plausibly be, from a soft mount to effectively rigid. The point
# is the ENVELOPE, not any single row.
STIFFNESSES = [1e7, 3e7, 5e7, 1e8, 2e8, 5e8, 1e9, 1e10]

print("BEARING STIFFNESS SWEEP")
print("-" * 74)
print(f"  {'k (N/m)':>10}  {'1st bending':>12}  {'2nd':>9}  {'3rd':>9}  "
      f"{'margin on':>10}")
print(f"  {'':>10}  {'Hz':>12}  {'Hz':>9}  {'Hz':>9}  {F_OP:>7.1f} Hz")
rows = []
for k in STIFFNESSES:
    rotor = build_rotor(k)
    # rotor.run_modal() is NOT used, and this is an environment failure rather
    # than a modelling choice. ROSS 2.3.0 against numba 0.67.0 raises
    # "No implementation of function argmax found for signature
    # argmax(array(complex128, 1d, C))" inside its mode-SHAPE orbit code, which
    # run_modal builds whether or not the shapes are wanted. Rotor._eigen is
    # the same eigensolve without that wrapper, so the frequencies below are
    # ROSS's own, not a reimplementation. Only the plotting-side mode shapes
    # are lost, and this study reports frequencies.
    evalues, _ = rotor._eigen(speed=2 * math.pi * N_RPM / 60, num_modes=12)
    wn_hz = np.abs(evalues) / (2 * math.pi)
    # Rigid body modes come back near zero when the bearings are soft; keep the
    # first three genuinely elastic ones.
    elastic = sorted(f for f in wn_hz if f > 1.0)
    # Six significant figures: the eigensolve varies in the 11th digit from run to
    # run, which would otherwise rewrite the saved JSONs on every run_all.
    f1, f2, f3 = (float(f"{f:.6g}") for f in (elastic + [float("nan")] * 3)[:3])
    rows.append((k, f1, f2, f3))
    print(f"  {k:>10.0e}  {f1:>12.1f}  {f2:>9.1f}  {f3:>9.1f}  "
          f"{f1 / F_OP:>9.2f}x")

f1s = [r[1] for r in rows]
print()
print(f"  first bending across the whole sweep: "
      f"{min(f1s):.1f} to {max(f1s):.1f} Hz")
print(f"  worst-case margin on {F_OP:.1f} Hz operating: "
      f"{min(f1s) / F_OP:.2f}x")
print()

# ── verdict ─────────────────────────────────────────────────────────────────
print("VERDICT")
print("-" * 74)
RULE = 1.3
worst = min(f1s) / F_OP
if worst >= RULE:
    print(f"  PASS at every stiffness in the sweep. The first bending mode")
    print(f"  clears {F_OP:.1f} Hz by at least {worst:.2f}x against the 1.3x rule")
    print(f"  of thumb, and it does so WITHOUT needing the bearing stiffness to")
    print(f"  be known. That is the useful form of this result: it does not")
    print(f"  depend on the one input we cannot yet cite.")
else:
    print(f"  NOT UNCONDITIONAL. The margin falls to {worst:.2f}x at the soft")
    print(f"  end of the sweep, below the 1.3x rule, so the verdict DOES depend")
    print(f"  on bearing stiffness and the catalogue value is now load bearing.")
    for k, f1, *_ in rows:
        if f1 / F_OP >= RULE:
            print(f"  Clears 1.3x once k reaches {k:.0e} N/m ({f1:.1f} Hz).")
            break

print()
print("AGAINST THE DUNKERLEY HAND ESTIMATE, WHICH IS THE POINT OF THE STUDY")
print("-" * 74)
rigid = rows[-1][1]
print(f"  Dunkerley, uniform shaft, no bearing stiffness   {DUNKERLEY:>7.1f} Hz")
print(f"  ROSS at the stiff end of the sweep               {rigid:>7.1f} Hz")
print(f"  difference                                       {(rigid - DUNKERLEY) / DUNKERLEY * 100:>+6.1f} percent")
print()
print("  00-COURSE/prior-art-review.md says no previous submission checked an")
print("  FEA result against its own hand calculation. This is that check, and")
print("  the comparison is worth more than either number alone.")
print()
if rigid < DUNKERLEY:
    print("  ROSS comes in BELOW Dunkerley. Expected, and worth saying why:")
    print("  Dunkerley assumes rigid supports, and the model carries the")
    print("  overhung sheave and the real rotor inertia distribution, both of")
    print("  which lower the first mode. Dunkerley was described in")
    print("  shaft_sizing.py as a lower bound; on rigid supports it is not.")
else:
    print("  ROSS comes in ABOVE Dunkerley, which supports the description of")
    print("  the hand estimate as a lower bound.")
print()
print("=" * 74)
print("WHAT THIS STUDY STILL DOES NOT COVER")
print("  - Bearing DAMPING is set to zero. It shifts damped frequencies")
print("    slightly and does not move the undamped criticals reported here.")
print("  - The hammers are lumped into the rotor disk's inertia. They are")
print("    pin-jointed, so a real rotor has hammer swing modes this model has")
print("    no elements for. They are far above the bending mode and do not")
print("    affect the 58.7 Hz question, but they are not zero.")
print("  - Housing and frame flexibility. The bearings are grounded to rigid")
print("    earth here. Study S4, the frame, is where that gets a number.")

# OPEN-QUESTIONS 51: this study emitted no checks. Recorded silently. The margin
# is the SOFT end of the sweep against 1.3 times the running frequency, so 1.0
# on the axis is the separation rule and the result holds whatever the uncited
# bearing stiffness turns out to be. It supersedes the Dunkerley estimate in
# shaft_sizing.py, which is recorded there as a fact so one mode plots once.
# Persist the sweep, added 2026-09-18. The checks record only the SOFT end,
# which is the number the verdict turns on, but figure slots 26 and 46 both need
# the whole envelope: 26 IS the sweep, and 46 draws the rotor's own bending band
# beside the frame modes. Written here rather than scraped back out of the table
# printed above, for the reason OPEN-QUESTIONS 50 settled for every other
# script: record, do not re-parse.
_out = ROOT / "05-CAD" / "exports" / "studies" / "M1_rotor_modal.json"
_out.parent.mkdir(parents=True, exist_ok=True)
_out.write_text(json.dumps({
    "study": "M1",
    "title": "Rotor assembly modal, bearing stiffness sweep",
    "f_op_Hz": float(F_OP),
    "n_rpm": float(N_RPM),
    "rule": float(RULE),
    "dunkerley_Hz": float(DUNKERLEY),
    "sweep": [{"k_N_per_m": float(k), "f1_Hz": float(f1),
               "f2_Hz": float(f2), "f3_Hz": float(f3)}
              for k, f1, f2, f3 in rows],
    "f1_min_Hz": float(min(f1s)),
    "f1_max_Hz": float(max(f1s)),
    "worst_ratio": float(min(f1s) / F_OP),
}, indent=1))
print(f"  wrote 05-CAD/exports/studies/{_out.name}")

fact("every stiffness in the sweep returned three elastic modes",
     all(not math.isnan(f) for r in rows for f in r[1:]))
margin("first bending mode clears 1.3x running speed at every bearing stiffness",
       min(f1s), RULE * F_OP, higher_is_better=True, unit="Hz",
       note=f"ROSS, k swept {STIFFNESSES[0]:.0e} to {STIFFNESSES[-1]:.0e} N/m")
gate("modal_M1", section="I", title="Rotor assembly modal, study M1")
