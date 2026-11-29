"""Figure slot 30: the rope end is load bearing, and 81 percent is where it stops being a free choice.

WHAT IT SHOWS. The sack hoist's factor of safety against the three load cases,
plotted as a function of the END FASTENER's efficiency, with the five fastenings
Khurmi Table 20.13 lists marked on the axis and the Table 20.11 requirement of 7
drawn across. The rope on its own clears the requirement by 24 percent on the
governing case. The fastener is what spends that margin, and one of the five
standard fastenings spends all of it.

THE FINDING. On an 8.67 margin the rope end looks like a free choice, and it is
not. Three bolt wire clamps at 75 percent give 6.50 and FAIL. The threshold sits
at 80.7 percent, which is between the two cheapest rows of the table, so the
choice is forced rather than preferred: the 75 percent fastening is the one a
workshop reaches for by default, and the drawing therefore has to say which
fastening is required rather than leaving it to the fitter.

WHY THE THREE CASES ARE ALL DRAWN. Because which one governs is itself a
result. Starting governs, not normal working, since the starting impact doubles
the direct load while the bending term does not move. The three lines make that
ordering visible in one look, and they make the point that the gap between the
cases is small next to the gap the fastener opens.

WHY A THRESHOLD CHART AND NOT A TWO-BAR COMPARISON. Two bars would say 7.37
passes and 6.50 fails. They would not say WHERE the boundary is, and the
boundary is the transferable part: any fastening under 80.7 percent is excluded
on this hoist, including ones not in the table. The crossing is the figure.

Data: 02-SPEC/params.json, written by scripts/wire_rope.py. The three effective
loads are rebuilt here from the published loads rather than copied as factors,
and every one of the three is gated against wire_rope.json.

DECLARED, and it is declared in wire-rope.md too: the acceleration time of 1.0 s
that sets Wa. It is not a params key because nothing else needs it. Wa is 7.6 N
against a 1,207 N bending load, so it cannot move a verdict, which is what the
declaration is for.

Width: designed for 5.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_rope_fastening.py
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads(
    (ROOT / "03-CALCULATIONS" / "checks" / "wire_rope.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


G = 9.81
T_ACCEL = 1.0                       # s, declared. See the docstring.
FOS_TABLE = 7.0                     # Khurmi Table 20.11, small hoists

F_BREAK = spec("hoist.breaking_load_N")
W_BEND = spec("hoist.bending_load_N")
W_START = spec("hoist.starting_impact_load_N")
M_SACK = spec("hoist.sack_mass_kg")
M_CARRIER = spec("hoist.carrier_allowance_kg")
V_HOIST = spec("hoist.hoist_speed_m_per_s")

W_DEAD = (M_SACK + M_CARRIER) * G
# The rope's own weight, recovered from the published starting impact rather
# than recomputed from Table 20.7's coefficient, so the two cannot drift apart:
# a taut rope at start gives Wst = 2(W + w).
W_ROPE = W_START / 2.0 - W_DEAD
W_ACCEL = (W_DEAD + W_ROPE) / G * (V_HOIST / T_ACCEL)

CASES = [
    ("normal working", W_DEAD + W_ROPE + W_BEND, "normal working",
     ps.STEEL["500"], (0, (5, 2))),
    ("accelerating", W_DEAD + W_ROPE + W_BEND + W_ACCEL, "accelerating",
     ps.STEEL["600"], (0, (1, 1.6))),
    ("starting", W_START + W_BEND, "starting, governing", ps.INK, "-"),
]
FOS = {name: F_BREAK / load for name, load, _, _, _ in CASES}
FOS_GOV = min(FOS.values())
GOVERNING = min(FOS, key=FOS.get)

# Khurmi Table 20.13, p.749, transcribed in full. The paper reproduces the
# table; the figure marks the same five rows so a reader can match them.
FASTENERS = [
    ("three bolt wire clamps", 0.75),
    ("regular thimble with clips", 0.85),
    ("special offset thimble with clips", 0.90),
    ("thimble, four or five tucks", 0.90),
    ("wire rope socket with zinc", 1.00),
]
SPECIFIED = 0.85
EXCLUDED = 0.75
ETA_MIN = FOS_TABLE / FOS_GOV

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. The three cases this figure rebuilds must be the three the calculation
#    published. If the rope, the sheave or the sack changes, this fails loudly
#    rather than drawing a stale chart.
for label, key in (("normal working", "normal working FoS meets Table 20.11"),
                   ("starting", "starting FoS meets Table 20.11"),
                   ("accelerating", "accelerating FoS meets Table 20.11")):
    want = next(c for c in REC["checks"] if c["label"] == key)
    got = FOS[label]
    if abs(got - want["value"]) > 5e-3 * want["value"]:
        raise SystemExit(
            f"{label}: this figure rebuilds FoS = {got:.4f} from the published "
            f"loads, wire_rope.json records {want['value']:.4f}. Re-run "
            f"03-CALCULATIONS/scripts/wire_rope.py before drawing.")

# 2. The governing case must still be starting. The figure says so in words.
if GOVERNING != "starting" or spec("hoist.governing_case") != "starting":
    raise SystemExit(
        f"the governing case is now {GOVERNING}, not starting. This figure "
        f"labels one line 'governing' and that label would be wrong.")

# 3. The specified fastening must clear, and the excluded one must not. This
#    is the figure's entire claim and it must not be asserted from memory.
want = next(c for c in REC["checks"]
            if "specified 85 percent fastener" in c["label"])
if abs(SPECIFIED * FOS_GOV - want["value"]) > 5e-3 * want["value"]:
    raise SystemExit(
        f"the 85 percent fastening gives {SPECIFIED * FOS_GOV:.4f} here and "
        f"{want['value']:.4f} in wire_rope.json.")
if SPECIFIED * FOS_GOV < FOS_TABLE:
    raise SystemExit("the SPECIFIED fastening no longer clears FoS 7.")
if EXCLUDED * FOS_GOV >= FOS_TABLE:
    raise SystemExit(
        f"the 75 percent fastening now PASSES at {EXCLUDED * FOS_GOV:.2f}. The "
        f"fastener is no longer load bearing, so this figure has no finding "
        f"and wire-rope.md section 6 needs rewriting before it is redrawn.")

# 4. The threshold must fall BETWEEN two rows of Table 20.13, or the chart's
#    point (the choice is forced, not preferred) is not true any more.
if not (EXCLUDED < ETA_MIN < SPECIFIED):
    raise SystemExit(
        f"the threshold is at {ETA_MIN:.3f}, no longer between the 75 and 85 "
        f"percent rows of Table 20.13.")

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, ax = plt.subplots(figsize=(5.5, 4.3))

eta = np.linspace(0.70, 1.02, 400)

# the region that fails, as a region rather than as a sentence
ax.axhspan(0, FOS_TABLE, color=ps.WARM["pale"], alpha=0.55, lw=0, zorder=1)
ax.axhline(FOS_TABLE, color=ps.ACCENT, lw=1.1, zorder=4)
ax.text(101.3, FOS_TABLE - 0.32, f"Table 20.11 requires {FOS_TABLE:.0f}",
        fontsize=7.2, color=ps.ACCENT, ha="right", va="top")

for name, load, label, colour, dash in CASES:
    ax.plot(eta * 100, FOS[name] * eta, color=colour, lw=1.7 if dash == "-"
            else 1.1, ls=dash, zorder=5, label=label)

# where the governing line crosses the requirement: the transferable number
ax.plot([ETA_MIN * 100], [FOS_TABLE], marker="o", ms=4.4, color=ps.ACCENT,
        zorder=7)
ax.plot([ETA_MIN * 100, ETA_MIN * 100], [0, FOS_TABLE], color=ps.ACCENT,
        lw=0.8, ls=(0, (2, 2)), zorder=4)
ps.callout(ax, (ETA_MIN * 100, FOS_TABLE),
           (ETA_MIN * 100 + 9.5, FOS_TABLE - 1.9),
           f"{ETA_MIN*100:.1f} percent", wrap=None, fontsize=7.6,
           color=ps.ACCENT)

# the two rows of Table 20.13 that decide the matter
for e, marker in ((EXCLUDED, "X"), (SPECIFIED, "o")):
    ax.plot([e * 100], [FOS_GOV * e], marker=marker, ms=6.0,
            color=ps.INK, mfc=ps.ACCENT if marker == "X" else "white",
            mew=1.4, zorder=8)
    # the failing point is labelled BELOW its marker, so neither label
    # crosses the requirement line it is being compared against
    above = FOS_GOV * e >= FOS_TABLE
    ax.text(e * 100, FOS_GOV * e + (0.34 if above else -0.34),
            f"{FOS_GOV*e:.2f}", fontsize=7.6, color=ps.INK,
            ha="center", va="bottom" if above else "top")

# Table 20.13 as a second axis: the fastenings are categories, not a legend
ticks, names = [], []
for name, e in FASTENERS:
    if e * 100 in ticks:
        names[ticks.index(e * 100)] += "\nand " + name
        continue
    ticks.append(e * 100)
    names.append(name)
axt = ax.secondary_xaxis("top")
axt.set_xticks(ticks)
axt.set_xticklabels(names, fontsize=6.0, rotation=32, ha="left",
                    color=ps.SUB, linespacing=1.15)
axt.tick_params(axis="x", length=3, color=ps.RULE)
for x in ticks:
    ax.axvline(x, color=ps.GRID, lw=0.6, zorder=2)

ax.set_xlim(70, 102)
ax.set_ylim(0, max(FOS.values()) * 1.02 + 0.4)
ax.set_xlabel("end fastener efficiency, Khurmi Table 20.13  [percent]")
ax.set_ylabel("factor of safety on the breaking load")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.155), ncol=3,
          fontsize=6.6, frameon=True, framealpha=1.0, edgecolor=ps.RULE,
          borderpad=0.6, columnspacing=1.6, handlelength=2.4)
ps.note(ax, f"6 x 19 rope, 6 mm, on a {spec('hoist.sheave_diameter_mm'):.0f} mm "
            f"sheave", loc="lower right")

fig.subplots_adjust(top=0.80, bottom=0.235, left=0.115, right=0.975)
ps.save(fig, "fig_rope_fastening", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    The rope end is load bearing on this hoist, which an "
      f"{FOS_GOV:.2f} margin")
print(f"    disguises. Factor of safety falls with fastener efficiency, so the")
print(f"    Table 20.11 requirement of {FOS_TABLE:.0f} is met only above "
      f"{ETA_MIN*100:.1f} percent efficiency.")
print(f"    Three bolt wire clamps, {EXCLUDED:.0%}, give "
      f"{FOS_GOV*EXCLUDED:.2f} and are EXCLUDED; a regular")
print(f"    thimble with clips, {SPECIFIED:.0%}, gives {FOS_GOV*SPECIFIED:.2f} "
      f"and is the cheapest row of")
print(f"    Table 20.13 that works. The threshold falls between those two rows,")
print(f"    so the fastening is a REQUIREMENT the drawing must state, not a")
print(f"    preference: 75 percent is what a workshop reaches for by default.")
print(f"    Starting governs, not normal working, because the starting impact")
print(f"    doubles the direct load while the bending term does not move.")
print()
print(f"  GATED against wire_rope.json: normal {FOS['normal working']:.4f}, "
      f"starting {FOS['starting']:.4f},")
print(f"  accelerating {FOS['accelerating']:.4f}, 85 percent fastening "
      f"{FOS_GOV*SPECIFIED:.4f},")
print(f"  and the {ETA_MIN*100:.1f} percent threshold still falls between "
      f"Table 20.13's two cheapest rows.")
