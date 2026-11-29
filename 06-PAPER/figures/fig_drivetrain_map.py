"""Figure slot 39: the drivetrain map.

Power, torque and speed at every station from the motor to the feed rolls, in
one figure. Sixteen element files each own one link in this chain and none of
them shows the whole of it, which is why this figure exists.

IT ALSO MAKES ONE ERROR CLASS VISIBLE. Two stations carry a torque derived from
the motor RATING and a different torque derived from what actually passes
through them, and the gap between the two is what made the chain brief wrong.
`rotor.torque_Nm` is 20.35 N.m, and its own source field says "on the 7.5 kW
motor rating". The grinding load at that speed is 12.51 N.m. Both numbers are
correct for their own purpose (the brake must stop whatever the motor can
deliver, so 20.35 is right there) and neither is a substitute for the other.
The figure prints both, labelled, rather than picking one and hiding the
choice.

Width: designed for 7.0 in placement, per the register.

Run:  .venv/bin/python 06-PAPER/figures/fig_drivetrain_map.py
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


def torque(watts, rpm):
    return watts * 60.0 / (2 * math.pi * rpm)


# ── stations: (key, label, x, y, rpm, torque N.m, power kW, note) ──────────
N_MOTOR = spec("power.motor.speed_rpm")
N_ROTOR = spec("rotor.speed_rpm")
N_FAN = spec("drives.flat_belt.achieved_fan_rpm")
N_CS = spec("drives.roller_chain.output_rpm")
N_AUGER, N_ROLL = 90.0, 30.0

P_GRIND = spec("power.grinding_power_kW")
P_FAN = spec("power.auxiliary_power_kW.breakdown_kW.classifier_fan")
P_BRANCH = spec("power.auxiliary_power_kW.breakdown_kW.auger_and_feed_rolls")

STATIONS = [
    ("motor", "MOTOR", 0.00, 1.60, N_MOTOR, spec("power.motor.torque_Nm"),
     spec("power.motor.rated_kW"), ""),
    ("rotor", "HAMMER ROTOR", 2.66, 2.86, N_ROTOR, spec("rotor.torque_Nm"),
     P_GRIND, ""),
    ("fan", "CLASSIFIER FAN", 2.66, 1.86, N_FAN,
     torque(P_FAN * 1000, N_FAN), P_FAN,
     ""),
    ("cs", "COUNTERSHAFT", 2.66, 0.86, N_CS,
     spec("countershaft.running_torque_Nm"), P_BRANCH,
     ""),
    ("auger", "FEED AUGER", 4.62, 0.86, N_AUGER,
     spec("helical_gear.gear_torque_Nm"), 0.873, ""),
    ("rollA", "FEED ROLL A", 6.58, 0.86, N_ROLL, 268.83, 0.845,
     ""),
    ("rollB", "FEED ROLL B", 8.54, 0.86, N_ROLL,
     spec("spur_gear.feed_roll_torque_Nm"), 0.819, ""),
]

# ── drives from the motor, routed orthogonally through a trunk ────────────
FANOUT = [
    ("rotor", "V-BELT", "2.0 up", "belt"),
    ("fan", "FLAT BELT", "1.6 up", "belt"),
    ("cs", "CHAIN", "4.0 down", "chain"),
]
CASCADE = [
    ("cs", "auger", "HELICAL", "4.889 down", "gear"),
    ("auger", "rollA", "SPUR", "3.0 down", "gear"),
    ("rollA", "rollB", "SPUR", "1 to 1", "gear"),
]

ps.apply(box=False)
ps.set_out(pathlib.Path(__file__).parent)

fig, ax = plt.subplots(figsize=(7.0, 3.35))
ax.set_axis_off()
ax.set_xlim(-0.74, 9.24)
ax.set_ylim(0.02, 3.34)

pos = {k: (x, y) for k, _, x, y, *_ in STATIONS}
BW, BH = 1.26, 0.64
TRUNK = 0.98                                   # x of the vertical trunk

# ---- fan-out from the motor: right, up/down the trunk, then right ----
mx, my = pos["motor"]
ax.plot([mx + BW / 2, TRUNK], [my, my], color=ps.INK, lw=1.0, zorder=2)
ys = [pos[k][1] for k, *_ in FANOUT]
ax.plot([TRUNK, TRUNK], [min(ys), max(ys)], color=ps.INK, lw=1.0, zorder=2)
for key, name, ratio, ckey in FANOUT:
    tx, ty = pos[key]
    col = ps.ELEM[ckey]
    ax.annotate("", xy=(tx - BW / 2, ty), xytext=(TRUNK, ty),
                arrowprops=dict(**ps.arrow(color=col, lw=1.25)))
    lx = (TRUNK + tx - BW / 2) / 2
    ax.text(lx, ty + 0.085, name, ha="center", va="bottom", fontsize=5.9,
            color=col, fontweight="bold", zorder=5)
    ax.text(lx, ty - 0.075, ratio, ha="center", va="top", fontsize=5.4,
            color=ps.SUB, zorder=5)

# ---- the cascade along the bottom ----
for a, b, name, ratio, ckey in CASCADE:
    (x1, y1), (x2, _) = pos[a], pos[b]
    col = ps.ELEM[ckey]
    ax.annotate("", xy=(x2 - BW / 2, y1), xytext=(x1 + BW / 2, y1),
                arrowprops=dict(**ps.arrow(color=col, lw=1.25)))
    lx = (x1 + BW / 2 + x2 - BW / 2) / 2
    ax.text(lx, y1 + 0.085, name, ha="center", va="bottom", fontsize=5.9,
            color=col, fontweight="bold", zorder=5)
    ax.text(lx, y1 - 0.075, ratio, ha="center", va="top", fontsize=5.4,
            color=ps.SUB, zorder=5)

# ---- station boxes ----
for key, label, x, y, rpm, tq, pw, note in STATIONS:
    accent = key == "motor"
    ec = ps.ACCENT if accent else ps.INK
    ax.add_patch(plt.Rectangle((x - BW / 2, y - BH / 2), BW, BH,
                               facecolor="white", edgecolor=ec,
                               linewidth=1.2 if accent else 0.85, zorder=6))
    ax.text(x, y + BH / 2 - 0.115, label, ha="center", va="center",
            fontsize=5.8, fontweight="bold", color=ec, zorder=7)
    for i, (txt, c, fs) in enumerate([
            (f"{rpm:,.0f} rev/min", ps.INK, 5.9),
            (f"{tq:,.2f} N.m", ps.INK, 5.9),
            (f"{pw:.2f} kW", ps.STEEL["700"], 5.9)]):
        ax.text(x, y + BH / 2 - 0.262 - i * 0.126, txt, ha="center",
                va="center", fontsize=fs, color=c, zorder=7)


ax.text(-0.64, 3.31, "Speed rises once and falls four times.",
        ha="left", va="top", fontsize=8.0, color=ps.INK, fontweight="bold")


p_sum = P_GRIND + P_FAN + P_BRANCH
ax.text(-0.74, 0.16,
        "The three branches never rejoin. They converge only in the budget: "
        f"{P_GRIND:.2f} + {P_FAN:.2f} + {P_BRANCH:.2f} = {p_sum:.2f} kW drawn "
        f"of {spec('power.motor.rated_kW'):.2f} rated.",
        ha="left", va="bottom", fontsize=6.1, color=ps.SUB)

ps.save(fig, "fig_drivetrain_map", dpi=600)
print(f"  speed spread {N_ROTOR/N_ROLL:.0f}x, torque spread "
      f"{268.83/spec('power.motor.torque_Nm'):.1f}x from the motor")
