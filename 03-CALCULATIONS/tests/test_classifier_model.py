"""Tests for _classifier_model.py.

Run:  .venv/bin/python -m unittest discover -s 03-CALCULATIONS/tests -v
"""
import math
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import _classifier_model as m                                    # noqa: E402


class LegacyStokes(unittest.TestCase):
    """K3's stated check: Stokes with shape factor 3 gives the old numbers."""

    def test_fibre_0_079(self):
        d_ve = m.cylinder_volume_diameter(15e-6, 500e-6)
        # params.json quotes 0.0785 (flat_belt.py prints 0.0786 at 4 places)
        self.assertAlmostEqual(m.stokes_velocity(d_ve, 2550, chi=3.0), 0.0785, delta=1e-4)

    def test_resin_grain_0_204(self):
        self.assertAlmostEqual(m.stokes_velocity(75e-6, 1200), 0.2042, places=4)


class Drag(unittest.TestCase):
    def test_sphere_shape_factors_are_one(self):
        d = 1e-3
        FS, FN = m.shape_factors(d, d, d, d)
        self.assertAlmostEqual(float(m.k_stokes(FS)), 1.0)
        self.assertAlmostEqual(float(m.k_newton(FN, 2000)), 1.0)

    def test_sphere_stokes_limit(self):
        d = 5e-6                                      # Re about 6e-4, Oseen term negligible
        v = m.settling_velocity(d, d, d, math.pi / 6 * d ** 3, 2550)
        self.assertAlmostEqual(float(v) / m.stokes_velocity(d, 2550), 1.0, delta=0.01)

    def test_sphere_newton_regime(self):
        # Large sphere: Cd -> 0.46 at high Re by Eq. (34), so w = sqrt(4 g d drho / (3 rho 0.46))
        d = 0.05
        v = float(m.settling_velocity(d, d, d, math.pi / 6 * d ** 3, 2550))
        v_newton = math.sqrt(4 * m.G * d * (2550 - 1.2) / (3 * 1.2 * 0.46))
        self.assertAlmostEqual(v / v_newton, 1.0, delta=0.05)

    def test_alpha2_beta2_reproduce_eq32_at_unit_density_ratio(self):
        # Eq. (29) at rho' = 1 must equal Eq. (32): log kN = 0.77 x^0.63
        FN = 0.05
        # Eq. (32) rounds Eq. (29)'s 0.7726 and 0.6337 to 0.77 and 0.63
        ratio = float(m.k_newton(FN, 1.0, "avg")) / float(m.k_newton(FN, 1.0, "max"))
        self.assertAlmostEqual(ratio, 1.0, delta=0.02)

    def test_orientation_bounds_bracket_average(self):
        L, W, T = 9e-3, 1.3e-3, 0.65e-3
        vol = math.pi / 4 * W * T * L
        slow, avg, fast = (float(m.settling_velocity(L, W, T, vol, 1875, o))
                           for o in ("slow", "avg", "fast"))
        self.assertLess(slow, avg)
        self.assertLess(avg, fast)

    def test_slender_fibre_settles_slower_than_its_volume_sphere(self):
        d, L = 15e-6, 500e-6
        vol = math.pi / 4 * d * d * L
        d_ve = m.cylinder_volume_diameter(d, L)
        v_fibre = float(m.settling_velocity(L, d, d, vol, 2550))
        v_sphere = float(m.settling_velocity(d_ve, d_ve, d_ve, math.pi / 6 * d_ve ** 3, 2550))
        self.assertLess(v_fibre, v_sphere)


class Cascade(unittest.TestCase):
    def test_closed_form_matches_markov_solve(self):
        for p in (0.1, 0.3, 0.5, 0.62, 0.9):
            for n, f in ((10, 7), (6, 3), (12, 1), (4, 4)):
                self.assertAlmostEqual(float(m.light_probability(p, n, f)),
                                       m.light_probability_markov([p] * n, f), places=10)

    def test_fair_coin_is_linear(self):
        self.assertAlmostEqual(float(m.light_probability(0.5, 10, 4)), 4 / 11)

    def test_between_stages_averages(self):
        a, b = (float(m.light_probability(0.4, 10, k)) for k in (6, 7))
        self.assertAlmostEqual(float(m.light_probability(0.4, 10, 6.5)), (a + b) / 2)

    def test_more_stages_sharpen(self):
        w = np.linspace(0.2, 2.0, 400)
        k_few = m.cut_and_sharpness(w, m.heavy_fraction(w, 1.0, 0.3, 2, 1))[1]
        k_many = m.cut_and_sharpness(w, m.heavy_fraction(w, 1.0, 0.3, 12, 6))[1]
        self.assertGreater(k_many, k_few)

    def test_partition_is_monotone_in_settling_velocity(self):
        w = np.linspace(0.01, 10, 500)
        T = m.heavy_fraction(w, 2.0, 0.4, 10, 7)
        self.assertTrue(np.all(np.diff(T) >= -1e-12))

    def test_extreme_probabilities_stay_finite(self):
        T = m.light_probability(np.array([1e-12, 1 - 1e-12]), 12, 8)
        self.assertTrue(np.all(np.isfinite(T)))


if __name__ == "__main__":
    unittest.main()
