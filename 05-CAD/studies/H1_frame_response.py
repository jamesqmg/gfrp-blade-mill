"""H1: the frame's forced response to rotor unbalance, swept through running speed.

WHY. S4 shows the frame's first mode at 1.31 times the rotor's running line, and
M1 that the rotor itself clears it. Both answer "is it near resonance?" and
neither answers what James asked, 2026-09-26: HOW MUCH DOES IT SHAKE. A mode
1.31x above running speed still amplifies the unbalance force, and only a
forced response puts a number on it that a vibration standard can judge.

WHAT. The S4 beam model exactly as S4 builds it (its frame, bracing, masses and
feet), loaded by the rotor's ISO 21940-11 G 6.3 unbalance force, which ROTATES:
horizontal and vertical components equal in size and 90 degrees apart, split
over the two bearing pedestals. The dynamic stiffness K(1 + i eta) - omega^2 M is
solved at every frequency from 5 Hz to 1.5x the running line, and the unbalance force is scaled
with the square of speed as a real one is. Reported at the pedestals: peak
displacement and RMS vibration velocity, v_rms = omega |u| / sqrt 2.

DAMPING IS DECLARED, NOT COMPUTED. Loss factor eta = 2 zeta with zeta = 0.02,
the usual value for a bolted and welded steel structure. The result at the
running line is not sensitive to it, because 1x sits below the mode, not on it;
the sweep prints the running-line velocity at zeta = 0.01 and 0.05 to show that.

HAND CHECK. One degree of freedom: the pedestal's static deflection under the
unbalance force, from the same K, times the dynamic magnification of mode 1,
1 / sqrt((1 - r^2)^2 + (2 zeta r)^2), r = f_1x / f_1. It ignores every mode but
the first, so it should land within a few tens of percent of the full solve.

Run:  .venv/bin/python 05-CAD/studies/H1_frame_response.py
"""
import contextlib
import io
import json
import math
import pathlib
import sys

import numpy as np
from scipy.sparse.linalg import spsolve

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(HERE.parents[1] / "_assets"))

ZETA = 0.02
F_LO, N_F = 5.0, 400   # the sweep runs to 1.5x the running line; the rotor never passes 1x

# ── the S4 model, built by S4 itself so the two can never drift apart ──────
# S4 ends in sys.exit with its own pass/fail, so the exit is caught here and its
# namespace kept: runpy.run_path would lose it, so exec in an explicit dict.
s4 = {"__name__": "S4_for_H1", "__file__": str(HERE / "S4_frame.py")}
with contextlib.redirect_stdout(io.StringIO()):
    try:
        exec(compile((HERE / "S4_frame.py").read_text(), str(HERE / "S4_frame.py"), "exec"), s4)
    except SystemExit as e:
        if e.code not in (0, None):
            raise SystemExit("S4 fails its own checks; fix S4 before reading H1")
fr, feet, extra = s4["fr"], s4["feet"], s4["extra"]
F_1X_UNBAL, N_ROTOR = s4["F_unbal"], s4["N_ROTOR"]
f_1x = N_ROTOR / 60.0
f_modes = s4["freqs"]
nearest, STATIONS, z_ped_at = s4["nearest"], s4["STATIONS"], s4["z_ped_at"]
pedestals = [nearest((0.0, y, z_ped_at[y])) for y in (STATIONS["bearing_A"], STATIONS["bearing_B"])]

K, M = fr._assemble()
M = M.tolil()
for i, kg in extra.items():
    for c in range(3):
        M[6 * i + c, 6 * i + c] += kg
M = M.tocsr()
n = len(fr.nodes) * 6
free = np.ones(n, dtype=bool)
for i in feet:
    free[6 * i:6 * i + 6] = False
idx = np.where(free)[0]
Kf = K[idx][:, idx].tocsc()
Mf = M[idx][:, idx].tocsc()


def force(f_hz):
    """The rotating unbalance at f_hz: F grows with the square of speed.
    x and z are equal and 90 degrees apart, the complex form of a rotating vector."""
    F = F_1X_UNBAL * (f_hz / f_1x) ** 2
    vec = np.zeros(n, dtype=complex)
    for nd in pedestals:
        vec[6 * nd + 0] += F / 2
        vec[6 * nd + 2] += -1j * F / 2
    return vec[idx]


def response(f_hz, zeta):
    """Complex displacements (mm) at every free dof. K in N/mm and M in kg, so
    omega^2 M must be divided by 1000 to come out in N/mm (see _frame_fea)."""
    w = 2 * math.pi * f_hz
    Z = Kf * (1 + 2j * zeta) - (w ** 2 / 1000.0) * Mf
    return spsolve(Z.tocsc(), force(f_hz))


def pedestal_velocity(u, f_hz):
    """Worst pedestal: peak displacement (mm) and RMS velocity (mm/s), in the
    plane the rotating force acts in (x and z)."""
    full = np.zeros(n, dtype=complex)
    full[idx] = u
    worst_u, worst_v = 0.0, 0.0
    for nd in pedestals:
        amp = math.hypot(abs(full[6 * nd + 0]), abs(full[6 * nd + 2]))
        worst_u = max(worst_u, amp)
        worst_v = max(worst_v, 2 * math.pi * f_hz * amp / math.sqrt(2))
    return worst_u, worst_v


F_HI = 1.5 * f_1x
freqs = np.linspace(F_LO, F_HI, N_F)
sweep = [pedestal_velocity(response(f, ZETA), f) for f in freqs]
u_1x, v_1x = pedestal_velocity(response(f_1x, ZETA), f_1x)
v_band = {z: pedestal_velocity(response(f_1x, z), f_1x)[1] for z in (0.01, 0.05)}
run_up = [k for k, f in enumerate(freqs) if f <= f_1x]
i_peak = max(run_up, key=lambda k: sweep[k][1])  # worst point the machine actually passes

# ── hand check, one degree of freedom on mode 1 ────────────────────────────
u_static = np.zeros(n)
u_static[idx] = spsolve(Kf, np.real(force(f_1x)))
u_st = max(abs(u_static[6 * nd + 0]) for nd in pedestals)
r = f_1x / f_modes[0]
mag = 1 / math.sqrt((1 - r ** 2) ** 2 + (2 * ZETA * r) ** 2)
u_hand = u_st * mag
v_hand = 2 * math.pi * f_1x * u_hand / math.sqrt(2)

print("H1  FRAME FORCED RESPONSE TO ROTOR UNBALANCE")
print("=" * 78)
print(f"  unbalance, ISO 21940-11 G 6.3 at {N_ROTOR:.0f} rev/min   {F_1X_UNBAL:>9.1f} N, rotating")
print(f"  running line f_1x                               {f_1x:>9.2f} Hz")
print(f"  frame mode 1 (S4)                               {f_modes[0]:>9.2f} Hz   r = {r:.3f}")
print(f"  damping, declared                               zeta = {ZETA}")
print()
print(f"  FULL SOLVE at the running line, worst pedestal")
print(f"    peak displacement                             {u_1x*1000:>9.2f} um")
print(f"    RMS velocity                                  {v_1x:>9.3f} mm/s")
print(f"    at zeta 0.01 / 0.05                           {v_band[0.01]:.3f} / {v_band[0.05]:.3f} mm/s")
print(f"  worst on run-up (0 to 1x)                       {sweep[i_peak][1]:>9.3f} mm/s at {freqs[i_peak]:.1f} Hz")
print()
print(f"  HAND CHECK, one degree of freedom on mode 1")
print(f"    static pedestal deflection under F            {u_st*1000:>9.3f} um")
print(f"    magnification 1/sqrt((1-r^2)^2+(2 zeta r)^2)  {mag:>9.3f}")
print(f"    dynamic displacement                          {u_hand*1000:>9.2f} um")
print(f"    RMS velocity                                  {v_hand:>9.3f} mm/s")
print(f"    full solve / hand                             {v_1x / v_hand:>9.2f}")
print(f"  ISO 20816-1 class I, zone A below 0.71 mm/s: running line is {0.71 / v_1x:.0f}x inside it")

# ── figure ────────────────────────────────────────────────────────────────
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

ps.apply(grid=True)
fig, ax = plt.subplots(figsize=(6.5, 3.6))
ax.semilogy(freqs, [v for _, v in sweep], color=ps.INK, lw=1.2, label="pedestal RMS velocity, full solve")
ax.axvline(f_1x, color=ps.ACCENT, lw=1.0, ls="--", label=f"running line, {f_1x:.1f} Hz")
for fm in [m for m in f_modes if m <= F_HI]:
    ax.axvline(fm, color=ps.STEEL["500"], lw=0.7, ls=":")
# ISO 20816-1:2016 (current, confirmed 2021 on iso.org) carries forward the
# ISO 10816-1 class I zone boundaries for small machines up to 15 kW: A/B 0.71,
# B/C 1.8, C/D 4.5 mm/s RMS. SOURCE OWED: those three values were read from
# secondary summaries, not the standard's own annex, which is paywalled.
for v_z, lab in ((0.71, "A/B"), (1.8, "B/C"), (4.5, "C/D")):
    ax.axhline(v_z, color=ps.STEEL["700"], lw=0.7)
    ax.text(F_HI - 1, v_z * 1.08, f"zone {lab}, {v_z} mm/s", fontsize=7, color=ps.STEEL["700"], ha="right")
ax.plot([f_1x], [v_1x], "o", color=ps.ACCENT, ms=5)
ax.plot([f_1x], [v_hand], "s", mfc="none", color=ps.INK, ms=6, label="one degree of freedom, hand")
ax.annotate(f"{v_1x:.2f} mm/s", (f_1x, v_1x), xytext=(-70, 18), textcoords="offset points",
            fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.6, color=ps.INK))
ax.set_xlabel("Rotor speed as frequency, Hz")
ax.set_ylabel("RMS velocity, mm/s")
ax.set_xlim(F_LO, F_HI)
ax.legend(loc="lower right", fontsize=7.5, frameon=False)
out = HERE.parent / "exports" / "studies"
out.mkdir(parents=True, exist_ok=True)
fig.tight_layout()
fig.savefig(out / "H1_frame_response.png", dpi=300)
plt.close(fig)

summary = {"F_unbal_N": F_1X_UNBAL, "f_1x_Hz": f_1x, "mode1_Hz": float(f_modes[0]), "r": r,
           "zeta": ZETA, "u_1x_um": u_1x * 1000, "v_rms_1x_mm_s": v_1x,
           "v_rms_1x_zeta01": v_band[0.01], "v_rms_1x_zeta05": v_band[0.05],
           "v_peak_sweep_mm_s": sweep[i_peak][1], "f_peak_sweep_Hz": float(freqs[i_peak]),
           "u_static_um": u_st * 1000, "magnification": mag, "v_rms_hand_mm_s": v_hand,
           "full_over_hand": v_1x / v_hand, "zone_AB_mm_s": 0.71,
           "margin_to_zone_A": 0.71 / v_1x}
(out / "H1_frame_response.json").write_text(json.dumps(summary, indent=1))
print(f"  -> {out / 'H1_frame_response.png'}")
