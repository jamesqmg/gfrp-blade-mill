"""T4. What each factor of safety buys, on the three tightest margins.

A factor of safety is a ratio of two numbers that are each uncertain. The
course's own entry point is lecture 10's reliability relation for rolling
bearings, L / L90 = [ln(1/R) / ln(1/0.9)]^(1/b), b = 1.17 (bearings.md). This
script extends the same idea to the other two tight margins and puts all three
on one map.

THE THREE LIMIT STATES
  M.7  pivot bushing   p = F / (d L), F = m omega^2 r_cg      against 25 N/mm2   FS 1.11
  O.9  brake lining    pv = T_B omega / (f theta w r)          against 1.93e6     FS 1.09
  L    bearing A life  L10 = 15,757 h                          against 15,000 h   FS 1.05

WHAT VARIES, AND WHERE EACH SPREAD COMES FROM
  hand-method error      lognormal, sigma from T6 (13 design-part pairs, this project), on every demand
  hammer mass            COV 2 percent, DECLARED: a flame-cut 6 mm plate and a bored boss
  running speed          COV 1 percent, DECLARED: induction motor slip across load
  lining friction f      COV 10 percent, DECLARED: pv scales as 1/f, so a low f raises it
  bearing radial load    COV 5 percent, DECLARED: belt tension set by hand at installation
  bearing life           Weibull, b = 1.17, lecture 10 (bearings.md eq. for L/L90)
The allowables are treated as fixed: they are the course's figures, and the
question here is how often the DEMAND crosses them, not whether they are right.
M3 (05-CAD/studies) supplies the pivot's axial edge factor, applied as a
separate case so its effect can be seen alone.
"""
import json

import numpy as np
from scipy import stats

import _quant as q
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import matplotlib.pyplot as plt


RNG = np.random.default_rng(4)
N = 400_000
t6 = json.loads((q.OUT / "T6b_bootstrap.json").read_text())
SIG_MODEL = t6["sd_log"]


def ln(cov, n=N):
    s = np.sqrt(np.log(1 + cov ** 2))
    return np.exp(RNG.normal(-s ** 2 / 2, s, n))


model = np.exp(RNG.normal(0, SIG_MODEL, N))

# pivot: p = 22.57 x (m/m0)(w/w0)^2 x model
p = 22.57 * ln(0.02) * ln(0.01) ** 2 * model
pf_pivot = float(np.mean(p > 25))
pf_pivot20 = float(np.mean(p > 20))
m3 = q.PROJECT / "05-CAD" / "exports" / "studies" / "M3_pivot_pin.json"
edge = json.loads(m3.read_text())["edge_factor"] if m3.exists() else None
pf_pivot_edge = float(np.mean(p * edge > 25)) if edge else None

# brake: pv = 1.775e6 x (w/w0) x (f0/f) x model   (T_B scales with I omega / t, held)
pv = 1.775e6 * ln(0.01) / ln(0.10) * model
pf_brake = float(np.mean(pv > 1.93e6))
# what it costs to bring the brake under 5 percent: pv scales as 1/w at fixed drum (brake.md, w r >= ...)
w_need = 32.0 * float(np.percentile(pv, 95)) / 1.93e6
print(f"  brake: band width for P < 5 percent: {w_need:.1f} mm against the 32 mm specified (lecture ceiling 100)")

# bearing A: L10 scales as (C/P)^3; each bearing's own life is Weibull about its L10
L10 = 15757 * (ln(0.05) * model) ** -3
R_at_req = np.exp(np.log(0.9) * (15000 / L10) ** 1.17)
pf_bear = float(1 - R_at_req.mean())
pf_bear_nominal = float(1 - np.exp(np.log(0.9) * (15000 / 15757) ** 1.17))


def beta(pf):
    return float(-stats.norm.ppf(pf)) if pf > 0 else np.inf


rows = [("pivot bushing  M.7", 1.11, pf_pivot, p / 25), ("brake pv  O.9", 1.09, pf_brake, pv / 1.93e6),
        ("bearing A life", 1.05, pf_bear, 15000 / L10)]
for name, fs, pf, _ in rows:
    print(f"  {name:<20} FS {fs:.2f}   P(demand > allowable) {pf * 100:8.4f}%   beta {beta(pf):.2f}")
print(f"  pivot against Khurmi's 20 N/mm2 link-pin figure instead: {pf_pivot20 * 100:.1f}%")
if edge:
    print(f"  pivot with M3's edge factor {edge:.2f}: {pf_pivot_edge * 100:.2f}%")
print(f"  bearing A nominal (no load scatter): {pf_bear_nominal * 100:.2f}%; that is what L10 means")

q.use()
COL = {"pivot bushing": q.V["800"], "brake pv": q.OCHRE, "bearing A life": q.PLUM}
# ── T4a: reliability index surface, its own figure ──
fig = plt.figure(figsize=(q.WIDTH, 5.2))
ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
FS = np.linspace(1.0, 2.0, 60)
COV = np.linspace(0.04, 0.30, 70)
F, C = np.meshgrid(FS, COV)
B = np.log(F) / np.sqrt(np.log(1 + C ** 2))
ax.plot_surface(F, C, np.minimum(B, 5), cmap=q.CMAP, vmin=-1.2, vmax=5, linewidth=0.15,
                edgecolor=(1, 1, 1, 0.25), rcount=40, ccount=40, zorder=1)
cs = ax.contour(F, C, B, levels=[1.28, 2.33, 3.09], zdir="z", offset=0, colors=[q.V["500"], q.V["700"], q.V["900"]],
                linewidths=0.9, zorder=0)
for (name, fs, pf, ratio) in rows:
    key = name.split("  ")[0]
    cov = float(np.std(np.log(ratio)))
    b = min(beta(pf), 5)
    ax.plot([fs, fs], [cov, cov], [0, b], color=COL[key], lw=1.4, zorder=4)
    ax.scatter([fs], [cov], [b], color=COL[key], s=55, depthshade=False, zorder=5, edgecolor=q.INK, linewidth=0.6,
               label=rf"{key}, FS {fs:.2f}, $\beta$ = {beta(pf):.2f}")
ax.set_xlabel("factor of safety", labelpad=6)
ax.set_ylabel("combined coefficient of variation", labelpad=6)
ax.set_zlabel(r"reliability index, $\beta$", labelpad=4)
ax.set_zlim(0, 5)
ax.view_init(elev=28, azim=118)
q.pane(ax)
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.97), fontsize=8.5)
fig.text(0.5, 0.02, r"floor contours: $\beta$ = 1.28, 2.33, 3.09, that is 90, 99 and 99.9 percent reliability",
         ha="center", fontsize=8.5, color=q.SUB)
q.save(fig, "T4a_reliability_surface")

# ── T4b: demand over allowable (a), bearing A survival (b) ──
fig, (a1, a2) = q.figure(3.4, ncols=2, gridspec_kw=dict(wspace=0.3))
bins = np.linspace(0.6, 1.3, 140)
for (name, fs, pf, ratio) in rows:
    key = name.split("  ")[0]
    h, _ = np.histogram(ratio, bins, density=True)
    a1.fill_between(bins[:-1], h, step="post", color=COL[key], alpha=0.18, lw=0)
    a1.step(bins[:-1], h, where="post", color=COL[key], lw=1.1, label=f"{key}, {pf * 100:.2f}%")
a1.axvline(1, color=q.LIMIT, lw=1.1, label="allowable")
a1.set_xlabel("demand / allowable")
a1.set_ylabel("probability density")
a1.set_xlim(0.6, 1.3)
a1.set_ylim(bottom=0)
a1.set_title("(a)", loc="left", fontweight="normal")
q.legend_below(a1, ncol=1, dy=-0.22)
hrs = np.linspace(0, 40000, 300)
a2.fill_between(hrs / 1000, np.exp(np.log(0.9) * (hrs / np.percentile(L10, 5)) ** 1.17),
                np.exp(np.log(0.9) * (hrs / np.percentile(L10, 95)) ** 1.17), color=q.V["300"], lw=0,
                label="5th to 95th percentile load")
a2.plot(hrs / 1000, np.exp(np.log(0.9) * (hrs / 15757) ** 1.17), color=q.PLUM, label=r"design, $L_{10}$ = 15,757 h")
a2.axvline(15, color=q.LIMIT, lw=1.0, label="required life, 15,000 h")
a2.axhline(0.9, color=q.SUB, lw=0.6, ls=":")
a2.set_xlabel("running time, thousand hours")
a2.set_ylabel("bearing A survival")
a2.set_xlim(0, 40)
a2.set_title("(b)", loc="left", fontweight="normal")
q.legend_below(a2, ncol=1, dy=-0.22)
q.save(fig, "T4b_reliability", sig_model=SIG_MODEL, pf_pivot=pf_pivot, pf_pivot20=pf_pivot20,
       pf_pivot_edge=pf_pivot_edge, edge_factor=edge, pf_brake=pf_brake, pf_bear=pf_bear,
       pf_bear_nominal=pf_bear_nominal, brake_w_for_5pct_mm=w_need, beta_pivot=beta(pf_pivot), beta_brake=beta(pf_brake), beta_bear=beta(pf_bear))
