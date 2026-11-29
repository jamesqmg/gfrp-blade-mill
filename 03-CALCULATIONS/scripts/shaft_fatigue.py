"""Rotor shaft, SECOND ANALYTICAL ROUTE: Soderberg fatigue with keyway.

shaft_sizing.py sized the shaft by the ASME code and then said, honestly, that
its two expressions are not independent: Khurmi's keyed allowables are exactly
2:1, so equivalent-twisting and equivalent-bending are one route written twice.
This file is the genuine second route, and it differs in every way that matters:

    ASME code route            this route
    ----------------------     -------------------------------------------
    blanket allowable, the     real material properties, per grade
    same for any steel
    keyway handled by a        keyway handled explicitly, Kfb and Kfs
    lump allowance
    impact handled by Km, Kt   impact NOT handled; see section 5
    no fatigue mechanism       Soderberg, endurance limit vs yield

Method, all from Khurmi:

    Art. 6.21   Soderberg line, 1/FS = sigma_m/sigma_y + sigma_v Kf / sigma_e
    Art. 6.22   Combined variable normal and shear stress:
                    sigma_ne = sigma_m + sigma_v sigma_y Kfb /(sigma_eb Ksur Ksz)
                    tau_es   = tau_m   + tau_v   tau_y   Kfs /(tau_e   Ksur Ksz)
                    tau_es(max) = 0.5 sqrt(sigma_ne^2 + 4 tau_es^2) = tau_y / FS
    Ex. 6.14    Kfb = 1.6 and Kfs = 1.3 for a keyway at a pulley, Ksur = 0.88,
                Ksz = 0.85. That example is a pulley keyed to a shaft between
                two bearings, which is this problem with the sheave inboard.
    Art. 6.x    sigma_e = sigma_u / 2, tau_e = 0.55 sigma_e, tau_y = 0.5 sigma_y
    Table 14.1  Mechanical properties of steels used for shafts.

LOADING. The rotor shaft is the textbook rotating-shaft case:
  - Bending is COMPLETELY REVERSED. The belt pull is fixed in space and the
    shaft turns under it, so every fibre goes tension to compression once per
    revolution. sigma_m = 0, sigma_v = M/Z.
  - Torque is STEADY. tau_m = T/Zp, tau_v = 0.

A TRAP NOT TAKEN. Khurmi Art. 14.7 offers a second allowable for shafts bought
to a definite physical specification, tau = 0.3 sigma_el or 0.18 sigma_u. For
40 C 8 that is 96 MPa against the 42 MPa blanket value, which would shrink the
shaft from 45 mm to about 33 mm. It is NOT used, because Art. 14.7 attaches no
keyway allowance to it: the 42 MPa figure is explicitly "with allowance for
keyways" and the definite-specification figure is not. Taking 96 MPa would more
than double the allowable while silently dropping the keyway. The keyway is
handled properly below instead, with a stress concentration factor.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/shaft_fatigue.py
"""
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402

M = P["rotor_shaft"]["bending_moment_at_A_Nm"]["value"] * 1000.0   # N.mm, reversed
T = P["rotor"]["torque_Nm"]["value"] * 1000.0                      # N.mm, steady
D_SEL = P["rotor_shaft"]["diameter_mm"]["value"]

# Khurmi Ex. 6.14. Keyway at the sheave, machined surface, 45 mm section.
KFB, KFS = 1.6, 1.3
KSUR, KSZ = 0.88, 0.85

# Khurmi Table 14.1. Ultimate strengths are ranges; the LOW end is taken, which
# is the conservative reading and the one a mill certificate must at least meet.
STEELS = {
    "40 C 8":  {"su": 560, "sy": 320, "note": "cheapest and most common"},
    "45 C 8":  {"su": 610, "sy": 350, "note": "Khurmi's own worked-example grade"},
    "50 C 4":  {"su": 640, "sy": 370, "note": ""},
    "50 C 12": {"su": 700, "sy": 390, "note": "700 MPa is a minimum, not a range"},
}

TARGET_FS = 2.0


def rule(t: str) -> None:
    print(f"\n{t}\n" + "=" * len(t))


def fos(d: float, su: float, sy: float, km: float = 1.0) -> float:
    """Soderberg + maximum shear stress theory. km scales the REVERSED bending
    moment, so km=1 is the belt pull alone and km>1 carries an impact allowance."""
    z = np.pi * d ** 3 / 32
    zp = np.pi * d ** 3 / 16
    sigma_v = km * M / z          # reversed bending
    tau_m = T / zp                # steady torsion
    sigma_e = su / 2              # endurance limit, reversed bending, Kb = 1
    tau_y = 0.5 * sy
    sigma_ne = 0.0 + sigma_v * sy * KFB / (sigma_e * KSUR * KSZ)
    tau_es = tau_m                # tau_v = 0, so the second term vanishes
    tau_max = 0.5 * np.sqrt(sigma_ne ** 2 + 4 * tau_es ** 2)
    return float(tau_y / tau_max)


def d_for_fs(su: float, sy: float, target: float, km: float = 1.0) -> float:
    """Diameter giving the target factor of safety. FoS scales as d^3 to a very
    good approximation here because the torsion term is negligible, but solve
    numerically rather than assume it."""
    lo, hi = 5.0, 300.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if fos(mid, su, sy, km) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ── 1. The loading ──────────────────────────────────────────────────────────
rule("1. LOADING, AND WHY IT IS THE TEXTBOOK ROTATING-SHAFT CASE")
z45 = np.pi * D_SEL ** 3 / 32
zp45 = np.pi * D_SEL ** 3 / 16
print(f"  reversed bending  M = {M / 1000:8,.1f} N.m   sigma_v = "
      f"{M / z45:6.2f} MPa at d = {D_SEL} mm")
print(f"  steady torque     T = {T / 1000:8,.1f} N.m   tau_m   = "
      f"{T / zp45:6.2f} MPa")
print(f"  sigma_m = 0 (the belt pull is fixed in space, the shaft rotates under it)")
print(f"  tau_v   = 0 (torque does not reverse)")
print(f"  keyway  Kfb = {KFB}, Kfs = {KFS}   surface {KSUR}, size {KSZ}  "
      f"(Khurmi Ex. 6.14)")

# ── 2. Candidate steels at the selected diameter ────────────────────────────
rule("2. CANDIDATE STEELS AT THE SELECTED 45 mm")
print("  Khurmi Table 14.1. Ultimate strength taken at the LOW end of its range.\n")
print(f"    {'grade':<9} {'su':>5} {'sy':>5} {'se':>5} {'tau_y':>6}   "
      f"{'FoS belt only':>13} {'FoS x2 impact':>13} {'FoS x3 impact':>13}")
for name, s in STEELS.items():
    su, sy = s["su"], s["sy"]
    print(f"    {name:<9} {su:>5} {sy:>5} {su / 2:>5.0f} {0.5 * sy:>6.0f}   "
          f"{fos(D_SEL, su, sy, 1.0):>13.2f} {fos(D_SEL, su, sy, 2.0):>13.2f} "
          f"{fos(D_SEL, su, sy, 3.0):>13.2f}")

# ── 3. Diameter each grade needs ────────────────────────────────────────────
rule(f"3. DIAMETER EACH GRADE NEEDS FOR FoS = {TARGET_FS}")
print(f"    {'grade':<9} {'belt only':>12} {'x2 impact':>12} {'x3 impact':>12}")
for name, s in STEELS.items():
    su, sy = s["su"], s["sy"]
    print(f"    {name:<9} "
          f"{d_for_fs(su, sy, TARGET_FS, 1.0):>10.1f} mm "
          f"{d_for_fs(su, sy, TARGET_FS, 2.0):>10.1f} mm "
          f"{d_for_fs(su, sy, TARGET_FS, 3.0):>10.1f} mm")

# ── 4. The two routes compared, which is the point of the exercise ──────────
rule("4. ROUTE A AGAINST ROUTE B")
print("""  Route A, ASME code with shock factors, gave 43.2 mm at the worst corner
  of the heavy-shock band and a factor of safety of 1.13 at 45 mm.
  Route B, above, gives a much larger factor of safety on the same shaft.

  They do NOT agree, and the disagreement is the useful part. Two reasons,
  and only the second is a real difference of opinion about the design:

  1. MATERIAL. Route A uses 42 MPa, a blanket allowable for unspecified
     commercial steel. Route B uses the actual grade. For 40 C 8 the yield
     in shear is 160 MPa, nearly four times the blanket figure. Naming the
     steel is worth more than any geometry change considered so far.

  2. IMPACT. Route A carries impact in Km and Kt. Route B does not carry it
     at all unless it is put there by hand, which is what the x2 and x3
     columns above do. The belt-pull-only column is NOT the design case for
     a hammer mill and must not be quoted as one.""")

# ── 5. Verification by limiting case ────────────────────────────────────────
rule("5. VERIFICATION BY LIMITING CASE")
ratio_mat = fos(D_SEL, 1120, 640, 1.0) / fos(D_SEL, 560, 320, 1.0)
print(f"  Double BOTH strengths and FoS must double exactly. sigma_ne carries")
print(f"  sigma_y/sigma_e, which is unchanged when the pair scales together, so")
print(f"  tau_max is unchanged and FoS follows tau_y linearly.")
print(f"    ratio = {ratio_mat:.3f}  -> "
      f"{'PASS' if abs(ratio_mat - 2.0) < 0.01 else 'FAIL'}")
print("  (An earlier version of this check asserted FoS should grow WITHOUT")
print("   LIMIT for an infinitely strong material and called 95 a failure. That")
print("   was the test being wrong, not the formula: FoS grows linearly with")
print("   strength here, not hyperbolically, because sigma_e is tied to sigma_u.)")
half = fos(D_SEL, 560, 320, 2.0) / fos(D_SEL, 560, 320, 4.0)
print(f"  Double the impact allowance and FoS must halve, since the torsion")
print(f"  term is negligible and sigma_ne is linear in the moment.")
print(f"    ratio = {half:.3f}  -> {'PASS' if abs(half - 2.0) < 0.02 else 'FAIL'}")

# ── 6. Recommendation ───────────────────────────────────────────────────────
rule("6. RECOMMENDATION")
# Which grades actually meet the bar at the selected diameter and worst corner.
passing = [(n, fos(D_SEL, s["su"], s["sy"], 3.0)) for n, s in STEELS.items()
           if fos(D_SEL, s["su"], s["sy"], 3.0) >= TARGET_FS]
rec = passing[0][0] if passing else None
print(f"""  {rec}, at the already-selected {D_SEL} mm.

  State the bar first: FoS >= {TARGET_FS} at the WORST corner of Khurmi's
  heavy-shock band, meaning a 3x impact allowance on the reversed bending.
  Against that bar, at {D_SEL} mm:

    40 C 8   {fos(D_SEL, 560, 320, 3.0):.2f}   short
    45 C 8   {fos(D_SEL, 610, 350, 3.0):.2f}   short by 4 percent
    50 C 4   {fos(D_SEL, 640, 370, 3.0):.2f}   FIRST GRADE THAT MEETS IT
    50 C 12  {fos(D_SEL, 700, 390, 3.0):.2f}   meets it with room

  So {rec} is the recommendation, and it is chosen on arithmetic rather than
  on preference. 45 C 8 would be the softer pick, since it is the grade
  Khurmi's own shaft examples use, but it lands at {fos(D_SEL, 610, 350, 3.0):.2f} and does not
  reach the bar. Two honest alternatives if 50 C 4 is hard to source: keep
  45 C 8 and go to a 50 mm shaft, or keep 45 C 8 at 45 mm and argue the
  impact allowance down from 3x to 2x, where it gives {fos(D_SEL, 610, 350, 2.0):.2f}. The second is a
  judgement about the duty, not a calculation, and it should be argued in
  the open rather than absorbed into a rounding.

  A 3x allowance on top of a Soderberg check that already carries Kfb = 1.6
  is arguably double-conservative. It is kept because this is a hammer mill
  and the whole point of the machine is repeated impact.

  NOT SETTLED HERE. 04-MATERIALS owns the final choice (TRACEABILITY G1,
  Velasco) and should weigh machinability, heat treatment and above all
  local availability. Khurmi Table 14.1 is INDIAN STANDARD notation, and a
  Philippine supplier stocks AISI or JIS. The BOM needs a real equivalent
  and a real price (TRACEABILITY D5, D6), and that equivalence must be
  cited, not asserted from memory.""")

print(f"\n  PUBLISHES: rotor_shaft.material, rotor_shaft.fatigue_FoS")

# ── OPEN-QUESTIONS 34, 2026-09-16: the brake drum in the overhang ───────────
# brake.md put a 1.75 kg, 160 mm drum between the sheave and bearing A, and the
# governing moment above is F_b x a alone. The drum's station is not fixed (it is
# not modelled), so it is placed at the sheave centre, the longest arm outboard
# of A, which is the conservative bound. Two cases, because the belt pull and the
# brake band do not act together: the brake works with the motor de-energised.
#   RUNNING  belt pull horizontal; sheave and drum weights vertical, in quadrature
#   BRAKING  band tensions T1 + T2 taken as one force on the arm (their true
#            resultant is smaller at a 270 degree wrap), weights added in line
G = 9.81
A_M = P["rotor_shaft"]["overhang_mm"]["value"] / 1000
M_SHEAVE_KG, M_DRUM_KG = 4.09, P["brake"]["drum_mass_kg"]["value"]
W_V = (M_SHEAVE_KG + M_DRUM_KG) * G
M_RUN = float(np.hypot(M / 1000, W_V * A_M))
BAND = P["brake"]["tension_tight_N"]["value"] + P["brake"]["tension_slack_N"]["value"]
M_BRAKE = (BAND + W_V) * A_M
M_GOV = max(M_RUN, M_BRAKE)
rule("OPEN-QUESTIONS 34, THE BRAKE DRUM IN THE OVERHANG")
print(f"  F_b x a, as sized                  {M / 1000:8.2f} N.m")
print(f"  running, + sheave and drum weight  {M_RUN:8.2f} N.m   ({(M_RUN * 1000 / M - 1) * 100:+.2f} percent)")
print(f"  braking, band T1 + T2 = {BAND:.0f} N     {M_BRAKE:8.2f} N.m")
_M_SAVED = M
M = M_GOV * 1000
_fs_drum = fos(D_SEL, 640, 370, 3.0)
M = _M_SAVED
print(f"  50 C 4 at {D_SEL} mm, 3x impact, on the governing {M_GOV:.2f} N.m: FoS {_fs_drum:.2f}")
print(f"  CLOSES OPEN-QUESTIONS 34: the drum moves the governing moment by under 0.1 percent")

# ── KEYWAY SECTIONS, 2026-09-26: Kf from study K1, at the moment each keyway sees ──
# Study K1 measured this keyway, 16 x 5 deep in 45 mm with a 0.9 mm (r/d 0.02)
# floor fillet, at its end: Kt 2.75 bending, Kts 2.76 torsion. Khurmi Art. 6.17,
# Kf = 1 + q (Kt - 1), with q = 0.6 read off Fig. 6.14 for normalised steel at a
# 0.9 mm notch radius. That makes Kf about 2.05, not Ex. 6.14's 1.6, so the
# lumped check above, Kfb 1.6 at bearing A's 221 N.m, is not the right pairing
# either way: bearing A has no keyway, and the keyways do not see 221 N.m.
# Each keyway END is checked at its own moment. The brake drum is BOLTED to the
# sheave's inboard face (DECISIONS 2026-09-26), so it adds no keyway of its own.
KT_K1, KTS_K1, Q_K1 = 2.75, 2.76, 0.6
KFB_K1, KFS_K1 = 1 + Q_K1 * (KT_K1 - 1), 1 + Q_K1 * (KTS_K1 - 1)
ST = P["rotor_shaft"]["stations_mm"]["value"]
Z_A, Z_B, Z_SH, Z_ROT = ST["bearing_A"], ST["bearing_B"], ST["sheave_centre"], ST["rotor_centre"]
SPAN = Z_B - Z_A
F_B = P["vbelt"]["overhung_pull_N"]["value"]
HUB_SH = P["vbelt"]["sheave_width_mm"]["value"]
KEY_ROT = P["keys"]["rotor_key_length_mm"]["value"]
# rotor weight, recovered from bearing B's published reaction: B carries the belt
# pull's F_B a / L horizontally and half the rotor weight vertically
R_B = P["rotor_shaft"]["bearing_B_radial_load_N"]["value"]
W_ROT = 2 * float(np.sqrt(R_B ** 2 - (F_B * (Z_A - Z_SH) / SPAN) ** 2))


def moment_at(z: float, f_over: float, w_over: float, braking: bool) -> float:
    """Resultant bending moment, N.mm, at station z. f_over is the overhung
    force at the sheave centre in its own plane (belt pull running, band
    braking), w_over the sheave and drum weight there; the rotor weight acts
    at mid-span. Running: belt pull horizontal, weights vertical, in
    quadrature. Braking: everything added in line, as the drum block above."""
    a = Z_A - Z_SH
    def overhung(F):
        return F * (z - Z_SH) if z <= Z_A else F * a * (Z_B - z) / SPAN
    rot = W_ROT / 2 * ((z - Z_A) if z <= Z_ROT else (Z_B - z)) if z > Z_A else 0.0
    if braking:
        return abs(overhung(f_over + w_over)) + abs(rot)
    return float(np.hypot(overhung(f_over), abs(overhung(w_over)) + abs(rot)))


def fos_at(m_nmm: float, kfb: float, km: float = 3.0) -> float:
    """fos() at a given moment and bending factor, 50 C 4, 45 mm."""
    global M, KFB
    saved = (M, KFB)
    M, KFB = m_nmm, kfb
    try:
        return fos(D_SEL, 640, 370, km)
    finally:
        M, KFB = saved


SECTIONS = [("sheave keyway, inboard end", Z_SH + HUB_SH / 2, KFB_K1),
            ("rotor keyway, end nearer A", Z_ROT - KEY_ROT / 2, KFB_K1),
            ("bearing A, plain shaft", Z_A, 1.0)]
rule("KEYWAY SECTIONS WITH K1's FACTORS, AT THE MOMENT EACH ONE SEES")
print(f"  K1: Kt {KT_K1}, Kts {KTS_K1};  q = {Q_K1} (Khurmi Fig. 6.14, normalised, r 0.9 mm)")
print(f"  Kfb = 1 + {Q_K1}({KT_K1} - 1) = {KFB_K1:.2f};  Kfs = {KFS_K1:.2f} "
      f"(torsion is {T / zp45:.2f} MPa and does not move the answer)")
print(f"  rotor weight from R_B: {W_ROT:.1f} N;  sheave and drum weight {W_V:.1f} N")
print(f"  {'section':<30}{'z mm':>7}{'M run':>9}{'M brake':>9}{'Kfb':>6}{'FoS 3x':>8}")
_sec_fos = []
for name, z, kfb in SECTIONS:
    m_run = moment_at(z, F_B, W_V, braking=False)
    m_brk = moment_at(z, BAND, W_V, braking=True)
    f_ = fos_at(max(m_run, m_brk), kfb)
    _sec_fos.append((name, f_))
    print(f"  {name:<30}{z:>7.1f}{m_run / 1000:>9.1f}{m_brk / 1000:>9.1f}{kfb:>6.2f}{f_:>8.2f}")
_worst_name, _worst_fs = min(_sec_fos, key=lambda t: t[1])
print(f"  governing: {_worst_name}, FoS {_worst_fs:.2f} at 3x impact")
print(f"  (Kfb {KFB_K1:.2f} applied at bearing A's moment would give {fos_at(M_GOV * 1000, KFB_K1):.2f};"
      f" no keyway is there)")

# ── GATE, added 2026-09-15 so run_all.py can fail on this file ─────────────
_fs = fos(D_SEL, 640, 370, 3.0)
_ok_fs = _fs >= TARGET_FS
_ok_lim = abs(ratio_mat - 2.0) < 0.01
print()
print(f"  {'PASS' if _ok_fs else 'FAIL'}  50 C 4 at {D_SEL} mm with 3x impact reaches FoS {TARGET_FS}   {_fs:.2f}")
print(f"  {'PASS' if _ok_lim else 'FAIL'}  limiting case, doubled strengths double FoS")
_ok_drum = _fs_drum >= TARGET_FS
print(f"  {'PASS' if _ok_drum else 'FAIL'}  with the brake drum, running and braking, FoS {TARGET_FS}   {_fs_drum:.2f}")
# Recorded silently beside the printed lines, so the transcript is unchanged.
# The as-sized case is a FACT: the drum case is the same shaft and grade on a
# governing moment at least as large, so it subsumes it, and two bars would
# double-count one section. The limiting case is a verification, not a margin.
fact("50 C 4 at the selected diameter with 3x impact reaches the target FoS", _ok_fs,
     note=f"FoS {_fs:.2f}, subsumed by the brake drum case")
fact("limiting case, doubled strengths double FoS", _ok_lim)
margin("with the brake drum, running and braking, FoS reaches target", _fs_drum, TARGET_FS,
       higher_is_better=True, note="50 C 4, 3x impact, Soderberg")
print(f"  {'PASS' if _worst_fs >= TARGET_FS else 'FAIL'}  every keyway section with K1's Kf, 3x impact, "
      f"FoS {TARGET_FS}   {_worst_fs:.2f}")
margin("keyway sections with K1's Kf, running and braking, FoS reaches target", _worst_fs, TARGET_FS,
       higher_is_better=True, note=f"50 C 4, 3x impact, Soderberg, governing: {_worst_name}")
gate("shaft_fatigue", section="I", title="Rotor shaft fatigue")
