"""T5. The weakest input in the machine, treated as the small sample it is.

The motor is sized on 23.1 kWh/t (83 kJ/kg), Cheng et al. 2021's figure for
TRIAX and BIAX at a 6 mm screen and 60 kg/h. That is ONE number off a designed
experiment of sixteen cells, two runs each: four fabrics (UD, TRIAX, BIAX, CSM),
two screens (6, 20 mm), two feed rates (10, 60 kg/h). A blade is a mixture of
those fabrics, so the fabric is not a factor we choose, it is a draw.

DATA. Figure 7(a) of Cheng et al. 2021, rendered and read bar by bar (the paper
prints no table). Each bar is a mean with an error bar; with two runs a cell,
the two runs are reconstructed as mean +/- half-range, declared. The 83 kJ/kg
in the text is the TOP of the TRIAX and BIAX 6-60 error bars, not their means
(74 and 69), so the design value already sits in the upper tail.

THREE READINGS OF THE SAME DATA.
  1. DOE (MSE133): effects of screen, feed and their interaction on log energy,
     fabric as a block; which factor moves the energy.
  2. Bootstrap of the eight 6-60 runs: the interval on the MEAN.
  3. Hierarchical Bayes (NUTS, pymc): log E = mu + screen + feed + screen x feed
     + fabric_j + noise, fabric_j ~ N(0, sigma_fab). The posterior predictive
     for a NEW fabric at 6-60 is what a blade of unknown lay-up needs.
Then each is pushed through the power budget, A.1 to A.4: P = E m_dot + aux,
m_dot 0.2 t/h, aux 1.99 kW, against the 7.5 kW motor.

Run with the interpreter that has pymc (miniconda):
  python 04-MATERIALS/mse/t5_grinding_energy.py
"""
import numpy as np

import _quant as q
import matplotlib.pyplot as plt

RNG = np.random.default_rng(20260928)
# Figure 7(a), Cheng et al. 2021: (fabric, screen mm, feed kg/h, mean kJ/kg, error bar kJ/kg)
CELLS = [("UD", 6, 60, 64, 5), ("UD", 20, 60, 35, 4.5), ("UD", 6, 10, 29, 8.5), ("UD", 20, 10, 19, 4),
         ("TRIAX", 6, 60, 74, 12), ("TRIAX", 20, 60, 37, 0.5), ("TRIAX", 6, 10, 32, 5), ("TRIAX", 20, 10, 25, 7),
         ("BIAX", 6, 60, 69, 12), ("BIAX", 20, 60, 35, 6), ("BIAX", 6, 10, 23, 5), ("BIAX", 20, 10, 18, 3.5),
         ("CSM", 6, 60, 75, 0.5), ("CSM", 20, 60, 34.5, 6.5), ("CSM", 6, 10, 24, 2.5), ("CSM", 20, 10, 17.5, 2)]
FABRICS = ["UD", "TRIAX", "BIAX", "CSM"]
E_DESIGN = 83.0                        # kJ/kg = 23.1 kWh/t, params duty
M_DOT = 0.2                            # t/h
AUX_KW = 6.61 - 23.1 * 0.2             # A.4: 6.61 kW total at 23.1 kWh/t
MOTOR_KW = 7.5

rows = []
for fab, s, f, m, e in CELLS:
    for sign in (-1, 1):
        rows.append((FABRICS.index(fab), -1 if s == 6 else 1, 1 if f == 60 else -1, m + sign * e))
rows = np.array(rows, float)
fab_i, xs, xf, y = rows[:, 0].astype(int), rows[:, 1], rows[:, 2], rows[:, 3]
ly = np.log(y)

# 1. DOE effects on log energy, coded -1/+1, fabric as a block
X = np.column_stack([np.ones_like(xs), xs, xf, xs * xf] + [(fab_i == k).astype(float) for k in range(1, 4)])
beta, *_ = np.linalg.lstsq(X, ly, rcond=None)
res = ly - X @ beta
s2 = res @ res / (len(ly) - X.shape[1])
se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
effects = {"screen 6 -> 20 mm": 2 * beta[1], "feed 10 -> 60 kg/h": 2 * beta[2], "screen x feed": 2 * beta[3]}
eff_se = {"screen 6 -> 20 mm": 2 * se[1], "feed 10 -> 60 kg/h": 2 * se[2], "screen x feed": 2 * se[3]}
fab_eff = {FABRICS[k]: beta[3 + k] for k in range(1, 4)}
print("  DOE on log E (effect = change low to high, as a factor exp(effect)):")
for k, v in effects.items():
    print(f"    {k:<20} x{np.exp(v):.2f}   t = {v / eff_se[k]:+.1f}")

# 2. bootstrap of the eight 6-60 runs
y660 = y[(xs == -1) & (xf == 1)]
boot = np.array([RNG.choice(y660, y660.size).mean() for _ in range(20000)])
b_lo, b_hi = np.percentile(boot, [2.5, 97.5])
print(f"  6-60 runs: n = {y660.size}, mean {y660.mean():.1f}, bootstrap 95% CI on the mean {b_lo:.1f} to {b_hi:.1f} kJ/kg")

# 3. hierarchical Bayes
import pymc as pm  # noqa: E402

with pm.Model():
    mu = pm.Normal("mu", np.log(40), 1.0)
    bs = pm.Normal("bs", 0, 0.5)
    bf = pm.Normal("bf", 0, 0.5)
    bsf = pm.Normal("bsf", 0, 0.5)
    sfab = pm.HalfNormal("sfab", 0.3)
    zfab = pm.Normal("zfab", 0, 1, shape=4)
    sig = pm.HalfNormal("sig", 0.3)
    eta = mu + bs * xs + bf * xf + bsf * xs * xf + sfab * zfab[fab_i]
    pm.Normal("obs", eta, sig, observed=ly)
    idata = pm.sample(2000, tune=2000, chains=4, target_accept=0.99, random_seed=7, progressbar=False)
post = idata.posterior
import arviz as az  # noqa: E402
summ = az.summary(idata, var_names=["mu", "bs", "bf", "bsf", "sfab", "sig"])
rhat = float(summ["r_hat"].max())
ess = float(summ["ess_bulk"].min())
flat = {v: post[v].values.reshape(-1) for v in ["mu", "bs", "bf", "bsf", "sfab", "sig"]}
eta660 = flat["mu"] - flat["bs"] + flat["bf"] - flat["bsf"]
mean_cell = np.exp(eta660 + flat["sig"] ** 2 / 2)                                     # the cell mean over the fabrics seen
new_fab = np.exp(eta660 + flat["sfab"] * RNG.standard_normal(eta660.size)
                 + flat["sig"] * RNG.standard_normal(eta660.size))                     # a NEW blade, one run
p_lo, p50, p95, p_hi = np.percentile(new_fab, [2.5, 50, 95, 97.5])
# THIS machine's screen, 8 mm, on the log scale between Cheng's 6 and 20 mm (coded -1, +1)
XS8 = 2 * (np.log(8) - np.log(6)) / (np.log(20) - np.log(6)) - 1
eta8 = flat["mu"] + flat["bs"] * XS8 + flat["bf"] + flat["bsf"] * XS8
new8 = np.exp(eta8 + flat["sfab"] * RNG.standard_normal(eta8.size) + flat["sig"] * RNG.standard_normal(eta8.size))
p8_50, p8_95 = np.percentile(new8, [50, 95])
p_exceed_design = float(np.mean(new_fab > E_DESIGN))
power = new_fab / 3.6 * M_DOT + AUX_KW                   # kJ/kg / 3.6 = kWh/t
p_motor = float(np.mean(power > MOTOR_KW))
p_motor8 = float(np.mean(new8 / 3.6 * M_DOT + AUX_KW > MOTOR_KW))
print(f"  NUTS: r_hat max {rhat:.3f}, ess min {ess:.0f}")
print(f"  new-fabric predictive at 6-60: median {p50:.1f}, 95% {p_lo:.1f} to {p_hi:.1f}, P95 {p95:.1f} kJ/kg")
print(f"  at the 8 mm screen (coded {XS8:+.2f}): median {p8_50:.1f}, P95 {p8_95:.1f} kJ/kg, P(motor) {p_motor8 * 100:.2f} percent")
print(f"  P(E > 83 design) = {p_exceed_design * 100:.1f} percent;  P(P > 7.5 kW motor) = {p_motor * 100:.2f} percent")
e_motor = (MOTOR_KW - AUX_KW) * 3.6 / M_DOT
print(f"  energy the motor can absorb: {e_motor:.0f} kJ/kg = {e_motor / 3.6:.1f} kWh/t")
# The samples the figure draws, so a figure can be redrawn without pymc installed.
np.savez_compressed(q.OUT / "T5_samples.npz", boot=boot.astype(np.float32),
                    mean_cell=mean_cell.astype(np.float32), new_fab=new_fab.astype(np.float32),
                    power6=power.astype(np.float32),
                    power8=(new8 / 3.6 * M_DOT + AUX_KW).astype(np.float32),
                    e_design=E_DESIGN, e_motor=e_motor, motor_kw=MOTOR_KW)

q.use()
fig = plt.figure(figsize=(q.WIDTH, 7.0))
gs = fig.add_gridspec(2, 2, height_ratios=[1.1, 1], hspace=0.62, wspace=0.34)
# (a) three readings of the 6 mm, 60 kg/h energy
ax = fig.add_subplot(gs[0, :])
bins = np.linspace(20, 140, 150)
for data, col, lab, a in ((boot, q.V["800"], "bootstrap, mean of the 8 runs", 0.25),
                          (mean_cell, q.V["500"], "Bayesian, cell mean", 0.25),
                          (new_fab, q.OCHRE, "Bayesian, a fabric not in the data", 0.18)):
    h, _ = np.histogram(data, bins, density=True)
    ax.fill_between(bins[:-1], h, step="post", color=col, alpha=a, lw=0)
    ax.step(bins[:-1], h, where="post", color=col, lw=1.1, label=lab)
ax.axvline(E_DESIGN, color=q.SUB, lw=1.1, ls="--", label="design value, 83 kJ/kg")
ax.axvline(e_motor, color=q.LIMIT, lw=1.1, label=f"motor limit, {e_motor:.0f} kJ/kg")
ax.set_xlim(20, 140)
ax.set_ylim(bottom=0)
ax.set_xlabel("specific grinding energy at 6 mm and 60 kg/h, kJ/kg")
ax.set_ylabel("probability density")
ax.set_title("(a)", loc="left", fontweight="normal")
ax.legend(loc="upper right", fontsize=8.5)
# (b) DOE factor effects
ax = fig.add_subplot(gs[1, 0])
names = ["screen 6 to 20 mm", "feed 10 to 60 kg/h", "screen x feed"]
keys = list(effects)
vals = np.exp([effects[k] for k in keys])
errs = np.array([[np.exp(effects[k]) - np.exp(effects[k] - 2 * eff_se[k]),
                  np.exp(effects[k] + 2 * eff_se[k]) - np.exp(effects[k])] for k in keys]).T
ax.barh(range(3), vals - 1, left=1, color=[q.V["600"], q.OCHRE, q.V["400"]], height=0.55, xerr=errs,
        ecolor=q.INK, error_kw=dict(lw=0.8, capsize=2.5))
ax.axvline(1, color=q.INK, lw=0.7)
ax.set_yticks(range(3), names)
ax.tick_params(axis="y", which="minor", left=False, right=False)
ax.set_xlabel("multiplier on specific energy")
ax.set_title("(b)", loc="left", fontweight="normal")
# (c) exceedance
ax = fig.add_subplot(gs[1, 1])
ps_ = np.sort(power)
ax.plot(ps_, 1 - np.arange(ps_.size) / ps_.size, color=q.V["800"], label="6 mm screen")
ps8 = np.sort(new8 / 3.6 * M_DOT + AUX_KW)
ax.plot(ps8, 1 - np.arange(ps8.size) / ps8.size, color=q.OCHRE, label="8 mm, this machine")
ax.set_yscale("log")
ax.set_ylim(1e-4, 1)
ax.set_xlim(3, 16)
ax.axvline(MOTOR_KW, color=q.LIMIT, lw=1.1, label="7.5 kW motor")
ax.set_xlabel("mill power, kW")
ax.set_ylabel("probability of exceeding")
ax.set_title("(c)", loc="left", fontweight="normal")
q.legend_below(ax, ncol=1, dy=-0.26)
q.save(fig, "T5_grinding_energy", n_runs=len(y), n_660=int(y660.size), mean_660=y660.mean(), boot_lo=b_lo,
       boot_hi=b_hi, pred_median=p50, pred_lo=p_lo, pred_hi=p_hi, pred_p95=p95, p_exceed_design=p_exceed_design,
       p_motor=p_motor, p_motor8=p_motor8, sfab_med=float(np.median(flat["sfab"])), sig_med=float(np.median(flat["sig"])), log_e8_med=float(np.median(eta8)), p8_median=p8_50, p8_p95=p8_95, e_motor_kJkg=e_motor, rhat=rhat, ess=ess,
       screen_mult=float(np.exp(effects["screen 6 -> 20 mm"])), feed_mult=float(np.exp(effects["feed 10 -> 60 kg/h"])))
