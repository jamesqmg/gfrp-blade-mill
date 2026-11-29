"""Figure slot 38: two jam cases that peak in different places, and why the shaft is sized on neither.

WHAT IT SHOWS. The auger shaft's bending moment under both of the jam cases the
torque limiter allows, drawn on one axes with the envelope of the two. The
limiter caps what reaches this branch; it does not say WHERE the jam is, and the
two possibilities load different parts of the shaft.

    J1, the feed rolls jam. The torque leaves through the spur pinion, so the
    pinion's tooth load is at its maximum and the torsion runs over 110 mm.

    J2, the auger jams. The torque leaves through the flighting, so there is NO
    tooth load at the spur pinion at all and the torsion runs the full 300 mm.

IN BENDING ALONE J1 BOUNDS J2 EVERYWHERE, AND THAT IS WHY PANEL (b) EXISTS.
Panel (a) is the honest picture of the bending: J1 is the larger case at every
station, so a reader who stopped there would conclude the envelope is a
formality and J2 can be discarded. It cannot, and the reason is TORSION. J1's
torque runs only from the wheel to the pinion, 110 mm, because that is where it
leaves the shaft. J2's runs from the wheel out past bearing B to the flighting.
Between the pinion and bearing B, J1 has a falling moment and NO torque while J2
has a small moment and the full design torque, and the ASME code combines the
two. Panel (b) is the diameter each case demands at each station, and there the
two cases CROSS: J2 governs the last stretch of the shaft, where J1 has nothing
left to give. The envelope is a real construction and panel (a) alone would have
hidden it.

A shaft sized on whichever case came to mind first is undersized for the other,
and which one came to mind first is not an engineering argument.

THE SECOND FINDING, drawn as the reason J2 has any moment at all. The helical
wheel's own WEIGHT is the largest single vertical load on this shaft, larger
than its tangential tooth load. The shaft turns at 90 rev/min, so its torque is
large and its tooth loads are not, and the mass that the torque needs a big
wheel to deliver is what actually bends it. A force-triangle treatment that
carries tooth loads and drops gear weight understates the bending at the gear
station, and on this shaft it would remove most of case J2.

WHY IT IS NOT DRAWN LIKE SLOT 31. Slot 31 is one case whose interest is a STEP
put in by a couple, so it needs the two planes separated and a counterfactual.
Here the planes are not the subject. The subject is two whole cases that swap
places along the shaft once torsion is counted, which is a comparison bending
diagrams cannot show and a required-diameter curve can.

THE DIAMETER CURVE IS A CONSTRUCTION THIS FIGURE MAKES, not one auger_shaft.py
publishes. The script sizes on the worst M and the worst T over the whole shaft,
which is correct and gives one number. Resolving that number station by station
is what shows the crossing. The gate below therefore checks that the peak of the
envelope reproduces the published requirement: if the construction were wrong,
it would not land on 44.01 mm.

Data: 02-SPEC/params.json, written by scripts/auger_shaft.py, with the gear
blank masses taken from the same _gear_blank helper that script uses rather than
recomputed, so the two cannot drift. Both beams are re-solved here.

Width: designed for 6.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_auger_shaft.py
"""
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
sys.path.insert(0, str(ROOT / "03-CALCULATIONS" / "scripts"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402
from _gear_blank import gear_mass_kg  # noqa: E402

P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads((ROOT / "03-CALCULATIONS" / "checks"
                  / "auger_shaft.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


G = 9.81
X_A = 0.0
X_GEAR = spec("auger_shaft.gear_station_mm")
X_SPUR = spec("auger_shaft.spur_pinion_station_mm")
X_B = spec("auger_shaft.bearing_span_mm")
L = X_B - X_A

W_T_G = spec("auger_shaft.gear_tangential_N")
W_R_G = spec("auger_shaft.gear_radial_N")
W_GEAR = spec("auger_shaft.gear_weight_N")
M_AXIAL = spec("auger_shaft.thrust_bending_couple_Nm") * 1000.0
W_T_S = spec("auger_shaft.spur_tangential_jam_N")
W_R_S = spec("auger_shaft.spur_radial_jam_N")

# The spur pinion's own weight is not published, so it comes from the SAME
# blank helper auger_shaft.py uses. Recomputing the rim-web-hub rule here by
# hand is exactly the duplication that lets two files drift.
W_SPUR = gear_mass_kg(spec("spur_gear.module_mm"),
                      spec("spur_gear.reduction_pinion_teeth"),
                      spec("spur_gear.face_width_mm"), 45.0) * G


def beam(loads, couples):
    """Simply supported at X_A and X_B. Returns reactions and M(x), N.mm.

    The MINUS on the couples is the sign trap countershaft.md section 4
    documents. The equilibrium gate below is what catches getting it wrong.
    """
    mb = sum(f * (x - X_A) for x, f in loads) - sum(c for _, c in couples)
    r_b = mb / L
    r_a = sum(f for _, f in loads) - r_b
    xs = np.linspace(X_A, X_B, 3001)
    m = r_a * (xs - X_A)
    for x, f in loads:
        m -= np.where(xs >= x, f * (xs - x), 0.0)
    for x, c in couples:
        m -= np.where(xs >= x, c, 0.0)
    return r_a, r_b, xs, m


def solve(spur_active):
    """Horizontal carries the radial tooth loads; vertical carries the
    tangential loads, the gear weights and the thrust couple."""
    h = [(X_GEAR, W_R_G)]
    v = [(X_GEAR, W_T_G + W_GEAR), (X_SPUR, W_SPUR)]
    if spur_active:
        h.append((X_SPUR, W_R_S))
        v.append((X_SPUR, W_T_S))
    # the thrust couple bends in WR's plane, sign set by the SPECIFIED helix
    # hand (corrected 2026-09-26, study B1, as auger_shaft.py)
    ra_h, rb_h, xs, m_h = beam(h, [(X_GEAR, M_AXIAL)])
    ra_v, rb_v, _, m_v = beam(v, [])
    m = np.hypot(m_h, m_v)
    return dict(xs=xs, m=m, r_a=math.hypot(ra_h, ra_v),
                r_b=math.hypot(rb_h, rb_v), peak=float(m.max()),
                at=float(xs[int(np.argmax(m))]))


J1 = solve(True)
J2 = solve(False)
XS = J1["xs"]
ENV = np.maximum(J1["m"], J2["m"])

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. Both beams in equilibrium. A simply supported beam has zero moment at its
#    supports; that is a property, not an opinion, so it is a free test.
for name, case in (("J1", J1), ("J2", J2)):
    for end, label in ((case["m"][0], "A"), (case["m"][-1], "B")):
        if abs(end) > 1e-6 * max(1.0, case["peak"]):
            raise SystemExit(
                f"{name} is not in equilibrium: M at bearing {label} is "
                f"{end/1000:.4f} N.m and must be zero. That is the couple sign "
                f"trap; do not draw over it.")

# 2. The governing case must reconcile with what the calculation published.
for name, got, recorded in (
        ("J1 maximum moment, N.m", J1["peak"] / 1000,
         spec("auger_shaft.max_bending_moment_Nm")),
        ("reaction at A, N", J1["r_a"], spec("auger_shaft.reaction_A_N")),
        ("reaction at B, N", J1["r_b"], spec("auger_shaft.reaction_B_N"))):
    if abs(got - recorded) > 5e-3 * max(1.0, abs(recorded)):
        raise SystemExit(
            f"{name}: this figure re-solves and gets {got:.3f}, params.json "
            f"records {recorded}. Re-run scripts/auger_shaft.py before drawing.")

if J1["peak"] < J2["peak"] or "J1" not in spec("auger_shaft.governing_case"):
    raise SystemExit(
        f"J1 no longer governs: J1 {J1['peak']/1000:.2f} N.m against J2 "
        f"{J2['peak']/1000:.2f}, params says "
        f"'{spec('auger_shaft.governing_case')}'.")

# 3. THE ENVELOPE MUST STILL EARN ITS PLACE. auger_shaft.py publishes a check
#    that the two cases differ by more than 5 percent. If they converge, the
#    envelope is a formality and this figure has no finding.
want = next(c for c in REC["checks"] if "two jam cases differ" in c["label"])
# auger_shaft.py defines the spread against the LARGER case, so this
# matches it rather than inventing a second definition of the same word.
spread = (J1["peak"] - J2["peak"]) / J1["peak"]
if abs(spread - want["value"]) > 1e-2 * max(1e-6, want["value"]):
    raise SystemExit(
        f"case spread: this figure computes {spread:.4f}, auger_shaft.json "
        f"recorded {want['value']:.4f}.")
if spread < want["allowable"]:
    raise SystemExit(
        f"the two jam cases now agree to within {spread:.1%} of the larger. The "
        f"envelope is "
        f"no longer a real construction and this figure has no finding.")

# 4. THE PEAKS MUST BE IN DIFFERENT PLACES. That is the figure's actual claim,
#    and it is a stronger statement than the spread.
if abs(J1["at"] - J2["at"]) < 1.0:
    raise SystemExit(
        f"both cases now peak at x = {J1['at']:.0f} mm. The figure marks two "
        f"different peak stations and would be drawing a distinction that has "
        f"gone away.")

# 5. The wheel weight must still exceed its tangential load, because the
#    caption says the weight is what bends this shaft.
want_w = next(c for c in REC["checks"] if "wheel weight exceeds" in c["label"])
if not want_w["ok"] or W_GEAR <= W_T_G:
    raise SystemExit(
        f"the wheel weight {W_GEAR:.1f} N no longer exceeds its tangential "
        f"tooth load {W_T_G:.1f} N.")

# ── the ASME requirement, station by station ──────────────────────────────
# Khurmi Art. 14.7 and Table 14.2, the same constants auger_shaft.py uses.
TAU_ALLOW, SIGMA_ALLOW = 42.0, 84.0
KM_BAND, KT_BAND = (2.0, 3.0), (1.5, 3.0)
T_DESIGN = spec("auger_shaft.design_torque_Nm") * 1000.0        # N.mm


def d_required(m_nmm, t_nmm):
    """Worst of the two ASME expressions over all four Km/Kt corners, mm."""
    worst = np.zeros_like(m_nmm)
    for km in KM_BAND:
        for kt in KT_BAND:
            te = np.hypot(km * m_nmm, kt * t_nmm)
            me = 0.5 * (km * m_nmm + te)
            worst = np.maximum.reduce([
                worst,
                (16 * te / (math.pi * TAU_ALLOW)) ** (1 / 3),
                (32 * me / (math.pi * SIGMA_ALLOW)) ** (1 / 3)])
    return worst


# WHERE THE TORQUE ACTUALLY IS, which is the whole difference between the two
# cases. J1's torque enters at the wheel and leaves at the pinion. J2's enters
# at the wheel and leaves past bearing B, through the flighting.
T_J1 = np.where((XS >= X_GEAR) & (XS <= X_SPUR), T_DESIGN, 0.0)
T_J2 = np.where(XS >= X_GEAR, T_DESIGN, 0.0)
D_J1 = d_required(J1["m"], T_J1)
D_J2 = d_required(J2["m"], T_J2)
D_ENV = np.maximum(D_J1, D_J2)
D_SEL = spec("auger_shaft.diameter_mm")

# 6. THE CONSTRUCTION MUST REPRODUCE THE PUBLISHED REQUIREMENT. This is what
#    makes the station-by-station curve trustworthy rather than decorative.
D_REQ = float(D_ENV.max())
if abs(D_REQ - spec("auger_shaft.diameter_required_mm")) > 5e-3 * D_REQ:
    raise SystemExit(
        f"the station-by-station requirement peaks at {D_REQ:.3f} mm, "
        f"params.json records {spec('auger_shaft.diameter_required_mm')} mm. "
        f"The construction in this figure does not reproduce the sizing.")

# 7. THE CASES MUST STILL CROSS. That is panel (b)'s entire claim, and it is
#    the reason J2 cannot be discarded on panel (a)'s evidence.
j2_governs = XS[D_J2 > D_J1 + 1e-9]
if j2_governs.size == 0:
    raise SystemExit(
        "J2 no longer governs the requirement anywhere, so J1 bounds it in "
        "both bending and torsion and the envelope IS a formality. Redraw "
        "this as a single case, and say so.")
X_CROSS = float(j2_governs.min())

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, (ax_m, ax_d) = plt.subplots(
    2, 1, figsize=(6.5, 5.4), sharex=True,
    gridspec_kw=dict(height_ratios=[1.0, 1.0], hspace=0.14))

# (a) bending alone, where J1 bounds J2 everywhere
ax_m.plot(XS, J1["m"] / 1000, color=ps.INK, lw=1.6, zorder=5)
ax_m.plot(XS, J2["m"] / 1000, color=ps.STEEL["600"], lw=1.4, ls=(0, (5, 2)),
          zorder=5)
ax_m.fill_between(XS, J2["m"] / 1000, J1["m"] / 1000, color=ps.STEEL["200"],
                  lw=0, zorder=2)
for case, colour in ((J1, ps.INK), (J2, ps.STEEL["600"])):
    ax_m.plot([case["at"]], [case["peak"] / 1000], "o", ms=4.4, color=colour,
              zorder=7)
ps.callout(ax_m, (J1["at"], J1["peak"] / 1000),
           (J1["at"] - 40, J1["peak"] / 1000 + 22),
           f"{J1['peak']/1000:.1f} N.m at the pinion", wrap=20, fontsize=6.8)
ps.callout(ax_m, (J2["at"], J2["peak"] / 1000),
           (J2["at"] + 42, J2["peak"] / 1000 + 26),
           f"{J2['peak']/1000:.1f} N.m at the wheel", wrap=20, fontsize=6.8)
ax_m.axhline(0, color=ps.RULE, lw=0.6, zorder=1)
ax_m.set_ylabel(r"bending moment  [N$\cdot$m]")
ax_m.set_ylim(-14, J1["peak"] / 1000 + 72)
ax_m.text(X_A - 4, J1["peak"] / 1000 + 64, "(a)", fontsize=9, color=ps.INK,
          ha="left", va="top")
# no legend on (a): the one below the figure names both cases already

# (b) what the ASME code actually demands, where they cross
ax_d.fill_between(XS, 0, D_ENV, where=(D_J2 > D_J1), color=ps.WARM["pale"],
                  lw=0, zorder=2)
ax_d.plot(XS, D_J1, color=ps.INK, lw=1.6, zorder=5)
ax_d.plot(XS, D_J2, color=ps.STEEL["600"], lw=1.4, ls=(0, (5, 2)), zorder=5)
ax_d.plot(XS, D_ENV, color=ps.ACCENT, lw=1.0, zorder=6)
ax_d.axhline(D_SEL, color=ps.SUB, lw=0.9, ls=(0, (2, 2)), zorder=4)
ax_d.text(X_A + 4, D_SEL + 0.7, f"{D_SEL:.0f} mm selected", fontsize=6.6,
          color=ps.SUB, ha="left", va="bottom")
ax_d.plot([X_CROSS], [float(D_J1[np.argmin(abs(XS - X_CROSS))])], "o", ms=4.4,
          color=ps.ACCENT, zorder=7)
ps.callout(ax_d, (X_CROSS, float(D_J1[np.argmin(abs(XS - X_CROSS))])),
           (X_CROSS - 30, D_SEL * 0.52),
           f"beyond {X_CROSS:.0f} mm J2 governs: J1 has no torque left here",
           wrap=24, fontsize=6.8, color=ps.ACCENT)
ax_d.set_ylabel("ASME required diameter  [mm]")
ax_d.set_xlabel("distance along the drive section, bearing A at zero  [mm]")
ax_d.set_ylim(0, D_SEL + 8)
ax_d.text(X_A - 4, D_SEL + 6.8, "(b)", fontsize=9, color=ps.INK, ha="left",
          va="top")

for ax in (ax_m, ax_d):
    for x in (X_GEAR, X_SPUR):
        ax.axvline(x, color=ps.GRID, lw=0.7, zorder=1)
ax_m.set_xlim(X_A - 10, X_B + 10)

axt = ax_m.secondary_xaxis("top")
axt.set_xticks([X_A, X_GEAR, X_SPUR, X_B])
axt.set_xticklabels(["bearing A", "helical wheel", "spur pinion", "bearing B"],
                    fontsize=6.4, color=ps.SUB)
axt.tick_params(axis="x", length=3, color=ps.RULE)

handles = [plt.Line2D([], [], color=ps.INK, lw=1.6),
           plt.Line2D([], [], color=ps.STEEL["600"], lw=1.4, ls=(0, (5, 2))),
           plt.Line2D([], [], color=ps.ACCENT, lw=1.6)]
ax_d.legend(handles, ["J1, the feed rolls jam", "J2, the auger jams",
                      "envelope, what the shaft is sized on"],
            loc="upper center", bbox_to_anchor=(0.5, -0.30), ncol=3,
            fontsize=6.6, frameon=True, framealpha=1.0, edgecolor=ps.RULE,
            borderpad=0.6, columnspacing=1.6, handlelength=2.4)
ps.note(ax_d, f"torque limiter capped at {T_DESIGN/1000:.2f} N.m in both cases",
        loc="lower right")

fig.subplots_adjust(top=0.945, bottom=0.185, left=0.105, right=0.985)
ps.save(fig, "fig_auger_shaft", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    The torque limiter caps what reaches this branch but does not say "
      f"WHERE the")
print(f"    jam is, and the two possibilities load different parts of the "
      f"shaft. (a) In")
print(f"    BENDING, J1, the feed rolls jamming, peaks at "
      f"{J1['peak']/1000:.1f} N.m at the pinion and")
print(f"    bounds J2 at every station, so bending alone would say J2 can be")
print(f"    discarded. (b) It cannot. J1's torque runs only the "
      f"{X_SPUR-X_GEAR:.0f} mm from the wheel")
print(f"    to the pinion, because that is where it leaves the shaft; J2's "
      f"runs from the")
print(f"    wheel out past bearing B to the flighting. Beyond "
      f"x = {X_CROSS:.0f} mm J1 has a falling")
print(f"    moment and NO torque while J2 has the full "
      f"{T_DESIGN/1000:.2f} N.m, and since the ASME")
print(f"    code combines the two, J2 GOVERNS THE REQUIRED DIAMETER over the "
      f"last")
print(f"    {X_B-X_CROSS:.0f} mm. The shaft is sized on the envelope, "
      f"{D_REQ:.2f} mm, taken to "
      f"{D_SEL:.0f} mm.")
print(f"    Case J2 exists at all because the {W_GEAR:.0f} N helical wheel "
      f"outweighs its own")
print(f"    {W_T_G:.0f} N tangential tooth load by {W_GEAR/W_T_G:.2f}: this "
      f"shaft turns at "
      f"{spec('auger_shaft.speed_rpm'):.0f} rev/min, so")
print(f"    its torque is large and its tooth loads are not, and a "
      f"force-triangle")
print(f"    treatment that drops gear weight would remove most of J2.")
print()
print(f"  GATED against params.json and auger_shaft.json: J1 "
      f"{J1['peak']/1000:.2f} N.m, reactions")
print(f"  {J1['r_a']:.1f} / {J1['r_b']:.1f} N, case spread {spread:.4f}, both "
      f"beams M zero at supports,")
print(f"  and the station-by-station envelope peaks at {D_REQ:.2f} mm against "
      f"the published")
print(f"  {spec('auger_shaft.diameter_required_mm')} mm.")
