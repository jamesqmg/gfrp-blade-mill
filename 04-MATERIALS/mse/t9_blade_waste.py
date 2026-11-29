"""T9. Philippine blade waste over time, as a fan chart.

RRL 2 states the stock: 4,400 to 5,900 t of blade composite standing in the
operating fleet. This script asks WHEN it arrives, and what arrives behind it.

SOURCED INPUTS
  Operating plants and capacities       DOE awarded wind projects, 30 Sep 2025 (doe2025wind)
  Commissioning, where a source dates it:
    Bangui Phase I, 15 x 1.65 MW       World Bank PID, appraised 2004 (worldbank2005northwind): COD 2005
    Burgos, Pililla, San Lorenzo,
    Bangui Bay financing year           World Bank/DOE roadmap Table 21.1 (worldbank2022owr): 2014, 2015, 2013, 2011
  Blade mass per MW by turbine class    Cooperman et al. 2021 Table 2, after Liu and Barlow 2017
  Lifetime, Weibull eta = 20 y, beta = 2.2   Cooperman et al. 2021 section 3.1.1 (after Faulstich 2016);
                                        eta widened to 20 to 25 y, the repowering range the same paper gives
  Offshore scenarios, low 3 GW 2040 / 5 GW 2050, high 20 GW 2040 / 40 GW 2050,
                                        high reaching 2 GW/yr by 2036 (worldbank2022owr)
DECLARED
  Plants the sources do not date (Bangui III, Caparispisan, Nabas, Puerto
  Galera) and Bangui Phase II: commissioning drawn uniformly over a stated
  window. First offshore capacity 2030. Machine capacity 400 t/yr (0.2 t/h x
  2,000 h, RRL 2).
"""
import numpy as np

import _quant as q
import matplotlib.pyplot as plt

RNG = np.random.default_rng(9)
N = 4000
YEARS = np.arange(2005, 2076)
T_PER_MACHINE = 0.2 * 2000

# (name, MW, commissioning window (lo, hi) inclusive, t/MW class options)
PLANTS = [("Bangui I", 24.75, (2005, 2005), (13.34,)),
          ("Bangui II", 8.25, (2008, 2012), (13.34,)),
          ("Bangui III", 18.9, (2013, 2016), (13.34, 13.41)),
          ("Burgos", 150.0, (2014, 2015), (13.34, 13.41)),
          ("Caparispisan", 81.0, (2014, 2020), (13.34, 13.41)),
          ("Pililla", 54.0, (2015, 2016), (13.34, 13.41)),
          ("San Lorenzo", 54.0, (2013, 2015), (13.34, 13.41)),
          ("Nabas", 36.0, (2014, 2020), (13.34, 13.41)),
          ("Puerto Galera", 15.53, (2014, 2022), (13.34, 13.41))]
OFFSHORE_TPMW = 12.58
BETA = 2.2


def offshore_adds(scn):
    """Annual MW added, piecewise linear in cumulative capacity through the roadmap's points."""
    pts = {"low": [(2030, 0), (2040, 3000), (2050, 5000)], "high": [(2030, 0), (2036, 8000), (2040, 20000), (2050, 40000)]}[scn]
    yrs = np.arange(2030, 2051)
    cum = np.interp(yrs, [p[0] for p in pts], [p[1] for p in pts])
    return yrs, np.diff(np.concatenate([[0], cum]))


def weibull_cdf(age, eta):
    age = np.clip(age, 0, None)
    return 1 - np.exp(-(age / eta) ** BETA)


def eol_series(cohorts, eta):
    """cohorts: list of (year, tonnes). Returns tonnes reaching end of life in each YEAR."""
    out = np.zeros(YEARS.size)
    for y0, t in cohorts:
        a1 = YEARS - y0 + 1
        a0 = YEARS - y0
        out += t * (weibull_cdf(a1, eta) - weibull_cdf(a0, eta))
    return out


sims = {"existing": np.zeros((N, YEARS.size)), "low": np.zeros((N, YEARS.size)), "high": np.zeros((N, YEARS.size))}
stock = np.zeros(N)
for i in range(N):
    eta = RNG.uniform(20, 25)
    coh = []
    for _, mw, (lo, hi), cls in PLANTS:
        t = mw * RNG.choice(cls)
        coh.append((RNG.integers(lo, hi + 1), t))
    stock[i] = sum(t for _, t in coh)
    base = eol_series(coh, eta)
    sims["existing"][i] = base
    for scn in ("low", "high"):
        yrs, adds = offshore_adds(scn)
        sims[scn][i] = base + eol_series(list(zip(yrs, adds * OFFSHORE_TPMW)), eta)

ex = sims["existing"]
peak_year = YEARS[np.argmax(np.median(ex, axis=0))]
peak_t = float(np.median(ex, axis=0).max())
yr_half = YEARS[np.argmax(np.median(np.cumsum(ex, axis=1), axis=0) >= np.median(stock) / 2)]
hi_2060 = np.percentile(sims["high"][:, YEARS == 2060], [5, 50, 95])
lo_2060 = np.percentile(sims["low"][:, YEARS == 2060], [5, 50, 95])
print(f"  standing stock {np.percentile(stock, 5):.0f} to {np.percentile(stock, 95):.0f} t (5-95%)")
print(f"  existing fleet: peak {peak_t:.0f} t/yr in {peak_year}, half the stock out by {yr_half}")
print(f"  2060, low offshore: {lo_2060[1]:.0f} t/yr ({lo_2060[1] / T_PER_MACHINE:.1f} machines); "
      f"high offshore: {hi_2060[1]:.0f} t/yr ({hi_2060[1] / T_PER_MACHINE:.1f} machines)")

q.use()
fig, axes = plt.subplots(2, 1, figsize=(q.WIDTH, 7.4), gridspec_kw=dict(hspace=0.55))


def fan(ax, data, col, pale, label):
    ax.fill_between(YEARS, np.percentile(data, 5, axis=0), np.percentile(data, 95, axis=0), color=pale, alpha=0.55,
                    lw=0, label=f"{label}, 5th to 95th percentile")
    ax.fill_between(YEARS, np.percentile(data, 25, axis=0), np.percentile(data, 75, axis=0), color=col, alpha=0.35,
                    lw=0)
    ax.plot(YEARS, np.median(data, axis=0), color=col, label=f"{label}, median")


ax = axes[0]
fan(ax, ex, q.V["800"], q.V["300"], "operating fleet, 442 MW")
for k in range(6):
    ax.plot(YEARS, ex[k], color=q.V["600"], lw=0.4)
ax.axhline(T_PER_MACHINE, color=q.LIMIT, lw=1.0, ls="--", label="one machine, 400 t/yr")
ax.set_xlim(2015, 2060)
ax.set_ylim(0, 450)
ax.set_xlabel("year")
ax.set_ylabel("blade composite reaching end of life, t/yr")
ax.set_title("(a)", loc="left", fontweight="normal")
q.legend_below(ax, ncol=2, dy=-0.2)
ax = axes[1]
fan(ax, sims["high"], q.PLUM, "#D8CFE0", "+ offshore, high")
fan(ax, sims["low"], q.OCHRE, q.OCHRE_PALE, "+ offshore, low")
fan(ax, ex, q.V["800"], q.V["300"], "operating fleet")
ax.set_yscale("log")
ax.set_ylim(10, 1e5)
ax.set_xlim(2020, 2075)
ax.set_xlabel("year")
ax.set_ylabel("t/yr, log scale")
ax.set_title("(b)", loc="left", fontweight="normal")
sec = ax.secondary_yaxis("right", functions=(lambda t: t / T_PER_MACHINE, lambda m: m * T_PER_MACHINE))
sec.set_ylabel("machines at 400 t/yr")
h_, l_ = ax.get_legend_handles_labels()
keep = [n for n, t in enumerate(l_) if t.endswith("median")]
ax.legend([h_[n] for n in keep], [l_[n].replace(", median", "") for n in keep], loc="upper center",
          bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=8.5, frameon=False)
q.save(fig, "T9_blade_waste", stock_p5=np.percentile(stock, 5), stock_p95=np.percentile(stock, 95),
       peak_t=peak_t, peak_year=int(peak_year), half_out_year=int(yr_half),
       low_2060_t=lo_2060[1], high_2060_t=hi_2060[1], high_2060_machines=hi_2060[1] / T_PER_MACHINE)
