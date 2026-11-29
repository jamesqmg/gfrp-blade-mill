"""D2: the driver sheave as the centrifugal clutch's drum, quadratic tets.

WHY. clutch.md puts the clutch INSIDE the driver V-belt sheave: the shoes bear on
a 100 mm radius bore, leaving 14 mm of rim to the groove roots at 114 mm, and it
publishes that 14 mm to pulleys.md as a constraint rather than checking it. No
file has asked what the shoes do to that rim. This study does.

WHAT. driver_sheave.step, cast iron, held at its 38 mm bore (keyed to the motor
shaft, not meshed). Three load cases on one stiffness matrix:
  LC1  spin at the motor's 1,760 rev/min.
  LC2  the four shoes at full speed: each presses the 100 mm bore outward at the
       contact pressure clutch.md closes on, p = 0.100 N/mm2, over its 60 degree
       arc and its 36.4 mm width, and drags it round with the friction traction
       f p, f = 0.4. Integrated, that friction is the design torque, 61.05 N.m,
       printed as a check.
  LC3  both.

HAND.
  Spin: the free thin ring, sigma = rho v^2 at the drum rim's mean radius.
  Shoes: a closed ring with n equal radial loads W = p A (Timoshenko, Strength
  of Materials Part I, ring with equally spaced radial loads; NOT a course
  source, declared): at a load point, with alpha = pi / n,
      N = W / (2 tan alpha),  M = (W R / 2)(1/alpha - 1/tan alpha)
  sigma = N / (b t) + 6 M / (b t^2). Point loads on a free ring: an UPPER bound,
  since the real shoe load is spread over 60 degrees and the web stiffens the rim.
The FE hoop stress is read in the drum rim, r 100 to 114 mm, at the shoe centres.

MATERIAL. Grey cast iron, rho 7,200 kg/m3, E 100 GPa, nu 0.26, as P1.

Run:  .venv/bin/python 05-CAD/studies/D2_clutch_drum.py
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import mesh_step, save_field, save_summary  # noqa: E402
from _spec import EXPORTS, spec  # noqa: E402

E, NU, RHO = 100_000.0, 0.26, 7.2e-6
SIGMA_ALLOW = 15.0                                    # cast iron, as P1 and pulleys
N_SHOE = int(spec("clutch.shoe_count"))
R_DRUM = spec("clutch.drum_inside_radius_mm")         # 100
P_SHOE = spec("clutch.contact_pressure_N_per_mm2")    # 0.100
F_FR = spec("clutch.friction_coefficient")            # 0.4
B_SHOE = spec("clutch.shoe_width_mm")                 # 36.4
ARC = math.radians(spec("clutch.shoe_angle_deg"))     # 60 deg
T_DESIGN = spec("clutch.design_torque_Nm")            # 61.05
R_ROOT = 114.0                                        # clutch.md: groove roots of the 250 mm sheave
OMEGA = 2 * math.pi * spec("power.motor.speed_rpm") / 60
BORE_R = 19.0                                         # driver_sheave.step, 38 mm bore
MESHES = (6.5, 5.5)
MAX_TETS = 70_000

T_RIM = R_ROOT - R_DRUM
R_M = (R_ROOT + R_DRUM) / 2
A_SHOE = R_DRUM * ARC * B_SHOE
W = P_SHOE * A_SHOE
v_rim = OMEGA * R_M / 1000
RHO_V2 = RHO * 1e9 * v_rim ** 2 / 1e6


def run(char_len):
    from scipy.sparse.linalg import LinearOperator, cg
    from skfem import Basis, ElementTetP2, ElementVector, FacetBasis, LinearForm, MeshTet, asm, condense
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    pts, tets = mesh_step(EXPORTS / "driver_sheave.step", char_len)
    if len(tets) > MAX_TETS:
        raise SystemExit(f"  {char_len} mm gives {len(tets):,} tets, over the {MAX_TETS:,} cap")
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    e = ElementVector(ElementTetP2())
    basis = Basis(m, e)
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)

    # the drum bore's axial extent, from the mesh itself
    rr = np.hypot(pts[:, 0], pts[:, 1])
    zb = pts[np.abs(rr - R_DRUM) < 0.3, 2]
    z0, z1 = float(zb.min()), float(zb.max())
    zc = (z0 + z1) / 2

    @LinearForm
    def centrifugal(v, w):
        return RHO * OMEGA ** 2 / 1000 * (w.x[0] * v[0] + w.x[1] * v[1])

    bore = m.facets_satisfying(lambda x: (np.abs(np.hypot(x[0], x[1]) - R_DRUM) < 0.5)
                               & (np.abs(x[2] - zc) < B_SHOE / 2), boundaries_only=True)
    fb = FacetBasis(m, e, facets=bore)
    centres = np.arange(N_SHOE) * 2 * math.pi / N_SHOE

    @LinearForm
    def shoes(v, w):
        th = np.arctan2(w.x[1], w.x[0])
        on = np.zeros_like(th, dtype=bool)
        for c in centres:
            on |= np.abs(np.angle(np.exp(1j * (th - c)))) <= ARC / 2
        p = np.where(on, P_SHOE, 0.0)
        er = (np.cos(th), np.sin(th))
        et = (-np.sin(th), np.cos(th))
        return sum((p * er[i] + F_FR * p * et[i]) * v[i] for i in range(2))

    f_spin, f_shoe = asm(centrifugal, basis), asm(shoes, fb)
    x, y, _ = basis.doflocs
    comp = np.arange(basis.N) % 3
    torque = float(np.sum(f_shoe[comp == 1] * x[comp == 1]) - np.sum(f_shoe[comp == 0] * y[comp == 0]))
    fixed = basis.get_dofs(lambda x: np.hypot(x[0], x[1]) < BORE_R + 0.6).all()

    cent = pts[tets].mean(axis=1)
    r_e = np.hypot(cent[:, 0], cent[:, 1])
    th_e = np.arctan2(cent[:, 1], cent[:, 0])
    rim = (r_e > R_DRUM) & (r_e < R_ROOT) & (cent[:, 2] > z0) & (cent[:, 2] < z1)
    at_shoe = rim & (np.abs(np.mod(np.degrees(th_e) + 45, 90) - 45) < 5)
    between = rim & (np.abs(np.mod(np.degrees(th_e), 90) - 45) < 5)
    out = {"tets": len(tets), "torque": torque, "z": (z0, z1)}
    for case, f in (("spin", f_spin), ("shoes", f_shoe), ("both", f_spin + f_shoe)):
        A, b, _, free = condense(K, f, D=fixed)
        dinv = 1.0 / A.diagonal()
        uf, info = cg(A, b, M=LinearOperator(A.shape, matvec=lambda r_: dinv * r_), rtol=1e-9, maxiter=20_000)
        if info != 0:
            raise RuntimeError(f"CG did not converge on {case} (info {info})")
        u = np.zeros(basis.N)
        u[free] = uf
        sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
        Sq = np.stack([np.stack([np.asarray(sig[i][j]) for j in range(3)], -1) for i in range(3)], -2)
        S = Sq.mean(axis=1)
        c, s_ = np.cos(th_e), np.sin(th_e)
        hoop = S[:, 0, 0] * s_ ** 2 - 2 * S[:, 0, 1] * s_ * c + S[:, 1, 1] * c ** 2
        tr = np.trace(S, axis1=1, axis2=2) / 3
        dev = S - tr[:, None, None] * np.eye(3)
        vm = np.sqrt(1.5 * np.einsum("nij,nij->n", dev, dev))
        out[case] = {"hoop_mean": float(hoop[rim].mean()), "hoop_shoe": float(np.abs(hoop[at_shoe]).max()),
                     "hoop_between": float(np.abs(hoop[between]).max()), "vm_rim": float(vm[rim].max()),
                     "vm_peak": float(vm.max()), "field": (pts, tets, vm)}
        del A, b, Sq, sig
    return out


alpha = math.pi / N_SHOE
N_ring = W / (2 * math.tan(alpha))
M_ring = W * R_M / 2 * (1 / alpha - 1 / math.tan(alpha))
B_RING = 63.0                                        # the drum face, clutch.md: the 63 mm sheave
S_RING = N_ring / (B_RING * T_RIM) + 6 * M_ring / (B_RING * T_RIM ** 2)

bar = "=" * 78
print(bar)
print("  D2.  DRIVER SHEAVE AS THE CLUTCH DRUM, SPIN AND FOUR SHOES   quadratic tets")
print(bar)
print(f"  drum bore r {R_DRUM:.0f} mm, groove roots r {R_ROOT:.0f}: rim {T_RIM:.0f} mm; {N_SHOE} shoes, "
      f"{math.degrees(ARC):.0f} deg x {B_SHOE} mm, p {P_SHOE} N/mm2, f {F_FR}; {spec('power.motor.speed_rpm'):.0f} rev/min")
print(f"  HAND  spin: rho v^2 = 7200 x {v_rim:.2f}^2 = {RHO_V2:.2f} MPa at r {R_M:.0f} mm")
print(f"        shoes: W = p A = {P_SHOE} x {A_SHOE:,.0f} = {W:.1f} N; ring with {N_SHOE} radial loads, "
      f"N = {N_ring:.1f} N, M = {M_ring:,.0f} N.mm, sigma = {S_RING:.2f} MPa (point-load upper bound)")
print(f"        torque: n f p A R = {N_SHOE * F_FR * W * R_DRUM / 1000:.2f} N.m against the design {T_DESIGN}")
print()
res = []
for h in MESHES:
    r_ = run(h)
    res.append(r_)
    print(f"  mesh {h:.1f} mm {r_['tets']:>7,} tets  torque {r_['torque'] / 1000:.2f} N.m  spin hoop mean "
          f"{r_['spin']['hoop_mean']:.2f}  shoes hoop at shoe {r_['shoes']['hoop_shoe']:.2f}  both rim vM "
          f"{r_['both']['vm_rim']:.2f} MPa")
coarse, fine = res
spin, sh, both = fine["spin"], fine["shoes"], fine["both"]
ch = abs(sh["hoop_shoe"] - coarse["shoes"]["hoop_shoe"]) / coarse["shoes"]["hoop_shoe"]
ch_spin = abs(spin["hoop_mean"] - coarse["spin"]["hoop_mean"]) / coarse["spin"]["hoop_mean"]
print()
print(f"  spin   rim hoop mean {spin['hoop_mean']:.2f} MPa against rho v^2 {RHO_V2:.2f} ({spin['hoop_mean'] / RHO_V2:.2f}x)")
print(f"  shoes  rim hoop at a shoe {sh['hoop_shoe']:.2f} MPa against the free-ring bound {S_RING:.2f} "
      f"({sh['hoop_shoe'] / S_RING:.2f}x); between shoes {sh['hoop_between']:.2f}")
print(f"  both   rim von Mises {both['vm_rim']:.2f} MPa, {SIGMA_ALLOW / both['vm_rim']:.1f}x under {SIGMA_ALLOW:.0f} MPa; "
      f"element peak anywhere {both['vm_peak']:.2f}")
print(f"  applied torque {fine['torque'] / 1000:.2f} N.m against {T_DESIGN}")
save_field("D2_clutch_drum", *both["field"], f"D2 driver sheave as clutch drum, spin plus shoes, {MESHES[-1]} mm mesh")
save_summary("D2_clutch_drum", rho_v2_MPa=RHO_V2, fe_spin_hoop_MPa=spin["hoop_mean"], spin_ratio=spin["hoop_mean"] / RHO_V2,
             ring_bound_MPa=S_RING, fe_shoe_hoop_MPa=sh["hoop_shoe"], shoe_ratio=sh["hoop_shoe"] / S_RING,
             fe_between_MPa=sh["hoop_between"], fe_rim_vm_MPa=both["vm_rim"], fos_rim=SIGMA_ALLOW / both["vm_rim"],
             torque_Nm=fine["torque"] / 1000, W_N=W, mesh_change=max(ch, ch_spin), tets=fine["tets"])
checks = [("applied friction torque within 3 percent of the design torque", abs(fine["torque"] / 1000 / T_DESIGN - 1) < 0.03),
          ("rim hoop converged under 5 percent", ch < 0.05 and ch_spin < 0.05),
          ("spin hoop within 15 percent of rho v^2", abs(spin["hoop_mean"] / RHO_V2 - 1) < 0.15),
          ("shoe hoop at or under the free-ring point-load bound", sh["hoop_shoe"] <= S_RING * 1.05),
          (f"rim below the {SIGMA_ALLOW:.0f} MPa allowable", both["vm_rim"] < SIGMA_ALLOW)]
for name, ok in checks:
    print(f"    {'ok ' if ok else 'CHECK'}  {name}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
