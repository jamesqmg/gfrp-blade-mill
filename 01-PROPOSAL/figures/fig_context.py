"""Figure 1: the Philippine problem, at the scale that justifies the machine.

Panel (a) is the operating fleet, straight off the DOE register.
Panel (b) converts that fleet to blade composite and sets it against what one
mill actually processes, which is the honest defence of the design point.

Every number here is traceable. See 06-PAPER/motivation-evidence.md.
  fleet capacities and the pipeline .... doe2025wind (DOE, 30 Sept 2025)
  blade mass intensity ................. cooperman2021 Table 2, after liu2017
  throughput ........................... 02-SPEC/params.json duty.throughput

NOTE ON WHAT IS DELIBERATELY NOT PLOTTED. There is no commissioning-year axis
here. Per-plant commercial operation dates are not yet confirmed against a
primary source, and drawing a timeline would present unverified dates with the
same authority as the DOE capacities beside them. The cohort argument stays in
the prose until the COD sheet is obtained.
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import plotstyle as ps

ps.apply()
ps.set_out(pathlib.Path(__file__).parent)

ROOT = pathlib.Path(__file__).resolve().parents[2]
PARAMS = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
THROUGHPUT_KG_H = PARAMS["duty"]["throughput_kg_per_h"]["value"]
HOURS_PER_YEAR = 2000

# ── DOE register, Awarded Wind Projects as of 30 September 2025 ──────────────
FLEET = [("Burgos", 150.00), ("Caparispisan", 81.00), ("Pililla", 54.00),
         ("San Lorenzo", 54.00), ("Nabas", 36.00), ("Bangui I-II", 33.00),
         ("Bangui III", 18.90), ("Puerto Galera", 15.53)]
PIPELINE_MW = 90029.51

# Blade mass intensity, t/MW. Lower bound is the older constant ratio, upper is
# the Liu and Barlow 2 to 5 MW band, both reported in cooperman2021.
T_PER_MW_LO, T_PER_MW_HI = 10.00, 13.41

total_mw = sum(mw for _, mw in FLEET)
fleet_lo, fleet_hi = total_mw * T_PER_MW_LO, total_mw * T_PER_MW_HI
pipe_10 = PIPELINE_MW * 0.10 * T_PER_MW_HI
mill_year = THROUGHPUT_KG_H / 1000 * HOURS_PER_YEAR

fig, (axL, axR) = plt.subplots(1, 2, figsize=(6.6, 2.95))

# ── (a) the operating fleet ─────────────────────────────────────────────────
names = [n for n, _ in FLEET]
caps = [c for _, c in FLEET]
cols = [ps.ACCENT if n.startswith("Bangui") else ps.STEEL["600"] for n in names]
axL.bar(range(len(caps)), caps, color=cols, edgecolor=ps.INK,
        linewidth=ps.LW["frame"], width=0.7, zorder=3)
axL.set_xticks(range(len(names)))
axL.set_xticklabels(names, rotation=52, ha="right", fontsize=7.6)
axL.set_ylabel("installed capacity  [MW]")
axL.set_ylim(0, 168)
axL.set_title("(a)  Operating fleet", loc="left")
axL.text(0.97, 0.94, f"8 plants\n{total_mw:.2f} MW total",
         transform=axL.transAxes, ha="right", va="top", fontsize=8.6,
         color=ps.INK,
         bbox=dict(boxstyle="square,pad=0.42", facecolor="white",
                   edgecolor=ps.RULE, linewidth=ps.LW["frame"]))

# ── (b) inventory against what one machine does ─────────────────────────────
# Dot-and-range on a log axis, NOT bars. A bar encodes length from zero, and a
# log axis has no zero, so bars here would imply a comparison the scale cannot
# support. Point quantities get a marker, the one genuine range gets a span
# with end caps, and the two are visually distinct on purpose.
rows = [
    ("One mill,\none year", mill_year, None, ps.STEEL["700"]),
    ("Existing fleet,\nblade composite", fleet_lo, fleet_hi, ps.ACCENT),
    ("Awarded pipeline,\n10 % realised", pipe_10, None, ps.STEEL["700"]),
]
for i, (label, lo, hi, col) in enumerate(rows):
    if hi is None:
        axR.plot([lo], [i], marker="D", markersize=5.2, color=col,
                 markeredgecolor=ps.INK, markeredgewidth=ps.LW["frame"], zorder=4)
        axR.text(lo * 1.45, i, f"{lo:,.0f} t", va="center", ha="left",
                 fontsize=7.8, color=ps.INK)
    else:
        axR.plot([lo, hi], [i, i], color=col, lw=2.6, solid_capstyle="butt", zorder=3)
        for x in (lo, hi):
            axR.plot([x, x], [i - 0.13, i + 0.13], color=ps.INK,
                     lw=ps.LW["frame"], zorder=4)
        axR.text(hi * 1.45, i, f"{lo:,.0f} to {hi:,.0f} t", va="center",
                 ha="left", fontsize=7.8, color=ps.INK)

axR.set_yticks(range(len(rows)))
axR.set_yticklabels([r[0] for r in rows], fontsize=7.9, linespacing=1.35)
axR.set_ylim(-0.62, 2.62)
axR.set_xscale("log")
axR.set_xlim(200, 2.2e6)
axR.set_xlabel("mass of blade composite  [t]")
axR.set_title("(b)  Inventory against throughput", loc="left")
axR.grid(axis="x", which="major", color=ps.GRID, linewidth=0.5, zorder=0)
axR.set_axisbelow(True)

# The sizing argument, stated on the figure. Drawn on the baseline between the
# mill marker and the fleet span, which is the comparison it refers to.
yrs_lo, yrs_hi = fleet_lo / mill_year, fleet_hi / mill_year
axR.annotate("", xy=(fleet_lo, 0.52), xytext=(mill_year, 0.52),
             arrowprops=dict(arrowstyle="<->", color=ps.SUB,
                             linewidth=ps.LW["leader"], shrinkA=0, shrinkB=0))
axR.text(mill_year * 2.1, 0.62,
         f"{yrs_lo:.0f} to {yrs_hi:.0f} machine-years",
         fontsize=7.6, color=ps.SUB, style="italic", ha="left", va="bottom")

fig.tight_layout(w_pad=2.4)
ps.save(fig, "fig_context")
print(f"    fleet {total_mw:.2f} MW -> {fleet_lo:,.0f} to {fleet_hi:,.0f} t")
print(f"    mill  {mill_year:.0f} t/yr -> {yrs_lo:.1f} to {yrs_hi:.1f} machine-years")
