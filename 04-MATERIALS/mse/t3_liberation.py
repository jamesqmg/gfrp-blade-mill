"""T3. Liberation, not fineness, in numbers.

The machine's objective (duty.target_reduction) is to LIBERATE fibre, not to
make powder. This script turns that sentence into a computed claim.

A recovered fibre only reinforces a new matrix if it is long enough for the
interface to load it. Kelly and Tyson's critical length

    l_c = sigma_f d / (2 tau)

is where the shear built up along each half of the fibre reaches the fibre's
own strength. Shorter, the fibre pulls out before it breaks and carries at most
tau l / d; longer, it carries sigma_f over all but l_c / 2 at each end. The
length efficiency of strength is therefore

    eta_l = l / (2 l_c)            l <  l_c
    eta_l = 1 - l_c / (2 l)        l >= l_c

and the modulus follows Halpin-Tsai with shape factor xi = 2 l / d, in-plane
random orientation 3/8 (Krenchel), reusing the thesis implementation
(Thesis/src/uq/micromechanics.py) unchanged.

SOURCED INPUTS, all read in the source text:
  d     = 17.5 um, E-glass, silane sized          Thomason and Yang 2014, section 2.1
  tau   = 54 MPa at 20 C, glass-epoxy microbond   Thomason and Yang 2014, section 3
  sigma_f = 2.5 to 4 GPa as quoted for E-glass,
            lower for commercial chopped fibre    Jenkins et al. 2016, section 3.1
DECLARED, NOT YET CITED (params: NEEDS_CITATION):
  E_f = 72 to 78 GPa, E_m = 3 GPa. Neither changes l_c, which is the claim.
FROM THE SPEC: the classifier cut 60 um and the screen aperture 8 mm, which
bound what leaves the machine.

T3b, ADDED 2026-09-28 from the MSE degradation and polymer courses (MSE137,
MSE146): the same interface, in the BLADE's own matrix, while it is being
milled. Grinding energy is dissipated as heat, and a fraction f of it stays in
the product: dT = f E_s / c_p. Thomason and Yang's Figure 5 (rendered and read)
gives the glass-epoxy IFSS falling from 54 MPa at 20 C to 20.6 at 80 C and
2.0 at 150 C, with Tg between 60 and 80 C. If the product runs into that band,
the old interface lets go of the fibre, which is liberation doing itself.
ENERGY BALANCE with the classifier air (params), c_p 1.0 kJ/kg.K DECLARED (NEEDS_CITATION), ambient 30 C.
E_s from T5's 8 mm posterior predictive.
"""
import sys

import numpy as np

from _halpin_tsai import effective_modulus  # noqa: E402

import json  # noqa: E402
import _quant as q  # noqa: E402
from mpl_toolkits.mplot3d import Axes3D  # noqa: E402,F401
import matplotlib.pyplot as plt  # noqa: E402

D_UM = 17.5
TAU = 54.0
SIG_LO, SIG_MID, SIG_HI = 1500.0, 3000.0, 4000.0   # MPa: damaged chopped, mid of quoted band, top
E_F, E_M = 75.0, 3.0                               # GPa, declared band centre
CUT_UM = q.spec("classifier.cut_size_um")
SCREEN_MM = q.spec("classifier.screen_aperture_mm")


def l_c_mm(sig):
    return sig * D_UM / (2 * TAU) / 1000.0


def eta_len(l_mm, lc):
    l_mm = np.asarray(l_mm, float)
    return np.where(l_mm < lc, l_mm / (2 * lc), 1 - lc / (2 * l_mm))


lc_lo, lc_mid, lc_hi = l_c_mm(SIG_LO), l_c_mm(SIG_MID), l_c_mm(SIG_HI)
print(f"  l_c = sigma_f d / 2 tau: {lc_lo:.3f} / {lc_mid:.3f} / {lc_hi:.3f} mm at "
      f"{SIG_LO:.0f} / {SIG_MID:.0f} / {SIG_HI:.0f} MPa")
ar_cut = CUT_UM / D_UM
print(f"  classifier cut {CUT_UM:.0f} um = aspect ratio {ar_cut:.1f}; "
      f"strength efficiency there {float(eta_len(CUT_UM / 1000, lc_mid)) * 100:.1f} percent")


# ── T3b inputs: Thomason and Yang 2014, Figure 5, GF-EP, read off the rendered page ──
IFSS_T = np.array([20, 40, 60, 80, 100, 120, 150], float)
IFSS = np.array([54.0, 47.6, 43.3, 20.6, 6.8, 3.3, 2.0])
IFSS_ERR = np.array([2.7, 2.5, 3.7, 5.0, 0.4, 0.3, 0.2])
T_AMB, CP = 30.0, 1.0                       # C; GFRP c_p, kJ/kg.K, DECLARED
t5 = json.loads((q.OUT / "T5_grinding_energy.json").read_text())
E_MED, E_95 = t5["p8_median"], t5["p8_p95"]
# ENERGY BALANCE, 2026-09-28 (heat transfer): the grinding power ends as heat, carried
# out by the product and by the classifier air that sweeps it. m_p = 0.2 t/h; the air
# is params classifier.air_flow_m3_s at 1.16 kg/m3 (30 C), c_p 1.006 kJ/kg.K. Two
# bounds: all heat to the product (no air contact), and product and air leaving at one
# temperature (full mixing).
M_P = q.spec("duty.throughput_kg_per_h") / 3600.0
M_A = q.spec("classifier.air_flow_m3_s") * 1.16
CP_A = 1.006
Q_MED, Q_95 = E_MED * M_P, E_95 * M_P          # kW
T_mix_med = T_AMB + Q_MED / (M_P * CP + M_A * CP_A)
T_mix_95 = T_AMB + Q_95 / (M_P * CP + M_A * CP_A)
T_dry_med = T_AMB + Q_MED / (M_P * CP)
T_dry_95 = T_AMB + Q_95 / (M_P * CP)
T_lo, T_mid, T_hi = T_mix_med, T_mix_95, T_dry_95
print(f"  heat {Q_MED:.2f} kW (median) / {Q_95:.2f} kW (P95); product with air mixing {T_mix_med:.0f} / {T_mix_95:.0f} C, "
      f"product alone {T_dry_med:.0f} / {T_dry_95:.0f} C")
tau_at = lambda T: float(np.interp(T, IFSS_T, IFSS))  # noqa: E731
print(f"  IFSS at {T_lo:.0f} / {T_mid:.0f} / {T_hi:.0f} C: {tau_at(T_lo):.1f} / {tau_at(T_mid):.1f} / {tau_at(T_hi):.1f} MPa")

q.use()
# ── figure T3a: the stiffness surface, on its own and full width ──
fig = plt.figure(figsize=(q.WIDTH, 5.2))
ax = fig.add_subplot(111, projection="3d")
lar = np.linspace(0, 3.2, 70)
vf = np.linspace(0.02, 0.40, 50)
LAR, VF = np.meshgrid(lar, vf)
Z = np.vectorize(lambda a, v: effective_modulus(E_F, E_M, v, 10 ** a, "in-plane-random") / E_M)(LAR, VF)
ax.plot_surface(LAR, VF, Z, cmap=q.CMAP, linewidth=0.15, edgecolor=(1, 1, 1, 0.25), antialiased=True,
                rcount=35, ccount=25, vmin=Z.min() - 0.6, vmax=Z.max())
ax.contour(LAR, VF, Z, zdir="z", offset=0, levels=8, colors=q.V["600"], linewidths=0.5)
for a, col, lab in ((np.log10(ar_cut), q.OCHRE, f"classifier cut, {CUT_UM:.0f} $\\mu$m"),
                    (np.log10(lc_mid * 1000 / D_UM), q.LIMIT, f"critical length, {lc_mid:.2f} mm")):
    ax.plot([a, a], [vf[0], vf[-1]], [0, 0], color=col, lw=1.8, label=lab)
ax.set_xlabel("log$_{10}$ aspect ratio, $l/d$", labelpad=6)
ax.set_ylabel("fibre volume fraction, $V_f$", labelpad=6)
ax.set_zlabel("$E_c/E_m$", labelpad=4)
ax.set_zlim(0, Z.max())
ax.view_init(elev=24, azim=-128)
q.pane(ax)
ax.legend(loc="upper left", bbox_to_anchor=(0.02, 0.95), fontsize=9)
q.save(fig, "T3a_stiffness_surface")

# ── figure T3b: length efficiency (a) and the interface at milling temperature (b) ──
fig, (a1, a2) = q.figure(3.4, ncols=2, gridspec_kw=dict(wspace=0.34))
L = np.logspace(-2.3, 1.3, 400)
a1.fill_between(L, eta_len(L, lc_hi), eta_len(L, lc_lo), color=q.V["300"], lw=0,
                label=f"$\\sigma_f$ {SIG_LO / 1000:.1f} to {SIG_HI / 1000:.1f} GPa")
a1.plot(L, eta_len(L, lc_mid), color=q.V["800"], label=f"$\\sigma_f$ {SIG_MID / 1000:.1f} GPa")
a1.axvline(CUT_UM / 1000, color=q.OCHRE, lw=1.1, label=f"classifier, {CUT_UM:.0f} $\\mu$m")
a1.axvline(SCREEN_MM, color=q.V["600"], lw=1.1, ls="--", label=f"screen, {SCREEN_MM:.0f} mm")
a1.axvline(lc_mid, color=q.LIMIT, lw=0.9, ls=":", label=f"$l_c$ = {lc_mid:.2f} mm")
a1.set_xscale("log")
a1.set_xlim(L[0], L[-1])
a1.set_ylim(0, 1.02)
a1.set_xlabel("fibre length, mm")
a1.set_ylabel("strength efficiency, $\\eta_l$")
a1.set_title("(a)", loc="left", fontweight="normal")
q.legend_below(a1, ncol=1, dy=-0.22)
a2.axvspan(60, 80, facecolor="none", edgecolor=q.V["600"], hatch="////", lw=0, zorder=1.5, label="epoxy $T_g$, 60 to 80 $^\\circ$C")
a2.axvspan(T_lo, T_hi, color=q.OCHRE_PALE, alpha=0.7, lw=0, label="milled product: air-mixed median to product-only P95")
a2.errorbar(IFSS_T, IFSS, yerr=IFSS_ERR, color=q.V["800"], marker="o", ms=4, capsize=2, lw=1.2,
            label="glass-epoxy IFSS")
a2.axvline(T_mid, color=q.OCHRE, lw=1.0, ls="--")
a2.set_xlim(0, 160)
a2.set_ylim(0, 60)
a2.set_xlabel("temperature, $^\\circ$C")
a2.set_ylabel("interfacial shear strength, MPa")
a2.set_title("(b)", loc="left", fontweight="normal")
q.legend_below(a2, ncol=1, dy=-0.22)
q.save(fig, "T3b_liberation", d_um=D_UM, tau_MPa=TAU, lc_lo_mm=lc_lo, lc_mid_mm=lc_mid, lc_hi_mm=lc_hi,
       ar_cut=ar_cut, eta_at_cut=float(eta_len(CUT_UM / 1000, lc_mid)),
       eta_at_screen=float(eta_len(SCREEN_MM, lc_mid)), T_lo=T_lo, T_mid=T_mid, T_hi=T_hi,
       ifss_T_mid=tau_at(T_mid), ifss_T_lo=tau_at(T_lo), ifss_T_hi=tau_at(T_hi),
       Q_med_kW=Q_MED, Q_95_kW=Q_95, T_mix_med=T_mix_med, T_mix_95=T_mix_95, T_dry_med=T_dry_med, T_dry_95=T_dry_95,
       m_air=M_A)
