"""Figure slot 12: the flywheel, and the question of what the cycle actually IS.

THE FLYWHEEL IS INTEGRAL WITH THE ROTOR. There is no bolt-on wheel; the rotor
disc stack IS the flywheel, and the design question is therefore not "how big a
flywheel" but "is the rotor already enough". The answer depends entirely on ONE
choice that the original specification made without noticing it was a choice:
how long the load excursion lasts.

(a) THE WHOLE ARGUMENT. Required inertia rises linearly with the duration of the
    excursion, I_req = P_excess x T / (omega^2 Cs), so it is a straight line on
    log-log. The rotor's actual inertia is a horizontal line across it, and
    everything above that line is an excursion this machine cannot ride out.
    Four candidate cycles are marked, and all four are real periods of real
    things:

        one hammer impact, 18 hammers      the comminution event itself
        one rotor revolution               the per-revolution figure in the spec
        one auger revolution               feed delivered per flight
        one feed roll revolution           the SLOWEST metering element

    The fifth marker is the specification's own "even assuming 5 s", and it is
    the only one that fails, at 0.9x. It fails because it is not a period of
    anything. A load variation cannot have a period longer than the slowest
    element that creates it; anything longer is not a fluctuation at all, it is
    a change of operating condition, and a flywheel is not the answer to one.

    THE BOUNDING REAL CASE IS THE FEED ROLLS AT 2.0 s, giving 2.28x. That is the
    number the paper carries, and it is the honest one: it is the worst of the
    cases that can actually happen rather than the most comfortable.

(b) THE SAME RESULT AS ENERGY, because that is the form the lecture works in.
    Of 41.5 kJ stored in the rotor at running speed, only what lies inside the
    permitted speed swing is releasable: dE = I omega^2 Cs = 16.6 kJ at Cs = 0.2.
    The bounding cycle demands 3.64 kW for 2.0 s, which is 7.3 kJ. The releasable
    energy is what the margin is measured against, NOT the stored energy, and
    conflating the two would claim 5.7x where the design has 2.28x.

WHERE Cs = 0.2 COMES FROM, AND IT IS NOT A CHOICE. Lecture 6 defines Cs and
hands its sample problems a value; it tables none. Khurmi Table 22.1 does, and
under the source-precedence rule that is exactly when Khurmi applies. A hammer
mill shredding GFRP is BOTH a crushing machine (row 1, 0.200) and a hammering
machine (row 6, 0.200). Two different named rows, one number, arrived at rather
than picked.

THE 3.64 kW IS NOT THE MACHINE'S POWER. Both figures the specification carried
were built on total_demand 6.61 kW, which includes a classifier fan on the flat
belt and an auger and feed rolls on the chain, none of which reach this shaft;
and on peak_to_idle 1.91, whose own field in params.json says "NOT a coefficient
of fluctuation". The rotor carries GRINDING power only, 4.61 kW, at
peak_to_mean 1.79, so the excess over mean is 3.64 kW. The two spec figures
overstate the duty by 1.65x before any question of duration arises.

Data: 02-SPEC/params.json flywheel block, and the two recorded margins in
03-CALCULATIONS/checks/flywheel.json, which this run reproduces or raises.

Width: designed for 6.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_cycle.py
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
    (ROOT / "03-CALCULATIONS" / "checks" / "flywheel.json").read_text())
FW = P["flywheel"]


def fw(key):
    node = FW[key]
    return node["value"] if isinstance(node, dict) and "value" in node else node


I_ROTOR = fw("inertia_kg_m2")
CS = fw("coefficient_of_fluctuation_Cs")
P_EXCESS = fw("energy_fluctuation_rate_kW") * 1000.0      # W
KE_STORED = fw("stored_energy_kJ") * 1000.0               # J
DE_RELEASABLE = fw("releasable_energy_kJ") * 1000.0       # J
T_SUPPORTED = fw("supported_excursion_s")
N_RPM = P["rotor"]["speed_rpm"]["value"]
OMEGA = 2 * math.pi * N_RPM / 60.0
OMEGA2 = OMEGA ** 2

# The candidate cycles, and each one is a period of a REAL thing. flywheel.py
# section 4 lists them; the speeds are published and the periods follow.
N_HAMMERS = 18
CYCLES = [
    ("one hammer impact\n18 hammers", 60.0 / N_RPM / N_HAMMERS, True),
    ("one rotor\nrevolution", 60.0 / N_RPM, True),
    ("one auger\nrevolution", 60.0 / 90.0, True),
    ("one feed roll\nrevolution", 60.0 / 30.0, True),
    ('the spec\'s\n"even assuming" 5 s', 5.0, False),
]


def I_required(T):
    return P_EXCESS * T / (OMEGA2 * CS)


# GATE. Both recorded margins must come back out of the expression above.
def recorded(fragment):
    return next(c for c in REC["checks"] if fragment in c["label"])


for frag, T in (("bounding real cycle", 60.0 / 30.0),
                ("per-revolution cycle", 60.0 / N_RPM)):
    want = recorded(frag)["allowable"]
    got = I_required(T)
    if abs(got - want) / want > 5e-3:
        raise SystemExit(f"  figure I_req {got:.6f} for '{frag}' disagrees with "
                         f"the recorded {want:.6f}")

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)
fig, (axa, axb) = plt.subplots(1, 2, figsize=(6.8, 3.8),
                               gridspec_kw={"width_ratios": [1.5, 1.0],
                                            "wspace": 0.56})

# ── (a) required inertia against excursion duration ────────────────────────
T = np.logspace(-4, 1.2, 300)
axa.fill_between(T, I_ROTOR, 1e2, color=ps.WARM["pale"], alpha=0.40, lw=0,
                 zorder=0)
axa.plot(T, I_required(T), color=ps.STEEL["700"], lw=1.5, zorder=3)
axa.axhline(I_ROTOR, color=ps.ACCENT, lw=1.2, zorder=4)

for label, t, real in CYCLES:
    ireq = I_required(t)
    ok = ireq <= I_ROTOR
    axa.plot(t, ireq, "o" if real else "D", ms=5.4 if real else 5.0,
             mfc=ps.STEEL["700"] if ok else "white",
             mec=ps.INK if ok else ps.ACCENT, mew=0.6 if ok else 1.2, zorder=6)

# Only the two that decide anything are named in the plot area: the bounding
# real case and the one that fails. The other three are in the caption.
T_BOUND = 60.0 / 30.0
ps.callout(axa, (T_BOUND, I_required(T_BOUND)), (0.40, 2.1),
           f"feed rolls, {T_BOUND:.1f} s, "
           f"{I_ROTOR / I_required(T_BOUND):.2f}x", fontsize=6.3)
ps.callout(axa, (5.0, I_required(5.0)), (1.05, 15.0),
           f"the spec's 5 s, {I_ROTOR / I_required(5.0):.2f}x, FAILS",
           fontsize=6.3, color=ps.WARM["dark"])

axa.set_xscale("log")
axa.set_yscale("log")
axa.set_xlim(2e-4, 16)
axa.set_ylim(2e-5, 60)
axa.set_xlabel("Duration of the load excursion, s", fontsize=7.6)
axa.set_ylabel("Inertia required, kg.m$^2$", fontsize=7.4)
axa.tick_params(labelsize=6.8)
axa.set_title("(a)  What the rotor can ride out", loc="left", fontsize=7.0,
              color=ps.SUB, pad=5)

# ── (b) the same thing as energy ───────────────────────────────────────────
E_DEMAND = P_EXCESS * T_BOUND
BARS = [
    ("stored in\nthe rotor", KE_STORED / 1000,
     ps.STEEL["300"]),
    (f"releasable at\n$C_s$ = {CS:.1f}", DE_RELEASABLE / 1000,
     ps.STEEL["700"]),
    ("demanded by the\nbounding cycle", E_DEMAND / 1000, ps.WARM["mid"]),
]
for i, (label, e, col) in enumerate(BARS):
    axb.barh(i, e, height=0.54, color=col, edgecolor=ps.INK, lw=0.5, zorder=3)
    axb.text(e + 0.9, i, f"{e:.1f}", va="center", ha="left", fontsize=6.4,
             color=ps.INK)
axb.set_yticks(range(len(BARS)))
axb.set_yticklabels([b[0] for b in BARS], fontsize=6.2)
axb.set_ylim(len(BARS) - 0.45, -0.6)
axb.set_xlim(0, KE_STORED / 1000 * 1.22)
axb.set_xlabel("Energy, kJ", fontsize=7.6)
axb.tick_params(labelsize=6.8)
axb.set_title("(b)  Only the releasable part counts", loc="left",
              fontsize=7.0, color=ps.SUB, pad=5)

handles = [
    plt.Line2D([], [], color=ps.STEEL["700"], lw=1.5),
    plt.Line2D([], [], color=ps.ACCENT, lw=1.2),
    plt.Line2D([], [], ls="none", marker="o", ms=5.4, mfc=ps.STEEL["700"],
               mec=ps.INK, mew=0.6),
    plt.Line2D([], [], ls="none", marker="D", ms=5.0, mfc="white",
               mec=ps.ACCENT, mew=1.2),
    plt.Rectangle((0, 0), 1, 1, fc=ps.WARM["pale"], ec="none", alpha=0.40),
]
labels = [
    "inertia required",
    f"rotor as built, {I_ROTOR:.3f} kg.m$^2$",
    "a real cycle period",
    "not a period of anything",
    "cannot be ridden out",
]
fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.135),
           ncol=3, fontsize=6.2, frameon=True, framealpha=1.0,
           edgecolor=ps.RULE, borderpad=0.5, columnspacing=1.5,
           handlelength=1.8)
fig.subplots_adjust(top=0.935, bottom=0.275)

ps.save(fig, "fig_cycle", dpi=600)

print(f"  rotor I {I_ROTOR:.3f} kg.m2, stored {KE_STORED/1000:.1f} kJ, "
      f"releasable {DE_RELEASABLE/1000:.1f} kJ at Cs {CS:.1f}")
print(f"  excess demand {P_EXCESS/1000:.2f} kW, supported excursion "
      f"{T_SUPPORTED:.2f} s")
print(f"  {'cycle':34s}{'period s':>10}{'I_req':>10}{'margin':>9}")
for label, t, real in CYCLES:
    ireq = I_required(t)
    flat = label.replace("\n", " ")
    print(f"  {flat:34s}{t:>10.4f}{ireq:>10.4f}{I_ROTOR/ireq:>8.2f}x"
          f"{'' if ireq <= I_ROTOR else '  FAILS'}")
print()
print("  CAPTION MUST CARRY:")
print("    - HEADLINE: the rotor is its own flywheel, and it clears every cycle "
      "the machine can actually have")
print(f"    - required inertia is LINEAR in the excursion duration, so the only "
      "question is what the cycle is")
print(f"    - the bounding REAL case is one feed roll revolution, "
      f"{T_BOUND:.1f} s, at {I_ROTOR/I_required(T_BOUND):.2f}x, because the "
      "feed rolls are the slowest element metering material in")
print(f"    - the spec's 5 s fails at {I_ROTOR/I_required(5.0):.2f}x and is not "
      "a period of anything; a variation cannot outlast the slowest element "
      "that creates it")
print("    - margin is measured against the RELEASABLE energy, not the stored: "
      f"{DE_RELEASABLE/1000:.1f} kJ of the {KE_STORED/1000:.1f} kJ, and "
      f"conflating them would claim {KE_STORED/E_DEMAND:.1f}x")
print(f"    - Cs = {CS:.1f} is Khurmi Table 22.1 rows 1 (crushing) AND 6 "
      "(hammering), two named rows agreeing, not a chosen value")
print(f"    - the {P_EXCESS/1000:.2f} kW is GRINDING power excess only; the fan "
      "and the feed train are on other belts and never reach this shaft")
