"""Halpin-Tsai modulus with Krenchel's orientation factor, for t3_liberation.py.

Copied from the author's pla-mwcnt-uq package (src/uq/micromechanics.py, MIT), trimmed
to the four functions T3 uses so this repo has no dependency on it.

    E_c / E_m = (1 + xi * eta * V_f) / (1 - eta * V_f),   xi = 2 (l/d)
    eta       = ((E_f/E_m) - 1) / ((E_f/E_m) + xi)
    E_eff     = E_m + eta_0 (E_c - E_m),   eta_0 = 1, 3/8, 1/5 (Krenchel 1964)

E_f and E_m must share units.
"""
from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

ORIENTATION_FACTORS: dict[str, float] = {
    "aligned": 1.0,
    "in-plane-random": 3.0 / 8.0,
    "3d-random": 1.0 / 5.0,
}


def reinforcing_efficiency(E_f: float, E_m: float, xi: float) -> float:
    if E_m <= 0.0:
        raise ValueError("E_m must be positive.")
    ratio = E_f / E_m
    return (ratio - 1.0) / (ratio + xi)


def halpin_tsai_modulus(E_f: float, E_m: float, V_f: ArrayLike, ar: float) -> np.ndarray | float:
    xi = 2.0 * ar
    eta = reinforcing_efficiency(E_f, E_m, xi)
    vf = np.asarray(V_f, dtype=float)
    denom = 1.0 - eta * vf
    if np.any(denom <= 0.0):
        raise ValueError("eta*V_f >= 1: Halpin-Tsai denominator non-positive; check V_f.")
    ec = (1.0 + xi * eta * vf) / denom * E_m
    return ec if ec.ndim else float(ec)


def orientation_factor(orientation: str) -> float:
    try:
        return ORIENTATION_FACTORS[orientation]
    except KeyError:
        raise ValueError(
            f"Unknown orientation {orientation!r}; expected one of {sorted(ORIENTATION_FACTORS)}."
        ) from None


def effective_modulus(
    E_f: float, E_m: float, V_f: ArrayLike, ar: float, orientation: str = "in-plane-random"
) -> np.ndarray | float:
    """Orientation-scaled modulus: E_m + eta_0 (E_c_aligned - E_m)."""
    eta_0 = orientation_factor(orientation)
    ec_aligned = halpin_tsai_modulus(E_f, E_m, V_f, ar)
    return E_m + eta_0 * (ec_aligned - E_m)
