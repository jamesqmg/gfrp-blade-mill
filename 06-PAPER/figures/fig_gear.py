"""Figure slot 13: the spur gear pairs, all three tooth-load criteria on one axis.

WHAT IT SHOWS. Lecture 11 sizes a spur tooth against three separate failure
routes, and the design is only as good as the tightest of them:

    Lewis           beam strength of the tooth against the DESIGN tangential
                    load, which carries the 1.8 service factor
    Buckingham      static strength W_S against 1.5 times the DYNAMIC load W_D,
                    where W_D adds the load the tooth picks up from its own
                    inaccuracy and inertia at speed
    wear            limiting wear load W_W against the same dynamic load

They are three different questions with three different allowables, so a paper
that reports only the one it likes is not reporting the design. This figure puts
both meshes and all six checks on ONE newton axis, so the reader sees which
criterion governs and by how much, and sees that neither mesh is close on any of
them.

WHAT GOVERNS. Wear, on both meshes, since 2026-09-26. Until then the Lewis
capacity was pi times too low (spur_gear.py dropped the pi of P_c = pi m, lecture
11 slide 42) and Lewis read tightest at 2.38x; restored, it is 7.46x and the
Buckingham wear load, 3.64x on the reduction pinion, governs. The three criteria
are measured against DIFFERENT loads (Lewis against the design load with the
service factor in it, the Buckingham pair against the dynamic load), so a reader
scanning bar LENGTHS alone would pick the wrong one, which is why the requirement
is drawn as its own mark against each bar instead of being left to the caption.
The governing bar is chosen from the data, the smallest ratio, not named here.

WHY THE REDUCTION PINION AND NOT THE GEAR. Lewis form factor y rises with tooth
count, so on a pair cut with the same module, face width and material the pinion
is always the weaker member. The 18-tooth pinion is checked and the 54-tooth
gear is not, and that is the standard treatment rather than an omission.

Data: 03-CALCULATIONS/checks/spur_gear.json, written by spur_gear.py.
      02-SPEC/params.json for the geometry named in the panel labels.
Width: designed for 6.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_gear.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
REC = json.loads(
    (ROOT / "03-CALCULATIONS" / "checks" / "spur_gear.json").read_text())
_SPUR = json.loads((ROOT / "02-SPEC" / "params.json").read_text())["spur_gear"]


def spec(key):
    """params.json wraps a number with its status and source. Unwrap it."""
    node = _SPUR[key]
    return node["value"] if isinstance(node, dict) and "value" in node else node

# The six tooth-load checks, in newtons. The throughput check is in kg/h and the
# nip check has no scale, so neither belongs on this axis; both are elsewhere.
CRITERION = {
    "Lewis": "Lewis, beam strength\nagainst the design load",
    "static/1.5WD": "Buckingham static\nagainst 1.5 $W_D$",
    "wear/WD": "limiting wear load\nagainst $W_D$",
}
MESH = {
    "Reduction pair (pinion, weaker member)":
        f"Reduction pair, {spec('reduction_pinion_teeth')} on "
        f"{spec('reduction_gear_teeth')} teeth",
    "1:1 pair (either member, equal teeth)":
        f"Timing pair, {spec('oneone_pair_teeth')} on "
        f"{spec('oneone_pair_teeth')} teeth",
}

rows = []
for c in REC["checks"]:
    if c["unit"] != "N":
        continue
    mesh, crit = (p.strip() for p in c["label"].rsplit(":", 1))
    rows.append({"mesh": MESH[mesh], "crit": crit,
                 "capacity": c["value"], "required": c["allowable"],
                 "ratio": c["ratio"]})

meshes = list(MESH.values())
crits = list(CRITERION)
GOVERNING = min(rows, key=lambda r: r["ratio"])

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig, axes = plt.subplots(2, 1, figsize=(6.5, 4.3),
                         gridspec_kw={"hspace": 0.30})

for ax, mesh in zip(axes, meshes):
    mine = [r for r in rows if r["mesh"] == mesh]
    mine.sort(key=lambda r: crits.index(r["crit"]))
    for i, r in enumerate(mine):
        governs = r is GOVERNING
        ax.barh(i, r["capacity"] / 1e3, height=0.52,
                color=ps.STEEL["700"] if governs else ps.STEEL["400"],
                edgecolor=ps.INK, lw=0.5, zorder=3)
        # The REQUIREMENT, drawn as its own mark on the same bar. Bar length
        # alone ranks the capacities, which is the wrong ranking: what decides
        # the design is capacity OVER requirement, and the two criteria are
        # measured against different loads.
        ax.plot([r["required"] / 1e3] * 2, [i - 0.30, i + 0.30], color=ps.ACCENT,
                lw=1.6, solid_capstyle="butt", zorder=5)
        ax.text(r["capacity"] / 1e3 + 0.5, i, f"{r['ratio']:.2f}x", va="center",
                ha="left", fontsize=6.4,
                color=ps.INK if governs else ps.SUB)

    ax.set_yticks(range(len(mine)))
    ax.set_yticklabels([CRITERION[r["crit"]] for r in mine], fontsize=6.2)
    ax.set_ylim(len(mine) - 0.45, -0.55)
    # from the data: the largest capacity plus room for its ratio label. A fixed
    # 28.5 kN ran every bar off the axis once the Lewis pi was restored.
    ax.set_xlim(0, max(r["capacity"] for r in rows) / 1e3 * 1.12)
    ax.tick_params(labelsize=6.6)
    ax.set_title(mesh, loc="left", fontsize=7.0, color=ps.SUB, pad=5)

axes[-1].set_xlabel("Tooth load, kN", fontsize=7.6)
axes[0].tick_params(axis="x", which="both", labelbottom=False)

handles = [
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["700"], ec=ps.INK, lw=0.5),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["400"], ec=ps.INK, lw=0.5),
    plt.Line2D([], [], color=ps.ACCENT, lw=1.6),
]
fig.legend(handles, ["capacity, governing check", "capacity",
                     "what it must carry"],
           loc="upper center", bbox_to_anchor=(0.5, 0.075), ncol=3,
           fontsize=6.2, frameon=True, framealpha=1.0, edgecolor=ps.RULE,
           borderpad=0.5, columnspacing=1.6, handlelength=1.8)
fig.subplots_adjust(top=0.945, bottom=0.215)

ps.save(fig, "fig_gear", dpi=600)

for mesh in meshes:
    print(f"  {mesh}")
    for r in sorted([x for x in rows if x["mesh"] == mesh],
                    key=lambda r: crits.index(r["crit"])):
        print(f"    {r['crit']:14s} {r['capacity']:>10,.0f} N  against "
              f"{r['required']:>9,.0f} N   {r['ratio']:.2f}x")
print()
print("  CAPTION MUST CARRY:")
print(f"    - HEADLINE: {GOVERNING['crit']} governs, the {GOVERNING['mesh']} at "
      f"{GOVERNING['ratio']:.2f}x")
print("    - three criteria, three DIFFERENT allowables: Lewis is measured "
      "against the design load (service factor 1.8 included), the Buckingham "
      "pair against the dynamic load $W_D$")
print("    - so the shortest bar is NOT the tightest check; the red mark on "
      "each bar is what that bar has to carry")
print(f"    - module {spec('module_mm'):.0f} mm, face width "
      f"{spec('face_width_mm'):.0f} mm, {spec('pressure_angle_deg')} deg full "
      f"depth, {spec('material')}")
print("    - only the PINION is checked on the reduction pair: Lewis y rises "
      "with tooth count, so on a common module and face width the pinion is "
      "always the weaker member")
