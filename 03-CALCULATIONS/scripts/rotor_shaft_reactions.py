"""Rotor shaft reactions, and the bearing B uplift question.  OPEN QUESTION 6.

Reads 02-SPEC/params.json. No literal dimension lives here except the geometry
under PROV, which shafting.md owns and has not fixed yet.

Arrangement, left to right:
    overhung driven sheave  |  bearing A  |  rotor hammer pack  |  bearing B

Taking moments about A, with the rotor a distance xr inboard of A:

    R_B = (W * xr - F_b * a) / L
    R_A = F_b + W - R_B

The question this file answers is not "what is R_B" but "can R_B be made
positive, and is positive even what we want".

Run:  .venv/bin/python 03-CALCULATIONS/scripts/rotor_shaft_reactions.py
"""
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402

G = 9.81

# From the spec. These are closed numbers, not assumptions.
F_BELT = P["vbelt"]["overhung_pull_N"]["value"]          # N, with 1.5 overload
OVERLOAD = 1.5                                            # declared in v-belt.md s3
ROTOR_RPM = P["rotor"]["speed_rpm"]["value"]

# PROVISIONAL geometry. shafting.md owns these. Edit here only.
PROV = {
    "rotor_mass_kg": 49.4,        # modelled rotor train, rotor_mass_properties.json
    "overhang_mm": 120.0,
    "span_mm": 400.0,
    "rotor_from_A_mm": 200.0,     # mid-span
}
W_ROTOR = PROV["rotor_mass_kg"] * G


def reactions(f_belt: float, a_mm: float, l_mm: float,
              xr_mm: float, w_rotor: float = W_ROTOR) -> tuple[float, float]:
    """Return (R_A, R_B) in N.  Positive is upward, opposing the applied loads."""
    a, ell, xr = a_mm / 1000, l_mm / 1000, xr_mm / 1000
    r_b = (w_rotor * xr - f_belt * a) / ell
    r_a = f_belt + w_rotor - r_b
    return r_a, r_b


def rule(title: str) -> None:
    print(f"\n{title}\n" + "=" * len(title))


# ── 1. The current geometry, recomputed from scratch ────────────────────────
rule("1. CURRENT GEOMETRY, RECOMPUTED")
R_A, R_B = reactions(F_BELT, PROV["overhang_mm"], PROV["span_mm"],
                     PROV["rotor_from_A_mm"])
a_m, L_m = PROV["overhang_mm"] / 1000, PROV["span_mm"] / 1000
xr_m = PROV["rotor_from_A_mm"] / 1000
M_A = -F_BELT * a_m
M_rotor = -F_BELT * (a_m + xr_m) + R_A * xr_m

print(f"  belt pull F_b        {F_BELT:>10,.1f} N   (incl. {OVERLOAD} overload)")
print(f"  rotor weight W       {W_ROTOR:>10,.1f} N   ({PROV['rotor_mass_kg']:.0f} kg)")
print(f"  F_b / W              {F_BELT / W_ROTOR:>10,.2f}     <- the whole problem")
print(f"  overhang a           {PROV['overhang_mm']:>10,.0f} mm")
print(f"  span L               {PROV['span_mm']:>10,.0f} mm")
print(f"  rotor from A         {PROV['rotor_from_A_mm']:>10,.0f} mm")
print(f"  R_A                  {R_A:>10,.1f} N")
print(f"  R_B                  {R_B:>10,.1f} N   <- REVERSED, not near zero")
print(f"  M at bearing A       {M_A:>10,.1f} N.m")
print(f"  M at rotor           {M_rotor:>10,.1f} N.m")

# ── 2. Can R_B be made positive at all ──────────────────────────────────────
rule("2. CAN R_B BE MADE POSITIVE")
# R_B > 0  requires  W * xr > F_b * a
xr_needed_mm = F_BELT * a_m / W_ROTOR * 1000
a_max_mm = W_ROTOR * xr_m / F_BELT * 1000
# with the rotor held at mid-span, xr = L/2, so R_B = W/2 - F_b*a/L
L_needed_mm = F_BELT * a_m / (W_ROTOR / 2) * 1000

print(f"  Hold a = {PROV['overhang_mm']:.0f} mm, L = {PROV['span_mm']:.0f} mm:")
print(f"    rotor would have to sit {xr_needed_mm:,.0f} mm inboard of A")
print(f"    but the span is only    {PROV['span_mm']:,.0f} mm  -> IMPOSSIBLE")
print(f"  Hold L = {PROV['span_mm']:.0f} mm, rotor at mid-span:")
print(f"    overhang would have to be under {a_max_mm:,.1f} mm")
print(f"    the sheave face alone is {P['vbelt']['sheave_width_mm']['value']:.0f} mm  -> IMPOSSIBLE")
print(f"  Hold a = {PROV['overhang_mm']:.0f} mm, rotor at mid-span:")
print(f"    span would have to exceed {L_needed_mm:,.0f} mm  -> a 1.2 m shaft, IMPRACTICAL")

# ── 3. The three options named in OPEN-QUESTIONS.md item 6 ──────────────────
rule("3. THE THREE NAMED OPTIONS, TESTED")
print("  R_B as each option is pushed. Watch which direction it moves.\n")
print("  (a) SHORTEN THE OVERHANG, span and rotor position held")
for a_try in (120, 100, 80, 60, 43, 40, 20):
    _, rb = reactions(F_BELT, a_try, PROV["span_mm"], PROV["rotor_from_A_mm"])
    flag = "  <-- THROUGH ZERO, skid risk" if abs(rb) < 60 else ""
    print(f"      a = {a_try:>3} mm   R_B = {rb:>8,.1f} N{flag}")

print("\n  (b) LENGTHEN THE SPAN, rotor kept at mid-span")
for l_try in (400, 600, 800, 1000, 1126, 1200):
    _, rb = reactions(F_BELT, PROV["overhang_mm"], l_try, l_try / 2)
    flag = "  <-- THROUGH ZERO, skid risk" if abs(rb) < 60 else ""
    print(f"      L = {l_try:>4} mm  R_B = {rb:>8,.1f} N{flag}")

print("\n  (c) MOVE THE SHEAVE INBOARD, between the bearings")
print("      Removes the overhung moment entirely, so R_B is set by the rotor")
print("      alone and is comfortably positive. It also needs a shaft long")
print("      enough to carry a 63 mm sheave face plus clearance BETWEEN the")
print("      bearings, which is the arrangement fig_moment.py rejected on")
print("      shaft length. Costed in the write-up, not dismissed.")

# ── 4. What actually happens across the duty cycle ──────────────────────────
rule("4. R_B ACROSS THE DUTY CYCLE")
print("  Belt pull is not constant. It is zero at rest and rises to the")
print("  overloaded value. R_B therefore sweeps a range every start.\n")
cases = [
    ("at rest, motor off", 0.0),
    ("clutch engaging, half tension", F_BELT / OVERLOAD * 0.5),
    ("running, no overload", F_BELT / OVERLOAD),
    ("running, 1.5 overload (design)", F_BELT),
]
for label, fb in cases:
    _, rb = reactions(fb, PROV["overhang_mm"], PROV["span_mm"],
                      PROV["rotor_from_A_mm"])
    print(f"    {label:<32} F_b = {fb:>7,.0f} N   R_B = {rb:>8,.1f} N")
fb_zero = W_ROTOR * xr_m / a_m
print(f"\n  R_B crosses zero at F_b = {fb_zero:,.0f} N, which is "
      f"{fb_zero / (F_BELT / OVERLOAD) * 100:.0f} percent of running tension.")
print("  That crossing happens during run-up, at low speed, and is transient.")
print("  In STEADY operation R_B stays between "
      f"{reactions(F_BELT / OVERLOAD, PROV['overhang_mm'], PROV['span_mm'], PROV['rotor_from_A_mm'])[1]:,.0f} "
      f"and {R_B:,.0f} N, never near zero.")

# ── 5. Belt pull ORIENTATION, which everything above quietly assumed ────────
rule("5. BELT PULL ORIENTATION, THE ASSUMPTION NOBODY DECLARED")
print("""  Everything above assumes the belt pull acts straight DOWN, in the same
  plane as gravity and pointing the same way. That is a layout choice, not
  a given: it is true only if the motor sits directly below the rotor.
  Mount the motor beside the rotor and the pull is HORIZONTAL, which puts
  it perpendicular to the rotor weight instead of in line with it.

  A radial bearing does not care about load DIRECTION, only magnitude. Two
  perpendicular components add in quadrature, so they cannot cancel the way
  two collinear ones do. Sweep the pull angle, theta = 0 straight down:
""")


def r_b_resultant(f_belt: float, theta_deg: float) -> tuple[float, float, float]:
    """Return (R_Bv, R_Bh, |R_B|) with the belt pull at theta from straight down."""
    th = np.deg2rad(theta_deg)
    r_bv = (W_ROTOR * xr_m - f_belt * np.cos(th) * a_m) / L_m
    r_bh = -f_belt * np.sin(th) * a_m / L_m
    return r_bv, r_bh, float(np.hypot(r_bv, r_bh))


print(f"    {'theta':>6}  {'layout':<22} {'R_Bv':>9} {'R_Bh':>9} {'|R_B|':>9}")
LAYOUTS = {0: "motor directly below", 90: "motor beside  <-- normal",
           180: "motor directly above"}
for th in (0, 30, 45, 60, 90, 120, 150, 180):
    rbv, rbh, rb_res = r_b_resultant(F_BELT, th)
    print(f"    {th:>5} deg  {LAYOUTS.get(th, ''):<22} {rbv:>9,.1f} "
          f"{rbh:>9,.1f} {rb_res:>9,.1f}")

_, _, rb_min = r_b_resultant(F_BELT, 0)
print(f"\n  The collinear case, theta = 0, is the WORST case at {rb_min:,.0f} N.")
print("  Every other orientation gives MORE load at B, not less. So the")
print("  answer above is conservative, and the motor position is a design")
print("  lever with a number on it rather than an afterthought.")

# ── 6. The check that actually binds: minimum bearing load ──────────────────
rule("6. MINIMUM LOAD, WHICH IS THE REAL CONSTRAINT")
# Rule of thumb from bearing catalogues, OUTSIDE the lectures and Khurmi.
# Declared as such. Ball 0.01C, cylindrical roller 0.02C.
MIN_LOAD_FRAC = {"deep groove ball": 0.01, "cylindrical roller": 0.02}
LH_TARGET = 20_000  # h, design life target for bearings.md to confirm
L_mrev = 60 * ROTOR_RPM * LH_TARGET / 1e6
C_A = R_A * L_mrev ** (1 / 3)
R_B_run = abs(reactions(F_BELT / OVERLOAD, PROV["overhang_mm"], PROV["span_mm"],
                        PROV["rotor_from_A_mm"])[1])

print(f"  Target life {LH_TARGET:,} h at {ROTOR_RPM:,} rev/min = {L_mrev:,.0f} million rev")
print(f"  Bearing A carries {R_A:,.0f} N, so it needs C_A = {C_A / 1000:,.1f} kN\n")

# The min-load test is about skidding in NORMAL running, so it uses the
# unoverloaded belt pull, and it has to be run at both candidate layouts.
_, _, rb_run_side = r_b_resultant(F_BELT / OVERLOAD, 90)
_, _, rb_run_below = r_b_resultant(F_BELT / OVERLOAD, 0)
for layout, rb_run in (("motor directly below (theta = 0)", rb_run_below),
                       ("motor beside     (theta = 90)", rb_run_side)):
    print(f"  {layout}:  |R_B| running = {rb_run:,.0f} N")
    for kind, frac in MIN_LOAD_FRAC.items():
        min_load_if_same = frac * C_A
        margin = rb_run / min_load_if_same
        verdict = ("SKIDS" if margin < 1.0
                   else "MARGINAL" if margin < 1.15 else "ok")
        print(f"    {kind:<20} identical bearing needs "
              f"{min_load_if_same:>6,.0f} N  ->  {verdict} "
              f"({margin:.2f}x)")
        print(f"    {'':<20} else cap C_B at {rb_run / frac / 1000:>5,.1f} kN")
    print()

# ── 7. Sensitivity to rotor mass, at BOTH orientations ──────────────────────
rule("7. SENSITIVITY TO ROTOR MASS")
print("  Rotor mass is provisional at 40 kg and flywheel.md may raise it.")
print("  Run it at both layouts, because they behave completely differently.\n")
print(f"    {'mass':>7}   {'theta=0 running':>16}   {'theta=90 running':>17}")
for m in (30, 40, 50, 55, 60, 70, 75, 80, 100):
    w = m * G
    _, rb_run = reactions(F_BELT / OVERLOAD, PROV["overhang_mm"],
                          PROV["span_mm"], PROV["rotor_from_A_mm"], w_rotor=w)
    rbh_90 = -(F_BELT / OVERLOAD) * a_m / L_m
    rb90 = float(np.hypot(w * xr_m / L_m, rbh_90))
    flag = "  <-- near zero" if abs(rb_run) < 60 else ""
    print(f"    {m:>4} kg   {rb_run:>12,.1f} N   {rb90:>14,.1f} N{flag}")

m_cross = 2 * (F_BELT / OVERLOAD) * (a_m / L_m) / G
m_band = 2 * ((F_BELT / OVERLOAD) * (a_m / L_m) - 60.0) / G
floor_run = abs((F_BELT / OVERLOAD) * a_m / L_m)
floor_design = abs(F_BELT * a_m / L_m)
print(f"""
  theta = 0 : the running case crosses zero at m = {m_cross:.0f} kg and enters
              the near-zero band at about m = {m_band:.0f} kg. Rotor mass becomes a
              CONSTRAINT, capped near {m_band:.0f} kg.
  theta = 90: the horizontal component {floor_run:,.0f} N is a FLOOR that rotor
              weight cannot erode, because the two components are
              perpendicular. |R_B| only ever rises with mass. There is no
              mass ceiling at all.

  That asymmetry is the strongest single argument for the side-mounted
  motor, and it is not a small effect: it removes a constraint on
  flywheel.md rather than merely easing one.""")

# ── 7. Verdict ──────────────────────────────────────────────────────────────
rule("8. VERDICT")
_, _, rb_design_90 = r_b_resultant(F_BELT, 90)
print("""  The question was posed as "bearing B unloads and may go into uplift".
  That framing is wrong, and correcting it is most of the answer. A radial
  bearing carries load in ANY direction, so a reversed reaction is not a
  fault. The failure mode is |R_B| near ZERO, where the rolling elements
  skid instead of rolling. The original -19 N was dangerous because it was
  near zero, not because it was negative.

  So the target is not "make R_B positive", it is "keep |R_B| decisively
  away from zero across the whole duty cycle".

  GEOMETRY CANNOT DELIVER THAT. The belt pull is {ratio:.1f} times the rotor
  weight, and all three options named in OPEN-QUESTIONS.md item 6 walk R_B
  TOWARD zero rather than away: shortening the overhang crosses zero at
  a = 43 mm, lengthening the span crosses at L = 1,126 mm, and moving the
  sheave inboard needs a shaft the layout already rejected.

  ORIENTATION DELIVERS IT. Mount the motor BESIDE the rotor so the belt
  pull is horizontal rather than collinear with gravity:

      motor below  (theta = 0)   |R_B| = {rb0:>5,.0f} N design, {rb0r:>5,.0f} N running
      motor beside (theta = 90)  |R_B| = {rb90:>5,.0f} N design, {rb90r:>5,.0f} N running

  Perpendicular components add in quadrature and cannot cancel, so the
  horizontal term {floor:,.0f} N becomes a floor that neither rotor weight nor
  belt slack can erode. It also removes the {mband:.0f} kg rotor mass ceiling
  that the collinear layout imposes on flywheel.md.

  DECISION
    1. Motor mounted BESIDE the rotor. Belt pull horizontal. This is a
       machine-level layout decision and belongs in params.json.
    2. Keep the overhung sheave, a = {a:.0f} mm, L = {L:.0f} mm, rotor mid-span.
    3. Bearing B is NOT the same bearing as A. At {rb90r:,.0f} N running it sits
       right on the minimum load for a bearing sized like A, so bearing B
       drops a series. bearings.md owns the selection and now has both the
       load and the ceiling it must respect.
""".format(ratio=F_BELT / W_ROTOR, a=PROV["overhang_mm"], L=PROV["span_mm"],
           rb0=abs(R_B), rb0r=rb_run_below, rb90=rb_design_90,
           rb90r=rb_run_side, floor=floor_run, mband=m_band))

# ── GATE, added 2026-09-15 so run_all.py can fail on this file ─────────────
# The published bearing loads are the DESIGN case with the motor beside the
# rotor: belt pull horizontal, rotor weight vertical, in quadrature.
_a, _L, _xr = PROV["overhang_mm"], PROV["span_mm"], PROV["rotor_from_A_mm"]
_RAh, _RAv = F_BELT * (_a + _L) / _L, W_ROTOR * (_L - _xr) / _L
_RBh, _RBv = F_BELT * _a / _L, W_ROTOR * _xr / _L
_gates = [
    ("published bearing_A_radial_load_N", float(np.hypot(_RAh, _RAv)), P["rotor_shaft"]["bearing_A_radial_load_N"]["value"], 1.0),
    ("published bearing_B_radial_load_N", float(np.hypot(_RBh, _RBv)), P["rotor_shaft"]["bearing_B_radial_load_N"]["value"], 1.0),
    ("published bending_moment_at_A_Nm", F_BELT * _a / 1000, P["rotor_shaft"]["bending_moment_at_A_Nm"]["value"], 0.1),
]
print()
for _label, _derived, _pub, _tol in _gates:
    _ok = abs(_derived - _pub) <= _tol
    print(f"  {'PASS' if _ok else 'FAIL'}  {_label:44} {_pub:>10} {_derived:>10.1f}")
# Published against re-derived within a tolerance: agreement, not a margin.
for _label, _derived, _pub, _tol in _gates:
    fact(_label, abs(_derived - _pub) <= _tol)
gate("rotor_shaft_reactions", section="I", title="Rotor shaft reactions")
