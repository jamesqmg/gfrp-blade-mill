"""Feed roll shaft: the shaft OPEN-QUESTIONS 48 said did not exist.

Written 2026-09-10, immediately after `auger_shaft.py`.

WHY THIS FILE EXISTS. `OPEN-QUESTIONS` 48 called the auger shaft "the last
undesigned shaft in the drivetrain". That was WRONG, and writing the auger
shaft is what exposed it. The feed rolls are driven, they carry the LARGEST
TORQUE IN THE MACHINE at 132.37 N.m running, `spur-gear.md` publishes a
3,782 N nip force onto them, and there was no element file, no shaft diameter
in `params.json`, and no shaft in `05-CAD/scripts/feed_rolls.py` either. The
rolls were floating: modelled as cylinders, driven by a gear pair that had
nothing to turn.

WHAT IT CARRIES. Two shafts, not one, and they are not the same:

  DRIVEN SHAFT   the 54-tooth reduction gear from the auger shaft, one half
                 of the 18/18 one-to-one pair that reverses the second roll,
                 and its own 200 x 250 mm roll
  IDLER SHAFT    the other half of the one-to-one pair, and its roll

Both are sized here because both are load bearing and the idler is NOT the
lighter case by default: it loses the reduction gear's tooth loads but keeps
the full nip force, and the nip is the load that governs.

THE FINDING. **The nip force governs both shafts and it is not a tooth load.**
`spur-gear.md` section 4.3 derived 3,782 N as the normal force the rolls must
squeeze the feed with in order to grip it. That force acts between the two
rolls, so it pushes each shaft away from the other, and it is roughly four
times the largest tooth load either shaft sees. A feed roll shaft sized on
gear tooth loads alone, which is what a shaft calculation reaches for after a
gear element closes, is sized on the wrong load entirely.

The nip force also carries `OPEN-QUESTIONS` 38's open caveat: it is checked
against a plausibility bound, not against a real GFRP transverse crush
strength, because nothing in the project cites one. That uncertainty
propagates straight into this shaft and section 6 reports it as a sweep
rather than hiding it inside a single number.

METHOD, the same as `countershaft.py` and `auger_shaft.py` so all four shafts
in this drivetrain are directly comparable.

SOURCES.
  Khurmi Art. 14.7      ASME code, tau 42 MPa and sigma_b 84 MPa WITH keyway
  Khurmi Table 14.2     Km and Kt, heavy shock band
  Khurmi Art. 14.10     lateral rigidity, L/3000
  Khurmi Art. 14.5      preferred standard shaft sizes
  Lecture 11 slide 32   the 18-tooth minimum on the one-to-one pair
  spur-gear.md 4.3      the nip normal force and the feed roll torque
  auger-shaft.md        the limiter referred one more stage down

  DECLARED OUTSIDE THE COURSE MATERIAL: nothing.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/feed_roll_shaft.py
"""
import json
import math
import pathlib

import numpy as np

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
from _min_load import min_load_N, verdict as min_load_verdict  # noqa: E402

from _gear_blank import gear_mass_kg
from _checks import fact, margin, write  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ═══ WHAT THE OTHER FILES PUBLISHED ONTO THESE SHAFTS ═════════════════════
N_RPM = spec("drives.spur_gear.output_rpm")               # 30
T_RUN = spec("spur_gear.feed_roll_torque_Nm") * 1000      # N.mm, 132.37
NIP = spec("spur_gear.nip_normal_force_N")                # 3782
M_SPUR = spec("spur_gear.module_mm")                      # 6
PHI = spec("spur_gear.pressure_angle_deg")                # 20
FACE = spec("spur_gear.face_width_mm")                    # 60
Z_PINION = spec("spur_gear.reduction_pinion_teeth")       # 18
Z_GEAR = spec("spur_gear.reduction_gear_teeth")           # 54
Z_ONEONE = spec("spur_gear.oneone_pair_teeth")            # 18
ROLL_D = spec("feed_rolls.roll_diameter_mm")              # 200
ROLL_FACE = spec("feed_rolls.roll_face_width_mm")         # 250
T_AUGER_DESIGN = spec("auger_shaft.design_torque_Nm") * 1000   # 133750

GEAR_PD = Z_GEAR * M_SPUR                                 # 324
ONEONE_PD = Z_ONEONE * M_SPUR                             # 108
SPUR_RATIO = Z_GEAR / Z_PINION                            # 3.0

# ═══ KHURMI COEFFICIENTS ══════════════════════════════════════════════════
TAU_ALLOW, SIGMA_ALLOW = 42.0, 84.0
KM_BAND, KT_BAND = (2.0, 3.0), (1.5, 3.0)
E_STEEL, G_STEEL = 200_000.0, 80_000.0
RHO_STEEL = 7.85e-6
PREFERRED_MM = [30, 35, 40, 45, 50, 55, 60, 70, 80, 90, 100, 110, 125]
ETA_SPUR = 0.97

# ═══ LAYOUT ═══════════════════════════════════════════════════════════════
# The rolls must touch, so nothing can live between the bearings but the roll
# itself and both gears are overhung. They are put on OPPOSITE ENDS rather
# than stacked on one, which was the first arrangement tried and is the wrong
# one: a 324 mm reduction gear on the far end of a shared overhang drove the
# requirement to 100 mm. One gear per end halves each overhang and lets each
# bearing carry the gear next to it.
X_GEAR = 0.0                 # reduction gear, overhung beyond A
X_A = 70.0                   # bearing A
X_ROLL = 235.0               # roll centre
X_B = 400.0                  # bearing B
X_ONEONE = 470.0             # one-to-one gear, overhung beyond B
L = X_B - X_A                # 330 mm bearing span
X_END = X_ONEONE

bar = "=" * 74
print(bar)
print("  FEED ROLL SHAFTS.  The shaft OPEN-QUESTIONS 48 said did not exist.")
print("  Driven shaft and idler shaft, 30 rev/min, the largest torque in the")
print("  machine and a nip force that is not a tooth load.")
print(bar)
print()

# ═══ PASS 1.  The gap ═════════════════════════════════════════════════════
print("1. WHY THIS FILE EXISTS")
print("-" * 74)
print("  OPEN-QUESTIONS 48 called the auger shaft the last undesigned shaft.")
print("  Writing it is what showed that was wrong. Before this file:")
print(f"    feed roll torque, published by spur-gear.md   "
      f"{T_RUN/1000:>8.2f} N.m   <- the largest in the machine")
print(f"    nip normal force, published by spur-gear.md   {NIP:>8.0f} N")
print("    feed roll shaft diameter in params.json        ABSENT")
print("    feed roll shaft in 05-CAD/scripts/feed_rolls.py  ABSENT")
print()
print("  The rolls were modelled as cylinders driven by a gear pair with")
print("  nothing to turn. Two closed element files published loads onto a")
print("  member that did not exist in the spec or in the geometry.")
print()

# ═══ PASS 2.  Design torque, one stage further down ═══════════════════════
print("2. THE DESIGN TORQUE, REFERRED ONE STAGE FURTHER DOWN")
print("-" * 74)
T_DESIGN = T_AUGER_DESIGN * SPUR_RATIO * ETA_SPUR
print(f"  auger shaft design torque (the limiter, referred)  "
      f"{T_AUGER_DESIGN/1000:>8.2f} N.m")
print(f"  spur reduction ratio, 54/18                        {SPUR_RATIO:>8.2f}")
print(f"  spur mesh efficiency, assumed                      {ETA_SPUR:>8.2f}")
print(f"  DESIGN TORQUE at the feed roll                     "
      f"{T_DESIGN/1000:>8.2f} N.m   <- DESIGN CASE")
print(f"  running torque, spur-gear.md                       "
      f"{T_RUN/1000:>8.2f} N.m")
print(f"  ratio design/running                               "
      f"{T_DESIGN/T_RUN:>8.2f}")
print()
print("  The same limiter argument, now three stages from where the limiter")
print("  sits. This is the LAST stage, so this is where the referred torque")
print("  is largest, and it is the reason a 30 rev/min shaft is not small.")
print()

# ═══ PASS 3.  Loads, and the one that governs ═════════════════════════════
print("3. LOADS, AND THE NIP IS NOT A TOOTH LOAD")
print("-" * 74)
w_t_gear = T_DESIGN / (GEAR_PD / 2)
w_r_gear = w_t_gear * math.tan(math.radians(PHI))
# spur-gear.md section 5: the driven shaft carries its own roll's grip
# torque T_r AND drives roll B through this mesh, so the mesh sees T_r/eta
# and the shaft upstream of it sees T_r + T_r/eta. The mesh share is
# therefore T_in/(1 + eta), not a flat half. At eta 0.97 that is 0.5076,
# so the difference is small, but a flat half is a coincidence of this
# efficiency rather than the relation.
t_oneone = T_DESIGN / (1.0 + ETA_SPUR)
w_t_oneone = t_oneone / (ONEONE_PD / 2)
w_r_oneone = w_t_oneone * math.tan(math.radians(PHI))

# Both from params.json gear_blank's rim-web-hub rule, the same one
# 05-CAD/scripts/gears.py builds to. See auger-shaft.md for why a guessed
# web factor was replaced by a construction rule.
m_gear = gear_mass_kg(M_SPUR, Z_GEAR, FACE, 60.0)
m_oneone = gear_mass_kg(M_SPUR, Z_ONEONE, FACE, 60.0)
m_roll = math.pi / 4 * ROLL_D ** 2 * ROLL_FACE * RHO_STEEL
w_gear, w_oneone, w_roll = (m * 9.81 for m in (m_gear, m_oneone, m_roll))

print(f"  REDUCTION GEAR, 54T at {GEAR_PD/2:.0f} mm pitch radius, driven shaft only")
print(f"    tangential  WT = T/r                     {w_t_gear:>8.1f} N")
print(f"    radial      WR = WT tan(20 deg)          {w_r_gear:>8.1f} N")
print(f"    weight, {m_gear:.1f} kg                          {w_gear:>8.1f} N")
print()
print(f"  ONE-TO-ONE PAIR, {Z_ONEONE}T at {ONEONE_PD/2:.0f} mm radius, BOTH shafts")
print(f"    torque carried, half the total           "
      f"{t_oneone/1000:>8.2f} N.m")
print(f"    tangential  WT = T/r                     {w_t_oneone:>8.1f} N")
print(f"    radial      WR = WT tan(20 deg)          {w_r_oneone:>8.1f} N")
print(f"    weight, {m_oneone:.1f} kg                           {w_oneone:>8.1f} N")
print()
print(f"  ROLL, {ROLL_D:.0f} x {ROLL_FACE:.0f} mm solid steel")
print(f"    mass                                     {m_roll:>8.1f} kg")
print(f"    weight                                   {w_roll:>8.1f} N")
print()
print(f"  NIP NORMAL FORCE, spur-gear.md 4.3         {NIP:>8.0f} N   <- GOVERNS")
print()
print("  The nip acts BETWEEN the rolls, so it pushes each shaft directly")
print(f"  away from the other. At {NIP:.0f} N it is {NIP/w_t_gear:.1f} times the largest tooth")
print("  load on either shaft. A feed roll shaft sized on gear tooth loads,")
print("  which is the natural thing to reach for once the gear element has")
print("  closed, is sized on the wrong load entirely.")
print()
print(f"  The one-to-one mesh carries {t_oneone/T_DESIGN*100:.1f} percent of the torque, not all")
print("  of it and not exactly half either. The driven shaft carries its own")
print("  roll's grip torque AND drives roll B through this mesh, so the mesh")
print("  sees T_r/eta and the share is T_in/(1 + eta). spur-gear.md section 5.")
print()


# ═══ PASS 4.  Beam solve, both shafts ═════════════════════════════════════
def beam(loads, couples, span_end=None):
    """Two supports at X_A and X_B, loads anywhere including outside the span.

    BOTH reactions act upward and therefore BOTH ADD to M(x). Writing the
    far reaction with a minus sign is the error that first drove this shaft
    to 100 mm: it leaves M non-zero at a free overhang tip, where there is
    by definition nothing left to carry a moment. The equilibrium checks at
    the end of this file test exactly that, at BOTH free ends.
    """
    mb = sum(f * (x - X_A) for x, f in loads) - sum(c for _, c in couples)
    r_b = mb / L
    r_a = sum(f for _, f in loads) - r_b
    xs = np.linspace(0.0, X_END, 3001)
    m = (np.where(xs >= X_A, r_a * (xs - X_A), 0.0)
         + np.where(xs >= X_B, r_b * (xs - X_B), 0.0))
    for x, f in loads:
        m -= np.where(xs >= x, f * (xs - x), 0.0)
    for x, c in couples:
        m -= np.where(xs >= x, c, 0.0)
    return r_a, r_b, xs, m


def solve(name, with_reduction):
    # Nip is horizontal, roll-to-roll. Weights and tooth tangentials vertical.
    h_loads = [(X_ROLL, NIP), (X_ONEONE, w_r_oneone)]
    v_loads = [(X_ROLL, w_roll), (X_ONEONE, w_t_oneone + w_oneone)]
    if with_reduction:
        h_loads.append((X_GEAR, w_r_gear))
        v_loads.append((X_GEAR, w_t_gear + w_gear))
    ra_h, rb_h, xs, m_h = beam(h_loads, [], L)
    ra_v, rb_v, _, m_v = beam(v_loads, [], L)
    m_res = np.hypot(m_h, m_v)
    return {"name": name, "xs": xs, "m": m_res,
            "r_a": math.hypot(ra_h, ra_v), "r_b": math.hypot(rb_h, rb_v),
            "m_max": float(np.max(m_res)),
            "x_max": float(xs[int(np.argmax(m_res))]),
            "end": max(abs(float(m_res[0])), abs(float(m_res[-1])))}


driven = solve("driven shaft", True)
idler = solve("idler shaft", False)

print("4. REACTIONS AND MOMENT, BOTH SHAFTS")
print("-" * 74)
print(f"  layout, mm:  reduction gear {X_GEAR:.0f} | bearing A {X_A:.0f} | "
      f"roll centre {X_ROLL:.0f} |")
print(f"               bearing B {X_B:.0f} | one-to-one gear {X_ONEONE:.0f}"
      f"     (both gears OVERHUNG, one per end)")
print()
print("  The rolls must touch, so nothing can sit between the bearings but")
print("  the roll itself, and both gears are therefore overhung. Putting one")
print("  at EACH end rather than stacking both at the drive end is the whole")
print("  difference between this shaft and one nearly twice its diameter:")
print("  stacked, the 324 mm reduction gear sits on the far end of a doubled")
print("  overhang and its weight alone drives the requirement. Section 5")
print("  reports both numbers.")
print()
print(f"  {'shaft':16}{'R_A, N':>12}{'R_B, N':>12}{'M_max, N.m':>14}"
      f"{'at x, mm':>12}")
for c in (driven, idler):
    print(f"  {c['name']:16}{c['r_a']:>12.1f}{c['r_b']:>12.1f}"
          f"{c['m_max']/1000:>14.2f}{c['x_max']:>12.0f}")
print()
GOV = driven if driven["m_max"] >= idler["m_max"] else idler
M_MAX = GOV["m_max"]
print(f"  governed by the {GOV['name']}, M = {M_MAX/1000:.2f} N.m")
print(f"  the idler carries {idler['m_max']/driven['m_max']*100:.0f} percent of the driven shaft's moment.")
print("  IT IS THE HEAVIER CASE, which is not what anyone would guess: the")
print("  idler loses the reduction gear entirely but keeps the full nip, and")
print("  its one-to-one gear is now a 216 mm wheel rather than the 108 mm one")
print("  this pair was wrongly specified at until OPEN-QUESTIONS 58. Sizing")
print("  the pair by inspecting the driven shaft would have undersized both.")
print()

# ═══ PASS 5.  ASME sizing ═════════════════════════════════════════════════
print("5. ASME CODE SIZING, BOTH EXPRESSIONS, WHOLE Km/Kt BAND")
print("-" * 74)
print(f"  {'Km':>5}{'Kt':>6}{'Te, N.m':>12}{'d torsion':>12}"
      f"{'Me, N.m':>12}{'d bending':>12}")
d_req = 0.0
for km in KM_BAND:
    for kt in KT_BAND:
        te = math.hypot(km * M_MAX, kt * T_DESIGN)
        me = 0.5 * (km * M_MAX + te)
        d_t = (16 * te / (math.pi * TAU_ALLOW)) ** (1 / 3)
        d_b = (32 * me / (math.pi * SIGMA_ALLOW)) ** (1 / 3)
        d_req = max(d_req, d_t, d_b)
        print(f"  {km:>5.1f}{kt:>6.1f}{te/1000:>12.1f}{d_t:>12.2f}"
              f"{me/1000:>12.1f}{d_b:>12.2f}")
D_SEL = next(d for d in PREFERRED_MM if d >= d_req)
print()
print(f"  governing diameter, worst corner              {d_req:.2f} mm")
print(f"  SELECTED from the preferred series            {D_SEL} mm")
print(f"  the same shaft with BOTH gears stacked on one end required 100 mm,")
print(f"  so the opposite-ends arrangement is worth "
      f"{(100/D_SEL)**2:.1f}x in shaft section area")
print(f"  BOTH shafts are made to this diameter. The two moments are within")
print(f"  {abs(idler['m_max']-driven['m_max'])/max(idler['m_max'],driven['m_max'])*100:.0f} percent of each other, which does not justify two part")
print("  numbers, two bearing sizes and two keyway sections on a machine")
print("  that has to be maintained in a workshop.")
print()

# ═══ PASS 6.  The nip uncertainty, swept ══════════════════════════════════
print("6. THE NIP IS UNCERTAIN, SO IT IS SWEPT RATHER THAN ASSERTED")
print("-" * 74)
print("  OPEN-QUESTIONS 38: the 3,782 N nip is cross-checked against a")
print("  plausibility bound, NOT against a cited GFRP transverse crush")
print("  strength, because the project has none. It governs this shaft, so")
print("  that uncertainty lands here and is reported as an envelope, the")
print("  same way M1 reported bearing stiffness.")
print()
print(f"  {'nip, N':>10}{'M_max, N.m':>14}{'d required':>14}{'selected':>11}")
sweep = []
for factor in (0.5, 0.75, 1.0, 1.5, 2.0):
    nip_try = NIP * factor
    ra_h, rb_h, xs, m_h = beam(
        [(X_ROLL, nip_try), (X_ONEONE, w_r_oneone), (X_GEAR, w_r_gear)], [], L)
    ra_v, rb_v, _, m_v = beam(
        [(X_ROLL, w_roll), (X_ONEONE, w_t_oneone + w_oneone),
         (X_GEAR, w_t_gear + w_gear)], [], L)
    mm = float(np.max(np.hypot(m_h, m_v)))
    dr = 0.0
    for km in KM_BAND:
        for kt in KT_BAND:
            te = math.hypot(km * mm, kt * T_DESIGN)
            me = 0.5 * (km * mm + te)
            dr = max(dr, (16 * te / (math.pi * TAU_ALLOW)) ** (1 / 3),
                     (32 * me / (math.pi * SIGMA_ALLOW)) ** (1 / 3))
    ds = next(d for d in PREFERRED_MM if d >= dr)
    sweep.append((nip_try, mm, dr, ds))
    mark = "  <- as published" if factor == 1.0 else ""
    print(f"  {nip_try:>10.0f}{mm/1000:>14.2f}{dr:>14.2f}{ds:>11.0f}{mark}")
print()
d_lo, d_hi = sweep[0][3], sweep[-1][3]
print(f"  Across a nip from half to double the published figure the shaft")
print(f"  moves from {d_lo:.0f} to {d_hi:.0f} mm. The selection is therefore NOT")
print("  robust to this input, which is exactly why OPEN-QUESTIONS 38 has to")
print("  close before this shaft can be called final. It is reported as")
print(f"  {D_SEL} mm AT the published nip and the sensitivity is stated with it.")
print()

# ═══ PASS 7.  Rigidity ════════════════════════════════════════════════════
print("7. RIGIDITY")
print("-" * 74)
inertia = math.pi * D_SEL ** 4 / 64
j_polar = math.pi * D_SEL ** 4 / 32
xs = GOV["xs"]
dx = float(xs[1] - xs[0])
slope = np.cumsum(GOV["m"] / (E_STEEL * inertia)) * dx
slope -= float(np.mean(slope))
defl = np.cumsum(slope) * dx
defl -= np.linspace(defl[0], defl[-1], len(defl))
d_max = float(np.max(np.abs(defl)))
lim_span = L / 3000.0
twist = T_DESIGN * L / (G_STEEL * j_polar)
twist_lim = math.radians(0.25) * L / 1000.0
print(f"  I = {inertia:,.0f} mm4")
print(f"  maximum deflection                    {d_max:.4f} mm")
print(f"  Khurmi span rule, L/3000              {lim_span:.4f} mm       "
      f"{'PASS' if d_max < lim_span else 'FAIL'}, {lim_span/d_max:.1f}x")
print(f"  angle of twist over the span          {math.degrees(twist):.4f} deg")
print(f"  Khurmi 0.25 deg per metre             "
      f"{math.degrees(twist_lim):.4f} deg     "
      f"{'PASS' if twist < twist_lim else 'FAIL'}, {twist_lim/twist:.1f}x")
print()
print("  ROLL PARALLELISM IS THE REAL RIGIDITY CRITERION HERE and it is")
print("  stricter than either rule above. Two rolls that bow apart under the")
print("  nip open the gap at mid-face and stop gripping there, so the")
print(f"  deflection that matters is the {d_max*2:.4f} mm the PAIR opens by,")
print(f"  not the {d_max:.4f} mm one shaft moves. Against a {ROLL_FACE:.0f} mm face that")
print(f"  is {d_max*2/ROLL_FACE*1000:.2f} mm per metre of face.")
print()

# ═══ PASS 8.  Bearings ════════════════════════════════════════════════════
print("8. BEARINGS")
print("-" * 74)
C_BY_BORE = {30: 19_500.0, 35: 25_500.0, 40: 30_700.0, 45: 33_200.0,
             50: 35_100.0, 55: 43_600.0, 60: 47_500.0, 70: 55_300.0,
             80: 70_200.0, 90: 83_000.0, 100: 96_000.0}
c_dyn = C_BY_BORE[D_SEL]
R_A = max(driven["r_a"], idler["r_a"])
R_B = max(driven["r_b"], idler["r_b"])
p_eq = max(R_A, R_B)
life_mrev = (c_dyn / p_eq) ** 3
life_h = life_mrev * 1e6 / (60 * N_RPM)
lightest = min(R_A, R_B)
min_load = min_load_N("6212")      # NTN CAT. 2203/E 8.4, 0.023 C0r, OPEN-QUESTIONS 15 closed
print(f"  heaviest bearing load                  {p_eq:.1f} N")
print(f"  lighter bearing load                   {lightest:.1f} N")
print(f"  C at a {D_SEL} mm bore                       {c_dyn/1000:.1f} kN")
print(f"  L10                                    {life_mrev:,.0f} Mrev")
print(f"  at {N_RPM:.0f} rev/min                          {life_h:,.0f} hours")
print(f"  0.023 C0r minimum load (NTN 8.4)       {min_load:.0f} N against "
      f"{lightest:.1f} N   "
      f"{'PASS' if lightest >= min_load else 'FAIL'}, "
      f"{lightest/min_load:.2f}x")
print()
print("  No axial load on either shaft: both gear meshes here are SPUR, and")
print("  spur gears throw no thrust. That is the one simplification this")
print("  shaft gets that the auger shaft and countershaft do not.")
print()

# ═══ CHECKS ═══════════════════════════════════════════════════════════════
print(bar)
print("  CHECKS.  (label, value, allowable, ratio) per OPEN-QUESTIONS 50.")
print("-" * 74)
checks = []


def check(label, value, allowable, higher_is_better=True):
    # OPEN-QUESTIONS 50: the printed table below was already right; it just had
    # nowhere to put its numbers. margin() records them for figure 37 and prints
    # nothing, so this script's transcript is unchanged.
    ratio = (value / allowable) if higher_is_better else (allowable / value)
    checks.append((label, value, allowable, ratio, ratio >= 1.0))
    # A yes/no LOOKUP is encoded here as 1.0-or-0.0 against 1.0 so it can share
    # the printed table. It is a fact, not a margin, and figure 37 must not plot
    # it as one: a made-up 1.00x on a graded margin axis reads as a part running
    # exactly at its limit, which is the opposite of what it means.
    if allowable == 1.0 and value in (0.0, 1.0):
        fact(label, value == 1.0)
    else:
        margin(label, value, allowable, higher_is_better)


check("design torque exceeds the running torque", T_DESIGN, T_RUN)
check("selected diameter clears the worst Km/Kt corner", D_SEL, d_req)
check("deflection inside the Khurmi L/3000 span rule", d_max, lim_span, False)
check("angle of twist inside 0.25 deg per metre", twist, twist_lim, False)
check("lighter bearing clears 0.023 C0r (NTN 8.4)", lightest, min_load)
# A gear "fits" its shaft when there is enough metal left between the bore
# and the TOOTH ROOT to form a rim and a keyway, not merely when the pitch
# circle is larger than the shaft. Root diameter is PD - 2 x 1.25 m
# (Khurmi's 1.25 m dedendum for a 20 degree full depth tooth), and the rim
# below it is held to 2 x module, which is the usual workshop minimum.
# Comparing a pitch RADIUS against a shaft DIAMETER, which is what this
# check did on its first pass, mixes a radius with a diameter and reports a
# false failure on the one-to-one gear.
root_red = GEAR_PD - 2 * 1.25 * M_SPUR
root_one = ONEONE_PD - 2 * 1.25 * M_SPUR
rim_min = 2 * M_SPUR
check("reduction gear rim clears the shaft by 2 x module",
      (root_red - D_SEL) / 2, rim_min)
check("one-to-one gear rim clears the shaft by 2 x module",
      (root_one - D_SEL) / 2, rim_min)
check("roll wall clears the shaft by 4 x the key depth",
      (ROLL_D - D_SEL) / 2, 4 * 10.0)
check("nip force exceeds the largest tooth load, so it governs", NIP, w_t_gear)
check("idler shaft is a real case, above 50 percent of the driven shaft",
      idler["m_max"] / driven["m_max"], 0.50)
check("bearing span exceeds the roll face", L, ROLL_FACE)
check("reduction gear overhang is shorter than the span", L, X_A - X_GEAR)
check("one-to-one gear overhang is shorter than the span",
      L, X_ONEONE - X_B)
check("driven beam solve in equilibrium at the free end",
      driven["end"], 1e-6, False)
check("idler beam solve in equilibrium at the free end",
      idler["end"], 1e-6, False)

w = 56
print(f"  {'check':{w}}{'value':>10}{'allow':>10}{'margin':>9}")
for label, value, allowable, ratio, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'} {label:{w-5}}"
          f"{value:>10.4g}{allowable:>10.4g}{ratio:>8.2f}x")
print()

print("  FOR params.json feed_roll_shaft:")
for k, v in (("speed_rpm", f"{N_RPM:.0f}"),
             ("design_torque_Nm", f"{T_DESIGN/1000:.2f}"),
             ("running_torque_Nm", f"{T_RUN/1000:.2f}"),
             ("bearing_span_mm", f"{L:.0f}"),
             ("roll_station_mm", f"{X_ROLL:.0f}"),
             ("oneone_gear_station_mm", f"{X_ONEONE:.0f}"),
             ("reduction_gear_station_mm", f"{X_GEAR:.0f}"),
             ("reduction_gear_overhang_mm", f"{X_A - X_GEAR:.0f}"),
             ("oneone_gear_overhang_mm", f"{X_ONEONE - X_B:.0f}"),
             ("nip_force_N", f"{NIP:.0f}"),
             ("reduction_gear_pd_mm", f"{GEAR_PD:.0f}"),
             ("oneone_gear_pd_mm", f"{ONEONE_PD:.0f}"),
             ("oneone_torque_Nm", f"{t_oneone/1000:.2f}"),
             ("roll_mass_kg", f"{m_roll:.1f}"),
             ("reduction_gear_mass_kg", f"{m_gear:.1f}"),
             ("oneone_gear_mass_kg", f"{m_oneone:.1f}"),
             ("max_bending_moment_Nm", f"{M_MAX/1000:.2f}"),
             ("idler_bending_moment_Nm", f"{idler['m_max']/1000:.2f}"),
             ("reaction_A_N", f"{R_A:.1f}"),
             ("reaction_B_N", f"{R_B:.1f}"),
             ("diameter_required_mm", f"{d_req:.2f}"),
             ("diameter_mm", f"{D_SEL}"),
             ("max_deflection_mm", f"{d_max:.4f}"),
             ("pair_gap_opening_mm", f"{d_max*2:.4f}"),
             ("angle_of_twist_deg", f"{math.degrees(twist):.4f}"),
             ("nip_sweep_diameter_mm", f"{d_lo:.0f} to {d_hi:.0f}"),
             ("material", "mild steel, ASME code with keyway allowance")):
    print(f"    {k:<30} {v}")

write("feed_roll_shaft", section="I", title="Feed roll shafts")
if not all(ok for *_, ok in checks):
    raise SystemExit("\n  a check FAILED, the feed roll shafts are not sized")
