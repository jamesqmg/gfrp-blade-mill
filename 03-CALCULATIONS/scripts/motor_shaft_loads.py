"""Motor shaft loads, both extensions.  OPEN-QUESTIONS 46.

WHAT CHANGED THE QUESTION. OQ46 was raised when three drives hung off one motor
shaft. Since lineshaft.md (2026-09-10) the chain and flat belt run from the line
shaft, so the motor now carries two V-belt pulls, one per extension:

    drive end       main V-belt to the rotor      vbelt.overhung_pull_N
    non-drive end   feed V-belt to the line shaft lineshaft feed V-belt pull

THE SOURCE. A representative WEG W22 132M 4-pole catalogue, READ 2026-09-16
(params motor.catalogue_reference, bib wegW22). DECLARED OUTSIDE THE COURSE
MATERIAL: a manufacturer's permissible radial thrust table.

1. DRIVE END, against Table 14.1. The table is for 50 Hz, where a 4-pole motor
   runs near 1470 rev/min; this one runs at 1760. Lecture 10's life relation,
   L = (C/P)^3 million revolutions, gives the same HOURS at the higher speed for
   a load smaller by (1470/1760)^(1/3). The belt pull is checked at the tip of
   the extension (column L), the conservative end, because the sheave's belt line
   on the extension is a layout position rather than a published one.

2. NON-DRIVE END. The catalogue gives this extension's dimensions, 28j6 x 60,
   and no permissible load. So the 28 mm stub is checked as a shaft by Khurmi
   Art. 14.10 (combined bending and torsion, Table 14.2 shock factors) at its
   shoulder, and the bearing's acceptance of the load is written as a
   requirement on the motor order rather than claimed.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/motor_shaft_loads.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402


def val(block, key):
    v = block[key]
    return v["value"] if isinstance(v, dict) else v


CAT = P["power"]["motor"]["catalogue_reference"]
N_MOTOR = P["power"]["motor"]["speed_rpm"]
N_TABLE = 1470.0                          # 4-pole at 50 Hz, the catalogue's 7.5 kW 132M row
F_DE = val(P["vbelt"], "overhung_pull_N")                  # N, includes 1.5 overload
OVERLOAD = 1.5
LS = P["lineshaft"]
F_NDE = val(LS, "sheave_pull_N")                            # N, includes 1.5 overload
T_NDE = val(LS, "design_torque_Nm")
D_NDE, L_NDE = CAT["shaft_nde_mm"]["diameter"], CAT["shaft_nde_mm"]["length"]
TAB = CAT["permissible_radial_de_kN_4pole_50Hz"]

print("MOTOR SHAFT LOADS, OPEN-QUESTIONS 46")
print("=" * 78)
speed_factor = (N_TABLE / N_MOTOR) ** (1 / 3)
print(f"  catalogue: {CAT['value']}")
print(f"  speed correction (L = (C/P)^3, lecture 10): (1470 / {N_MOTOR:.0f})^(1/3) = {speed_factor:.4f}")
print()
print("  1. DRIVE END, main V-belt, WEG Tables 14.1 and 14.2, 4 pole, frame 132")
print(f"  {'basis':<22}{'table kN':>10}{'at 1760':>10}{'design N':>10}{'margin':>8}{'running':>10}")
checks = []
for life, cols in (("L10 20,000 h", TAB["L10_20000h"]), ("L10 40,000 h", TAB["L10_40000h"])):
    for where in ("at_L", "at_L_half"):
        allow = cols[where] * 1000 * speed_factor
        m_design, m_run = allow / F_DE, allow / (F_DE / OVERLOAD)
        print(f"  {life + ', ' + where.replace('at_L_half', 'L/2').replace('at_L', 'L'):<22}"
              f"{cols[where]:>10.1f}{allow:>10.0f}{F_DE:>10.1f}{m_design:>7.2f}x{m_run:>9.2f}x")
de_margin = TAB["L10_20000h"]["at_L"] * 1000 * speed_factor / F_DE
checks.append(("drive end: design pull inside the 20,000 h rating at the shaft tip", de_margin >= 1.0))
print("  Read: the design pull (1.5x overload) is inside the 20,000 h rating even at the")
print("  tip; running pull is inside the 40,000 h rating everywhere. The 40,000 h row at the")
print("  tip is the only one the OVERLOADED pull does not clear, which is a life statement,")
print("  not a strength one.")
print()

print("  2. NON-DRIVE END, feed V-belt on the 28j6 x 60 extension, Khurmi Art. 14.10")
arm = L_NDE / 2                                          # belt line at mid-extension
M = F_NDE * arm                                          # N.mm
T = T_NDE * 1000
KM, KT = 1.5, 1.0                                        # Khurmi Table 14.2, rotating, gradually applied
Te = math.sqrt((KM * M) ** 2 + (KT * T) ** 2)
tau = 16 * Te / (math.pi * D_NDE ** 3)
TAU_ALLOW = 42.0                                         # Khurmi Art. 14.5, commercial shaft with keyway
print(f"  feed V-belt pull {F_NDE:.1f} N (1.5x overload) at the mid-extension, arm {arm:.0f} mm")
print(f"  M = {M / 1000:.2f} N.m, T = {T_NDE:.2f} N.m, Km = {KM}, Kt = {KT}")
print(f"  Te = sqrt((Km M)^2 + (Kt T)^2) = {Te / 1000:.2f} N.m")
print(f"  tau = 16 Te / (pi d^3) = {tau:.1f} MPa against {TAU_ALLOW:.0f} MPa, {TAU_ALLOW / tau:.2f}x")
checks.append(("non-drive end: 28 mm extension in combined bending and torsion", TAU_ALLOW / tau >= 1.0))
print("  REQUIREMENT ON THE MOTOR ORDER, not a checked value: the maker confirms the 6207-ZZ")
print(f"  non-drive-end bearing accepts {F_NDE:.0f} N at the extension. The catalogue does not tabulate it.")
print()
print("  CLOSES OPEN-QUESTIONS 46. The sheave on this extension must be bored 28 mm, not 38.")
print()
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
_MARGINS = {
    "drive end: design pull inside the 20,000 h rating at the shaft tip":
        (F_DE, TAB["L10_20000h"]["at_L"] * 1000 * speed_factor, False, "N", "WEG Table 14.1"),
    "non-drive end: 28 mm extension in combined bending and torsion":
        (tau, TAU_ALLOW, False, "MPa"),
}
# Recorded silently, so the transcript above is unchanged. Only the labels in
# _MARGINS stand against an allowable; every other line is a fact.
for label, ok in checks:
    if label in _MARGINS:
        margin(label, *_MARGINS[label])
    else:
        fact(label, ok)
gate("motor_shaft_loads", section="J", title="Motor shaft extensions")
