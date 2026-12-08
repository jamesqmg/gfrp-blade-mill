"""Physics of the zigzag classifier: drag, settling, stage cascade.  

Imported by classifier_partition.py (the gated element script) and by the tests
in 03-CALCULATIONS/tests/. Prints nothing; run_all.py lists it in MODULES.

DRAG. Bagheri and Bonadonna 2016 [@bagheri2016], Eq. (34) and Table 8: the drag
of a freely falling non-spherical particle in a gas, AVERAGED OVER ORIENTATION,
from its three form dimensions L >= I >= S and its volume. It replaces the
fixed shape factor of 3 under pure Stokes flow that flat_belt.py used, and it
holds from Stokes to Newton flow (Re < 3e5). Orientation end members are
Eq. (26) for k_S and Eqs. (32), (33) for k_N.

  The arXiv text of Eq. (26) prints the SAME exponent pair (alpha1 0.55,
  beta1 0.29) for both the maximum and the minimum. k_S = (F^a + F^-b)/2 with
  F < 1 grows as a falls and as b rises, so the maximum is (0.05, 0.35) and the
  minimum (0.55, 0.29). Resolved by that monotonicity, recorded here.

  "log" in Eqs. (29) to (33) is taken as log10. Check: at rho' = 1 Eq. (29)
  gives alpha2 = 0.7726 and beta2 = 0.6337, which are Eq. (32)'s 0.77 and 0.63,
  as the paper says they should be. In air (rho' about 1,600) the base changes
  alpha2 by under 1 percent.

CASCADE. A zigzag channel of n stages is a chain of cross-flow separations
(Kaas et al. 2022 [@kaas2022], the Markov-chain model of Senden). A particle in
a stage moves up one stage with probability p and down with 1 - p; above the top
stage it leaves with the air (LIGHT), below the bottom one it falls out (HEAVY).
With p the same in every stage this is the gambler's ruin, solved exactly.

SINGLE STAGE. p = Phi((u - w) / (sigma u)): the particle rises when the local
air speed beats its settling speed w, and the local speed scatters about the
mean u with relative spread sigma. sigma lumps turbulence, wall impacts,
recirculation and particle contacts. It is NOT taken from a turbulence intensity
alone, because that makes the cascade far sharper than any measured zigzag
classifier; it is calibrated on measured partition curves (K3b).
"""
import math

import numpy as np

G = 9.81
RHO_AIR = 1.2          # kg/m3, as flat_belt.py
MU_AIR = 1.8e-5        # Pa.s, as flat_belt.py

# Eq. (26): exponent pairs (alpha1, beta1).
KS_EXPONENTS = {"avg": (1 / 3, 1 / 3), "max": (0.05, 0.35), "min": (0.55, 0.29)}


# ═══ Legacy check: the single-particle Stokes numbers of flat_belt.py ═════════
def stokes_velocity(d, rho_p, chi=1.0, rho_f=RHO_AIR, mu=MU_AIR):
    """Stokes terminal velocity of a sphere of diameter d, divided by a dynamic
    shape factor chi. flat_belt.py's method, kept so K3 can reproduce it."""
    return G * d * d * (rho_p - rho_f) / (18 * mu) / chi


def cylinder_volume_diameter(d, length):
    """Diameter of the sphere with the volume of a cylinder d x length."""
    return (1.5 * d * d * length) ** (1 / 3)


# ═══ Shape ════════════════════════════════════════════════════════════════════
def form_dimensions(a, b, c):
    """Sort three dimensions into L >= I >= S (vectorised)."""
    dims = np.sort(np.stack([np.asarray(a, float), np.asarray(b, float),
                             np.asarray(c, float)]), axis=0)
    return dims[2], dims[1], dims[0]


def shape_factors(L, I, S, d_eq):
    """Bagheri Table 8: F_S = f e^1.3 (d_eq^3/LIS), F_N = f^2 e (d_eq^3/LIS),
    flatness f = S/I, elongation e = I/L."""
    L, I, S, d_eq = (np.asarray(x, float) for x in (L, I, S, d_eq))
    f, e = S / I, I / L
    corr = d_eq ** 3 / (L * I * S)
    return f * e ** 1.3 * corr, f * f * e * corr


def k_stokes(FS, mode="avg"):
    a, b = KS_EXPONENTS[mode]
    FS = np.asarray(FS, float)
    return 0.5 * (FS ** a + FS ** (-b))


def k_newton(FN, rho_ratio, mode="avg"):
    """Eq. (29) averaged; Eq. (32) normal to the flow (max); Eq. (33)
    non-streamline parallel (min, stated for F_N > 0.1 and extrapolated below)."""
    FN = np.asarray(FN, float)
    x = -np.log10(np.minimum(FN, 1.0))
    if mode == "avg":
        lr = np.log10(np.asarray(rho_ratio, float))     # per particle
        a2 = 0.45 + 10 / (np.exp(2.5 * lr) + 30)
        b2 = 1 - 37 / (np.exp(3 * lr) + 100)
        return 10 ** (a2 * x ** b2)
    if mode == "max":
        return 10 ** (0.77 * x ** 0.63)
    if mode == "min":
        # Eq. (33) is fitted for F_N > 0.1 only. Below that it runs away (a
        # 9 mm bundle would settle at 25 m/s), so F_N is held at 0.1: the
        # 'fast' end member is then a bound inside the data, not beyond it.
        x = np.minimum(x, 1.0)
        return 10 ** (-0.6 * x ** 1.17)
    raise ValueError(mode)


def drag_coefficient(re, ks, kn):
    """Bagheri Eq. (34)."""
    re = np.asarray(re, float)
    r = re * kn / ks
    return 24 * ks / re * (1 + 0.125 * r ** (2 / 3)) + 0.46 * kn / (1 + 5330 / r)


def terminal_velocity(d_eq, rho_p, ks, kn, rho_f=RHO_AIR, mu=MU_AIR):
    """Settling velocity from weight = drag, vectorised bisection on log w.
    Weight - buoyancy = (pi/6) d^3 (rho_p - rho_f) g; drag = Cd rho_f w^2 (pi/8) d^2."""
    d_eq, rho_p, ks, kn = np.broadcast_arrays(*(np.asarray(x, float)
                                                for x in (d_eq, rho_p, ks, kn)))
    lo = np.full(d_eq.shape, -9.0)
    hi = np.full(d_eq.shape, 3.0)          # 1e-9 to 1e3 m/s
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        w = 10 ** mid
        cd = drag_coefficient(rho_f * w * d_eq / mu, ks, kn)
        excess = 4 * G * d_eq * (rho_p - rho_f) / (3 * rho_f * cd) - w * w
        lo = np.where(excess > 0, mid, lo)
        hi = np.where(excess > 0, hi, mid)
    return 10 ** (0.5 * (lo + hi))


def settling_velocity(a, b, c, volume, rho_p, orientation="avg",
                      rho_f=RHO_AIR, mu=MU_AIR):
    """Settling velocity of a particle with form dimensions a, b, c (any order)
    and the given volume. orientation: 'avg' (random, the design case), 'slow'
    (k_S and k_N at their maxima) or 'fast' (at their minima)."""
    L, I, S = form_dimensions(a, b, c)
    d_eq = (6 * np.asarray(volume, float) / math.pi) ** (1 / 3)
    FS, FN = shape_factors(L, I, S, d_eq)
    ks_mode, kn_mode = {"avg": ("avg", "avg"), "slow": ("max", "max"),
                        "fast": ("min", "min")}[orientation]
    ks = k_stokes(FS, ks_mode)
    kn = k_newton(FN, np.asarray(rho_p, float) / rho_f, kn_mode)
    return terminal_velocity(d_eq, rho_p, ks, kn, rho_f, mu)


# ═══ Cascade ══════════════════════════════════════════════════════════════════
def _phi(x):
    return 0.5 * (1 + np.vectorize(math.erf)(np.asarray(x, float) / math.sqrt(2)))


def stage_rise_probability(w, u, sigma):
    """Probability that a particle settling at w is carried up one stage."""
    if sigma <= 0:
        return np.where(np.asarray(w) < u, 1.0, np.where(np.asarray(w) > u, 0.0, 0.5))
    return _phi((u - np.asarray(w, float)) / (sigma * u))


def light_probability(p, n_stages, feed_stage):
    """Gambler's ruin. Stages 1..n from the bottom; the particle enters stage
    feed_stage; state 0 is the heavy outlet and n + 1 the light outlet. A
    fractional feed_stage (fed BETWEEN two stages) averages the two."""
    lo = math.floor(feed_stage)
    if feed_stage != lo:
        frac = feed_stage - lo
        return ((1 - frac) * light_probability(p, n_stages, lo)
                + frac * light_probability(p, n_stages, lo + 1))
    p = np.clip(np.asarray(p, float), 1e-15, 1 - 1e-15)
    N, k = n_stages + 1, feed_stage
    r = (1 - p) / p
    near_half = np.abs(r - 1) < 1e-9
    # (1 - r^k)/(1 - r^N), written to stay finite for r far above 1
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        big = r > 1
        q = np.where(big, 1 / r, r)
        ruin = np.where(big, (q ** (N - k) - q ** N) / (1 - q ** N),
                        (1 - q ** k) / (1 - q ** N))
    return np.where(near_half, k / N, ruin)


def light_probability_markov(p_stages, feed_stage):
    """The same chain solved as a linear system, with a p per stage. Used by the
    tests to check the closed form, and available for stage-varying p."""
    n = len(p_stages)
    A = np.zeros((n, n))
    rhs = np.zeros(n)
    for i, p in enumerate(p_stages):       # x_i = p x_{i+1} + (1-p) x_{i-1}
        A[i, i] = 1.0
        if i + 1 < n:
            A[i, i + 1] = -p
        else:
            rhs[i] += p                      # above the top stage: light, x = 1
        if i - 1 >= 0:
            A[i, i - 1] = -(1 - p)           # below the bottom: heavy, x = 0
    return np.linalg.solve(A, rhs)[feed_stage - 1]


def heavy_fraction(w, u, sigma, n_stages, feed_stage):
    """Partition number T(w): the fraction of particles settling at w that leave
    with the heavy product."""
    return 1 - light_probability(stage_rise_probability(w, u, sigma), n_stages, feed_stage)


def level_crossing(x, y, level):
    """x where a rising y first crosses level, by linear interpolation."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    i = int(np.argmax(y >= level))
    if i == 0:
        return float(x[0])
    return float(x[i - 1] + (level - y[i - 1]) * (x[i] - x[i - 1]) / (y[i] - y[i - 1]))


def cut_and_sharpness(x, T):
    """x50 and kappa = x25 / x75 (Kaas 2022 definition) of a partition curve."""
    x25, x50, x75 = (level_crossing(x, T, lv) for lv in (0.25, 0.5, 0.75))
    return x50, x25 / x75
