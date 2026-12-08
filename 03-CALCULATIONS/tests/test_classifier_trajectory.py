"""Tests for _classifier_trajectory.py and _classifier_population.py.

Run:  .venv/bin/python -m unittest discover -s 03-CALCULATIONS/tests -v
"""
import math
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import _classifier_population as pop                             # noqa: E402
import _classifier_trajectory as tr                              # noqa: E402


class Geometry(unittest.TestCase):
    def setUp(self):
        self.ch = tr.Channel(10, 0.1, 2.5)

    def test_segments_join_end_to_end(self):
        for k in range(1, 10):
            end = self.ch.p0[k - 1] + self.ch.L * self.ch.t[k - 1]
            np.testing.assert_allclose(end, self.ch.p0[k], atol=1e-12)

    def test_each_segment_rises_twice_the_width(self):
        self.assertAlmostEqual(self.ch.L * self.ch.t[0, 1], 2 * 0.1)

    def test_stage_angle_is_120_degrees(self):
        cosang = -float(np.dot(self.ch.t[0], self.ch.t[1]))
        self.assertAlmostEqual(math.degrees(math.acos(cosang)), 120.0)

    def test_plain_section_carries_the_mean_flow(self):
        ch = tr.Channel(3, 0.1, 2.5, r_rec=0.0)
        q = np.linspace(-0.05, 0.05, 20001)
        k = np.zeros(len(q), int)
        speed = ch.gas(k, np.full(len(q), 0.1), q) @ ch.t[0]
        self.assertAlmostEqual(float(np.mean(speed)) / 2.5, 1.0, delta=0.01)


class Limits(unittest.TestCase):
    def run_spheres(self, w, turbulence=False):
        ch = tr.Channel(6, 0.05, 2.0)
        d = tr.sphere_for_velocity(np.full(40, w), 2500.0)
        one = np.ones((40, 3))
        return tr.simulate(ch, d, np.full(40, 2500.0), one, one, 4, 0.2,
                           np.random.default_rng(0), turbulence=turbulence)

    def test_fast_settler_goes_heavy(self):
        self.assertTrue(np.all(self.run_spheres(8.0) == -1))

    def test_slow_settler_goes_light(self):
        self.assertTrue(np.all(self.run_spheres(0.3) == 1))

    def test_sphere_for_velocity_inverts(self):
        d = tr.sphere_for_velocity(np.array([0.5, 3.0]), 2700.0)
        w = tr.cm.settling_velocity(d, d, d, math.pi / 6 * d ** 3, 2700.0)
        np.testing.assert_allclose(w, [0.5, 3.0], rtol=1e-3)


class Population(unittest.TestCase):
    def test_mass_shares_sum_to_one(self):
        p = pop.particles(pop.DEFAULT, n_sample=500)
        self.assertAlmostEqual(float(p["mass"].sum()), 1.0, places=9)

    def test_composite_share_is_seventy_percent(self):
        p = pop.particles(pop.DEFAULT, n_sample=500)
        heavy = np.isin(p["label"], ["bundle", "chip"])
        self.assertAlmostEqual(float(p["mass"][heavy].sum()), 0.70, places=9)


if __name__ == "__main__":
    unittest.main()
