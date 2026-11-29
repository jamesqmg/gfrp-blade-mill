"""Figure slot 29: one thrust force, two shafts, five times the couple.

THE FINDING THIS FIGURE EXISTS TO SHOW. A helical mesh pushes its two gears
apart along their shaft axes. That axial thrust is a SINGLE force: by action and
reaction it is identical on the pinion and on the wheel, and `params.json` says
so in two places that a reader could easily mistake for a duplicated number,
`countershaft.pinion_axial_N` and `auger_shaft.gear_axial_N`, both 190.1 N.

What is NOT identical is what it does. The thrust does not act on the shaft
axis. It acts at the PITCH RADIUS, so it applies a bending couple of WA times
that radius, and the two gears have very different radii:

    countershaft, 18T pinion      r =  54 mm      M = 190.1 x 0.054 = 10.26 N.m
    auger shaft, 88T wheel        r = 264 mm      M = 190.1 x 0.264 = 50.18 N.m

The ratio is 4.89, which is not a coincidence and is not an extra fact to
remember: it IS the gear ratio, 88/18 = 4.889, because the pitch radii are in
that ratio by definition. The same force, moved to the far side of the same
mesh, bends its shaft five times harder.

WHY IT MATTERS ENOUGH TO GET A FIGURE. `auger_shaft.py` names this as the single
biggest bending term at the gear station, and OPEN-QUESTIONS 48 flagged it in
advance precisely because it is the term a shaft calculation normally drops. The
usual mistake is to carry WT and WR into the bending analysis and treat WA as a
pure axial load that the locating bearing takes, which is true of the FORCE and
false of the MOMENT. Dropping it understates the bending at the one station on
the one shaft where it is largest.

WHY THIS IS A DRAWING AND NOT A BAR CHART. The claim is geometric: same force,
different arm. Two bars labelled 10.26 and 50.18 would state the result and hide
the reason, and the reason is the whole point. Both gears are drawn TO THE SAME
SCALE with the SAME thrust arrow, so the only thing that differs between the two
halves of the figure is the length of the arm, which is what the reader should
come away with. It is also a deliberate change of form: six of the ten figures
built in the 2026-09-18 batches are horizontal bars in the same steel ramp, and
SPRINT-PLAN.md lists that repetition as a real defect.

Data: 02-SPEC/params.json, written by scripts/countershaft.py and
scripts/auger_shaft.py. Gear geometry from scripts/helical_gear.py.
The figure GATES ITSELF against auger_shaft.json's recorded couple ratio.

Width: designed for 5.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_helical_thrust.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads(
    (ROOT / "03-CALCULATIONS" / "checks" / "auger_shaft.json").read_text())


def val(section, key):
    v = P[section][key]
    return v["value"] if isinstance(v, dict) and "value" in v else v


HG = {k: val("helical_gear", k) for k in
      ("pinion_pitch_dia_mm", "gear_pitch_dia_mm", "face_width_mm",
       "pinion_teeth", "gear_teeth", "helix_angle_deg")}
WA_PINION = val("countershaft", "pinion_axial_N")
WA_GEAR = val("auger_shaft", "gear_axial_N")
M_PINION = val("countershaft", "thrust_bending_couple_Nm")
M_GEAR = val("auger_shaft", "thrust_bending_couple_Nm")

R_PINION = HG["pinion_pitch_dia_mm"] / 2
R_GEAR = HG["gear_pitch_dia_mm"] / 2
FACE = HG["face_width_mm"]

# ── THE GATE ──────────────────────────────────────────────────────────────
# Three things are checked, not one, because each could drift on its own.
#
# 1. THE THRUST IS ONE FORCE. If these two ever stop being equal, the figure's
#    whole claim is void and it must not draw. This is also the check that
#    would catch somebody "fixing" what looks like a duplicated number.
if abs(WA_PINION - WA_GEAR) > 1e-6:
    raise SystemExit(
        f"THE AXIAL THRUST IS NOT ONE FORCE ANY MORE: countershaft says "
        f"{WA_PINION} N, auger shaft says {WA_GEAR} N. By action and reaction a "
        f"helical mesh applies the same axial force to both gears, so one of "
        f"the two scripts has changed its mind. This figure asserts they are "
        f"equal and must not draw until they are.")

# 2. EACH COUPLE IS ITS OWN FORCE TIMES ITS OWN ARM, recomputed here from the
#    geometry rather than taken on trust from the number beside it.
for name, wa, r, recorded in (("countershaft pinion", WA_PINION, R_PINION, M_PINION),
                              ("auger shaft wheel", WA_GEAR, R_GEAR, M_GEAR)):
    got = wa * r / 1000.0
    if abs(got - recorded) > 5e-3 * max(1.0, recorded):
        raise SystemExit(
            f"{name}: WA x r gives {got:.3f} N.m, params.json records "
            f"{recorded} N.m. Re-run the shaft script or fix the radius.")

# 3. THE RATIO IS THE ONE THE CALCULATION RECORDED. auger_shaft.py checks the
#    auger couple against the countershaft's per OPEN-QUESTIONS 48, and that
#    recorded ratio is what this figure's headline claim rests on.
want = next(c for c in REC["checks"] if "thrust couple exceeds" in c["label"])
ratio = M_GEAR / M_PINION
if abs(ratio - want["ratio"]) > 5e-3:
    raise SystemExit(
        f"couple ratio drifted: this figure computes {ratio:.4f}, "
        f"auger_shaft.json recorded {want['ratio']:.4f}")

# And the ratio should be the gear ratio, which is the figure's actual point.
gear_ratio = HG["gear_teeth"] / HG["pinion_teeth"]
if abs(ratio - gear_ratio) > 2e-3 * gear_ratio:
    raise SystemExit(
        f"the couple ratio {ratio:.4f} is no longer the gear ratio "
        f"{gear_ratio:.4f}. The figure claims these are the same thing.")

# ── the drawing ───────────────────────────────────────────────────────────
# THE REAL MESH, AT ITS REAL CENTRE DISTANCE, IN ONE PANEL. An earlier version
# drew the two gears in separate stacked panels sharing a y-limit. It was
# truthful and it was wasteful: the pinion panel was nine tenths empty, and
# nothing tied the two arms to the same point. Drawing the mesh as it actually
# sits puts both arms on the SAME pitch point, measured from their OWN shaft
# axes, so the comparison is made by the geometry rather than asserted by two
# numbers in two boxes.
CENTRE_DISTANCE = R_PINION + R_GEAR        # 54 + 264 = 318 mm, by definition
PITCH_Y = R_GEAR                           # where the two pitch circles touch
SHAFT_HALF = 330.0
ARROW_MM = 175.0

ps.apply(box=False)
fig, ax = plt.subplots(figsize=(5.5, 4.4))

# The two gear bodies share the same axial band, because that is what meshing
# means, so they need DIFFERENT FILLS or they read as one rectangle with a dot
# on it. They are the same steel family, one step apart.
for name, y_axis, r, wa, m, sign, fill in (
        ("auger shaft", 0.0, R_GEAR, WA_GEAR, M_GEAR, -1, ps.STEEL["200"]),
        ("countershaft", CENTRE_DISTANCE, R_PINION, WA_PINION, M_PINION, +1,
         ps.STEEL["400"])):
    ax.add_patch(plt.Rectangle((-FACE / 2, y_axis - r), FACE, 2 * r,
                               facecolor=fill, edgecolor=ps.INK,
                               lw=0.9, zorder=2))
    ax.plot([-SHAFT_HALF, SHAFT_HALF], [y_axis, y_axis], color=ps.INK,
            lw=0.8, ls=(0, (8, 3, 1, 3)), zorder=4)
    # the thrust, at the pitch point, along the axis. Opposite senses, because
    # a helical mesh pushes its two gears APART.
    x0 = sign * FACE / 2
    ax.annotate("", xy=(x0 + sign * ARROW_MM, PITCH_Y), xytext=(x0, PITCH_Y),
                arrowprops=dict(arrowstyle="-|>", lw=1.7, color=ps.ACCENT),
                zorder=6)
    ax.text(x0 + sign * (ARROW_MM + 12), PITCH_Y + (26 if sign > 0 else -30),
            f"$W_A$ = {wa:.1f} N", fontsize=8.5, color=ps.ACCENT,
            ha="right" if sign < 0 else "left", va="center")
    # the arm, from that shaft's own axis to the pitch point
    x_dim = sign * (FACE / 2 + 34)
    ax.annotate("", xy=(x_dim, PITCH_Y), xytext=(x_dim, y_axis),
                arrowprops=dict(arrowstyle="<|-|>", lw=0.9, color=ps.INK,
                                shrinkA=0, shrinkB=0), zorder=5)
    ax.text(x_dim + sign * 9, (PITCH_Y + y_axis) / 2,
            f"r = {r:.0f} mm", fontsize=8.5, color=ps.INK, rotation=90,
            ha="center", va="center")
    ax.text(-SHAFT_HALF, y_axis + 16, f"{name}", fontsize=9, color=ps.SUB,
            ha="left", va="bottom")
    ax.text(SHAFT_HALF, y_axis + 16, f"$M$ = {m:.2f} N$\\cdot$m", fontsize=9.5,
            color=ps.INK, ha="right", va="bottom")

ax.plot([0], [PITCH_Y], marker="o", ms=4, color=ps.INK, zorder=7)
ps.callout(ax, (0, PITCH_Y), (-150, PITCH_Y - 120),
           "the pitch point: both arms are measured to here, "
           "from their own shaft axis")

ax.set_xlim(-SHAFT_HALF - 30, SHAFT_HALF + 30)
ax.set_ylim(-R_GEAR - 60, CENTRE_DISTANCE + R_PINION + 60)
ax.set_aspect("equal")
ax.axis("off")
ps.note(ax, f"Drawn to scale at the true {CENTRE_DISTANCE:.0f} mm centre "
            f"distance. {HG['helix_angle_deg']:.0f} degree helix, "
            f"{FACE:.0f} mm face.", loc="lower right")

fig.tight_layout()
ps.save(fig, "fig_helical_thrust", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    The helical mesh's axial thrust is ONE force, {WA_GEAR:.1f} N on both")
print(f"    gears, but it acts at the pitch radius, so it applies "
      f"{M_PINION:.2f} N.m")
print(f"    to the countershaft and {M_GEAR:.2f} N.m to the auger shaft. The "
      f"{ratio:.2f}x")
print(f"    is the gear ratio, {HG['gear_teeth']}/{HG['pinion_teeth']} = "
      f"{gear_ratio:.3f}, because the pitch radii are in that ratio.")
print("    It is the largest single bending term at the auger shaft's gear")
print("    station, and it is the term a shaft calculation normally drops.")
print()
print(f"  GATED against auger_shaft.json: couple ratio {ratio:.4f} "
      f"matches the recorded {want['ratio']:.4f}")
