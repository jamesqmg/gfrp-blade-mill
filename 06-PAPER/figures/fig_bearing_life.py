"""Figure slot 15: the rotor bearings, squeezed from both ends.

THE FINDING THIS FIGURE EXISTS TO SHOW. The natural instinct on a shaft with one
heavily loaded end and one lightly loaded end is to fit the same, generous
bearing at both stations. Doing that here would be wrong, and wrong in a way no
life calculation would ever reveal, because the two stations fail in OPPOSITE
directions:

    station A   heavily loaded. Too SMALL a bearing and the L10 life falls
                short of the 15,000 h target.
    station B   lightly loaded. Too LARGE a bearing and the running load drops
                below the minimum needed to keep the rolling elements rolling.
                Below it they SKID, and a skidding bearing's L10 life is
                meaningless because skidding is not a fatigue mechanism.

So the two stations take DIFFERENT SERIES on the same 45 mm bore: 6409 heavy at
A, 6209 light at B. That is not an inconsistency to apologise for, it is the
result, and panels (a) and (b) are the two halves of it side by side.

(a) LIFE AGAINST LOAD. The L10 curve for each candidate series, life on a log
    axis against radial load, with the 15,000 h target drawn and station A's
    design load marked. 6209 and 6309 both cross the target well to the left of
    where A actually sits; only 6409 reaches it, at 1.05x. The curves are
    (C/W)^3, so they are straight on log-log, and the 45 mm bore range runs out
    immediately above 6409.

(b) THE OTHER END. Minimum load required against load available, at station B.
    Every candidate is drawn, and EVERY ONE FAILS, which is the honest result:
    no 45 mm deep groove ball bearing in the lecture's table clears 0.023 C0r at
    417 N. 6209 has the lowest minimum and comes closest at 0.89x, and the
    arrangement therefore carries a declared spring preload on the floating
    outer ring. Note the direction of the bars: bigger bearings are WORSE here.

(c) RELIABILITY, WHICH IS WHERE THIS RUNS OUT. L10 is 90 percent reliability by
    definition, and a machine with a burst hazard is entitled to ask for more.
    The panel shows what more costs: at 95 percent the required rating is 72.5
    kN and at 99 percent it is 115.3 kN, both off the top of the 45 mm bore
    range. Buying reliability here means a bigger shaft, a roller bearing, or a
    shorter life, and the figure says so rather than quoting 90 percent as if it
    were free. `00-COURSE/prior-art-review.md` names "no treatment of
    uncertainty" as the third gap in every previous submission; this panel is
    part of closing it.

THE LOAD USED IS THE RUNNING LOAD TIMES Ks, NOT THE DESIGN LOAD TIMES Ks. Using
the design load, which already carries a 1.5 belt overload, and then multiplying
by the 2.5 heavy-shock service factor charges the same shock twice and inflates
the load by 149 percent. bearing_selection.py names that trap explicitly and this
figure follows it.

Data and every constant: 03-CALCULATIONS/scripts/bearing_selection.py, which
reads 02-SPEC/params.json. Catalogue ratings are lecture 10 Table 6. The minimum
load rule is NTN CAT. 2203/E section 8.4, 0.023 C0r.

Width: designed for 7.0 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_bearing_life.py
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import numpy as np
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads(
    (ROOT / "03-CALCULATIONS" / "checks" / "bearing_selection.json").read_text())
RS = P["rotor_shaft"]

N_RPM = P["rotor"]["speed_rpm"]["value"]
W_A_RUN = RS["bearing_A_radial_load_N"]["running_N"]
W_B_RUN = RS["bearing_B_radial_load_N"]["running_N"]
KS, K_BALL, LH_TARGET = 2.5, 3, 15_000

# TWO CATALOGUES, AND THEY ARE NOT INTERCHANGEABLE. This figure got it wrong
# once, and the only reason it was caught is that the numbers it printed
# disagreed with the script's.
#
#   C_kN   Lecture 10 Table 6. The LIFE calculation is the lecture's, so panel
#          (a) uses the lecture's dynamic rating.
#   C0r    NTN CAT. 2203/E section B-17. The MINIMUM LOAD rule is NTN's, 0.023
#          C0r, so it is applied to NTN's OWN static rating. The lecture's C0
#          differs (18.3 against NTN's 20.4 for a 6209), and using the lecture's
#          puts the 6209 at 0.99x instead of its real 0.89x: a bearing that
#          needs a DECLARED PRELOAD would read as borderline fine.
#
# So the static ratings are not copied here at all. The figure imports the same
# module the calculation uses, `_min_load`, and calls the same function. There
# is one NTN table in this project and this figure is not a second copy of it.
sys.path.insert(0, str(ROOT / "03-CALCULATIONS" / "scripts"))
from _min_load import min_load_N  # noqa: E402

CATALOGUE = {
    "6209": {"C_kN": 25.5, "series": "light"},
    "6309": {"C_kN": 41.5, "series": "medium"},
    "6409": {"C_kN": 60.0, "series": "heavy"},
}
PICK_A, PICK_B = P["bearings"]["station_A"]["value"], P["bearings"]["station_B"]["value"]
W_A, W_B = W_A_RUN * KS, W_B_RUN * KS


def life_hours(c_N, w):
    return (c_N / w) ** K_BALL * 1e6 / (60 * N_RPM)


def C_required(w, lh):
    return w * (60 * N_RPM * lh / 1e6) ** (1 / K_BALL)


def rel_factor(R):
    return (np.log(1 / R) / np.log(1 / 0.90)) ** (1 / 1.17)


# THE FIGURE CHECKS ITSELF. Both recorded margins are reproduced from the
# constants above, so a figure that has drifted from the calculation raises
# instead of publishing.
def recorded(fragment):
    return next(c for c in REC["checks"] if fragment in c["label"])


life_A = life_hours(CATALOGUE[PICK_A]["C_kN"] * 1000, W_A)
ratio_A = life_A / LH_TARGET
min_B = min_load_N(PICK_B)
ratio_B = W_B_RUN / min_B
want_A = recorded("station A reaches the life target")
if abs(ratio_A - want_A["ratio"]) > 5e-3:
    raise SystemExit(f"  figure life ratio {ratio_A:.4f} disagrees with the "
                     f"recorded {want_A['ratio']:.4f}")
# Station B's check is recorded as a FACT, so there is no ratio field to gate
# against. What IS on record is the declared preload entry in params.json, which
# states the ratio in prose because it is a requirement on the arrangement
# rather than a number the script publishes. Hold the figure to it.
_declared = P["bearings"]["preload_required"]["rotor_B"]
_m = re.search(r"([0-9]*\.?[0-9]+)x", _declared)
if _m is None:
    raise SystemExit("  bearings.preload_required.rotor_B no longer states a "
                     "ratio; the figure cannot check itself")
_want_B = float(_m.group(1))
if abs(ratio_B - _want_B) > 5e-3:
    raise SystemExit(f"  figure min-load ratio {ratio_B:.4f} disagrees with the "
                     f"declared {_want_B:.4f} in bearings.preload_required")

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig = plt.figure(figsize=(7.0, 5.7))
gs = fig.add_gridspec(2, 2, height_ratios=[3.2, 2.3], hspace=0.46, wspace=0.30)
axa = fig.add_subplot(gs[0, :])
axb = fig.add_subplot(gs[1, 0])
axc = fig.add_subplot(gs[1, 1])

TONE = dict(zip(CATALOGUE, [ps.STEEL["400"], ps.STEEL["500"], ps.STEEL["700"]]))

# ── (a) life against load ──────────────────────────────────────────────────
w = np.logspace(np.log10(900), np.log10(1.4e4), 200)
for name, cat in CATALOGUE.items():
    sel = name == PICK_A
    axa.plot(w, life_hours(cat["C_kN"] * 1000, w), color=TONE[name],
             lw=1.6 if sel else 1.0, zorder=4 if sel else 2)
axa.axhline(LH_TARGET, color=ps.ACCENT, lw=1.1, zorder=3)
axa.axvline(W_A, color=ps.INK, lw=0.9, ls=(0, (5, 3)), zorder=3)
axa.plot(W_A, life_A, "o", ms=5.6, mfc=ps.ACCENT, mec=ps.INK, mew=0.6, zorder=6)
ps.callout(axa, (W_A, life_A), (5.2e3, 7.0e4),
           f"{PICK_A} at station A, {life_A:,.0f} h, {ratio_A:.2f}x",
           fontsize=6.3)

axa.set_xscale("log")
axa.set_yscale("log")
axa.set_xlim(900, 1.4e4)
axa.set_ylim(2e2, 3e5)
axa.set_xlabel(f"Radial load including the {KS} service factor, N", fontsize=7.6)
axa.set_ylabel("$L_{10}$ life, hours", fontsize=7.4)
axa.tick_params(labelsize=6.8)
axa.set_title("(a)  Station A: too small and the life falls short",
              loc="left", fontsize=7.1, color=ps.SUB, pad=5)

# ── (b) the minimum load, where bigger is worse ────────────────────────────
names = list(CATALOGUE)
for i, name in enumerate(names):
    m = min_load_N(name)
    sel = name == PICK_B
    axb.barh(i, m, height=0.56, color=TONE[name], edgecolor=ps.INK,
             lw=1.6 if sel else 0.5, zorder=3)
    axb.text(m + 30, i, f"{W_B_RUN / m:.2f}x", va="center", ha="left",
             fontsize=6.3, color=ps.INK if sel else ps.SUB)
axb.axvline(W_B_RUN, color=ps.ACCENT, lw=1.2, zorder=5)
axb.set_yticks(range(len(names)))
axb.set_yticklabels([f"{n}  {CATALOGUE[n]['series']}" for n in names], fontsize=6.4)
axb.set_ylim(len(names) - 0.45, -0.6)
axb.set_xlim(0, 1500)
axb.set_xlabel("Minimum load needed, N", fontsize=7.4)
axb.tick_params(labelsize=6.6)
axb.set_title("(b)  Station B: too big and it skids", loc="left",
              fontsize=7.1, color=ps.SUB, pad=5)

# ── (c) what reliability costs ─────────────────────────────────────────────
Rs = [0.90, 0.95, 0.99]
need = [C_required(W_A, LH_TARGET / rel_factor(R)) / 1000 for R in Rs]
for i, (R, c) in enumerate(zip(Rs, need)):
    ok = c <= CATALOGUE[PICK_A]["C_kN"]
    axc.bar(i, c, width=0.56, color=ps.STEEL["700"] if ok else ps.STEEL["300"],
            edgecolor=ps.INK, lw=0.5, zorder=3)
    axc.text(i, c + 3, f"{c:.0f}", ha="center", va="bottom", fontsize=6.3,
             color=ps.INK if ok else ps.SUB)
axc.axhline(CATALOGUE[PICK_A]["C_kN"], color=ps.ACCENT, lw=1.2, zorder=5)
axc.set_xticks(range(len(Rs)))
axc.set_xticklabels([f"{R:.0%}" for R in Rs], fontsize=6.6)
axc.set_xlim(-0.65, len(Rs) - 0.35)
axc.set_ylim(0, max(need) * 1.18)
axc.set_xlabel("Reliability", fontsize=7.4)
axc.set_ylabel("Rating needed, kN", fontsize=7.2)
axc.tick_params(axis="y", labelsize=6.6)
axc.set_title("(c)  What more than 90 percent costs", loc="left",
              fontsize=7.1, color=ps.SUB, pad=5)

handles = [plt.Line2D([], [], color=TONE[n], lw=1.6 if n == PICK_A else 1.0)
           for n in names]
labels = [f"{n} {CATALOGUE[n]['series']}, C {CATALOGUE[n]['C_kN']:.1f} kN"
          for n in names]
handles += [
    plt.Rectangle((0, 0), 1, 1, fc="white", ec=ps.INK, lw=1.6),
    plt.Line2D([], [], color=ps.ACCENT, lw=1.2),
    plt.Line2D([], [], color=ps.INK, lw=0.9, ls=(0, (5, 3))),
]
# The accent line is a different QUANTITY in each panel, so it is named by all
# three rather than as a vague "the limit".
labels += ["selected at that station",
           f"binding limit: (a) {LH_TARGET:,} h  (b) {W_B_RUN:.0f} N available  "
           f"(c) {CATALOGUE[PICK_A]['C_kN']:.0f} kN available",
           "station A design load"]
fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.085),
           ncol=2, fontsize=6.2, frameon=True, framealpha=1.0,
           edgecolor=ps.RULE, borderpad=0.5, columnspacing=1.5,
           handlelength=1.9)
fig.subplots_adjust(top=0.955, bottom=0.185)

ps.save(fig, "fig_bearing_life", dpi=600)

print(f"  station A  W {W_A:,.0f} N, {PICK_A} gives {life_A:,.0f} h "
      f"against {LH_TARGET:,} h target, {ratio_A:.2f}x")
print(f"  station B  running {W_B_RUN:,.0f} N against 0.023 C0r:")
for n in names:
    m = min_load_N(n)
    print(f"    {n}  min {m:>6,.0f} N   {W_B_RUN / m:.2f}x   "
          f"{'SKIDS' if W_B_RUN < m else 'ok'}")
print("  reliability: " + ", ".join(
    f"{R:.0%} needs {c:.1f} kN" for R, c in zip(Rs, need)))
print()
print("  CAPTION MUST CARRY:")
print("    - HEADLINE: the two stations fail in OPPOSITE directions, so they "
      "take different series on the same 45 mm bore")
print(f"    - A is life limited: only {PICK_A} reaches {LH_TARGET:,} h, at "
      f"{ratio_A:.2f}x")
print(f"    - B is MINIMUM load limited and every candidate fails; {PICK_B} is "
      f"the closest at {ratio_B:.2f}x, so a spring preload on the floating "
      "outer ring is a DECLARED requirement, not an optional extra")
print("    - in panel (b) a longer bar is WORSE: the minimum load rises with "
      "the bearing, so fitting A's bearing at B would make the skidding worse")
print("    - load is the RUNNING load times Ks; using the design load, which "
      "already carries a 1.5 belt overload, would charge the same shock twice")
print(f"    - (c) 95 percent needs {need[1]:.1f} kN and 99 percent "
      f"{need[2]:.1f} kN, both off the 45 mm bore range, so reliability above "
      "L10 costs a bigger shaft or a shorter life")
print("    - 0.023 C0r is NTN CAT. 2203/E section 8.4, cited; it replaced an "
      "uncited 0.01C rule and is more than twice as severe")
