"""Figure slot 31: the countershaft in two planes, and the step the thrust puts in one of them.

WHAT IT SHOWS. The countershaft carries a chain sprocket at 60 mm and a helical
pinion at 180 mm on a 240 mm bearing span. The chain pull and the pinion's
radial load act in the HORIZONTAL plane; the pinion's tangential load acts in
the VERTICAL plane. Neither of those is the interesting part. The interesting
part is that the pinion's axial thrust, 190.1 N acting at the 54 mm pitch
radius, applies a concentrated COUPLE of 10.26 N.m, and a concentrated couple
puts a vertical STEP in the bending moment diagram. That step is visible in the
figure and is the whole reason the figure exists.

WHY IT IS DRAWN AS A COUNTERFACTUAL. The claim worth making is not "here is a
moment diagram", it is "a calculation that drops this term is wrong by a
quantity you can see". So the diagram is drawn TWICE: the resultant as solved,
and as a ghost the resultant a calculation gets if it carries WA as a bearing
load only, which is the normal way to get this wrong. The gap between the two
lines IS the dropped term.

THIS FIGURE CORRECTS TWO NUMBERS THE PAPER CURRENTLY CARRIES, and they are
recomputed here rather than transcribed:

    countershaft.md line 81 and params.json countershaft._THRUST_COUPLE both
    say including the couple moves the maximum moment "from 20.5 to 33.4 N.m".
    20.53 N.m is not the no-couple maximum. It is the value the SIGN ERROR
    produced at bearing B, which countershaft.md section 4 itself documents
    eleven lines further down. Solved without the couple the maximum is
    26.35 N.m, so the term is worth 27 percent, not 63.

    The same two places say the required diameter moves "from 23.3 to 25.1 mm".
    23.31 mm is a cell in the Km 3.0 / Kt 1.5 row of the section 5 table, not
    the no-couple requirement. Swept over the same four Km/Kt corners the
    no-couple requirement is 24.12 mm.

    THE CONCLUSION SURVIVES BOTH CORRECTIONS, which is why they are corrections
    and not a retraction: 24.12 mm takes 25 mm from the preferred series and
    25.14 mm takes 30 mm, so the dropped term really is the difference between
    a 25 and a 30 mm shaft. Raised as OQ77.

WHY IT IS NOT THE SAME PICTURE AS SLOT 10. Slot 10 is the rotor shaft, one
plane, shear above moment, both filled. This is two planes plus a resultant
plus a counterfactual, unfilled, and the feature it points at is a
discontinuity rather than a peak. SPRINT-PLAN's deferred item 1 is about six
figures that are the same horizontal bar chart; two moment diagrams of
different shafts showing different things are not that.

Data: 02-SPEC/params.json, written by scripts/countershaft.py. The beam is
re-solved here from the stations and loads, NOT read as a curve, so the gate
below is a real reconciliation and not a restatement.

Width: designed for 6.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_countershaft.py
"""
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads(
    (ROOT / "03-CALCULATIONS" / "checks" / "countershaft.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ── what the other element files published onto this shaft ────────────────
SPROCKET_PD = spec("drives.roller_chain.driven_pd_mm")
PINION_PD = spec("helical_gear.pinion_pitch_dia_mm")
PHI = spec("helical_gear.transverse_pressure_angle_deg")
T_LIMIT = spec("countershaft.design_torque_Nm") * 1000.0       # N.mm
X_A = 0.0
X_SPROCKET = spec("countershaft.sprocket_station_mm")
X_PINION = spec("countershaft.pinion_station_mm")
X_B = spec("countershaft.bearing_span_mm")
L = X_B - X_A

# Khurmi Art. 14.7 and Table 14.2, the same constants countershaft.py uses.
TAU_ALLOW, SIGMA_ALLOW = 42.0, 84.0
KM_BAND, KT_BAND = (2.0, 3.0), (1.5, 3.0)
PREFERRED_MM = [20, 25, 30, 35, 40, 45, 50]

F_CHAIN = T_LIMIT / (SPROCKET_PD / 2)
W_T = T_LIMIT / (PINION_PD / 2)
W_R = W_T * math.tan(math.radians(PHI))
W_A = W_R
M_COUPLE = W_A * (PINION_PD / 2)                               # N.mm


def beam(loads, couples):
    """Simply supported at X_A and X_B. Returns reactions and M(x), in N.mm.

    The MINUS on the couples in the reaction equation is the sign that
    countershaft.md section 4 records getting wrong the first time. It is
    reproduced here deliberately: this function must be the same beam, or the
    gate below is not a reconciliation.
    """
    mb = sum(f * (x - X_A) for x, f in loads) - sum(c for _, c in couples)
    r_b = mb / L
    r_a = sum(f for _, f in loads) - r_b
    xs = np.linspace(X_A, X_B, 2401)
    m = r_a * (xs - X_A)
    for x, f in loads:
        m -= np.where(xs >= x, f * (xs - x), 0.0)
    for x, c in couples:
        m -= np.where(xs >= x, c, 0.0)
    return r_a, r_b, xs, m


# the thrust couple bends in WR's plane, the horizontal one (corrected
# 2026-09-26, study B1); the worse of the two helix hands, as countershaft.py
ra_v, rb_v, xs, m_v = beam([(X_PINION, W_T)], [])
_hands = [beam([(X_SPROCKET, F_CHAIN), (X_PINION, W_R)], [(X_PINION, s * M_COUPLE)]) for s in (1, -1)]
ra_h, rb_h, _, m_h = max(_hands, key=lambda t: float(np.max(np.hypot(t[3], m_v))))
m_res = np.hypot(m_h, m_v)

# the counterfactual: WA carried as a bearing load only, couple dropped
_, _, _, m_h0 = beam([(X_SPROCKET, F_CHAIN), (X_PINION, W_R)], [])
m_res0 = np.hypot(m_h0, m_v)

i_max = int(np.argmax(m_res))
M_MAX, X_MAX = float(m_res[i_max]), float(xs[i_max])
M_MAX0 = float(m_res0.max())
R_A = math.hypot(ra_h, ra_v)
R_B = math.hypot(rb_h, rb_v)


def d_required(m_nmm):
    """Worst of the two ASME expressions over all four Km/Kt corners, mm."""
    worst = 0.0
    for km in KM_BAND:
        for kt in KT_BAND:
            te = math.hypot(km * m_nmm, kt * T_LIMIT)
            me = 0.5 * (km * m_nmm + te)
            worst = max(worst,
                        (16 * te / (math.pi * TAU_ALLOW)) ** (1 / 3),
                        (32 * me / (math.pi * SIGMA_ALLOW)) ** (1 / 3))
    return worst


D_REQ = d_required(M_MAX)
D_REQ0 = d_required(M_MAX0)
PREF = next(d for d in PREFERRED_MM if d >= D_REQ)
PREF0 = next(d for d in PREFERRED_MM if d >= D_REQ0)

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. A simply supported beam has zero moment at both supports. This is a
#    property, not an opinion, so it is a free test, and it is the test that
#    caught the sign error countershaft.md section 4 documents.
for end, label in ((m_res[0], "A"), (m_res[-1], "B")):
    if abs(end) > 1e-6 * max(1.0, M_MAX):
        raise SystemExit(
            f"the beam solve is not in equilibrium: M at bearing {label} is "
            f"{end/1000:.3f} N.m and must be zero. This is the sign error "
            f"countershaft.md section 4 records; do not draw over it.")

# 2. This figure's own solve must land on what the calculation published.
for name, got, recorded in (("max bending moment, N.m", M_MAX / 1000,
                             spec("countershaft.max_bending_moment_Nm")),
                            ("reaction at A, N", R_A,
                             spec("countershaft.reaction_A_N")),
                            ("reaction at B, N", R_B,
                             spec("countershaft.reaction_B_N")),
                            ("thrust couple, N.m", M_COUPLE / 1000,
                             spec("countershaft.thrust_bending_couple_Nm")),
                            ("required diameter, mm", D_REQ,
                             spec("countershaft.diameter_required_mm"))):
    if abs(got - recorded) > 5e-3 * max(1.0, abs(recorded)):
        raise SystemExit(
            f"{name}: this figure re-solves the beam and gets {got:.3f}, "
            f"params.json records {recorded}. One of the two is stale. "
            f"Re-run 03-CALCULATIONS/scripts/countershaft.py before drawing.")

# 3. The selected shaft must still clear the requirement, or the figure is
#    drawing a machine that is not the one in the paper.
want = next(c for c in REC["checks"]
            if "selected diameter clears" in c["label"])
if not want["ok"] or spec("countershaft.diameter_mm") < D_REQ:
    raise SystemExit("the selected countershaft diameter no longer clears the "
                     "requirement; countershaft.json says the check failed.")

# 4. Until 2026-09-26 the headline was that the dropped term changed the shaft
#    SIZE, 25 against 30 mm. With the couple in WR's plane (study B1) both land
#    on 25 mm and the 30 mm shaft is HELD for commonality with the line shaft,
#    so the figure now shows the couple's step and its size, not a size change.
print(f"  with the couple {D_REQ:.2f} mm (takes {PREF}), without it {D_REQ0:.2f} mm (takes {PREF0}); "
      f"30 mm is held for the line shaft's bearing and key")

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, (ax_s, ax_m) = plt.subplots(
    2, 1, figsize=(6.5, 5.0), sharex=True,
    gridspec_kw=dict(height_ratios=[1.0, 2.5], hspace=0.12))

# (a) the shaft, so the stations below have somewhere to come from
SH_H = 0.16
ax_s.add_patch(plt.Rectangle((X_A, -SH_H), L, 2 * SH_H,
                             facecolor=ps.STEEL["200"], edgecolor=ps.INK,
                             lw=ps.LW["outline"], zorder=2))
for x in (X_A, X_B):
    ax_s.plot([x - 9, x + 9, x, x - 9], [-SH_H - 0.30, -SH_H - 0.30, -SH_H,
                                         -SH_H - 0.30],
              color=ps.INK, lw=ps.LW["outline"], zorder=3)
    for h in range(-2, 3):
        ax_s.plot([x + h * 7, x + h * 7 - 5],
                  [-SH_H - 0.30, -SH_H - 0.46],
                  color=ps.RULE, lw=ps.LW["dim"], zorder=3)

# the sprocket and the pinion, as hubs on the shaft
for x, half, w, name in ((X_SPROCKET, 0.40, 20, "chain sprocket"),
                         (X_PINION, 0.52, 26, "helical pinion")):
    ax_s.add_patch(plt.Rectangle((x - w / 2, -half), w, 2 * half,
                                 facecolor=ps.STEEL["400"], edgecolor=ps.INK,
                                 lw=ps.LW["outline"], zorder=4))
    ax_s.text(x, -half - 0.16, name, fontsize=7.4, color=ps.SUB,
              ha="center", va="top")

# the loads, each in the plane it acts in
ax_s.annotate("", xy=(X_SPROCKET, 0.40), xytext=(X_SPROCKET, 1.15),
              arrowprops=dict(arrowstyle="-|>", lw=1.2, color=ps.STEEL["700"]),
              zorder=6)
ax_s.text(X_SPROCKET - 6, 1.18, f"$F$ = {F_CHAIN:.0f} N", fontsize=7.4,
          color=ps.STEEL["700"], ha="right", va="bottom")
ax_s.annotate("", xy=(X_PINION, 0.52), xytext=(X_PINION, 1.15),
              arrowprops=dict(arrowstyle="-|>", lw=1.2, color=ps.INK),
              zorder=6)
ax_s.text(X_PINION + 6, 1.18,
          f"$W_T$ = {W_T:.0f} N,  $W_R$ = {W_R:.0f} N", fontsize=7.4,
          color=ps.INK, ha="left", va="bottom")

# the couple, drawn as what it is: a moment applied at a point
arc = np.linspace(-2.1, 2.1, 80)
ax_s.plot(X_PINION + 15 * np.cos(arc), 0.30 + 0.38 * np.sin(arc),
          color=ps.ACCENT, lw=1.5, zorder=7)
ax_s.annotate("", xy=(X_PINION + 15 * math.cos(2.35),
                      0.30 + 0.38 * math.sin(2.35)),
              xytext=(X_PINION + 15 * math.cos(2.1),
                      0.30 + 0.38 * math.sin(2.1)),
              arrowprops=dict(arrowstyle="-|>", lw=1.5, color=ps.ACCENT),
              zorder=7)
ax_s.text(X_PINION - 22, 0.42,
          f"$W_A r$ = {M_COUPLE/1000:.2f} N$\\cdot$m", fontsize=7.6,
          color=ps.ACCENT, ha="right", va="center")

ax_s.set_xlim(X_A - 22, X_B + 22)
ax_s.set_ylim(-1.15, 1.75)
ax_s.axis("off")
ax_s.text(X_A - 14, 1.55, "(a)", fontsize=9, color=ps.INK, ha="left", va="top")

# (b) the two planes, the resultant, and the term a calculation drops
ax_m.plot(xs, m_h / 1000, color=ps.STEEL["500"], lw=1.1, ls=(0, (5, 2)),
          zorder=3, label="horizontal plane, couple included")
ax_m.plot(xs, m_v / 1000, color=ps.STEEL["700"], lw=1.1, ls=(0, (1, 1.6)),
          zorder=3, label="vertical plane")
ax_m.plot(xs, m_res0 / 1000, color=ps.RULE, lw=1.3, zorder=4,
          label="resultant if the couple is dropped")
ax_m.plot(xs, m_res / 1000, color=ps.INK, lw=1.8, zorder=5,
          label="resultant, as solved")

# the dropped term, shown as the gap it is
ax_m.fill_between(xs, m_res0 / 1000, m_res / 1000,
                  where=(m_res > m_res0), color=ps.WARM["pale"],
                  lw=0, zorder=2)

ax_m.plot([X_MAX], [M_MAX / 1000], marker="o", ms=4.4, color=ps.ACCENT,
          zorder=7)
ps.callout(ax_m, (X_MAX, M_MAX / 1000), (X_PINION - 60, M_MAX / 1000 + 4.0),
           f"{M_MAX/1000:.2f} against {M_MAX0/1000:.2f} N.m", wrap=None,
           fontsize=7.4)

for x in (X_SPROCKET, X_PINION):
    ax_m.axvline(x, color=ps.GRID, lw=0.6, zorder=1)
ax_m.axhline(0, color=ps.RULE, lw=0.6, zorder=1)

ax_m.set_xlim(X_A - 22, X_B + 22)
ax_m.set_ylim(-2.0, M_MAX / 1000 + 9)
ax_m.set_xlabel("distance along the shaft, bearing A at zero  [mm]")
ax_m.set_ylabel(r"bending moment  [N$\cdot$m]")
ax_m.text(X_A - 14, M_MAX / 1000 + 7.6, "(b)", fontsize=9, color=ps.INK,
          ha="left", va="top")
ps.note(ax_m, f"design torque {T_LIMIT/1000:.1f} N.m, the limiter setting",
        loc="upper right")

# ONE legend, off to the side of the plot area, per the house rule. Nothing
# that names a line sits on it.
handles, labels = ax_m.get_legend_handles_labels()
ax_m.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.255),
            ncol=2, fontsize=6.6, frameon=True, framealpha=1.0,
            edgecolor=ps.RULE, borderpad=0.6, labelspacing=0.5,
            columnspacing=1.8, handlelength=2.4)

fig.subplots_adjust(top=0.99, bottom=0.265, left=0.105, right=0.985)
ps.save(fig, "fig_countershaft", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    The helical pinion's axial thrust applies a "
      f"{M_COUPLE/1000:.2f} N.m couple at the")
print(f"    pitch radius, and a concentrated couple puts a STEP in the bending")
print(f"    moment diagram. Carrying WA as a bearing load only gives a maximum")
print(f"    of {M_MAX0/1000:.2f} N.m; carrying the couple as well gives "
      f"{M_MAX/1000:.2f} N.m at the pinion,")
print(f"    {M_MAX/M_MAX0:.2f}x. Swept over all four Khurmi Table 14.2 corners "
      f"that is")
print(f"    {D_REQ0:.2f} mm required against {D_REQ:.2f} mm, which is "
      f"{PREF0} mm against {PREF} mm from the")
print(f"    preferred series: the dropped term is the difference between a "
      f"{PREF0} and")
print(f"    a {PREF} mm shaft. Reactions {R_A:.1f} N at A and {R_B:.1f} N at B.")
print()
print("  NOTE FOR THE PROSE, raised as OQ77")
print(f"    countershaft.md line 81 and params.json _THRUST_COUPLE say the")
print(f"    couple moves the maximum 'from 20.5 to 33.4 N.m' and the required")
print(f"    diameter 'from 23.3 to 25.1 mm'. Re-solved here, the no-couple")
print(f"    maximum is {M_MAX0/1000:.2f} N.m and the no-couple requirement is "
      f"{D_REQ0:.2f} mm.")
print(f"    20.53 N.m is the SIGN ERROR value at bearing B, which the same")
print(f"    section documents; 23.31 mm is a cell in the Km 3.0 / Kt 1.5 row.")
print(f"    The conclusion is unchanged, the two numbers are not.")
print()
print(f"  GATED against params.json and countershaft.json: M_max "
      f"{M_MAX/1000:.2f} N.m,")
print(f"  reactions {R_A:.1f} / {R_B:.1f} N, d_req {D_REQ:.2f} mm, "
      f"M zero at both supports.")
