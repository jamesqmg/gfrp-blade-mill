"""T10. Watching the machine through its own motor: an EWMA chart on grinding energy.

ADDED 2026-09-28 from Quality Assurance (MSE144). The one quantity this machine
measures for free is its power draw, and power over throughput is the specific
grinding energy T5 already models. A sustained rise in it is what blunting
hammers, a blinding screen or a change in the feed look like from outside, so
it is the natural statistic to chart.

IN-CONTROL MODEL. T5's posterior at the 8 mm screen: log E ~ N(mu8, s^2) with
s^2 = sigma_fabric^2 + sigma_run^2 (posterior medians). A charted point is the
mean of n readings of log E; one reading per lot (n = 1) and eight per shift
(n = 8, hourly) are compared. The fabric term does not average down within a
shift, since one shift grinds one lot of blade; only the run term does.

CHART. EWMA, lambda = 0.1, limits L sigma_z with L = 2.7, the usual pairing for
an in-control average run length near 500 (Montgomery's tables, NOT yet cited;
the ARL0 is computed here by simulation rather than taken from the table).

WHAT IS SIMULATED, STATED. Panel (a) is an illustration drawn from the
in-control model with a 10 percent rise introduced at point 40. It is not
measured data; no machine exists yet. The ARL curve in (b) is exact to
simulation error.
"""
import json

import numpy as np

import _quant as q
import matplotlib.pyplot as plt

RNG = np.random.default_rng(10)
t5 = json.loads((q.OUT / "T5_grinding_energy.json").read_text())
MU, SF, SR = t5["log_e8_med"], t5["sfab_med"], t5["sig_med"]
LAM, L = 0.1, 2.7


def sd_point(n):
    return np.sqrt(SF ** 2 + SR ** 2 / n)


def ewma_limits(n):
    return L * sd_point(n) * np.sqrt(LAM / (2 - LAM))


def arl(shift, n, reps=4000, cap=5000):
    """Average run length to a signal, EWMA on log E, a multiplicative shift (1 + shift) from point 1."""
    s, lim = sd_point(n), ewma_limits(n)
    runs = np.empty(reps)
    for r in range(reps):
        z, t = 0.0, 0
        while t < cap:
            t += 1
            x = RNG.normal(np.log1p(shift), s)
            z = LAM * x + (1 - LAM) * z
            if abs(z) > lim:
                break
        runs[r] = t
    return runs.mean()


shifts = np.array([0.0, 0.025, 0.05, 0.075, 0.10, 0.15, 0.20, 0.30])
arl1 = {n: np.array([arl(sh, n, reps=1500 if sh == 0 else 3000) for sh in shifts]) for n in (1, 8)}
for n in (1, 8):
    print(f"  n = {n}: ARL0 {arl1[n][0]:.0f} points; 10% rise detected in {arl1[n][4]:.1f} points, "
          f"20% in {arl1[n][6]:.1f}")

q.use()
fig = plt.figure(figsize=(q.WIDTH, 7.4))
gs = fig.add_gridspec(2, 1, hspace=0.85)
ax = fig.add_subplot(gs[0])
n = 8
N_PTS, SHIFT_AT = 80, 40
x = MU + RNG.normal(0, sd_point(n), N_PTS)
x[SHIFT_AT:] += np.log1p(0.10)
z = np.zeros(N_PTS)
for t in range(N_PTS):
    z[t] = LAM * (x[t] - MU) + (1 - LAM) * (z[t - 1] if t else 0.0)
lim = ewma_limits(n)
sig_at = int(np.argmax(np.abs(z) > lim)) if np.any(np.abs(z) > lim) else None
k = np.arange(1, N_PTS + 1)
ax.plot(k, (np.exp(x - MU) - 1) * 100, "o", color=q.V["400"], ms=3, label="shift mean of log energy, 8 hourly readings")
ax.plot(k, (np.exp(z) - 1) * 100, color=q.V["800"], lw=1.3, label=rf"EWMA, $\lambda$ = {LAM}")
ax.axhline((np.exp(lim) - 1) * 100, color=q.LIMIT, lw=1.0, label=f"control limits, L = {L}")
ax.axhline((np.exp(-lim) - 1) * 100, color=q.LIMIT, lw=1.0)
ax.axvline(SHIFT_AT + 0.5, color=q.OCHRE, lw=1.0, ls="--", label="10% rise begins (simulated)")
if sig_at is not None:
    ax.plot(sig_at + 1, (np.exp(z[sig_at]) - 1) * 100, "s", color=q.OCHRE, ms=7, mec=q.INK, label="first signal")
ax.set_xlim(0, N_PTS + 1)
ax.set_xlabel("production shift")
ax.set_ylabel("specific energy against\nin-control median, percent")
ax.set_title("(a)", loc="left", fontweight="normal")
q.legend_below(ax, ncol=2, dy=-0.25)
ax = fig.add_subplot(gs[1])
ax.plot(shifts * 100, arl1[1], "o-", color=q.OCHRE, label="one reading per lot")
ax.plot(shifts * 100, arl1[8], "s-", color=q.V["800"], label="eight readings per shift")
ax.set_yscale("log")
ax.set_xlabel("sustained rise in specific energy, percent")
ax.set_ylabel("average run length to a signal")
ax.set_title("(b)", loc="left", fontweight="normal")
q.legend_below(ax, ncol=2, dy=-0.25)
q.save(fig, "T10_energy_monitor", lam=LAM, L=L, arl0_n1=arl1[1][0], arl0_n8=arl1[8][0],
       arl10_n1=arl1[1][4], arl10_n8=arl1[8][4], arl20_n1=arl1[1][6], arl20_n8=arl1[8][6],
       sd_point_n1=sd_point(1), sd_point_n8=sd_point(8), first_signal=sig_at + 1 if sig_at is not None else -1)
