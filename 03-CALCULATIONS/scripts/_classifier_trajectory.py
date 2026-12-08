"""Particle trajectories through a 2D zigzag channel.  

Imported by classifier_trajectory.py and the tests; prints nothing.

GEOMETRY. n straight segments of width b, each inclined 30 deg from vertical and
alternating side, so successive segments meet at 120 deg (Kaas et al. 2022). With
the edges in line, each segment rises h = 2 b. A particle's position is held in
global (x, z); its segment and local (s along, q across) coordinates are found
from the centreline. Below segment 0 it leaves HEAVY, above segment n-1 LIGHT.

GAS. Flow along each segment at the channel mean U with a 1/7-power wall profile
(the turbulent channel profile, cf. Laufer 1954 Fig. 3), and a recirculation band on
the inner wall of each bend (the convex edge the flow detaches from, Kaas et al.
2022, "vortex rolls"): reverse flow -f_rec U over a fraction r of the width,
the jet speeding up to keep the volume flow. r and f_rec are DECLARED (no
measured zigzag flow field was found) and swept.

TURBULENCE. Eddy interaction: each particle sees a Gaussian velocity fluctuation
of rms sigma_u per component, redrawn after an eddy lifetime ell / sigma_u.
sigma_u = 1.3 u_tau, Laufer (1954) [@laufer1954] Fig. 5 at mid radius (0.8 u_tau
at the centre, 2 near the wall), u_tau from the Blasius friction factor at the
channel's hydraulic-diameter Reynolds number. ell is declared, 0.2 b.

DRAG AND TUMBLING. Bagheri and Bonadonna's Eq. (34) with k_S and k_N set by the
orientation: zeta = sin^2 of the angle between the particle axis and the slip
velocity, from a random orientation, redrawn with each eddy so the particle
tumbles. k runs log-linearly from the 'min' end member at zeta = 0 through
Bagheri's orientation AVERAGE at zeta = 0.75 (the median of zeta over random
orientations) to the 'max' end member at zeta = 1, so the typical tumbling
particle carries the averaged drag the cascade uses. (A plain linear blend of the
end members gave bundles about twice the averaged k_N and left them hovering.)

WALLS. A particle crossing a wall is put back on it with its normal velocity
reversed and scaled by e_n and its tangential velocity by e_t; both DECLARED
(no restitution data for GFRP bundles on steel were found), swept.

Particle-particle effects are not modelled; the loading limit of K3 covers them.
"""
import math

import numpy as np

import _classifier_model as cm

SIN30, COS30 = 0.5, math.sqrt(3) / 2


class Channel:
    def __init__(self, n_stages, width, u_mean, r_rec=0.3, f_rec=0.3):
        self.n, self.b, self.U = n_stages, width, u_mean
        self.h = 2 * width                         # rise per segment, 120 deg, edges in line
        self.L = self.h / COS30                    # segment length along its axis
        side = np.array([1 if k % 2 == 0 else -1 for k in range(n_stages)], float)
        self.t = np.stack([side * SIN30, np.full(n_stages, COS30)], axis=1)   # unit axis
        self.nrm = np.stack([self.t[:, 1], -self.t[:, 0]], axis=1)          # right-hand normal
        start = np.zeros((n_stages, 2))
        for k in range(1, n_stages):
            start[k] = start[k - 1] + self.L * self.t[k - 1]
        self.p0 = start
        # inner wall of the bend INTO segment k: the side the flow turns toward
        turn = np.zeros(n_stages)
        turn[1:] = np.sign(self.t[:-1, 0] * self.t[1:, 1] - self.t[:-1, 1] * self.t[1:, 0])
        self.inner = -turn          # +1: recirculation on the +q (right) wall, -1 left, 0 none
        self.r_rec, self.f_rec = r_rec, f_rec
        self.u_jet = (1 + r_rec * f_rec) / (1 - r_rec) if r_rec > 0 else 1.0

    def local(self, k, xz):
        d = xz - self.p0[k]
        return np.einsum("ij,ij->i", d, self.t[k]), np.einsum("ij,ij->i", d, self.nrm[k])

    def gas(self, k, s, q):
        """Mean gas velocity (global) at local (s, q) of segment k."""
        # The band occupies the lower half of a segment, behind the edge; there the
        # jet carries the volume flow past it. Elsewhere the flow is plug at U.
        lower = (self.inner[k] != 0) & (s < 0.5 * self.L)
        in_band = lower & (self.inner[k] * q > self.b / 2 - self.r_rec * self.b)
        speed = np.where(lower, self.U * self.u_jet, self.U)
        # turbulent wall profile, 1/7 power across the slot (mean 7/8 of the peak),
        # so a particle lying on a wall sits in slow air and slides to the edge
        eta = np.clip(1 - np.abs(2 * q / self.b), 0, 1)
        speed = speed * (8 / 7) * eta ** (1 / 7)
        speed = np.where(in_band, -self.f_rec * self.U, speed)
        return speed[:, None] * self.t[k]


def sigma_u(u_mean, width, depth):
    """Laufer's mid-radius 1.3 u_tau with Blasius at the hydraulic diameter."""
    dh = 2 * width * depth / (width + depth)
    re = u_mean * dh * cm.RHO_AIR / cm.MU_AIR
    f = 0.316 * re ** -0.25
    return 1.3 * u_mean * math.sqrt(f / 8)


def simulate(ch, d_eq, rho_p, ks_rng, kn_rng, feed_stage, depth, rng, e_n=0.5, e_t=0.8,
             ell_frac=0.2, turbulence=True, turb_scale=1.0, dt=1e-3, t_max=10.0):
    """Return +1 (light), -1 (heavy) or 0 (still inside at t_max) per particle.
    ks_rng, kn_rng: (min, avg, max) per particle, shape (n, 3)."""
    npart = len(d_eq)
    k = np.full(npart, int(math.floor(feed_stage)))
    frac = feed_stage - math.floor(feed_stage)
    xz = ch.p0[k] + (frac * ch.L) * ch.t[k]
    v = np.zeros((npart, 2))
    fate = np.zeros(npart, int)
    su = turb_scale * sigma_u(ch.U, ch.b, depth) if turbulence else 0.0
    t_eddy = (ell_frac * ch.b / su) if su > 0 else np.inf
    u_fl = rng.normal(0, su, (npart, 2)) if su > 0 else np.zeros((npart, 2))
    zeta = 1 - rng.uniform(-1, 1, npart) ** 2
    clock = rng.uniform(0, t_eddy, npart) if np.isfinite(t_eddy) else np.full(npart, np.inf)
    g_eff = np.zeros((npart, 2))
    g_eff[:, 1] = -cm.G * (1 - cm.RHO_AIR / rho_p)
    live = np.ones(npart, bool)
    t = 0.0
    while live.any() and t < t_max:
        i = np.flatnonzero(live)
        s, q = ch.local(k[i], xz[i])
        ug = ch.gas(k[i], s, q) + u_fl[i]
        slip = ug - v[i]
        mag = np.maximum(np.linalg.norm(slip, axis=1), 1e-9)
        ks = orient_blend(ks_rng[i], zeta[i])
        kn = orient_blend(kn_rng[i], zeta[i])
        re = cm.RHO_AIR * mag * d_eq[i] / cm.MU_AIR
        cd = cm.drag_coefficient(re, ks, kn)
        tau = 4 * rho_p[i] * d_eq[i] / (3 * cm.RHO_AIR * cd * mag)
        a = dt / tau
        v[i] = (v[i] + dt * g_eff[i] + a[:, None] * ug) / (1 + a)[:, None]   # implicit in drag
        xz[i] = xz[i] + dt * v[i]
        # segment changes
        s, q = ch.local(k[i], xz[i])
        up, down = s > ch.L, s < 0
        top, bot = up & (k[i] == ch.n - 1), down & (k[i] == 0)
        fate[i[top]], fate[i[bot]] = 1, -1
        live[i[top | bot]] = False
        k[i[up & ~top]] += 1
        k[i[down & ~bot]] -= 1
        j = i[live[i]]
        s, q = ch.local(k[j], xz[j])
        hit = np.abs(q) > ch.b / 2
        if hit.any():
            jj = j[hit]
            sign = np.sign(q[hit])
            nrm = ch.nrm[k[jj]]
            xz[jj] -= ((np.abs(q[hit]) - ch.b / 2) * sign)[:, None] * nrm
            vn = np.einsum("ij,ij->i", v[jj], nrm)
            vt = v[jj] - vn[:, None] * nrm
            vn_out = np.where(vn * sign > 0, -e_n * vn, vn)
            v[jj] = e_t * vt + vn_out[:, None] * nrm
        clock[i] -= dt
        renew = i[clock[i] <= 0]
        if len(renew):
            u_fl[renew] = rng.normal(0, su, (len(renew), 2))
            zeta[renew] = 1 - rng.uniform(-1, 1, len(renew)) ** 2
            clock[renew] = t_eddy
        t += dt
    return fate


def sphere_for_velocity(w, rho_p):
    """Diameter of a sphere of density rho_p that settles at w (bisection)."""
    lo, hi = np.full(np.shape(w), -7.0), np.full(np.shape(w), -1.0)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        d = 10 ** mid
        wm = cm.settling_velocity(d, d, d, math.pi / 6 * d ** 3, rho_p)
        lo, hi = np.where(wm < w, mid, lo), np.where(wm < w, hi, mid)
    return 10 ** (0.5 * (lo + hi))


ZETA_MEDIAN = 0.75


def orient_blend(k3, zeta):
    """log k from k_min (zeta 0) through k_avg (zeta 0.75) to k_max (zeta 1)."""
    lk = np.log(k3)
    lo = lk[:, 0] + (lk[:, 1] - lk[:, 0]) * zeta / ZETA_MEDIAN
    hi = lk[:, 1] + (lk[:, 2] - lk[:, 1]) * (zeta - ZETA_MEDIAN) / (1 - ZETA_MEDIAN)
    return np.exp(np.where(zeta < ZETA_MEDIAN, lo, hi))


def drag_ranges(L, I, S, d_eq, rho_p):
    """(min, avg, max) of k_S and of k_N per particle, for the tumbling blend."""
    L, I, S = cm.form_dimensions(L, I, S)
    FS, FN = cm.shape_factors(L, I, S, d_eq)
    ratio = np.asarray(rho_p, float) / cm.RHO_AIR
    ks = np.stack([cm.k_stokes(FS, m) for m in ("min", "avg", "max")], axis=1)
    kn = np.stack([cm.k_newton(FN, ratio, m) for m in ("min", "avg", "max")], axis=1)
    ks = np.sort(ks, axis=1)
    kn = np.column_stack([np.minimum(kn[:, 0], kn[:, 1]), kn[:, 1], np.maximum(kn[:, 2], kn[:, 1])])
    return ks, kn
