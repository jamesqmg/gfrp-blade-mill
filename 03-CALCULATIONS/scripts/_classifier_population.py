"""The mill discharge as sampled particles.  shared by classifier_partition.py
(K3, the cascade) and classifier_trajectory.py (K3c, the trajectories), so both see
the same particles. Sources and declared bands are listed in classifier_partition.py.
Prints nothing.
"""
import math

import numpy as np

import _classifier_model as cm

RHO_GLASS, RHO_RESIN = 2550.0, 1200.0                        # as flat_belt.py
VF = 0.5
N_SAMPLE = 6000
SEED = 20261202

DEFAULT = dict(width_scale=1.0, flat=(0.3, 1.0), powder_mmd=60e-6, powder_rho=RHO_RESIN,
               fines=0.30, fines_powder=0.5, vf=VF)


def lognormal_from_stats(rng, mean, sd, lo, hi, n):
    s2 = math.log(1 + (sd / mean) ** 2)
    x = rng.lognormal(math.log(mean) - s2 / 2, math.sqrt(s2), 4 * n)
    x = x[(x >= lo) & (x <= hi)]
    return x[:n]


def particles(cfg, n_sample=N_SAMPLE, seed=SEED):
    """Per particle: form dimensions L, I, S, volume, density, mass weight (summing
    to the class's mass share) and class label."""
    rng = np.random.default_rng(seed)
    rho_b = cfg["vf"] * RHO_GLASS + (1 - cfg["vf"]) * RHO_RESIN
    parts = []

    def add(L, I, S, vol, rho, share, label, equal_weight=False):
        mass = vol * rho
        weight = np.full(len(L), share / len(L)) if equal_weight else share * mass / mass.sum()
        parts.append(dict(L=L, I=I, S=S, vol=vol, rho=np.full(len(L), float(rho)),
                          mass=weight, label=np.full(len(L), label)))

    composite = 1 - cfg["fines"]
    # Palmer Table 4.1, fine-fibre and coarse-fibre grades, 21 wt% each of 70
    for (lm, ls, lmin, lmax), (wm, ws, wmin, wmax) in (
            ((9.07, 4.04, 1.51, 29.13), (1.01, 0.58, 0.13, 3.17)),
            ((9.00, 5.29, 0.73, 20.78), (1.71, 1.10, 0.15, 5.76))):
        L = lognormal_from_stats(rng, lm, ls, lmin, lmax, n_sample) * 1e-3
        W = lognormal_from_stats(rng, wm, ws, wmin, wmax, n_sample) * 1e-3 * cfg["width_scale"]
        W = np.minimum(W, L)
        S = np.maximum(W * rng.uniform(*cfg["flat"], n_sample), 35e-6)
        add(L, W, S, math.pi / 4 * L * W * S, rho_b, composite * 21 / 70, "bundle")
    # Palmer 'reprocess' chips, 28 of 70
    a, b = rng.uniform(2e-3, 8e-3, n_sample), rng.uniform(2e-3, 8e-3, n_sample)
    c = rng.uniform(1e-3, 4e-3, n_sample)
    add(a, b, c, a * b * c, rho_b, composite * 28 / 70, "chip")
    # resin powder: drawn from the MASS distribution itself and weighted equally,
    # so the heavy tail that carries the mass is sampled densely
    sg = 2.5
    d = rng.lognormal(math.log(cfg["powder_mmd"]), math.log(sg), 4 * n_sample)
    d = d[(d > 1e-6) & (d < 1e-3)][:n_sample]
    f, e = rng.uniform(0.5, 1, len(d)), rng.uniform(0.5, 1, len(d))
    L, I, S = d, d * e, d * e * f
    add(L, I, S, math.pi / 6 * L * I * S, cfg["powder_rho"],
        cfg["fines"] * cfg["fines_powder"], "powder", equal_weight=True)
    # loose filaments
    dia = rng.uniform(15e-6, 17.5e-6, n_sample)
    Lf = np.clip(rng.lognormal(math.log(180e-6), math.log(2.0), n_sample), 20e-6, 8e-3)
    add(Lf, dia, dia, math.pi / 4 * dia ** 2 * Lf, RHO_GLASS,
        cfg["fines"] * (1 - cfg["fines_powder"]), "filament")
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def population(cfg, orientation="avg"):
    """Settling velocity, mass weight and class label per particle."""
    p = particles(cfg)
    w = cm.settling_velocity(p["L"], p["I"], p["S"], p["vol"], p["rho"], orientation)
    return w, p["mass"], p["label"]


