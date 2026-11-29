"""T7 (with T8). Cost-benefit as risk: a payback distribution, not one number.

Table 4 gives one payback, 4.8 months, at the EPRI coarse-grinding fee, 2,000
running hours and a flat 5 percent maintenance. Every one of those is a draw.
This script re-costs the machine through 05-CAD/pricing/cost_bom.py itself
(its functions, not a copy of its numbers) and samples:

  CAPITAL
    steel rate 43 to 60 PHP/kg, FAB 2 to 4, MACH 3 to 6       cost_bom.py's own sensitivity bounds
    PHP per GBP on the imported gears and belts, lognormal,
      sigma 8 percent over the procurement lead time           DECLARED (T8); gears are the largest item
  BENEFIT
    fee, uniform 0.25 to 1.0 x EPRI USD 99.21/t                DECLARED: a Philippine market fee does not
                                                                exist yet; the paper's sensitivity already runs x0.5, x0.25
    utilisation, uniform 0.45 to 1.0                           T9: the operating fleet peaks at 233 t/yr, 0.58 of
                                                                one machine; the rest must come from other GFRP streams
    mill power, T5's 8 mm posterior predictive (median, P95)   T5
    tariff 14.74 PHP/kWh +/- 15 percent, triangular            cost_bom.py, Meralco Sept 2026, DECLARED spread
    maintenance 3 to 8 percent of capital a year               DECLARED around the 5 percent of Table 4
                                                                (T2 replaces this with a computed hammer-wear cost)
Labour and energy scale with the hours actually run.

NPV, ADDED 2026-09-28 from Engineering Economy (ME40): payback ignores what
money is worth later. Five years, discount rate 10 percent a year, DECLARED
(a typical hurdle rate, not a cited Philippine figure), no salvage value.
"""
import json
import sys

import numpy as np

import _quant as q
import matplotlib.pyplot as plt

sys.path.insert(0, str(q.PROJECT / "05-CAD" / "pricing"))
import cost_bom as cb  # noqa: E402

RNG = np.random.default_rng(7)
N = 60_000
HOURS = 2000.0
T_PER_H = 0.2
IMPORTED = (17, 19, 20, 21, 25, 29, 30, 31, 35)          # GBP-priced catalogue rows in cost_bom.CAT
t5 = json.loads((q.OUT / "T5_grinding_energy.json").read_text())

rows = list(cb.rows())
gbp_share_items = sum(cb.cost(i, m)[0] for i, _, m in rows if i in IMPORTED)
cap_base = cb.totals()
_, _, _, pb_base = cb.case(cap_base)
print(f"  base capital PHP {cap_base:,.0f}, imported GBP rows {gbp_share_items / cap_base:.0%}, "
      f"base payback {pb_base * 12:.1f} months")


def sample(n, fix=None):
    fix = fix or {}
    d = {
        "steel": RNG.uniform(43, 60, n), "fab": RNG.uniform(2, 4, n), "mach": RNG.uniform(3, 6, n),
        "fx": np.exp(RNG.normal(0, 0.08, n)), "fee": RNG.uniform(0.25, 1.0, n) * cb.FEE,
        "util": RNG.uniform(0.45, 1.0, n),
        "kw": np.exp(RNG.normal(np.log(t5["p8_median"] / 3.6 * T_PER_H + 1.99),
                                (np.log(t5["p8_p95"] / 3.6 * T_PER_H + 1.99) - np.log(t5["p8_median"] / 3.6 * T_PER_H + 1.99)) / 1.645, n)),
        "tariff": RNG.triangular(0.85, 1.0, 1.15, n) * cb.TARIFF, "maint": RNG.uniform(0.03, 0.08, n)}
    for k, v in fix.items():
        d[k] = np.full(n, v)
    return d


def capital(d):
    # linear in steel and factors per row, so evaluate the FAB/MACH part on a grid-free basis
    fabmach = np.array([cb.totals(steel=1.0, fab=1.0, mach=0.0) - cb.totals(steel=0.0, fab=0.0, mach=0.0),
                        cb.totals(steel=1.0, fab=0.0, mach=1.0) - cb.totals(steel=0.0, fab=0.0, mach=0.0)])
    fixed = cb.totals(steel=0.0, fab=0.0, mach=0.0)
    return (fixed - gbp_share_items + gbp_share_items * d["fx"]
            + d["steel"] * (d["fab"] * fabmach[0] + d["mach"] * fabmach[1]))


RATE, YEARS = 0.10, 5


def npv(d):
    cap = capital(d)
    h = HOURS * d["util"]
    net = T_PER_H * h * d["fee"] - (d["kw"] * h * d["tariff"] + cb.LABOUR * d["util"] + d["maint"] * cap)
    annuity = (1 - (1 + RATE) ** -YEARS) / RATE
    return net * annuity - cap


def payback_months(d):
    cap = capital(d)
    h = HOURS * d["util"]
    rev = T_PER_H * h * d["fee"]
    opex = d["kw"] * h * d["tariff"] + cb.LABOUR * d["util"] + d["maint"] * cap
    net = rev - opex
    return np.where(net > 0, cap / np.where(net > 0, net, 1) * 12, np.inf), cap


# sanity: the deterministic base case must reproduce cost_bom within the energy-basis difference
chk = {"steel": np.array([cb.STEEL]), "fab": np.array([cb.FAB]), "mach": np.array([cb.MACH]), "fx": np.array([1.0])}
assert abs(capital(chk)[0] - cap_base) < 1.0, (capital(chk)[0], cap_base)

d = sample(N)
pb, cap = payback_months(d)
fin = np.isfinite(pb)
p_never = 1 - fin.mean()
p12 = float(np.mean(pb < 12))
p50, p90 = np.percentile(pb[fin], [50, 90])
print(f"  capital P5-P95 PHP {np.percentile(cap, 5):,.0f} to {np.percentile(cap, 95):,.0f}")
print(f"  payback median {p50:.1f} mo, P90 {p90:.1f} mo, P(<12 mo) {p12 * 100:.1f}%, P(never) {p_never * 100:.1f}%")

# tornado: each input at its 10th and 90th percentile, the rest at their medians, median payback
med = {k: float(np.median(v)) for k, v in d.items()}
tor = []
for k, lab in (("fee", "grinding fee"), ("util", "utilisation"), ("kw", "mill power"), ("tariff", "tariff"),
               ("maint", "maintenance"), ("steel", "steel rate"), ("fab", "FAB factor"), ("mach", "MACH factor"),
               ("fx", "PHP/GBP")):
    lo, hi = np.percentile(d[k], [10, 90])
    vals = []
    for v in (lo, hi):
        f = dict(med)
        f[k] = v
        vals.append(float(payback_months({kk: np.array([vv]) for kk, vv in f.items()})[0][0]))
    tor.append((lab, *vals))
base_med = float(payback_months({kk: np.array([vv]) for kk, vv in med.items()})[0][0])
tor.sort(key=lambda r: abs(r[2] - r[1]))

npv_draws = npv(d)
p_npv = float(np.mean(npv_draws > 0))
npv_med = float(np.median(npv_draws))
print(f"  NPV over {YEARS} years at {RATE:.0%}: median PHP {npv_med:,.0f}, P(NPV > 0) {p_npv * 100:.1f}%")

q.use()
# ── T7a: the payback surface, its own figure ──
fig, ax = q.figure(4.9)
fees = np.linspace(0.2, 1.05, 120) * cb.FEE
uts = np.linspace(0.35, 1.0, 120)
FE, UT = np.meshgrid(fees, uts)
g = {kk: np.full(FE.shape, vv) for kk, vv in med.items()}
g["fee"], g["util"] = FE, UT
Z, _ = payback_months(g)
Zc = np.where(np.isfinite(Z), np.minimum(Z, 60), 60)
im = ax.contourf(FE / cb.USD, UT, Zc, levels=np.arange(0, 61, 4), cmap=q.CMAP)
cs = ax.contour(FE / cb.USD, UT, Zc, levels=[6, 12, 24], colors=[q.V["600"], q.OCHRE, q.LIMIT], linewidths=1.1)
ax.clabel(cs, fmt=lambda v: f"{v:.0f} months", fontsize=8.5)
ax.axhline(233 / 400, color=q.INK, lw=0.9, ls="--", label="blades alone, T9 peak supply")
ax.plot([99.21], [1.0], "s", color=q.INK, ms=6, clip_on=False, label="Table 4 case")
ax.set_xlabel("grinding fee, USD/t")
ax.set_ylabel("utilisation")
cb_ = fig.colorbar(im, ax=ax, pad=0.02)
cb_.set_label("payback, months (60 or more shown as 60)")
q.legend_below(ax, ncol=2, dy=-0.16)
q.save(fig, "T7a_payback_surface")

# ── T7b: tornado (a), payback distribution (b), NPV distribution (c) ──
fig = plt.figure(figsize=(q.WIDTH, 6.4))
gs = fig.add_gridspec(2, 2, height_ratios=[1, 1], hspace=0.5, wspace=0.34)
ax = fig.add_subplot(gs[0, :])
for i_, (lab_, a_, b_) in enumerate(tor):
    lo_, hi_ = min(a_, b_), max(a_, b_)
    ax.barh(i_, hi_ - lo_, left=lo_, color=q.OCHRE if i_ >= len(tor) - 2 else q.V["500"], height=0.62)
ax.axvline(base_med, color=q.INK, lw=0.8)
ax.set_yticks(range(len(tor)), [t[0] for t in tor])
ax.tick_params(axis="y", which="minor", left=False, right=False)
ax.set_xlabel("median payback, months, with one input at its 10th and 90th percentile")
ax.set_title("(a)", loc="left", fontweight="normal")
ax = fig.add_subplot(gs[1, 0])
s_ = np.sort(np.where(fin, pb, 1e9))
ax.plot(s_, np.arange(s_.size) / s_.size, color=q.V["800"])
ax.axvline(12, color=q.OCHRE, lw=1.0, label="one year")
ax.axvline(pb_base * 12, color=q.SUB, lw=0.9, ls=":", label=f"Table 4, {pb_base * 12:.1f} months")
ax.set_xlim(0, 48)
ax.set_ylim(0, 1)
ax.set_xlabel("payback, months")
ax.set_ylabel("cumulative probability")
ax.set_title("(b)", loc="left", fontweight="normal")
q.legend_below(ax, ncol=1, dy=-0.24)
ax = fig.add_subplot(gs[1, 1])
bins = np.linspace(np.percentile(npv_draws, 0.5), np.percentile(npv_draws, 99.5), 70) / 1e6
h, _ = np.histogram(npv_draws / 1e6, bins, density=True)
ax.fill_between(bins[:-1], h, step="post", color=q.V["400"], lw=0)
ax.step(bins[:-1], h, where="post", color=q.V["800"], lw=1.0)
ax.axvline(0, color=q.LIMIT, lw=1.0, label=f"break-even, P(NPV > 0) = {p_npv * 100:.0f}%")
ax.set_xlabel(f"NPV over {YEARS} years at {RATE:.0%}, PhP million")
ax.set_ylabel("probability density")
ax.set_ylim(bottom=0)
ax.set_title("(c)", loc="left", fontweight="normal")
q.legend_below(ax, ncol=1, dy=-0.24)
q.save(fig, "T7b_cost_risk", cap_base=cap_base, pb_base_mo=pb_base * 12, cap_p5=np.percentile(cap, 5),
       cap_p95=np.percentile(cap, 95), pb_median_mo=p50, pb_p90_mo=p90, p_under_12=p12, p_never=p_never,
       imported_share=gbp_share_items / cap_base, tornado=[[t[0], t[1], t[2]] for t in tor], npv_median=npv_med, p_npv_pos=p_npv)
