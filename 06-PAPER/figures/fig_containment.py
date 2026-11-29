"""Figure slot 41: the hazard, quantified, and the two numbers that must not be mixed.

WHAT IT SHOWS. The energy a released hammer actually carries, against what a
6 mm mild steel chamber wall can absorb by shearing a plug the size of the
hammer's end out of itself. Both are energies, both are computed, and the whole
containment argument is the comparison between them.

THE FINDING THAT MATTERS MOST IS THE SLIVER. The wall's ELASTIC capacity, the
energy stored in it at first yield, is 6.1 J. That is 0.74 percent of what
arrives. It is drawn to scale and it is almost invisible, which is the point:
containment here is a PLASTIC event or it is nothing, and any argument that
reasons from stresses and a factor of safety on yield is answering a different
question. A finite element stress study of this wall, which exists as S3, is
what establishes that 0.74 percent rather than what establishes containment.

THE SECOND FINDING IS THAT THE PROJECT CARRIES TWO DIFFERENT ENERGIES FOR THE
SAME EVENT, AND ONE OF THEM FAILS. params.json's hazard register quotes the
released hammer at the ROTOR TIP SPEED, which treats the whole hammer mass as
travelling at the tip. It does not: a hammer pivoting on its pin has its mass
centred at the cg radius, so its kinetic energy is the translation of its cg
plus its spin about its own centre. The register's figure is therefore an upper
bound rather than the case, and it is a bound the 6 mm wall does NOT survive.
Both are drawn. Mixing them would either overstate the hazard or, far worse,
quote the register's number and the study's verdict in the same sentence.

WHY COLUMNS RATHER THAN A LOG LADDER. The quantities span two decades, so a log
axis would make them all legible and would destroy the only two comparisons that
matter: whether one column clears a line, and how small the elastic part is
against the whole. Both of those are RATIOS OF LENGTHS, which a linear axis
preserves and a log axis does not. SPRINT-PLAN's deferred item 1 is about six
horizontal bar charts in the same steel ramp reading as one picture; this is a
vertical comparison against a capacity line and is not that family.

Data: 05-CAD/exports/studies/S3_chamber_wall.json, written by
studies/S3_chamber_wall.py, plus 02-SPEC/params.json for the hammer and rotor.
The tip-speed bound is recomputed here from the published mass and tip speed.

Width: designed for 6.5 in placement. The register said 5.5 in when this
slot was a single hazard number; it carries three energies and a capacity
line and needs the width to label them without a leader crossing a bar.

Run:  .venv/bin/python 06-PAPER/figures/fig_containment.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
S3 = json.loads((ROOT / "05-CAD" / "exports" / "studies"
                 / "S3_chamber_wall.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


KE_CG = S3["ke_J"]
KE_SPIN = S3["ke_spin_J"]
KE_TOTAL = KE_CG + KE_SPIN
PLUG = S3["plug_J"]
ELASTIC = S3["elastic_J"]
SHARE = S3["share"]
MARGIN = S3["margin_with_spin"]

M_HAMMER = spec("rotor.hammer_mass_kg")
V_TIP = spec("rotor.tip_speed_m_per_s")
WALL_MM = spec("chamber.wall_thickness_mm")
KE_TIP_BOUND = 0.5 * M_HAMMER * V_TIP ** 2      # the hazard register's figure

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. The margin drawn must be the margin S3 published, rebuilt from its own
#    energies rather than copied.
if abs(PLUG / KE_TOTAL - MARGIN) > 5e-3 * MARGIN:
    raise SystemExit(
        f"margin: {PLUG:.1f} J over {KE_TOTAL:.1f} J is "
        f"{PLUG/KE_TOTAL:.4f}, S3_chamber_wall.json records {MARGIN:.4f}.")
if abs(ELASTIC / KE_CG - SHARE) > 5e-3 * SHARE:
    raise SystemExit(
        f"elastic share: {ELASTIC:.3f} J over {KE_CG:.1f} J is "
        f"{ELASTIC/KE_CG:.5f}, S3 records {SHARE:.5f}.")
if not S3["passed"]:
    raise SystemExit("S3_chamber_wall.json says the containment case FAILED.")

# 2. THE SPIN MUST STILL BE COUNTED. OPEN-QUESTIONS 72 is the decision to keep
#    6 mm on a 1.14x margin that INCLUDES the released hammer's spin. If a
#    re-run ever dropped the spin term the margin would read 1.20x and the
#    figure would be quoting a decision made on different evidence.
if KE_SPIN <= 0:
    raise SystemExit(
        "the released hammer's spin energy is zero or missing. OQ72 was "
        "decided on the margin WITH spin; do not draw the margin without it.")

# 3. THE ELASTIC CAPACITY MUST STILL BE NEGLIGIBLE, because that is the
#    figure's headline. If a thicker wall or a stiffener ever made it
#    material, this becomes a different argument and needs a different figure.
if SHARE > 0.05:
    raise SystemExit(
        f"the wall now stores {SHARE:.1%} of the hammer's energy elastically. "
        f"Containment is no longer purely plastic and this figure's headline "
        f"is wrong.")

# 4. THE TWO ENERGIES MUST STILL DISAGREE IN THE WAY THE FIGURE SAYS: the
#    register's bound above the plug capacity, the real case below it. If they
#    ever fell on the same side the second finding would evaporate.
if not (KE_TOTAL < PLUG < KE_TIP_BOUND):
    raise SystemExit(
        f"the ordering this figure is built on has changed: real case "
        f"{KE_TOTAL:.0f} J, plug capacity {PLUG:.0f} J, tip-speed bound "
        f"{KE_TIP_BOUND:.0f} J. The figure asserts the capacity sits between "
        f"them.")

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, ax = plt.subplots(figsize=(6.5, 4.3))

W = 0.56
x_real, x_cap, x_bound = 0.0, 1.15, 2.30

# 1. the released hammer, as it actually leaves
ax.bar(x_real, KE_CG, width=W, color=ps.STEEL["700"], edgecolor=ps.INK,
       lw=0.7, zorder=4)
ax.bar(x_real, KE_SPIN, width=W, bottom=KE_CG, color=ps.STEEL["500"],
       edgecolor=ps.INK, lw=0.7, zorder=4)
ax.text(x_real, KE_TOTAL + 34, f"{KE_TOTAL:.0f} J", fontsize=8.0,
        color=ps.INK, ha="center", va="bottom")
ax.text(x_real, KE_CG * 0.34, f"cg translation\n{KE_CG:.0f} J", fontsize=6.4,
        color=ps.text_on(ps.STEEL["700"]), ha="center", va="center",
        linespacing=1.25, zorder=6)
ps.callout(ax, (x_real + W / 2 - 0.04, KE_CG + KE_SPIN / 2),
           (x_real + 0.40, PLUG * 1.18),
           f"spin about its own centre, {KE_SPIN:.1f} J", wrap=18,
           fontsize=6.6)

# 2. what the wall can take, with its elastic part to scale
ax.bar(x_cap, PLUG, width=W, color="white", edgecolor=ps.ACCENT, lw=1.3,
       hatch="///", zorder=3)
ax.bar(x_cap, ELASTIC, width=W, color=ps.INK, edgecolor=ps.INK, lw=0.7,
       zorder=5)
ax.text(x_cap, PLUG + 34, f"{PLUG:.0f} J", fontsize=8.0, color=ps.ACCENT,
        ha="center", va="bottom")
ps.callout(ax, (x_cap - W / 2 + 0.05, ELASTIC), (x_cap + 0.46, KE_TIP_BOUND * 0.80),
           f"elastic, to first yield: {ELASTIC:.1f} J, {SHARE*100:.2f} percent",
           wrap=18, fontsize=6.6)

# 3. the hazard register's bound
ax.bar(x_bound, KE_TIP_BOUND, width=W, color=ps.WARM["pale"],
       edgecolor=ps.WARM["dark"], lw=0.9, zorder=4)
ax.text(x_bound, KE_TIP_BOUND + 34, f"{KE_TIP_BOUND:.0f} J", fontsize=8.0,
        color=ps.WARM["dark"], ha="center", va="bottom")

ax.axhline(PLUG, color=ps.ACCENT, lw=1.1, ls=(0, (4, 2)), zorder=6)
ax.text(-0.60, PLUG + 24, f"capacity, {MARGIN:.2f}x the real case",
        fontsize=7.0, color=ps.ACCENT, ha="left", va="bottom")

ax.set_xticks([x_real, x_cap, x_bound])
ax.set_xticklabels(["released hammer,\nas it leaves the pin",
                    f"{WALL_MM:.0f} mm wall,\nplug shear capacity",
                    "hazard register's\ntip-speed bound"],
                   fontsize=6.8, linespacing=1.3)
ax.tick_params(axis="x", length=0)
ax.set_xlim(-0.66, 2.92)
ax.set_ylim(0, KE_TIP_BOUND * 1.20)
ax.set_ylabel("energy  [J]")
ax.grid(axis="y", color=ps.GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)
ps.note(ax, f"hammer {M_HAMMER} kg at {spec('rotor.speed_rpm'):,.0f} rev/min",
        loc="upper left")

fig.subplots_adjust(top=0.98, bottom=0.145, left=0.13, right=0.98)
ps.save(fig, "fig_containment", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    A hammer that loses its pin leaves at its centre of gravity, "
      f"carrying")
print(f"    {KE_CG:.0f} J of translation and {KE_SPIN:.1f} J of spin about its "
      f"own centre, {KE_TOTAL:.0f} J in all.")
print(f"    The {WALL_MM:.0f} mm wall stops it only by shearing a plug the size "
      f"of the hammer's end")
print(f"    out of itself, which takes {PLUG:.0f} J, so the containment margin "
      f"is {MARGIN:.2f}x. THE")
print(f"    WALL'S ELASTIC CAPACITY IS {ELASTIC:.1f} J, "
      f"{SHARE*100:.2f} PERCENT OF WHAT ARRIVES, drawn")
print(f"    here to scale: containment is a plastic event or it is nothing, "
      f"and a")
print(f"    stress-and-factor-of-safety argument answers a different question.")
print(f"    The third column is the {KE_TIP_BOUND:,.0f} J the hazard register "
      f"quotes, which assumes")
print(f"    the whole hammer mass travels at the ROTOR TIP speed. It does not, "
      f"so")
print(f"    that is an upper bound and not the case, and it is a bound this "
      f"wall")
print(f"    does not survive, at {PLUG/KE_TIP_BOUND:.2f}x. The two must not be "
      f"quoted in one sentence.")
print()
print(f"  GATED against S3_chamber_wall.json: margin {PLUG/KE_TOTAL:.4f} and "
      f"elastic share")
print(f"  {ELASTIC/KE_CG:.5f} both rebuilt from its own energies, spin counted "
      f"per OQ72, and the")
print(f"  plug capacity still sits between the real case and the register's "
      f"bound.")
