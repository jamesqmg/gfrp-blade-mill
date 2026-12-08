"""Rolling bearing selection, rotor shaft stations A and B.  Feeds bearings.md.

Method from Lecture 10, Rolling Contact Bearings, which governs per README.md.

    L  = (C/W)^k x 10^6 revolutions        k = 3 ball, 10/3 roller
    L  = 60 N Lh
    W  = (X V W_R + Y W_A) Ks              dynamic equivalent radial load
    Table 5   service factor Ks
    Table 6   basic static and dynamic capacities, radial ball bearings
    L/L90 = [ln(1/R) / ln(1/0.90)]^(1/1.17)      reliability relation

The V-belt puts a PURE RADIAL load on this shaft, so W_A = 0, X = 1, and the
inner race rotates so V = 1. The equivalent load collapses to W = W_R Ks.

THE DOUBLE-COUNTING TRAP, which is the reason this file is not three lines:
`vbelt.overhung_pull_N` = 1,840.9 N already carries a 1.5 overload factor,
applied in v-belt.md to size the belt count for shock duty. Multiplying that
again by Ks = 2.5 would charge the same shock twice and inflate every load by
50 percent. The RUNNING loads are used instead, and Ks is applied to those.
Both treatments are printed so the choice is visible rather than buried.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/bearing_selection.py
"""
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
RS = P["rotor_shaft"]

N_RPM = P["rotor"]["speed_rpm"]["value"]
BORE = RS["diameter_mm"]["value"]

W_A_RUN = RS["bearing_A_radial_load_N"]["running_N"]
W_B_RUN = RS["bearing_B_radial_load_N"]["running_N"]
W_A_DES = RS["bearing_A_radial_load_N"]["value"]
W_B_DES = RS["bearing_B_radial_load_N"]["value"]

KS = 2.5          # Lec 10 Table 5, heavy shock load
K_BALL = 3        # Lec 10, exponent for ball bearings

# DESIGN CHOICE, declared. Lecture 10 lists "desired life of bearing, hours" as
# an INPUT and tables nothing, so this number comes from outside the lecture.
# 8 h/day x 250 days/yr x 7.5 yr = 15,000 h.
LH_TARGET = 15_000

# Lec 10 Table 6, single row deep groove ball, 45 mm bore (last two digits x 5).
CATALOGUE = {
    "6209": {"C0_kN": 18.3, "C_kN": 25.5, "series": "light (200)"},
    "6309": {"C0_kN": 30.0, "C_kN": 41.5, "series": "medium (300)"},
    "6409": {"C0_kN": 44.0, "C_kN": 60.0, "series": "heavy (400)"},
}

# RATINGS, 2026-12-02. The lecture table's C for these sizes is an older, lower
# figure; the selection and the life use the maker's current rating, NTN CAT.
# 2203/E (_min_load.py), the same source already used for the minimum load. The
# life on the lecture's C is printed beside it.

# Necessary minimum load, OUTSIDE the lecture and Khurmi, now CITED: NTN CAT.
# 2203/E section 8.4, 0.023 C0r on NTN's own C0r (_min_load.py). Replaced the
# uncited 0.01C on 2026-09-16, OPEN-QUESTIONS 15. It is more than twice as severe.
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
from _min_load import NTN, min_load_N, preloaded  # noqa: E402
from _checks import check, check_true, gate                      # noqa: E402
LECTURE_C = {k: v["C_kN"] for k, v in CATALOGUE.items()}
for _k, _b in CATALOGUE.items():
    _b["C_kN"], _b["C0_kN"] = NTN[_k][3], NTN[_k][4]


def rule(t: str) -> None:
    print(f"\n{t}\n" + "=" * len(t))


def life_Mrev(lh: float) -> float:
    return 60 * N_RPM * lh / 1e6


def C_required(w: float, lh: float) -> float:
    """Basic dynamic load rating needed for load w over life lh hours."""
    return w * life_Mrev(lh) ** (1 / K_BALL)


def life_hours(c_N: float, w: float) -> float:
    """Hours a bearing of rating c_N gives under load w."""
    return (c_N / w) ** K_BALL * 1e6 / (60 * N_RPM)


def rel_factor(R: float) -> float:
    """L_R / L_90 from the Lec 10 reliability relation."""
    return (np.log(1 / R) / np.log(1 / 0.90)) ** (1 / 1.17)


# ── 1. Loads, and the trap ──────────────────────────────────────────────────
rule("1. LOADS, AND THE DOUBLE-COUNTING TRAP")
print(f"  speed {N_RPM:,} rev/min, shaft {BORE} mm, pure radial so W = W_R x Ks")
print(f"  Ks = {KS} (Lec 10 Table 5, heavy shock load)\n")
print(f"  {'':22} {'bearing A':>12} {'bearing B':>12}")
print(f"  {'running load':22} {W_A_RUN:>10,.0f} N {W_B_RUN:>10,.0f} N")
print(f"  {'x Ks, USED BELOW':22} {W_A_RUN * KS:>10,.0f} N {W_B_RUN * KS:>10,.0f} N")
print(f"  {'design load (1.5 belt)':22} {W_A_DES:>10,.0f} N {W_B_DES:>10,.0f} N")
print(f"  {'x Ks, DOUBLE COUNTED':22} {W_A_DES * KS:>10,.0f} N {W_B_DES * KS:>10,.0f} N")
print(f"\n  The last row charges the same shock twice, once in the belt overload")
print(f"  and once in Ks, and inflates the load {W_A_DES / W_A_RUN:.0%}. Not used.")

# ── 2. Life target ──────────────────────────────────────────────────────────
rule("2. LIFE TARGET, A DECLARED DESIGN CHOICE")
print(f"  Lecture 10 lists desired life as an INPUT and tables no recommendation,")
print(f"  so this is a design choice from outside the lecture and is declared:")
print(f"    {LH_TARGET:,} h = 8 h/day x 250 days/yr x 7.5 years")
print(f"    L = 60 N Lh = {life_Mrev(LH_TARGET):,.0f} million revolutions")

# ── 3. Bearing A ────────────────────────────────────────────────────────────
rule("3. BEARING A")
w_a = W_A_RUN * KS
c_req_a = C_required(w_a, LH_TARGET)
print(f"  W = {W_A_RUN:,.0f} x {KS} = {w_a:,.0f} N")
print(f"  C required = W (L)^(1/3) = {c_req_a / 1000:,.1f} kN\n")
print(f"    {'bearing':<8} {'series':<14} {'C kN':>6} {'meets?':>8} {'life h':>10}")
pick_a = None
for name, b in CATALOGUE.items():
    ok = b["C_kN"] * 1000 >= c_req_a
    lh = life_hours(b["C_kN"] * 1000, w_a)
    if ok and pick_a is None:
        pick_a = name
    print(f"    {name:<8} {b['series']:<14} {b['C_kN']:>6.1f} "
          f"{'yes' if ok else 'no':>8} {lh:>10,.0f}")
print(f"\n  SELECT {pick_a}. Life {life_hours(CATALOGUE[pick_a]['C_kN'] * 1000, w_a):,.0f} h "
      f"against the {LH_TARGET:,} h target.")
print(f"  Note the 6409 is the HEAVY series: 120 mm OD on a 45 mm bore. The")
print(f"  housing and the frame have to carry that, so it is a layout input,")
print(f"  not just a part number.")

# ── 4. Bearing B, where the minimum load rules ──────────────────────────────
rule("4. BEARING B, WHERE MINIMUM LOAD RULES")
w_b = W_B_RUN * KS
c_req_b = C_required(w_b, LH_TARGET)
print(f"  W = {W_B_RUN:,.0f} x {KS} = {w_b:,.0f} N")
print(f"  C required = {c_req_b / 1000:,.1f} kN, which almost anything meets.")
print(f"  The binding check is the OTHER end: minimum load.\n")
print(f"    {'bearing':<8} {'C kN':>6} {'life h':>10} {'min load N':>11} "
      f"{'actual N':>9} {'verdict':>10}")
pick_b = None
for name, b in CATALOGUE.items():
    c_N = b["C_kN"] * 1000
    minload = min_load_N(name)
    lh = life_hours(c_N, w_b)
    ok_life = c_N >= c_req_b
    ok_min = W_B_RUN >= minload
    verdict = "OK" if (ok_life and ok_min) else ("SKIDS" if not ok_min else "short life")
    if ok_life and ok_min and pick_b is None:
        pick_b = name
    print(f"    {name:<8} {b['C_kN']:>6.1f} {lh:>10,.0f} {minload:>11,.0f} "
          f"{W_B_RUN:>9,.0f} {verdict:>10}")
# On the cited rule NO 45 mm bearing reaches its minimum load at bearing B's
# running load. The light series has the lowest minimum, so it is still the
# selection, and NTN 8.3.1's remedy, preload, is REQUIRED and declared in
# params.json bearings.preload_required.rotor_B.
PRELOAD_B = pick_b is None
if PRELOAD_B:
    pick_b = min(CATALOGUE, key=min_load_N)
    print(f"\n  NO bearing in the row clears 0.023 C0r at {W_B_RUN:,.0f} N. SELECT {pick_b}, the lowest")
    print(f"  minimum ({min_load_N(pick_b):,.0f} N, {W_B_RUN / min_load_N(pick_b):.2f}x), WITH A PRELOAD SPRING (NTN 8.3.1).")
print(f"\n  SELECT {pick_b}, the LIGHT series.")
print(f"  This is the finding shafting.md flagged, now with numbers on it: the")
print(f"  natural instinct is to fit {pick_a} at both stations, and that would put")
print(f"  bearing B under a {min_load_N(pick_a):,.0f} N minimum against only {W_B_RUN:,.0f} N available.")
print(f"  The bearing would skid rather than roll, and its L10 life would be")
print(f"  meaningless because skidding is not a fatigue mechanism.")

# ── 5. Reliability, which is TRACEABILITY G2 ────────────────────────────────
rule("5. RELIABILITY")
print(f"  L10 means 90 percent reliability. Lec 10 gives the relation for other")
print(f"  values. This machine has a burst hazard, so 90 percent is worth")
print(f"  questioning rather than accepting by default.\n")
print(f"    {'R':>6} {'L_R/L90':>9} {'A life h':>10} {'C needed kN':>12} {'available?':>11}")
for R in (0.90, 0.95, 0.99):
    f = rel_factor(R)
    lh_at_R = life_hours(CATALOGUE[pick_a]["C_kN"] * 1000, w_a) * f
    c_needed = C_required(w_a, LH_TARGET / f)
    avail = "yes" if c_needed <= 60_000 else "NO, off the table"
    print(f"    {R:>6.2f} {f:>9.3f} {lh_at_R:>10,.0f} {c_needed / 1000:>12,.1f} {avail:>11}")
print(f"\n  At 99 percent the required rating leaves the 45 mm bore range")
print(f"  entirely. Buying reliability here means a bigger shaft, a roller")
print(f"  bearing, or accepting a shorter life, and that is a design")
print(f"  conversation rather than a number to quote.")

# ── 6. Checks ───────────────────────────────────────────────────────────────
rule("6. CHECKS")
c_a = CATALOGUE[pick_a]["C_kN"] * 1000
lh_a = life_hours(c_a, w_a)
back = C_required(w_a, lh_a)
print(f"  On the lecture table's C = {LECTURE_C[pick_a]} kN the same bearing gives "
      f"{life_hours(LECTURE_C[pick_a] * 1000, w_a):,.0f} h.")
print(f"  Round trip: C -> life -> C must return the rating.")
print(f"    {c_a / 1000:.1f} kN -> {lh_a:,.0f} h -> {back / 1000:.1f} kN  "
      f"-> {'PASS' if abs(back - c_a) < 1.0 else 'FAIL'}")
print(f"  Reliability factor at R = 0.90 must be exactly 1.")
print(f"    {rel_factor(0.90):.6f}  -> "
      f"{'PASS' if abs(rel_factor(0.90) - 1) < 1e-9 else 'FAIL'}")
print(f"  Static check: peak load must not brinell the races, W < C0.")
for name, w in ((pick_a, W_A_DES * KS), (pick_b, W_B_DES * KS)):
    c0 = CATALOGUE[name]["C0_kN"] * 1000
    print(f"    {name}: worst-case {w:,.0f} N against C0 {c0:,.0f} N  -> "
          f"{'PASS' if w < c0 else 'FAIL'}")

# ── 6b. CHECKS, in the house format with a GUARD ────────────────────────────
# Section 6 above printed PASS and FAIL inline and then exited zero regardless,
# so a FAIL would have been printed and ignored. Added 2026-09-09,
# OPEN-QUESTIONS 51.
rule("6b. CHECKS")
c_b = CATALOGUE[pick_b]["C_kN"] * 1000
# Round trips, an exact factor, the bore identity and the service factor are
# FACTS. Station B's minimum load is a fact too: it runs SHORT at 0.89x and
# passes only because a preload is declared, so a margin would plot a failure
# the design has already answered.
check_true("round trip C -> life -> C returns the rating", abs(back - c_a) < 1.0)
check_true("reliability factor at R = 0.90 is exactly 1",
           abs(rel_factor(0.90) - 1) < 1e-9)
check("station A clears its static rating C0", W_A_DES * KS,
      CATALOGUE[pick_a]["C0_kN"] * 1000, higher_is_better=False, unit="N", note=pick_a)
check("station B clears its static rating C0", W_B_DES * KS,
      CATALOGUE[pick_b]["C0_kN"] * 1000, higher_is_better=False, unit="N", note=pick_b)
check("station A reaches the life target", life_hours(c_a, w_a), LH_TARGET,
      higher_is_better=True, unit="h", note=pick_a)
check_true("station B clears 0.023 C0r (NTN 8.4) or its preload is declared",
           W_B_RUN >= min_load_N(pick_b) or preloaded("rotor_B"),
           f"{W_B_RUN / min_load_N(pick_b):.2f}x, preload declared: {preloaded('rotor_B')}")
checks = [
    # Every entry in CATALOGUE is an "09" size, which in the 6xxx designation
    # means a 45 mm bore: the last two digits times 5. Both picks therefore
    # share the shaft diameter and NO STEP is needed at B, which section 7
    # publishes. Checked on the designation rather than on a bore column the
    # catalogue does not carry.
    ("both bearings are 09 sizes, so they share the 45 mm bore and the "
     "shaft needs no step at B",
     pick_a.endswith("09") and pick_b.endswith("09") and BORE == 45),
    ("service factor is applied, not left at unity", KS > 1.0),
]
for label, ok in checks:
    check_true(label, ok)

# ── 6c. Preloads, specified 2026-12-02 ───────────────────────────
rule("6c. PRELOAD METHOD AND L10 WITH IT")
print("  A wave spring washer against the FLOATING bearing's outer ring (NTN 8.3.1).")
print("  Force F = k d (SKF, Rolling bearings in electric motors and generators, PUB 54/P7")
print("  13459, 2013, pp. 49-50; F kN, d mm; k 0.005 to 0.01 quiet running, 0.02 against false")
print("  brinelling). k = 0.01 is taken. An axial spring load keeps the balls loaded; it is")
print("  compared with the radial minimum load, not claimed equal to it.")
K_PRE, E_AX, X_AX, Y_AX = 0.01, 0.21, 0.56, 2.0      # X, Y: deep groove ball, Fa/C0r about 0.02
F_PRE = K_PRE * BORE * 1000
print(f"  F = {K_PRE} x {BORE} = {F_PRE:.0f} N; minimum load 0.023 C0r (6209) = {min_load_N('6209'):.0f} N\n")
print(f"    {'bearing':<18}{'Fr N':>7}{'Fa N':>6}{'P N':>7}{'rev/min':>8}{'L10 h':>12}")
life_pre = {}
for name, fr, rpm in (("rotor B", W_B_RUN, N_RPM), ("auger shaft B", 437.0, 90), ("auger tail", 49.0, 90)):
    w = fr * KS
    p_eq = X_AX * w + Y_AX * F_PRE if F_PRE / w > E_AX else w
    p_eq = max(p_eq, w)
    life_pre[name] = (NTN["6209"][3] * 1000 / p_eq) ** K_BALL * 1e6 / (60 * rpm)
    print(f"    {name:<18}{fr:>7.0f}{F_PRE:>6.0f}{p_eq:>7.0f}{rpm:>8}{life_pre[name]:>12,.0f}")
check("preloaded bearings reach the life target", min(life_pre.values()), LH_TARGET,
      higher_is_better=True, unit="h", note="6209, NTN rating")

# ── 7. Publishes ────────────────────────────────────────────────────────────
rule("7. PUBLISHES TO params.json")
print(f"  bearings.station_A            {pick_a}, C = {CATALOGUE[pick_a]['C_kN']} kN")
print(f"  bearings.station_B            {pick_b}, C = {CATALOGUE[pick_b]['C_kN']} kN")
print(f"  bearings.life_target_h        {LH_TARGET:,}")
print(f"  bearings.service_factor_Ks    {KS}")
print(f"  rotor_shaft.step_at_B_mm      NOT SET. {pick_b} has a {BORE} mm bore, the")
print(f"                                same as {pick_a}, so NO STEP IS NEEDED.")

gate("bearing_selection", section="L", title="Rotor shaft rolling bearings")
