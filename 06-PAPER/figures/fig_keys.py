"""Figure slot 32: sixteen keys, and not one of them is sized by strength.

WHAT IT SHOWS. Every hub-on-shaft joint in the machine, sixteen of them across
six shafts and the motor's second shaft extension, with three lengths on one row each: the length the key needs in
SHEARING, the length it needs in CRUSHING, and the hub it actually has to fill.
The x axis is logarithmic because the three quantities are two orders of
magnitude apart, which is itself the finding.

TWO RESULTS, AND THE SECOND IS THE ONE WORTH READING.

    Crushing governs at every joint, never shearing. For a rectangular sunk key
    that is a property of the SECTION, not of the load: crushing governs
    whenever w/t exceeds sigma_c/(2 tau), and Khurmi Table 13.1's sections are
    wider than they are thick on every row this machine uses. The crushing
    requirement is a fixed multiple of the shearing one on any given shaft.

    And then the hub governs both, by between 1.9 and 56.9 times. Key length is
    set by the HUB in every one of the sixteen cases and by strength in none.
    These shafts are sized by BENDING, so a key sized on torque alone is always
    far shorter than the hub it has to fill. keys.md reached that on the rotor
    shaft's two keys when the rotor shaft was the only designed shaft in the
    machine; the other fourteen joints, sized later, do not contradict it once.

WHY THAT IS WORTH A FIGURE AND NOT A SENTENCE. A reader who is told "the keys
are adequate" learns nothing. A reader who sees every joint's strength
requirement sitting one to two decades to the left of its hub can see that the
key calculation, done correctly, is not what decides these keys, and can see
which joint is closest to being the exception. That is the feed roll shaft's
reduction gear at 1.9x, and it is closest because it carries the largest torque
in the machine on the largest shaft.

WHY IT IS A DOT PLOT AND NOT BARS. Three related lengths per row, spanning two
decades, compared against each other rather than summed or ranked. Bars on a
log axis stop encoding magnitude by length, which SPRINT-PLAN records as a real
defect found in batch 1.

Data: 03-CALCULATIONS/checks/key_sizing_drivetrain.json for every joint's hub
and its strength requirement, and 02-SPEC/params.json for the shaft diameters
and torques. Khurmi Table 13.1 is transcribed below and the transcription is
VERIFIED rather than trusted: the gate recomputes each joint's crushing length
from torque, diameter and the transcribed section, and refuses to draw if it
disagrees with what key_sizing_drivetrain.py published.

DECLARED: the motor's non-drive-end extension is 28 mm, from the WEG W22
catalogue via motor_shaft_loads.py and OPEN-QUESTIONS 46. It is not a params
key because no other file needs it. The gate below checks it the same way it
checks everything else.

Width: designed for 6.5 in placement. The register said 5.5 in when this slot
covered the two rotor-shaft keys; it now covers sixteen joints and needs the
width for their names.

Run:  .venv/bin/python 06-PAPER/figures/fig_keys.py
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
REC = json.loads((ROOT / "03-CALCULATIONS" / "checks"
                  / "key_sizing_drivetrain.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# Khurmi Table 13.1, IS 2292 and 2293-1974 (Reaffirmed 1992), transcribed in
# FULL and not as the rows this machine happens to use. A partial
# transcription is what let the line shaft cite a row that does not exist.
TABLE_13_1 = [
    (6, 2, 2), (8, 3, 3), (10, 4, 4), (12, 5, 5), (17, 6, 6), (22, 8, 7),
    (30, 10, 8), (38, 12, 8), (44, 14, 9), (50, 16, 10), (58, 18, 11),
    (65, 20, 12), (75, 22, 14), (85, 25, 14), (95, 28, 16), (110, 32, 18),
    (130, 36, 20), (150, 40, 22), (170, 45, 25), (200, 50, 28),
    (230, 56, 32), (260, 63, 32), (290, 70, 36), (330, 80, 40),
    (380, 90, 45), (440, 100, 50),
]
TAU_KEY, SIGMA_C_KEY = 42.0, 70.0      # Khurmi Ex. 13.1, mild steel key

# shaft name as key_sizing_drivetrain.py labels it -> (diameter mm, torque N.m)
SHAFTS = {
    "rotor shaft": (spec("rotor_shaft.diameter_mm"), spec("rotor.torque_Nm")),
    "countershaft": (spec("countershaft.diameter_mm"),
                     spec("countershaft.design_torque_Nm")),
    "line shaft": (spec("lineshaft.diameter_mm"),
                   spec("lineshaft.design_torque_Nm")),
    "motor NDE extension": (28.0, spec("lineshaft.design_torque_Nm")),
    "auger shaft": (spec("auger_shaft.diameter_mm"),
                    spec("auger_shaft.design_torque_Nm")),
    "feed roll shaft, driven": (spec("feed_roll_shaft.diameter_mm"),
                                spec("feed_roll_shaft.design_torque_Nm")),
    "feed roll shaft, idler": (spec("feed_roll_shaft.diameter_mm"),
                               spec("feed_roll_shaft.oneone_torque_Nm")),
}


def key_section(d):
    """Table 13.1 is BANDED. Take the first row whose bound is at or above d."""
    for bound, w, t in TABLE_13_1:
        if d <= bound:
            return w, t
    raise SystemExit(f"shaft {d} mm is off the end of Khurmi Table 13.1")


def l_shear(torque_nmm, w, d):
    return 2 * torque_nmm / (w * TAU_KEY * d)


def l_crush(torque_nmm, t, d):
    return 4 * torque_nmm / (t * SIGMA_C_KEY * d)


# ── the joints, read from what the calculation published ──────────────────
SUFFIX = " hub exceeds the strength length"
joints = []
for c in REC["checks"]:
    if not c["label"].endswith(SUFFIX) or c["value"] is None:
        continue
    shaft, joint = c["label"][:-len(SUFFIX)].split(": ", 1)
    if shaft not in SHAFTS:
        raise SystemExit(
            f"key_sizing_drivetrain.json names a shaft this figure does not "
            f"know, '{shaft}'. Add it to SHAFTS with its diameter and torque "
            f"rather than letting the figure drop a joint silently.")
    d, torque_nm = SHAFTS[shaft]
    w, t = key_section(d)
    joints.append(dict(shaft=shaft, joint=joint, d=d, w=w, t=t,
                       hub=c["value"], req=c["allowable"], ratio=c["ratio"],
                       shear=l_shear(torque_nm * 1000.0, w, d),
                       crush=l_crush(torque_nm * 1000.0, t, d)))

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. EVERY JOINT IS DRAWN. A figure that silently plots fifteen of sixteen
#    joints is worse than no figure, and the count is published.
want = next(c for c in REC["checks"] if "every joint in the drivetrain" in
            c["label"])
if len(joints) != int(want["value"]):
    raise SystemExit(
        f"this figure found {len(joints)} joints, key_sizing_drivetrain.json "
        f"says the machine has {int(want['value'])}. One is being dropped.")

# 2. THE TRANSCRIPTION OF TABLE 13.1 IS VERIFIED, NOT TRUSTED. If a band, a
#    diameter or a torque is wrong here, the recomputed crushing length will
#    not match what the calculation published, and this refuses to draw.
for j in joints:
    if abs(j["crush"] - j["req"]) > 5e-3 * max(1.0, j["req"]):
        raise SystemExit(
            f"{j['shaft']}, {j['joint']}: this figure recomputes a crushing "
            f"length of {j['crush']:.3f} mm from a {j['w']}x{j['t']} key on a "
            f"{j['d']:.0f} mm shaft, key_sizing_drivetrain.json published "
            f"{j['req']:.3f} mm. The Table 13.1 band, the diameter or the "
            f"torque is wrong here.")

# 3. CRUSHING MUST STILL GOVERN EVERYWHERE, because the figure says so.
for j in joints:
    if j["crush"] < j["shear"]:
        raise SystemExit(
            f"{j['shaft']}, {j['joint']}: shearing now governs, "
            f"{j['shear']:.3f} mm against {j['crush']:.3f} mm crushing. The "
            f"figure's second claim would be false.")

# 4. THE HUB MUST STILL GOVERN EVERYWHERE. The moment one joint becomes
#    strength-limited, this is a different figure with a different caption.
strength_limited = [j for j in joints if j["hub"] < j["req"]]
if strength_limited:
    raise SystemExit(
        "these joints are now sized by STRENGTH, not by their hub: "
        + "; ".join(f"{j['shaft']} {j['joint']}" for j in strength_limited))

tight = min(joints, key=lambda j: j["ratio"])
loose = max(joints, key=lambda j: j["ratio"])
RATIO_CRUSH_SHEAR = {round(j["crush"] / j["shear"], 4) for j in joints}

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True, grid=False)
fig, ax = plt.subplots(figsize=(6.5, 5.1))

order, ylabels, group_at = [], [], {}
for shaft in SHAFTS:
    rows = [j for j in joints if j["shaft"] == shaft]
    if not rows:
        continue
    group_at[shaft] = (len(order), len(order) + len(rows) - 1)
    order.extend(rows)
    ylabels.extend(r["joint"] for r in rows)

y = np.arange(len(order))[::-1]          # first joint at the top

for yy, j in zip(y, order):
    # the slack between what strength asks for and what the hub provides
    ax.plot([j["req"], j["hub"]], [yy, yy], color=ps.STEEL["300"], lw=3.0,
            solid_capstyle="round", zorder=2)
    ax.plot([j["shear"], j["crush"]], [yy, yy], color=ps.RULE, lw=0.7,
            zorder=3)

ax.plot([j["shear"] for j in order], y, "o", ms=3.6, mfc="white",
        mec=ps.STEEL["600"], mew=1.0, zorder=5, label="required in shearing")
ax.plot([j["crush"] for j in order], y, "o", ms=4.4, color=ps.STEEL["700"],
        zorder=6, label="required in crushing, governs")
ax.plot([j["hub"] for j in order], y, "D", ms=4.8, color=ps.INK, zorder=7,
        label="hub length available")

# the two joints that bound the finding
for j, note_xy in ((tight, 1.0), (loose, 1.0)):
    yy = y[order.index(j)]
    ax.plot([j["hub"]], [yy], "D", ms=4.8, color=ps.ACCENT, zorder=8)
    ax.text(j["hub"] * 1.22, yy, f"{j['ratio']:.1f}x", fontsize=7.4,
            color=ps.ACCENT, ha="left", va="center", zorder=8)

# Shaft grouping, named once in its own column OUTSIDE the joint names, so
# neither label sits on the other. x is in axes fractions, y in data.
tr = ax.get_yaxis_transform()
for shaft, (lo, hi) in group_at.items():
    y_hi, y_lo = y[lo], y[hi]
    ax.plot([-0.395, -0.395], [y_lo - 0.34, y_hi + 0.34], color=ps.RULE,
            lw=0.9, zorder=4, transform=tr, clip_on=False)
    ax.text(-0.415, (y_lo + y_hi) / 2, shaft, fontsize=6.6, color=ps.SUB,
            ha="right", va="center", transform=tr, clip_on=False)

ax.set_yticks(y)
ax.set_yticklabels(ylabels, fontsize=7.0)
ax.set_ylim(-0.8, len(order) - 0.2)
ax.set_xscale("log")
ax.set_xlim(0.45, 620)
ax.set_xlabel("key length  [mm, logarithmic]")
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color=ps.GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.105), ncol=3,
          fontsize=6.6, frameon=True, framealpha=1.0, edgecolor=ps.RULE,
          borderpad=0.6, columnspacing=1.8, handlelength=1.6)
# The allowables belong in the caption, not on the image. House rule 1.
ps.note(ax, "Khurmi Ex. 13.1", loc="lower left")

fig.subplots_adjust(top=0.985, bottom=0.165, left=0.425, right=0.985)
ps.save(fig, "fig_keys", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    All {len(joints)} hub-on-shaft joints in the machine, across "
      f"{len(group_at)} shafts. Crushing")
print(f"    governs every one of them and shearing governs none, because a")
print(f"    Table 13.1 section is wider than it is thick and crushing governs")
print(f"    whenever w/t exceeds sigma_c/(2 tau). The hub then governs both, by")
print(f"    between {tight['ratio']:.1f} and {loose['ratio']:.1f} times: key "
      f"length is set by the HUB at every")
print(f"    joint and by strength at none, because these shafts are sized by")
print(f"    BENDING and a key sized on torque alone is far shorter than the hub")
print(f"    it fills. The tightest is the {tight['joint']} on the "
      f"{tight['shaft']},")
print(f"    at {tight['ratio']:.1f}x, which carries the largest torque in the "
      f"machine; the loosest")
print(f"    is the {loose['joint']} on the {loose['shaft']}, at "
      f"{loose['ratio']:.1f}x.")
print(f"    Mild steel key throughout, tau {TAU_KEY:.0f} MPa and sigma_c "
      f"{SIGMA_C_KEY:.0f} MPa, Khurmi Ex. 13.1,")
print(f"    sections from Table 13.1 by shaft diameter.")
print()
print(f"  GATED against key_sizing_drivetrain.json: all {len(joints)} joints "
      f"drawn, every")
print(f"  crushing length recomputed from the transcribed Table 13.1 band and")
print(f"  matched, crushing governs at all {len(joints)}, hub governs at all "
      f"{len(joints)}.")
