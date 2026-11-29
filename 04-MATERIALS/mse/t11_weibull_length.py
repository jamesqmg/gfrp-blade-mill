"""T11. The strength the critical length actually sees: Weibull size effect.

ADDED 2026-09-28 from Mechanical Properties of Materials (MSE128P). T3 carries the
fibre strength as a band, 1.5 to 4 GPa, because a glass fibre has no single
strength: it fails at its worst flaw, and a longer fibre holds more flaws. That is
the Weibull weakest-link size effect,

    sigma(L) = sigma_0 (L_0 / L)^(1/m)

and it means the strength that sets l_c is the strength of a fibre about l_c long,
not the strength quoted at a 20 mm test gauge. Solving l_c = sigma(l_c) d / (2 tau)
self-consistently removes the band's guesswork.

SOURCED. Commercial chopped E-glass: 1.8 GPa at a 0.3 mm gauge length and 1.5 GPa at
2 mm (Thomason and Kalinka 2001, as reported in Thomason et al. 2016, read in full).
Two points fix m: m = ln(L2/L1) / ln(sigma1/sigma2). d = 17.5 um and tau = 54 MPa as
T3 (Thomason and Yang 2014). The textbook 3.5 GPa is shown for contrast (Thomason
et al. 2016 quote it as the textbook figure).
"""
import json

import numpy as np

import _quant as q
import matplotlib.pyplot as plt

L1, S1 = 0.3, 1800.0          # mm, MPa
L2, S2 = 2.0, 1500.0
D_UM, TAU = 17.5, 54.0
M = np.log(L2 / L1) / np.log(S1 / S2)


def sigma(L):
    return S1 * (L1 / np.asarray(L, float)) ** (1 / M)


# fixed point of l = sigma(l) d / (2 tau), l in mm
k = D_UM * 1e-3 / (2 * TAU)
lc = L1
for _ in range(60):
    lc = sigma(lc) * k
lc_textbook = 3500 * k
t3 = json.loads((q.OUT / "T3b_liberation.json").read_text())
print(f"  Weibull modulus m = ln({L2}/{L1}) / ln({S1:.0f}/{S2:.0f}) = {M:.1f}")
print(f"  self-consistent l_c = {lc * 1000:.0f} um at sigma = {sigma(lc):.0f} MPa; textbook 3.5 GPa would give "
      f"{lc_textbook * 1000:.0f} um; T3's band was {t3['lc_lo_mm'] * 1000:.0f} to {t3['lc_hi_mm'] * 1000:.0f} um")
print(f"  strength at the 8 mm screen length {sigma(8.0):.0f} MPa, at the 60 um cut {sigma(0.06):.0f} MPa")

q.use()
fig, ax = q.figure(4.4)
L = np.logspace(-2, 1.4, 300)
ax.plot(L, sigma(L) / 1000, color=q.V["800"], label=f"Weibull size effect, $m$ = {M:.1f}")
ax.plot([L1, L2], [S1 / 1000, S2 / 1000], "o", color=q.V["800"], ms=6, mfc="white", mew=1.4,
        label="commercial chopped E-glass, measured")
ax.plot(L, L / k / 1000, color=q.OCHRE, lw=1.1, ls="--", label=r"$l = \sigma d / 2\tau$, the critical-length line")
ax.plot([lc], [sigma(lc) / 1000], "s", color=q.OCHRE, ms=8, mec=q.INK, label=f"self-consistent $l_c$ = {lc * 1000:.0f} $\\mu$m")
ax.axhline(3.5, color=q.SUB, lw=0.9, ls=":", label="textbook E-glass, 3.5 GPa")
ax.axvline(q.spec("classifier.cut_size_um") / 1000, color=q.V["500"], lw=0.9, label="classifier cut, 60 $\\mu$m")
ax.axvline(q.spec("classifier.screen_aperture_mm"), color=q.V["500"], lw=0.9, ls="-.", label="screen, 8 mm")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(L[0], L[-1])
ax.set_ylim(0.25, 6)
from matplotlib.ticker import NullFormatter  # noqa: E402
ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_yticks([0.3, 0.5, 1, 2, 3, 5], ["0.3", "0.5", "1", "2", "3", "5"])
ax.set_xlabel("fibre or gauge length, mm")
ax.set_ylabel("average fibre strength, GPa")
q.legend_below(ax, ncol=2, dy=-0.16)
q.save(fig, "T11_weibull_length", m=M, lc_mm=lc, sigma_at_lc=float(sigma(lc)), lc_textbook_mm=lc_textbook,
       sigma_8mm=float(sigma(8.0)), sigma_60um=float(sigma(0.06)))
