"""T6. How good are the hand methods, as a statistical result.

Section S reports twenty-one matched hand and finite element pairs "within 5.4
percent". That is a range. This script treats the pairs as DATA: the error of
a hand method is the log ratio e = ln(FE / hand), and the question is its bias
and scatter, with intervals, and the interval a NEXT hand calculation should
carry. That last number is what T4 needs: the hand method's own error enters
the reliability calculation as a random variable, not as zero.

The pairs are read from 06-PAPER/figures/fig_verification.py itself (its PAIRS
list, executed, not copied), so this figure and Figure (verification) cannot
disagree about which pairs exist.
"""
import pathlib

import numpy as np
from scipy import stats

import _quant as q
import matplotlib.pyplot as plt

RNG = np.random.default_rng(6)
src = (q.PROJECT / "06-PAPER" / "figures" / "fig_verification.py").read_text()
head = src.split("# ── panel (b)")[0]
ns = {"__file__": str(q.PROJECT / "06-PAPER" / "figures" / "fig_verification.py")}
exec(compile(head.replace("import plotstyle as ps", "ps = None").replace("import matplotlib.pyplot as plt", ""),
             "fig_verification_head", "exec"), ns)
PAIRS = ns["PAIRS"]
lab = [f"{s}  {d}" for s, d, _, _ in PAIRS]
kind = np.array([k for *_, k in PAIRS])
e = np.array([np.log(p["fe"] / p["hand"]) for _, _, p, _ in PAIRS])
st = kind == "study"
print(f"  {len(e)} pairs, {st.sum()} on design parts, {(~st).sum()} validation")


def boot(x, n=20000):
    idx = RNG.integers(0, x.size, (n, x.size))
    xb = x[idx]
    return xb.mean(axis=1), xb.std(axis=1, ddof=1)


results = {}
for name, x in (("all", e), ("study", e[st])):
    mb, sb = boot(x)
    n = x.size
    pi = stats.t.ppf(0.975, n - 1) * x.std(ddof=1) * np.sqrt(1 + 1 / n)
    results[name] = dict(n=n, bias=x.mean(), bias_lo=np.percentile(mb, 2.5), bias_hi=np.percentile(mb, 97.5),
                         sd=x.std(ddof=1), sd_lo=np.percentile(sb, 2.5), sd_hi=np.percentile(sb, 97.5),
                         pi95=pi, mb=mb, sb=sb)
    r = results[name]
    print(f"  {name:>5}: bias {np.expm1(r['bias']) * 100:+.2f}% "
          f"[{np.expm1(r['bias_lo']) * 100:+.2f}, {np.expm1(r['bias_hi']) * 100:+.2f}], scatter {r['sd'] * 100:.2f}% "
          f"[{r['sd_lo'] * 100:.2f}, {r['sd_hi'] * 100:.2f}], next-pair 95% band +/-{np.expm1(pi) * 100:.1f}%")
w_p = stats.shapiro(e[st]).pvalue
print(f"  Shapiro-Wilk on the design-part errors p = {w_p:.2f}")

q.use()
R = results["study"]
pi = np.expm1(R["pi95"]) * 100
# ── T6a: every pair (a) and the normal probability plot (b) ──
fig = plt.figure(figsize=(q.WIDTH, 5.6))
gs = fig.add_gridspec(1, 2, width_ratios=[1.7, 1], wspace=0.08)
ax = fig.add_subplot(gs[0, 0])
order = np.argsort(e)
y = np.arange(e.size)
ax.axvspan(-pi, pi, color=q.V["200"], lw=0, label=f"95% band for a next pair, $\\pm${pi:.1f}%")
ax.axvline(0, color=q.INK, lw=0.7)
for yi, k in zip(y, order):
    col = q.V["800"] if kind[k] == "study" else q.OCHRE
    ax.plot([0, np.expm1(e[k]) * 100], [yi, yi], color=col, lw=1.0)
    ax.plot(np.expm1(e[k]) * 100, yi, "o", color=col, ms=4.5)
ax.set_yticks(y, [lab[k] for k in order], fontsize=7.5)
ax.tick_params(axis="y", which="minor", left=False, right=False)
ax.set_xlim(-8, 8)
ax.set_xlabel("finite element / hand $-$ 1, percent")
ax.set_title("(a)", loc="left", fontweight="normal")
ax.plot([], [], "o-", color=q.V["800"], ms=4.5, label="design part")
ax.plot([], [], "o-", color=q.OCHRE, ms=4.5, label="solver validation")
q.legend_below(ax, ncol=1, dy=-0.1)
ax2 = fig.add_subplot(gs[0, 1])
(osm, osr), (sl, ic, _) = stats.probplot(e[st], dist="norm")
ax2.plot(osm, np.expm1(sl * osm + ic) * 100, color=q.OCHRE, lw=1.1)
ax2.plot(osm, np.expm1(osr) * 100, "o", color=q.V["800"], ms=4.5)
ax2.set_xlabel("normal quantile")
ax2.set_ylabel("error, percent")
ax2.yaxis.set_label_position("right")
ax2.yaxis.tick_right()
ax2.set_title("(b)", loc="left", fontweight="normal")
q.note(ax2, f"Shapiro-Wilk\n$p$ = {w_p:.2f}", loc=(0.95, 0.12), ha="right")
fig.subplots_adjust(left=0.38)
q.save(fig, "T6a_hand_error")
# ── T6b: joint bootstrap of bias and scatter, its own figure ──
fig, ax = q.figure(4.6)
xb, yb = np.expm1(R["mb"]) * 100, R["sb"] * 100
sub = RNG.choice(xb.size, 6000, replace=False)
kde = stats.gaussian_kde(np.vstack([xb[sub], yb[sub]]))
gx, gy = np.meshgrid(np.linspace(-2.5, 3.5, 160), np.linspace(0.5, 4.2, 160))
dens = kde(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
lv = np.sort(dens.ravel())[::-1]
cum = np.cumsum(lv) / lv.sum()
l95, l50 = lv[np.searchsorted(cum, 0.95)], lv[np.searchsorted(cum, 0.50)]
cf = ax.contourf(gx, gy, dens, levels=14, cmap=q.CMAP)
ax.contour(gx, gy, dens, levels=[l95, l50], colors=[q.V["700"], q.V["900"]], linewidths=[0.8, 1.1])
ax.axvline(0, color=q.LIMIT, lw=1.0, label="no bias")
ax.plot(np.expm1(R["bias"]) * 100, R["sd"] * 100, "+", color=q.OCHRE, ms=12, mew=2, label="observed, 13 pairs")
ax.plot([], [], color=q.V["900"], lw=1.1, label="50% region")
ax.plot([], [], color=q.V["700"], lw=0.8, label="95% region")
ax.set_xlabel("bias, percent")
ax.set_ylabel("scatter, percent")
cb = fig.colorbar(cf, ax=ax, pad=0.02)
cb.set_label("bootstrap density")
cb.set_ticks([])
ax.legend(loc="upper right", fontsize=8.5)
fig = fig
q.save(fig, "T6b_bootstrap", n_all=results["all"]["n"], n_study=R["n"], bias_pct=np.expm1(R["bias"]) * 100,
       bias_lo_pct=np.expm1(R["bias_lo"]) * 100, bias_hi_pct=np.expm1(R["bias_hi"]) * 100, sd_pct=R["sd"] * 100,
       sd_lo_pct=R["sd_lo"] * 100, sd_hi_pct=R["sd_hi"] * 100, pi95_pct=np.expm1(R["pi95"]) * 100,
       sd_log=R["sd"], bias_log=R["bias"], shapiro_p=w_p)
