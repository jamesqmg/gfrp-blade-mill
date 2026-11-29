"""Figure slot 47: the verification loop, as one plate.

WHY THIS FIGURE EXISTS. `00-COURSE/prior-art-review.md` reviewed four accepted
submissions and found that not one of them checked a finite element result
against its own hand calculation, or against a second analytical route. That is
this project's stated differentiator, and until now it was a differentiator made
only of sentences: each study reported its agreement as a line of prose inside
its own transcript, so a reader had to visit five files and take five separate
claims on trust. This plate is the whole argument in one image.

(a) AGREEMENT. Every matched hand/FE pair in the project, as the ratio of the
    two. The anchor rows are S0 and S0b, the harness validations, and they
    matter more than they look: a study agreeing with its own hand check proves
    nothing if the solver is wrong, so the solver is checked first on cases with
    closed-form answers, and only then are real parts put on the same axis.

    WHY NOT THE CLASSIC hand-against-FE SCATTER WITH A 1:1 LINE. It was built
    first and thrown away. Nine points spanning a 1 mm deflection to a 2.5e6
    N.mm moment need six decades of log axes, on which every point lands on the
    diagonal and a genuine 4 percent disagreement is invisible: the figure would
    have claimed more agreement than the project has. The labels also collided,
    because six of the nine sit inside one decade. The ratio is what a reader
    actually wants to read off that plot, so the ratio is what is plotted, and
    the axis is expanded until 4 percent is a visible distance.

(b) MESH CONVERGENCE, and it carries the honest result rather than the
    flattering one. Every study solves at two or three mesh densities. The bars
    are how far each quantity MOVED over the refinement, as a percentage.

    The reference sections, the places each study actually quotes, barely move.
    S2's LC1 PEAK moves 28 percent and would keep climbing: it sits at a modelled
    re-entrant corner where the elastic solution is singular, so the converged
    answer is unbounded and quoting that peak would be quoting a meshing
    artefact. That bar is in the figure rather than hidden precisely because it
    is the reason the paper quotes reference sections. A verification figure
    showing only the quantities that behaved would be an advertisement.

Data, all of it written by the studies themselves:
    05-CAD/exports/studies/S0_validation.json        S0_validation.py
    05-CAD/exports/studies/S0b_frame_validation.json S0b_frame_validation.py
    05-CAD/exports/studies/S1_rotor_shaft.json       S1_rotor_shaft.py
    05-CAD/exports/studies/S2_hammer.json            S2_hammer.py
    05-CAD/exports/studies/S3_chamber_wall.json      S3_chamber_wall.py

S4 IS ABSENT FROM PANEL (a), DELIBERATELY. It records a `hand_MPa` and a
`worst_MPa`, and they are NOT a matched pair: the hand figure is a simply
supported bearing cross rail and the worst member is a superstructure arm, a
different member under a different action. Plotting them against each other
would put a 6x "disagreement" on the axis that is nothing but two different
members sharing a JSON file. S4's verification is its mode shapes and Table R-1.

Width: designed for 7.0 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_verification.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
STUDIES = ROOT / "05-CAD" / "exports" / "studies"


def load(stem):
    return json.loads((STUDIES / f"{stem}.json").read_text())


S0, S0b = load("S0_validation"), load("S0b_frame_validation")
S1, S2, S3 = load("S1_rotor_shaft"), load("S2_hammer"), load("S3_chamber_wall")
R1, M2 = load("R1_rotor_disc"), load("M2_shaft_critical_speeds")   # added 2026-09-26
K1, P1 = load("K1_keyway"), load("P1_flat_pulley")                  # added 2026-09-26, later
B1, J1, T1 = (load("B1_transmission_shafts"), load("J1_hoist_jib"),
              load("T1_brake_drum"))

# ── panel (a): every matched hand/FE pair ──────────────────────────────────
# kind "validation" is a case with a closed-form answer, "study" is a real part.
PAIRS = [
    ("S0b", "cantilever tip deflection", S0b["pairs"][0], "validation"),
    ("S0b", "simply supported deflection", S0b["pairs"][1], "validation"),
    ("S0b", "simply supported moment", S0b["pairs"][2], "validation"),
    ("S0b", "cantilever first bending mode", S0b["pairs"][3], "validation"),
    ("S0", "cantilever tip deflection", S0["pairs"][0], "validation"),
    ("S0", "cantilever root bending stress", S0["pairs"][1], "validation"),
    ("S1", "rotor shaft reference section",
     {"hand": S1["hand_MPa"], "fe": S1["ref_MPa"], "unit": "MPa"}, "study"),
    ("S2", "hammer reference section, LC1",
     {"hand": S2["LC1_hand_MPa"], "fe": S2["LC1_ref_MPa"], "unit": "MPa"}, "study"),
    ("S2", "hammer reference section, LC2",
     {"hand": S2["LC2_hand_MPa"], "fe": S2["LC2_ref_MPa"], "unit": "MPa"}, "study"),
    ("R1", "rotor disc hoop stress, Lame",
     {"hand": R1["lame_hoop_ref_MPa"], "fe": R1["LC1_hoop_ref_MPa"], "unit": "MPa"}, "study"),
    ("M2", "line shaft critical, Dunkerley",
     {"hand": M2["lineshaft_dunkerley_Hz"], "fe": M2["lineshaft_fe_Hz"], "unit": "Hz"}, "study"),
    ("M2", "countershaft critical, Dunkerley",
     {"hand": M2["countershaft_dunkerley_Hz"], "fe": M2["countershaft_fe_Hz"], "unit": "Hz"}, "study"),
    ("M2", "auger shaft critical, Dunkerley",
     {"hand": M2["auger_shaft_dunkerley_Hz"], "fe": M2["auger_shaft_fe_Hz"], "unit": "Hz"}, "study"),
    # Later studies. Only like-for-like pairs: K1 against Shigley's Table 7-1,
    # P1's arm against Khurmi's cantilever and G1 against Lewis compare the FE
    # with a first-iteration estimate or a bound, not with a hand model of the
    # same quantity, so they stay in the S items' prose and off this axis. J1's
    # two moments are statically determinate and exact, so its stress stands
    # for them. L1 matches Euler exactly on its test columns but stores only a
    # pass flag, and the frame's own lambda sits between two bounds.
    ("K1", "plain shaft J, Prandtl torsion",
     {"hand": 1.0, "fe": K1["circle_J_ratio"], "unit": "-"}, "validation"),
    ("T1", "drum mean rise, lumped H/mc",
     {"hand": T1["lumped_C"], "fe": T1["fe_mean_ts_C"], "unit": "C"}, "validation"),
    ("P1", "pulley rim hoop, rho v^2",
     {"hand": P1["rho_v2_MPa"], "fe": P1["rim_hoop_mean_MPa"], "unit": "MPa"}, "study"),
    ("B1", "line shaft moment, beam",
     {"hand": B1["line_shaft_hand_at_clear_Nm"], "fe": B1["line_shaft_fe_at_clear_Nm"],
      "unit": "N.m"}, "study"),
    ("B1", "countershaft moment, beam",
     {"hand": B1["countershaft_hand_at_clear_Nm"], "fe": B1["countershaft_fe_at_clear_Nm"],
      "unit": "N.m"}, "study"),
    ("B1", "auger shaft moment, beam",
     {"hand": B1["auger_shaft_hand_at_clear_Nm"], "fe": B1["auger_shaft_fe_at_clear_Nm"],
      "unit": "N.m"}, "study"),
    ("J1", "jib mast base stress",
     {"hand": J1["hand_sig_base_MPa"], "fe": J1["fe_sig_max_MPa"], "unit": "MPa"}, "study"),
    ("J1", "jib sheave pin deflection",
     {"hand": J1["hand_pin_defl_mm"], "fe": J1["fe_pin_defl_mm"], "unit": "mm"}, "study"),
]
ROWS = [(f"{tag}   {name}", p["fe"] / p["hand"], p["unit"], kind)
        for tag, name, p, kind in PAIRS]

# ── panel (b): how far each quantity moved over the refinement ─────────────
# Measured between the two FINEST meshes, which is the convergence question:
# not "is it near the truth", which nobody knows, but "is it still moving".
def drift(series):
    a, b = series[-2], series[-1]
    return abs(b - a) / a * 100.0


BARS = [
    ("S0  cantilever", drift([m["tip_mm"] for m in S0["mesh"]]),
     drift([m["peak_MPa"] for m in S0["mesh"]])),
    ("S1  rotor shaft", drift([m["ref_MPa"] for m in S1["mesh"]]),
     drift([m["peak_MPa"] for m in S1["mesh"]])),
    ("S2  hammer, LC1", drift([m["ref_MPa"] for m in S2["LC1_mesh"]]),
     drift([m["peak_MPa"] for m in S2["LC1_mesh"]])),
    ("S2  hammer, LC2", drift([m["ref_MPa"] for m in S2["LC2_mesh"]]),
     drift([m["peak_MPa"] for m in S2["LC2_mesh"]])),
    ("S3  chamber wall", drift([m["sigma_MPa"] for m in S3["mesh"]]), None),
    ("K1  rotor keyway", K1["kts_section_mesh_change"] * 100.0,
     K1["kts_end_mesh_change"] * 100.0),
    ("P1  pulley arm", P1["arm_mesh_change"] * 100.0, None),
]

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)

fig, (axa, axb) = plt.subplots(1, 2, figsize=(7.0, 5.0),
                               gridspec_kw={"width_ratios": [1.28, 1.0],
                                            "wspace": 0.52})

# ── (a) agreement ──────────────────────────────────────────────────────────
axa.axvspan(0.95, 1.05, color=ps.STEEL["200"], zorder=1)
axa.axvline(1.0, color=ps.ACCENT, lw=1.0, zorder=2)
for i, (label, ratio, unit, kind) in enumerate(ROWS):
    marker = "o" if kind == "validation" else "s"
    fill = ps.STEEL["700"] if kind == "validation" else ps.WARM["mid"]
    axa.plot([1.0, ratio], [i, i], color=ps.RULE, lw=0.6, zorder=3)
    axa.plot(ratio, i, marker, ms=5.2, mfc=fill, mec=ps.INK, mew=0.5, zorder=4)
    axa.text(ratio + (0.004 if ratio >= 1.0 else -0.004), i,
             f"{ratio:.3f}x", va="center",
             ha="left" if ratio >= 1.0 else "right",
             fontsize=6.0, color=ps.SUB)

axa.set_yticks(range(len(ROWS)))
axa.set_yticklabels([r[0] for r in ROWS], fontsize=6.5)
# Headroom above row 0 so the key sits in blank space rather than on the
# top point, which it did at both lower left and upper left without it.
axa.set_ylim(len(ROWS) - 0.4, -3.4)
axa.set_xlim(0.925, 1.085)   # room for the M2 countershaft label, 1.054x
axa.set_xlabel("Finite element / hand calculation", fontsize=7.6)
axa.tick_params(axis="x", labelsize=6.8)
axa.set_title("(a)  Matched pairs", loc="left",
              fontsize=7.1, color=ps.SUB, pad=5)

handles = [
    plt.Line2D([], [], ls="none", marker="o", ms=5.2, mfc=ps.STEEL["700"],
               mec=ps.INK, mew=0.5),
    plt.Line2D([], [], ls="none", marker="s", ms=5.2, mfc=ps.WARM["mid"],
               mec=ps.INK, mew=0.5),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["200"], ec=ps.RULE, lw=0.5),
]
# Upper left: the rows there all sit on 1.000x, so the left third of the panel
# is empty exactly where the key goes. At lower left it covered two points.
axa.legend(handles, ["harness validation, closed form", "study, real part",
                     "5 percent"],
           loc="upper left", fontsize=6.1, frameon=True, framealpha=1.0,
           edgecolor=ps.RULE, borderpad=0.45, handlelength=1.5)

# ── (b) how far each quantity is still moving ──────────────────────────────
H = 0.34
for i, (label, ref, peak) in enumerate(BARS):
    axb.barh(i - H / 2, ref, height=H, color=ps.STEEL["700"],
             edgecolor=ps.INK, lw=0.5, zorder=3)
    axb.text(ref + 0.5, i - H / 2, f"{ref:.2f}", va="center", ha="left",
             fontsize=5.9, color=ps.INK)
    if peak is not None:
        # One tone for every peak. An earlier draft coloured any bar over 10
        # percent as "a modelled corner", which is a threshold inventing a
        # claim: it would have asserted that S1's rotor shaft peak sits at a
        # singular corner, and nothing in S1 establishes that. Which peak is a
        # meshing artefact is a judgement the caption makes by name, from the
        # study text, not something a cutoff can decide.
        axb.barh(i + H / 2, peak, height=H, color=ps.STEEL["400"],
                 edgecolor=ps.INK, lw=0.5, zorder=3)
        axb.text(peak + 0.5, i + H / 2, f"{peak:.1f}", va="center", ha="left",
                 fontsize=5.9, color=ps.INK)
    else:
        axb.text(0.5, i + H / 2, "no separate peak", va="center", ha="left",
                 fontsize=5.6, color=ps.SUB, style="italic")

axb.set_yticks(range(len(BARS)))
axb.set_yticklabels([b[0] for b in BARS], fontsize=6.5)
axb.set_ylim(len(BARS) - 0.45, -0.9)
axb.set_xlim(0, max(b[2] for b in BARS if b[2]) * 1.22)
axb.set_xlabel("Change over the last refinement, percent", fontsize=7.6)
axb.tick_params(axis="x", labelsize=6.8)
axb.set_title("(b)  Change under refinement", loc="left",
              fontsize=7.1, color=ps.SUB, pad=5)

hb = [
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["700"], ec=ps.INK, lw=0.5),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["400"], ec=ps.INK, lw=0.5),
]
axb.legend(hb, ["reference section, quoted", "peak"],
           loc="lower right", fontsize=6.1, frameon=True, framealpha=1.0,
           edgecolor=ps.RULE, borderpad=0.45, handlelength=1.5)

ps.save(fig, "fig_verification", dpi=600)

# ── what the run has to tell the caption ───────────────────────────────────
worst = max(ROWS, key=lambda r: abs(r[1] - 1.0))
lc1 = [m["peak_MPa"] for m in S2["LC1_mesh"]]
print(f"  {len(ROWS)} matched pairs, "
      f"{sum(1 for r in ROWS if r[3] == 'validation')} of them closed-form")
for label, ratio, unit, kind in ROWS:
    print(f"    {label[:46]:46s} {ratio:6.3f}x  ({unit})")
print()
print("  CAPTION MUST CARRY:")
print("    - HEADLINE: the hand calculation and the finite element agree, "
      "and what the paper quotes has stopped moving")
print(f"    - {len(ROWS)} matched pairs, every one within "
      f"{max(abs(r[1] - 1.0) for r in ROWS) * 100:.1f} percent")
print(f"    - the widest is {worst[0].strip()} at {worst[1]:.3f}x")
print(f"    - panel (b) is the change over the LAST refinement, so a short bar "
      "means the number has stopped moving, not that it is correct")
print(f"    - S2 LC1's peak moves {lc1[0]:.0f} to {lc1[-1]:.0f} MPa, "
      f"{drift(lc1):.0f} percent, and does not converge: a modelled re-entrant corner")
print("    - that non-convergence is WHY the paper quotes reference sections")
print("    - S4 is absent: its hand figure and its worst member are different "
      "members, not a matched pair")
