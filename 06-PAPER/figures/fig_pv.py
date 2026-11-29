"""Figure slot 33: the hammer pivot bushing, against an allowable that is about MOTION, not pressure.

THE PROBLEM THIS FIGURE SOLVES. Khurmi gives no allowable-pressure table for a
lever pin. What he gives, on p.562, is the governing sentence: "the allowable
bearing pressure depends upon the amount of relative motion between the pin and
the lever." The allowables are then scattered through seven worked examples, and
when they are collected they order themselves by relative motion exactly as that
sentence says they should, from 3.5 N/mm2 for a rocker arm that oscillates under
load every engine cycle to 25 N/mm2 for a safety valve lever that essentially
never moves. The ladder rising to the right IS Khurmi's rule, drawn.

THE JOINT HAS TWO OPERATING STATES AND THEY ARE AT OPPOSITE CORNERS. The hammer
swings out the instant centrifugal force beats gravity, at 70 rev/min, which is
2.0 percent of running speed. All of the sliding happens at or below that speed,
where the pressure is 0.0089 N/mm2. Above it the hammer is pinned hard against
its own radius and does not move relative to its pin at all, at 22.57 N/mm2.
Maximum load and maximum motion never coincide, and the figure is drawn to make
that separation the thing a reader sees.

WHY IT IS NOT A CONVENTIONAL pV CHART. A pV chart multiplies pressure by sliding
velocity and compares the product against a limit. That is a WEAR criterion and
it presumes continuous sliding. This joint does not slide continuously, so its
pV product is near zero and a pV chart would report a comfortable pass while
saying nothing about the mode that actually governs, which is crushing of the
bush under a load that does not move. Drawing the allowable against the motion
condition instead is what the source actually supports.

THE HONEST PART, and the figure carries it rather than hiding it: 22.57 N/mm2
clears the 25 N/mm2 safety-valve figure by 1.11 and FAILS the 20 N/mm2 link-pin
figure at 0.89. That is a coin toss on the number alone. The argument is not the
number, it is that this joint's motion condition sits at the safety-valve end of
Khurmi's own ordering, and is if anything more static than it, because a safety
valve does lift. Both allowables are drawn so a reader can see the margin is
thin and judge the motion argument for themselves.

Data: 02-SPEC/params.json rotor block, written by scripts/sliding_bearing.py.
Pressure, swing-out speed and sliding pressure are all RECOMPUTED here from the
load, the pin and the bush geometry, and gated against what was published.

Width: designed for 5.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_pv.py
"""
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads((ROOT / "03-CALCULATIONS" / "checks"
                  / "sliding_bearing.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


G = 9.81
F_PIVOT = spec("rotor.pivot_load_N")
D_PIN = spec("rotor.pin_diameter_mm")
L_BEAR = spec("rotor.pivot_bearing_length_mm")
R_CG = spec("rotor.pivot_cg_radius_mm")
M_HAMMER = spec("rotor.hammer_mass_kg")
N_RUN = spec("rotor.speed_rpm")

AREA = D_PIN * L_BEAR
P_RUN = F_PIVOT / AREA
# The hammer swings out when centrifugal force beats gravity, so at the
# swing-out speed the pin sees exactly the hammer's weight.
OMEGA_OUT = math.sqrt(G / (R_CG / 1000.0))
N_OUT = OMEGA_OUT * 60.0 / (2 * math.pi)
P_SLIDE = M_HAMMER * G / AREA

# Khurmi's lever allowables, collected from his worked examples and ORDERED BY
# RELATIVE MOTION, which is the ordering p.562 says governs. Each row carries
# where it comes from, because the ordering is the argument.
LADDER = [
    ("rocker arm fulcrum,\nroller pin", "Art. 15.14", 3.5, 6.0,
     "continuous oscillation under load"),
    ("lever with roller\nand pin", "Ex. 15.13", 7.0, None, "moderate"),
    ("bell crank lever", "Ex. 15.9", 8.0, None, "moderate"),
    ("cranked lever,\nhand operated", "Ex. 15.7", 10.0, None, "occasional"),
    ("foot lever", "Ex. 15.8", 12.0, None, "occasional"),
    ("link pins", "Fig. 15.27", 20.0, None, "little relative motion"),
    ("lever safety valve", "Ex. 15.5", 25.0, None, "essentially none"),
]
P_ALLOW = LADDER[-1][2]        # 25, the basis actually adopted
P_STRICT = LADDER[-2][2]       # 20, the one it does not meet

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. The pressure is rebuilt from the geometry, not read as a result.
if abs(AREA - spec("rotor.pivot_bearing_area_mm2")) > 1e-6:
    raise SystemExit(
        f"bearing area: {D_PIN:.0f} x {L_BEAR:.0f} = {AREA:.0f} mm2 here, "
        f"params.json records {spec('rotor.pivot_bearing_area_mm2')}.")
for name, got, recorded in (
        ("bearing pressure, N/mm2", P_RUN,
         spec("rotor.pivot_bearing_pressure_N_per_mm2")),
        ("swing-out speed, rev/min", N_OUT,
         spec("rotor.pivot_swingout_speed_rpm")),
        ("pressure while sliding, N/mm2", P_SLIDE,
         spec("rotor.pivot_pressure_while_sliding_N_per_mm2"))):
    if abs(got - recorded) > 6e-3 * max(1e-6, abs(recorded)):
        raise SystemExit(
            f"{name}: this figure recomputes {got:.5f}, params.json records "
            f"{recorded}. Re-run 03-CALCULATIONS/scripts/sliding_bearing.py.")

# 2. The adopted allowable must still be the one the calculation cites, and
#    the check must still be the passing one. If the basis ever changes, the
#    whole argument of this figure changes with it.
want = next(c for c in REC["checks"] if "matching-motion allowable" in
            c["label"])
if abs(want["allowable"] - P_ALLOW) > 1e-9 or not want["ok"]:
    raise SystemExit(
        f"sliding_bearing.json now checks against {want['allowable']} N/mm2, "
        f"not the {P_ALLOW:.0f} N/mm2 lever safety valve figure this figure "
        f"draws as the basis.")

# 3. KHURMI'S LADDER MUST STILL BE MONOTONE. The figure's whole claim is that
#    his allowables order themselves by relative motion. If a transcription
#    slip broke that ordering, the picture would assert something false.
lows = [lo for _, _, lo, _, _ in LADDER]
if lows != sorted(lows):
    raise SystemExit(
        "the transcribed allowables are no longer monotone in motion order: "
        f"{lows}. Check them against Khurmi ch. 15 before drawing.")

# 4. THE THIN PART IS NOT ALLOWED TO GO QUIET. If a change ever makes the
#    joint clear the stricter figure too, the caption stops being true and
#    this figure should be redrawn without its hedge.
if P_RUN <= P_STRICT:
    raise SystemExit(
        f"the joint now clears the {P_STRICT:.0f} N/mm2 link-pin allowable at "
        f"{P_RUN:.2f} N/mm2. The caption's honest hedge is obsolete; rewrite "
        f"it rather than drawing the old one.")

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, ax = plt.subplots(figsize=(5.5, 4.4))

xs = list(range(len(LADDER)))

# Khurmi's ladder: allowable rising as relative motion falls
ax.step([x + 0.5 for x in xs] + [len(LADDER) - 0.5],
        [lo for _, _, lo, _, _ in LADDER] + [LADDER[-1][2]],
        where="pre", color=ps.STEEL["600"], lw=1.2, zorder=4)
for x, (name, src, lo, hi, motion) in zip(xs, LADDER):
    if hi is not None:
        ax.plot([x, x], [lo, hi], color=ps.STEEL["600"], lw=2.6,
                solid_capstyle="round", zorder=5)
    ax.plot([x], [lo], "o", ms=4.0, color=ps.STEEL["600"], zorder=6)
    # the last row's marker is where the operating point sits, so its
    # source label steps aside rather than being drawn under the diamond
    last = x == len(LADDER) - 1
    ax.text(x - (0.14 if last else 0), lo * 0.86, src, fontsize=5.8,
            color=ps.SUB, ha="right" if last else "center", va="top")

# everything under the ladder is allowed, for this joint's motion condition
ax.fill_between([x + 0.5 for x in [-1] + xs],
                [LADDER[0][2]] + [lo for _, _, lo, _, _ in LADDER],
                0.004, step="pre", color=ps.STEEL["200"], lw=0, zorder=1)

# the two operating states
ax.plot([len(LADDER) - 1], [P_RUN], "D", ms=6.5, color=ps.ACCENT, zorder=8)
ps.callout(ax, (len(LADDER) - 1, P_RUN), (len(LADDER) - 2.5, P_RUN * 1.75),
           f"running, {P_RUN:.2f} N/mm2, no relative motion", wrap=24,
           fontsize=6.6)
ax.plot([3.0], [P_SLIDE], "o", ms=6.0, color=ps.ACCENT, mfc="white",
        mew=1.6, zorder=8)
ps.callout(ax, (3.0, P_SLIDE), (4.6, P_SLIDE * 3.4),
           f"sliding, {P_SLIDE:.4f} N/mm2, only below "
           f"{N_OUT:.0f} rev/min", wrap=24, fontsize=6.6)

# the allowable it does NOT meet, drawn rather than left in a footnote
ax.axhline(P_STRICT, color=ps.WARM["soft"], lw=0.9, ls=(0, (4, 2)), zorder=3)
ax.text(-0.42, P_STRICT * 1.07, f"{P_STRICT:.0f}, link pins: not met",
        fontsize=6.4, color=ps.WARM["dark"], ha="left", va="bottom")

ax.set_xlim(-0.5, len(LADDER) - 0.5)
ax.set_ylim(0.004, 60)
ax.set_yscale("log")
ax.set_xticks(xs)
ax.set_xticklabels([n for n, _, _, _, _ in LADDER], fontsize=6.0,
                   rotation=28, ha="right", linespacing=1.15)
ax.set_ylabel(r"bearing pressure  [N/mm$^2$, logarithmic]")
ax.set_xlabel("relative motion between pin and lever, decreasing to the right"
              "\nKhurmi ch. 15, collected from his worked examples")
ax.grid(axis="y", color=ps.GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)
ps.note(ax, f"{D_PIN:.0f} mm pin, {L_BEAR:.0f} mm boss, "
            f"3 mm phosphor bronze bush", loc="lower left")

fig.subplots_adjust(top=0.985, bottom=0.30, left=0.125, right=0.98)
ps.save(fig, "fig_pv", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    Khurmi gives no allowable table for a lever pin, only the rule that")
print(f"    the allowable depends on the relative motion between pin and lever.")
print(f"    Collected from his worked examples, his figures order themselves by")
print(f"    exactly that, from {LADDER[0][2]:.1f} N/mm2 for a rocker arm that "
      f"oscillates under")
print(f"    load to {P_ALLOW:.0f} N/mm2 for a safety valve lever that "
      f"essentially never moves.")
print(f"    The pivot bushing has two operating states and they never coincide:")
print(f"    {P_RUN:.2f} N/mm2 with no relative motion above "
      f"{N_OUT:.0f} rev/min, and {P_SLIDE:.4f} N/mm2,")
print(f"    {P_RUN/P_SLIDE:,.0f} times lower, in the only regime where it "
      f"slides at all, which")
print(f"    is below {N_OUT/N_RUN*100:.1f} percent of running speed. It clears "
      f"the {P_ALLOW:.0f} N/mm2 safety")
print(f"    valve figure by {P_ALLOW/P_RUN:.2f} and does NOT clear the "
      f"{P_STRICT:.0f} N/mm2 link pin figure,")
print(f"    at {P_STRICT/P_RUN:.2f}. The defence is the motion condition, not "
      f"the margin.")
print()
print(f"  GATED against params.json and sliding_bearing.json: pressure "
      f"{P_RUN:.2f} N/mm2")
print(f"  rebuilt from {F_PIVOT:,.0f} N on {D_PIN:.0f} x {L_BEAR:.0f} mm, "
      f"swing-out {N_OUT:.1f} rev/min,")
print(f"  sliding pressure {P_SLIDE:.5f} N/mm2, and the ladder is monotone in "
      f"motion order.")
