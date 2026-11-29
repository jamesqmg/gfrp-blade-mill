"""Figure slot 36: the chamber mount clears both forcing frequencies, and the question is how much mass that survives.

WHAT IT SHOWS. The chamber mount's natural frequency against the mass it
carries, with the two forcing frequencies that reach it through the frame and
the separation band each one needs. The mount is a lumped mass on four
cantilever brackets in parallel, so its frequency falls as the inverse square
root of the mass, and the curve is the whole design space rather than one point.

THE TWO FORCING FREQUENCIES. 1x rotor unbalance at the running speed, and pin
pass, the hammer stations sweeping past at the pin count times 1x. A mount
frequency has to clear each by a separation ratio, EITHER ABOVE OR BELOW, and
this mount clears both from above.

WHY IT IS PLOTTED AGAINST MASS AND NOT DRAWN AS THREE NUMBERS. Three numbers say
the mount passes. They do not say by how much it would survive being loaded,
and on this project that is the live question: the frame went from 303 kg to
over 1,000 kg once the feed train was lifted onto it, and mass has arrived late
more than once. The curve answers it directly. The chamber can gain a stated
amount of mass before the mount frequency falls onto the pin pass band, and that
number is a commissioning and modification limit a reader can use, not a margin
they have to take on trust.

WHAT THE FIGURE DELIBERATELY DOES NOT SHOW. This is not a Campbell diagram and
does not replace one. Slot 46 sweeps frequency against SPEED and is about which
orders cross which modes on the way up. This sweeps against MASS at fixed speed
and is about how much load the mount tolerates before a clearance closes. The
two ask different questions of the same machine.

Data: 02-SPEC/params.json chamber_mount block and scripts/chamber_mount.py. The
frequency model is the published one, f proportional to the inverse square root
of the supported mass, anchored on the published design point; the separation
ratio is RECOVERED from the check allowables rather than assumed.

Width: designed for 5.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_mount_freq.py
"""
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
REC = json.loads((ROOT / "03-CALCULATIONS" / "checks"
                  / "chamber_mount.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


M_DESIGN = spec("chamber_mount.supported_mass_kg")
F_MOUNT = spec("chamber_mount.mount_frequency_Hz")
N_PINS = spec("rotor.pin_count")
F_ROTOR = spec("rotor.speed_rpm") / 60.0
F_PIN = F_ROTOR * N_PINS

CHK_1X = next(c for c in REC["checks"] if "clear of 1x rotor" in c["label"])
CHK_PIN = next(c for c in REC["checks"] if "clear of pin pass" in c["label"])
F_EXACT = CHK_1X["value"]                    # the unrounded frequency

# The separation ratio is an outside rule the calculation declares. It is
# RECOVERED from the allowables rather than written here again, so this figure
# cannot disagree with the check it is drawing.
SEPARATION = CHK_1X["allowable"] / F_ROTOR


def mount_hz(mass):
    """f goes as the inverse square root of the carried mass, because the
    bracket stiffness is set by the post section and does not move."""
    return F_EXACT * np.sqrt(M_DESIGN / np.asarray(mass, dtype=float))


# the mass at which the mount would fall onto the pin pass separation band
M_LIMIT = M_DESIGN * (F_EXACT / (SEPARATION * F_PIN)) ** 2

# ── THE GATE ──────────────────────────────────────────────────────────────
# 1. The separation ratio recovered from BOTH checks must be the same number.
#    If they ever disagree, the two allowables were not built from one rule.
sep_pin = CHK_PIN["allowable"] / F_PIN
if abs(sep_pin - SEPARATION) > 1e-6:
    raise SystemExit(
        f"the separation ratio is {SEPARATION:.4f} on the 1x check and "
        f"{sep_pin:.4f} on the pin pass check. They should be one declared "
        f"rule applied twice.")

# 2. The curve must pass through the published design point, and its two
#    clearances must be the ones chamber_mount.py published.
if abs(float(mount_hz(M_DESIGN)) - F_MOUNT) > 5e-3 * F_MOUNT:
    raise SystemExit(
        f"the curve gives {float(mount_hz(M_DESIGN)):.2f} Hz at the design "
        f"mass, params.json records {F_MOUNT} Hz.")
for name, got, chk in (("1x rotor", F_EXACT / CHK_1X["allowable"], CHK_1X),
                       ("pin pass", F_EXACT / CHK_PIN["allowable"], CHK_PIN)):
    if abs(got - chk["ratio"]) > 5e-3 * chk["ratio"]:
        raise SystemExit(
            f"{name} clearance: this figure computes {got:.4f}x, "
            f"chamber_mount.json recorded {chk['ratio']:.4f}x.")
    if not chk["ok"]:
        raise SystemExit(f"chamber_mount.json says the {name} check FAILS.")

# 3. The mount must clear both from ABOVE, which is what the figure draws. A
#    mount that cleared from below would need the bands drawn the other way up
#    and a different caption.
if F_EXACT <= SEPARATION * F_PIN:
    raise SystemExit(
        f"the mount at {F_EXACT:.1f} Hz no longer sits above the pin pass "
        f"band. This figure draws both clearances from above.")

# 4. The mass headroom must be positive and finite, or the figure's headline
#    number does not exist.
if not (M_LIMIT > M_DESIGN):
    raise SystemExit(
        f"the mount is already at or past its mass limit: {M_LIMIT:.1f} kg "
        f"against a design mass of {M_DESIGN:.1f} kg.")

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, ax = plt.subplots(figsize=(5.5, 4.1))

m = np.linspace(M_DESIGN * 0.55, M_LIMIT * 1.55, 600)
ax.plot(m, mount_hz(m), color=ps.INK, lw=1.9, zorder=6)

# the two forcing frequencies and the band each needs kept clear
for f_force, label, fill in ((F_PIN, f"pin pass, {N_PINS:.0f} x 1x",
                              ps.WARM["pale"]),
                             (F_ROTOR, "1x rotor unbalance",
                              ps.STEEL["300"])):
    ax.axhspan(f_force, f_force * SEPARATION, color=fill, alpha=0.9, lw=0,
               zorder=1)
    ax.axhline(f_force, color=ps.SUB, lw=0.8, zorder=3)
    ax.text(m[0] + 1.5, f_force * SEPARATION + 9, label, fontsize=6.8,
            color=ps.SUB, ha="left", va="bottom")

ax.plot([M_DESIGN], [F_EXACT], "D", ms=5.6, color=ps.ACCENT, zorder=8)
ps.callout(ax, (M_DESIGN, F_EXACT), (M_DESIGN + 26, F_EXACT + 110),
           f"as designed, {M_DESIGN:.1f} kg at {F_EXACT:.0f} Hz", wrap=20,
           fontsize=6.8)

ax.plot([M_LIMIT], [SEPARATION * F_PIN], "o", ms=5.2, color=ps.ACCENT,
        zorder=8)
ps.callout(ax, (M_LIMIT, SEPARATION * F_PIN), (M_LIMIT + 24, F_EXACT * 0.42),
           f"the mount reaches the pin pass band at {M_LIMIT:.0f} kg, "
           f"{M_LIMIT - M_DESIGN:.0f} kg of headroom", wrap=24, fontsize=6.8,
           color=ps.ACCENT)

ax.set_xlim(m[0], m[-1])
ax.set_ylim(0, F_EXACT * 1.42)
ax.set_xlabel("mass carried by the four brackets  [kg]")
ax.set_ylabel("mount natural frequency  [Hz]")
ax.grid(color=ps.GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)
ps.note(ax, f"separation ratio {SEPARATION:.2f}, declared outside the course "
            f"material", loc="upper right")

fig.subplots_adjust(top=0.98, bottom=0.135, left=0.115, right=0.98)
ps.save(fig, "fig_mount_freq", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    Two forcing frequencies reach the chamber mount through the frame: "
      f"1x rotor")
print(f"    unbalance at {F_ROTOR:.2f} Hz and pin pass, the "
      f"{N_PINS:.0f} hammer stations sweeping past,")
print(f"    at {F_PIN:.2f} Hz. Each needs clearing by {SEPARATION:.2f}, "
      f"either above or below, and the")
print(f"    mount clears both from above at {F_EXACT:.0f} Hz, by "
      f"{CHK_1X['ratio']:.2f} and {CHK_PIN['ratio']:.2f} respectively.")
print(f"    The mount is a lumped mass on four cantilever brackets, so its")
print(f"    frequency falls as the inverse square root of what it carries: the")
print(f"    chamber can gain {M_LIMIT - M_DESIGN:.0f} kg, "
      f"{(M_LIMIT/M_DESIGN - 1)*100:.0f} percent of its present "
      f"{M_DESIGN:.1f} kg, before the")
print(f"    frequency falls onto the pin pass band. That is a modification "
      f"limit,")
print(f"    not a margin: this project's frame went from 303 kg to over "
      f"1,000 kg once")
print(f"    the feed train was lifted onto it, and mass has arrived late more "
      f"than once.")
print()
print(f"  GATED against chamber_mount.json: separation {SEPARATION:.2f} "
      f"recovered identically")
print(f"  from both allowables, the curve passes through "
      f"{float(mount_hz(M_DESIGN)):.1f} Hz at {M_DESIGN:.1f} kg, and both")
print(f"  clearances reproduce the published {CHK_1X['ratio']:.3f}x and "
      f"{CHK_PIN['ratio']:.3f}x.")
