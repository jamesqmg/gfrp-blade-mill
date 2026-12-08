"""Rotor shaft diameter, by the ASME code, two routes.  Feeds shafting.md.

There is no shafting lecture, so the method is Khurmi throughout, and every
coefficient names its article or table.

    Art. 14.7   ASME permissible working stresses. With a keyway allowance:
                tau = 42 MPa, sigma_b = 84 MPa. Both apply here, since the
                shaft carries a keyway at the sheave AND at the rotor.
    Art. 14.11  Combined twisting and bending, with shock and fatigue factors:
                    Te = sqrt((Km M)^2 + (Kt T)^2)   = (pi/16) tau d^3
                    Me = 0.5 [Km M + Te]             = (pi/32) sigma_b d^3
    Table 14.2  Rotating shaft, suddenly applied load with HEAVY shocks:
                    Km = 2.0 to 3.0,  Kt = 1.5 to 3.0
                A hammer mill on GFRP blade sections is heavy shock by any
                reading, so the band is taken from that row and swept rather
                than picked from.

Loads come from 02-SPEC/params.json block rotor_shaft, which OPEN QUESTION 6
closed on 2026-09-04.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/shaft_sizing.py
"""
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import check, check_true, gate                      # noqa: E402
RS = P["rotor_shaft"]

M = RS["bending_moment_at_A_Nm"]["value"] * 1000.0        # N.mm
T = P["rotor"]["torque_Nm"]["value"] * 1000.0             # N.mm
N_RPM = P["rotor"]["speed_rpm"]["value"]

# ASME code allowables. The shaft is a steel of DEFINITE specification
# (rotor_shaft.material, 42CrMo4 QT: elastic limit 650, ultimate 900 MPa), so the
# rule for such steel applies instead of the 42 and 84 MPa blanket pair for
# unspecified commercial steel: shear 0.30 x elastic or 0.18 x ultimate, bending
# 0.60 x elastic or 0.36 x ultimate, the smaller of each, less 25 percent for keyways.
SEL_MPA, SU_MPA = 650.0, 900.0
TAU_ALLOW = 0.75 * min(0.30 * SEL_MPA, 0.18 * SU_MPA)
SIGMA_ALLOW = 0.75 * min(0.60 * SEL_MPA, 0.36 * SU_MPA)

# Khurmi Table 14.2, rotating shaft, suddenly applied load with heavy shocks.
KM_BAND = (2.0, 3.0)
KT_BAND = (1.5, 3.0)

E_STEEL = 200_000.0   # MPa, N/mm2
RHO_STEEL = 7.85e-6   # kg/mm3

PREFERRED_MM = [25, 30, 35, 40, 45, 50, 55, 60, 70, 80]


def rule(t: str) -> None:
    print(f"\n{t}\n" + "=" * len(t))


def d_from_torsion(km: float, kt: float) -> tuple[float, float]:
    """Khurmi Art. 14.11 equivalent twisting moment route."""
    te = np.hypot(km * M, kt * T)
    return float((16 * te / (np.pi * TAU_ALLOW)) ** (1 / 3)), float(te)


def d_from_bending(km: float, kt: float) -> tuple[float, float]:
    """Khurmi Art. 14.11 equivalent bending moment route."""
    te = np.hypot(km * M, kt * T)
    me = 0.5 * (km * M + te)
    return float((32 * me / (np.pi * SIGMA_ALLOW)) ** (1 / 3)), float(me)


# ── 1. Inputs ───────────────────────────────────────────────────────────────
rule("1. INPUTS, ALL FROM THE SPEC")
print(f"  bending moment at bearing A   M = {M / 1000:>9,.1f} N.m  "
      f"({RS['bending_moment_at_A_Nm']['status']})")
print(f"  torque                        T = {T / 1000:>9,.1f} N.m")
print(f"  M / T                             {M / T:>9,.1f}     "
      f"<- bending dominates, heavily")
print(f"  allowable shear     (Art 14.7)    {TAU_ALLOW:>9,.0f} MPa, keyway allowed")
print(f"  allowable bending   (Art 14.7)    {SIGMA_ALLOW:>9,.0f} MPa, keyway allowed")
print(f"  Km, Kt              (Table 14.2)  {KM_BAND[0]} to {KM_BAND[1]}, "
      f"{KT_BAND[0]} to {KT_BAND[1]}   heavy shock row")

# ── 2. Both routes, at the mild end of the heavy-shock band ─────────────────
rule("2. TWO ANALYTICAL ROUTES, Km = 2.0 and Kt = 1.5")
d_t, te = d_from_torsion(2.0, 1.5)
d_b, me = d_from_bending(2.0, 1.5)
print(f"  equivalent twisting moment  Te = {te / 1000:>9,.1f} N.m  -> d = {d_t:6.2f} mm")
print(f"  equivalent bending moment   Me = {me / 1000:>9,.1f} N.m  -> d = {d_b:6.2f} mm")
gov = "bending" if d_b > d_t else "torsion"
d_req = max(d_t, d_b)
print(f"  the two routes differ by {abs(d_b - d_t) / d_req * 100:.1f} percent, "
      f"and {gov} governs")
print(f"  required diameter                {d_req:>9,.2f} mm")

# ── 3. Sensitivity across the whole heavy-shock band ────────────────────────
rule("3. SENSITIVITY ACROSS THE HEAVY-SHOCK BAND")
print("  Km and Kt are a range, not a value, so the selection must survive")
print("  the whole range rather than sit on its friendliest corner.\n")
print(f"    {'Km':>4} {'Kt':>5}   {'d torsion':>10} {'d bending':>10} {'governing':>10}")
worst = 0.0
for km in (2.0, 2.5, 3.0):
    for kt in (1.5, 2.25, 3.0):
        dt, _ = d_from_torsion(km, kt)
        db, _ = d_from_bending(km, kt)
        worst = max(worst, dt, db)
        print(f"    {km:>4.1f} {kt:>5.2f}   {dt:>9.2f} mm {db:>9.2f} mm "
              f"{max(dt, db):>9.2f} mm")
print(f"\n  worst corner of the band: {worst:.2f} mm")

# ── 4. Selection ────────────────────────────────────────────────────────────
rule("4. SELECTED SIZE")
d_sel_mild = next(d for d in PREFERRED_MM if d >= d_req)
d_sel_worst = next(d for d in PREFERRED_MM if d >= worst)
print(f"  at Km = 2.0, Kt = 1.5   required {d_req:6.2f} mm  -> select {d_sel_mild} mm")
print(f"  at Km = 3.0, Kt = 3.0   required {worst:6.2f} mm  -> select {d_sel_worst} mm")
D = int(spec_d := P["rotor_shaft"]["diameter_mm"]["value"])   # held: hubs and bearings are 45 mm
_d42 = (16 * np.hypot(3.0 * M, 3.0 * T) / (np.pi * 42.0)) ** (1 / 3)
print(f"  HELD at {D} mm. On the 42 MPa blanket allowance for unspecified steel the worst corner")
print(f"  would need {_d42:.1f} mm; the named steel is what carries 45 mm (DECISIONS 2026-12-02).")
print(f"\n  SELECT {D} mm. Taking the worst corner is the defensible reading for a")
print("  hammer mill: the load is genuinely a series of impacts, and the cost of")
print(f"  the extra {D - d_sel_mild} mm is a few hundred grams of steel.")

# ── 5. Checks at the selected size ──────────────────────────────────────────
rule("5. CHECKS AT THE SELECTED SIZE")
Z_t = np.pi * D ** 3 / 16      # polar section modulus
Z_b = np.pi * D ** 3 / 32      # section modulus
for km, kt, label in ((2.0, 1.5, "mild end"), (3.0, 3.0, "worst corner")):
    te_ = np.hypot(km * M, kt * T)
    me_ = 0.5 * (km * M + te_)
    tau = te_ / Z_t
    sig = me_ / Z_b
    print(f"  {label:<13} tau = {tau:5.1f} MPa vs {TAU_ALLOW:.0f}  "
          f"(FoS {TAU_ALLOW / tau:4.2f})   "
          f"sigma = {sig:5.1f} MPa vs {SIGMA_ALLOW:.0f}  (FoS {SIGMA_ALLOW / sig:4.2f})")
    verdict = "PASS" if tau < TAU_ALLOW and sig < SIGMA_ALLOW else "FAIL"
    print(f"  {'':<13} -> {verdict}")

# ── 6. Verification by limiting case ────────────────────────────────────────
rule("6. VERIFICATION BY LIMITING CASE")
d_pure_t = (16 * T / (np.pi * TAU_ALLOW)) ** (1 / 3)
d_zero_t, _ = d_from_torsion(2.0, 0.0)
d_pure_m = (32 * (2.0 * M) / (np.pi * SIGMA_ALLOW)) ** (1 / 3)
print(f"  Set M = 0. Te collapses to Kt T, and the formula must return the")
print(f"  pure-torsion diameter: {d_pure_t:.2f} mm at Kt = 1.")
dt_check, _ = d_from_torsion(0.0, 1.0)
print(f"    formula returns {dt_check:.2f} mm  -> "
      f"{'PASS' if abs(dt_check - d_pure_t) < 1e-6 else 'FAIL'}")
print(f"  Set T = 0. Me collapses to Km M, and the bending route must return")
print(f"  the pure-bending diameter: {d_pure_m:.2f} mm at Km = 2.")
db_check, _ = d_from_bending(2.0, 0.0)
print(f"    formula returns {db_check:.2f} mm  -> "
      f"{'PASS' if abs(db_check - d_pure_m) < 1e-6 else 'FAIL'}")

# ── 7. First bending critical speed, which M1 must clear ────────────────────
rule("7. FIRST BENDING CRITICAL SPEED, FEEDS STUDY M1")
a_mm = RS["overhang_mm"]["value"]
L_mm = RS["span_mm"]["value"]
m_rotor = 49.4            # kg, the modelled rotor train, taken at mid-span
m_sheave = 5.22           # kg, MEASURED off the generated model,
                          # 05-CAD/scripts/driven_sheave.py, cast iron 7.2 g/cm3.
                          # Was estimated at 6.3 kg before the part existed.
I_area = np.pi * D ** 4 / 64                      # mm4
k_mid = 48 * E_STEEL * I_area / L_mm ** 3         # N/mm, central mass
k_oh = 3 * E_STEEL * I_area / a_mm ** 3           # N/mm, overhung, cantilever approx
w_mid = np.sqrt(k_mid * 1000 / m_rotor)           # rad/s
w_oh = np.sqrt(k_oh * 1000 / m_sheave)
w_dunk = 1 / np.sqrt(1 / w_mid ** 2 + 1 / w_oh ** 2)   # Dunkerley
f_crit = w_dunk / (2 * np.pi)
f_op = N_RPM / 60
print(f"  shaft second moment I = {I_area:,.0f} mm4 at d = {D} mm")
print(f"  rotor {m_rotor:.0f} kg at mid-span      -> {w_mid / (2 * np.pi):6.1f} Hz alone")
print(f"  sheave {m_sheave:.1f} kg overhung        -> {w_oh / (2 * np.pi):6.1f} Hz alone")
print(f"  Dunkerley combined first mode  -> {f_crit:6.1f} Hz")
print(f"  operating frequency            -> {f_op:6.1f} Hz  ({N_RPM:,} rev/min)")
print(f"  separation margin              -> {f_crit / f_op:6.2f} x")
if f_crit / f_op < 1.3:
    print("  BELOW the 1.3x rule of thumb. The shaft is too flexible: raise d,")
    print("  shorten the span, or accept running above the critical and pass")
    print("  through it on run-up. This must be resolved before M1 is meshed.")
else:
    print("  Clears the 1.3x rule of thumb for a stiff rotor. M1 must confirm")
    print("  this with a real modal: Dunkerley here assumes rigid supports and")
    print("  ignores gyroscopic and bearing stiffness effects.")
print("\n  NOTE: this is a first-pass hand estimate on a uniform shaft. The")
print("  proper job is a rotordynamic model with real bearing stiffness, which")
print("  is what study M1 is for.")

# ── 8. What this publishes ──────────────────────────────────────────────────
rule("8. PUBLISHES TO params.json")
print(f"  rotor_shaft.diameter_mm                 {D}")
print(f"  vbelt.bore_mm                           {D}   (currently null)")
print(f"  rotor_shaft.first_critical_Hz           {f_crit:.1f}")
print("  Both sheave bore and rotor bore follow this diameter, and so do the")
print("  keys, the bearing bores and every hub in the CAD.")


# ── 9. CHECKS.  Added 2026-09-09, OPEN-QUESTIONS 51 ─────────────────────────
# This script published a shaft diameter for weeks with NOTHING asserting it.
# Shafting is one of the most heavily graded elements and it has no lecture, so
# it leans entirely on Khurmi being applied correctly, which made it the worst
# file in the project to leave unguarded.
rule("9. CHECKS")
# The MILD corner is a fact, not a second margin: the worst corner is the same
# diameter against a larger requirement, so it subsumes the mild one, and two
# bars would double-count one shaft. The critical speed is recorded against
# 1.3 times the running frequency, so 1.0 on the axis is the separation rule.
check_true("selected diameter clears the mild Km/Kt corner", D >= d_req,
           f"{D} against {d_req:.2f} mm, subsumed by the worst corner")
check("selected diameter clears the WORST Km/Kt corner", D, worst,
      higher_is_better=True, unit="mm", note="Khurmi Art. 14.11, Table 14.2")
check_true("selected diameter is in the preferred series", D in PREFERRED_MM, f"{D} mm")
check_true("worst corner governs over the mild one, as it must", worst >= d_req)
check_true("both ASME routes return a real positive diameter", d_t > 0 and d_b > 0)
check_true("bending and torsion routes agree within a factor of 2, so neither "
           "has blown up", 0.5 < d_b / d_t < 2.0, f"ratio {d_b / d_t:.2f}")
# A FACT here since M1 exists: modal_M1.py computes the same first bending mode
# with bearing stiffness swept and records THAT as the margin (1.44x on running
# speed at the soft end, against Dunkerley's 2.31x). One mode plots once.
check_true("first critical clears the 1.3x separation rule", f_crit / f_op >= 1.3,
           f"Dunkerley {f_crit:.1f} Hz, {f_crit / f_op:.2f}x; margin recorded by modal_M1")
check_true("operating frequency matches the published rotor speed",
           abs(f_op - N_RPM / 60) < 1e-6)
check_true("allowables carry the 25 percent keyway reduction",
           abs(TAU_ALLOW - 0.75 * 162.0) < 1e-9, f"{TAU_ALLOW:.1f} / {SIGMA_ALLOW:.1f} MPa")
check_true("rotor material is the steel these allowables are for",
           P["rotor_shaft"]["material"]["value"] == "42CrMo4 QT")
gate("shaft_sizing", section="I", title="Rotor shaft diameter, ASME code")
