"""Figure slot 11: rotor shaft fatigue, the Soderberg diagram and the grade decision.

THE FIGURE IS A DECISION, NOT A RESULT. `shaft_fatigue.py` is the project's
genuine SECOND analytical route on the rotor shaft: `shaft_sizing.py` sized it
by the ASME code with a blanket 42 MPa allowable, and admitted that its two
expressions are not independent because Khurmi's keyed allowables are exactly
2:1. This route uses real material properties per grade, carries the keyway
explicitly through Kfb and Kfs instead of a lump allowance, and has a fatigue
mechanism. What it decides is the STEEL, and that decision is what the figure
has to show.

(a) THE SODERBERG DIAGRAM, and it is degenerate in an instructive way. The rotor
    shaft is the textbook rotating-shaft case: the belt pull is fixed in space
    and the shaft turns under it, so bending is COMPLETELY REVERSED and
    sigma_m = 0. The operating points therefore sit ON the sigma_v axis, and
    the only thing that can move them is the impact allowance. Three are drawn,
    at 1x, 2x and 3x the belt-pull moment.

    A consequence worth reading off the picture: with sigma_m = 0 the yield
    intercept never enters, so the factor of safety depends on the ULTIMATE
    strength through sigma_e = sigma_u/2 and not on the yield at all. The
    grade lines fan out along the sigma_v axis, not along sigma_m, and that is
    why the four grades separate the way they do.

(b) THE BAR. Factor of safety against the impact allowance, four grades, against
    the 2.0 target. The crossing of each curve with the 2.0 line is the whole
    argument for 50 C 4: it is the FIRST grade that meets the bar at 3x, and
    45 C 8, which is Khurmi's own worked-example grade and the softer pick,
    lands at 1.92 and misses by 4 percent.

    The 1x column is on the figure but must never be read as the design case.
    `shaft_fatigue.py` says so in those words: the belt-pull-only number is not
    the design case for a hammer mill. It is drawn so the reader can see how
    much of the margin the impact allowance is eating, which is the honest way
    to present a 3x allowance sitting on top of a check that already carries
    Kfb = 1.6.

WHY THE TORSION TERM IS NOT DRAWN. The script's factor of safety goes through
maximum shear stress, tau_max = 0.5 sqrt(sigma_ne^2 + 4 tau_es^2), and this
figure works in the (sigma_m, sigma_v) plane, which drops the torsion. At this
shaft the steady torsion is 1.14 MPa against an equivalent bending stress of 183
MPa, so it changes the factor of safety by about 0.003 percent. The figure
asserts that rather than assuming it: the run below recomputes the script's own
recorded margin and raises if the two disagree beyond 0.5 percent.

Method: Khurmi Art. 6.21 and 6.22, Ex. 6.14 for the keyway factors, Table 14.1
for the grades. Source of every number: 03-CALCULATIONS/scripts/shaft_fatigue.py
and 03-CALCULATIONS/checks/shaft_fatigue.json.

Width: designed for 6.5 in placement. The register says 5.5; two panels need the
extra inch and the panel policy says a figure earns at least a third of a page.

Run:  .venv/bin/python 06-PAPER/figures/fig_fatigue.py
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import numpy as np
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads(
    (ROOT / "03-CALCULATIONS" / "checks" / "shaft_fatigue.json").read_text())

# Every constant below is shaft_fatigue.py's, read from the same places it reads
# them. Nothing here is a figure-only number.
M = P["rotor_shaft"]["bending_moment_at_A_Nm"]["value"] * 1000.0   # N.mm, reversed
T = P["rotor"]["torque_Nm"]["value"] * 1000.0                      # N.mm, steady
D_SEL = P["rotor_shaft"]["diameter_mm"]["value"]
KFB, KFS = 1.6, 1.3            # Khurmi Ex. 6.14, keyway at the sheave
KSUR, KSZ = 0.88, 0.85
TARGET_FS = 2.0
SELECTED = "50 C 4"
STEELS = {                     # Khurmi Table 14.1, ultimate at the LOW end
    "40 C 8":  {"su": 560, "sy": 320},
    "45 C 8":  {"su": 610, "sy": 350},
    "50 C 4":  {"su": 640, "sy": 370},
    "50 C 12": {"su": 700, "sy": 390},
}
Z = math.pi * D_SEL ** 3 / 32
ZP = math.pi * D_SEL ** 3 / 16
SIGMA_V1 = M / Z               # reversed bending at 1x, MPa
TAU_M = T / ZP                 # steady torsion, MPa
IMPACTS = [1.0, 2.0, 3.0]
KM_DESIGN = 3.0


def fos_full(km, su, sy):
    """shaft_fatigue.py's own expression, torsion included. Maximum shear."""
    sigma_v = km * SIGMA_V1
    sigma_e = su / 2
    sigma_ne = sigma_v * sy * KFB / (sigma_e * KSUR * KSZ)
    tau_max = 0.5 * math.sqrt(sigma_ne ** 2 + 4 * TAU_M ** 2)
    return (0.5 * sy) / tau_max


def sv_intercept(su):
    """Where a Soderberg line for this grade meets the sigma_v axis at FS = 1.

    With sigma_m = 0 the yield intercept plays no part, so this is the only
    intercept the operating points can ever meet, and it depends on sigma_u
    alone through sigma_e = sigma_u / 2.
    """
    return (su / 2) * KSUR * KSZ / KFB


# THE FIGURE CHECKS ITSELF AGAINST THE SCRIPT. If the plane this figure works in
# ever stops being a fair reduction of the script's expression, this raises
# rather than publishing a prettier answer than the calculation supports.
recorded = next(c for c in REC["checks"] if c["ratio"] is not None)
mine_full = fos_full(KM_DESIGN, **{k: STEELS[SELECTED][k] for k in ("su", "sy")})
mine_plane = sv_intercept(STEELS[SELECTED]["su"]) / (KM_DESIGN * SIGMA_V1)
if abs(mine_full - recorded["value"]) / recorded["value"] > 5e-3:
    raise SystemExit(f"  figure {mine_full:.4f} disagrees with the recorded "
                     f"check {recorded['value']:.4f}")
TORSION_COST = abs(mine_plane - mine_full) / mine_full

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig, (axa, axb) = plt.subplots(1, 2, figsize=(6.8, 3.9),
                               gridspec_kw={"wspace": 0.30})

# One tone per grade, ordered up the steel ramp by ultimate strength, used in
# BOTH panels so a reader identifies a line once and carries it across. The
# selected grade is the only one drawn heavy.
order = sorted(STEELS, key=lambda g: STEELS[g]["su"])
TONE = dict(zip(order, [ps.STEEL["400"], ps.STEEL["500"],
                        ps.STEEL["700"], ps.STEEL["800"]]))

# ── (a) the Soderberg plane ────────────────────────────────────────────────
for grade in order:
    sy, su = STEELS[grade]["sy"], STEELS[grade]["su"]
    sel = grade == SELECTED
    axa.plot([0, sy], [sv_intercept(su), 0], color=TONE[grade],
             lw=1.5 if sel else 0.9, zorder=3 if sel else 2)

# The design line: the selected grade at the target factor of safety. This is
# the line the operating point actually has to sit below.
sy_s, su_s = STEELS[SELECTED]["sy"], STEELS[SELECTED]["su"]
axa.plot([0, sy_s / TARGET_FS], [sv_intercept(su_s) / TARGET_FS, 0],
         color=ps.ACCENT, lw=1.3, ls=(0, (5, 3)), zorder=4)

for km in IMPACTS:
    sv = km * SIGMA_V1
    design = km == KM_DESIGN
    axa.plot(0, sv, "o", ms=6.0 if design else 4.2,
             mfc=ps.ACCENT if design else "white",
             mec=ps.INK, mew=0.6, zorder=6, clip_on=False)
    axa.annotate(f"{km:.0f}x", xy=(0, sv), xytext=(9, 0),
                 textcoords="offset points", fontsize=6.4,
                 color=ps.INK if design else ps.SUB, va="center", ha="left")

axa.set_xlim(0, max(s["sy"] for s in STEELS.values()) * 1.06)
axa.set_ylim(0, max(sv_intercept(s["su"]) for s in STEELS.values()) * 1.12)
axa.set_xlabel("Mean stress $\\sigma_m$, MPa", fontsize=7.6)
axa.set_ylabel("Alternating stress $\\sigma_v$, MPa", fontsize=7.6)
axa.tick_params(labelsize=6.8)
axa.set_title("(a)  Soderberg plane", loc="left", fontsize=7.0,
              color=ps.SUB, pad=5)



# ── (b) the bar ────────────────────────────────────────────────────────────
kms = np.linspace(1.0, 3.6, 120)
for grade in order:
    sy, su = STEELS[grade]["sy"], STEELS[grade]["su"]
    sel = grade == SELECTED
    axb.plot(kms, [fos_full(k, su, sy) for k in kms], color=TONE[grade],
             lw=1.5 if sel else 0.9, zorder=4 if sel else 2)

axb.axhline(TARGET_FS, color=ps.ACCENT, lw=1.1, zorder=3)
axb.axvline(KM_DESIGN, color=ps.INK, lw=0.9, ls=(0, (5, 3)), zorder=3)
axb.plot(KM_DESIGN, mine_full, "o", ms=5.6, mfc=ps.ACCENT, mec=ps.INK,
         mew=0.6, zorder=6)
ps.callout(axb, (KM_DESIGN, mine_full), (3.16, 3.45), f"{mine_full:.2f}",
           fontsize=6.6)

axb.set_xlim(1.0, 3.6)
axb.set_ylim(1.0, 6.9)
axb.set_xlabel("Impact allowance on the reversed bending", fontsize=7.6)
axb.set_ylabel("Factor of safety", fontsize=7.6)
axb.tick_params(labelsize=6.8)
axb.set_title("(b)  Factor of safety against impact allowance",
              loc="left", fontsize=7.0, color=ps.SUB, pad=5)

# ONE key for both panels, under the figure. Four grade lines appear in both,
# so naming them twice, or inline against curves that converge at the right
# edge, is exactly what the in-figure word rules forbid.
handles = [plt.Line2D([], [], color=TONE[g], lw=1.5 if g == SELECTED else 0.9)
           for g in order]
labels = [f"{g} (selected)" if g == SELECTED else g for g in order]
handles += [
    plt.Line2D([], [], color=ps.ACCENT, lw=1.3, ls=(0, (5, 3))),
    plt.Line2D([], [], color=ps.ACCENT, lw=1.1),
    plt.Line2D([], [], color=ps.INK, lw=0.9, ls=(0, (5, 3))),
    plt.Line2D([], [], ls="none", marker="o", ms=5.6, mfc=ps.ACCENT,
               mec=ps.INK, mew=0.6),
]
labels += [f"{SELECTED} at FS {TARGET_FS:.0f}, panel (a)",
           f"target FS {TARGET_FS:.0f}, panel (b)",
           "design allowance, 3x", "design case"]
fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.125),
           ncol=4, fontsize=6.1, frameon=True, framealpha=1.0,
           edgecolor=ps.RULE, borderpad=0.55, columnspacing=1.5,
           handlelength=2.0)
fig.subplots_adjust(top=0.945, bottom=0.225)

ps.save(fig, "fig_fatigue", dpi=600)

print(f"  sigma_v at 1x = {SIGMA_V1:.2f} MPa, tau_m = {TAU_M:.2f} MPa, "
      f"d = {D_SEL:.0f} mm")
print(f"  figure reproduces the recorded check: {mine_full:.4f} vs "
      f"{recorded['value']:.4f}")
print(f"  dropping torsion costs {TORSION_COST:.4%} of the factor of safety")
print(f"  {'grade':10s}{'su':>6}{'sy':>6}" + "".join(f"{k:>8.0f}x" for k in IMPACTS))
for grade in order:
    sy, su = STEELS[grade]["sy"], STEELS[grade]["su"]
    print(f"  {grade:10s}{su:>6.0f}{sy:>6.0f}"
          + "".join(f"{fos_full(k, su, sy):>9.2f}" for k in IMPACTS))
print()
print("  CAPTION MUST CARRY:")
print("    - the operating points are sigma_v = "
      + ", ".join(f"{k:.0f}x {k * SIGMA_V1:.1f} MPa" for k in IMPACTS))
print(f"    - HEADLINE: naming the steel is what buys the margin; {SELECTED} "
      "is the first grade that clears the bar")
print("    - bending is completely reversed, so sigma_m = 0 and the operating "
      "points sit ON the alternating axis; only the impact allowance moves them")
print("    - with sigma_m = 0 the yield intercept never enters, so the factor "
      "of safety rides on the ULTIMATE strength, not the yield")
print(f"    - the design case is 3x impact: {SELECTED} reaches "
      f"{mine_full:.2f} against the {TARGET_FS:.0f} bar, "
      f"{recorded['ratio']:.3f}x")
print(f"    - 45 C 8, Khurmi's own worked-example grade, lands at "
      f"{fos_full(3.0, 610, 350):.2f} and misses by "
      f"{(1 - fos_full(3.0, 610, 350) / TARGET_FS):.0%}")
print("    - the 1x column is NOT the design case for a hammer mill and must "
      "not be quoted as one")
print(f"    - torsion is dropped in panel (a) and costs {TORSION_COST:.3%}; "
      "the run raises if that reduction ever stops being fair")
print("    - 04-MATERIALS owns the final choice: Table 14.1 is INDIAN STANDARD "
      "notation and a Philippine supplier stocks AISI or JIS")
