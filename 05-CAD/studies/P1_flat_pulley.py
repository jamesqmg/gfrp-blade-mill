"""P1: flat belt driver pulley, arms under belt torque and rim under spin, quadratic tets.

WHY. flat-pulleys.md sized the 224 mm line shaft pulley's four elliptical arms
as Khurmi's cantilevers (Art. 19.5, 2 (ii)), and they are the tightest number
in that file: b1 12.68 mm required, 13 mm selected, 1.08x in section modulus.
Khurmi assumes only HALF the arms carry the torque at any time. This study
measures how the arms actually share it, and checks the rim's hoop stress
under spin against the thin-ring relation sigma = rho v^2.

TWO LOAD CASES, bore held (the pulley is keyed to the line shaft, which is not
meshed: only parts we design are meshed):
  LC1  spin alone at the line shaft's 1,760 rev/min. HAND: sigma = rho v^2 at
       the rim's mean radius, the free thin ring. Between arms the rim also
       bends, so the FE hoop stress straddles that figure rather than equalling it.
  LC2  spin plus the belt, times Khurmi's 1.75 dynamic factor, the factor his
       arm moment carries. The belt wraps the driver 186 degrees; along the
       wrap the tension rises from T2 to T1 as exp(mu' theta) (the capstan
       relation, mu' = ln(T1/T2) / wrap), and the rim face takes a radial
       pressure T / (R b) and a tangential friction traction (dT/dtheta) / (R b).
       Integrated, that load is (T1 - T2) R of torque, printed as a check.
       HAND: Khurmi's arm, M / Z with Z = pi b1 a1^2 / 32 at the hub (Ex. 19.1:
       the major axis lies in the plane of bending). flat-pulleys.md had squared
       the minor axis; this study found it (DECISIONS 2026-09-26).
       The FE figure is the along-arm stress at a section 6 mm out from the
       hub, clear of the sharp arm-hub corner the CAD carries.

MATERIAL. Grey cast iron, rho 7,200 kg/m3. The loads are forces and body
forces on one material, so the STRESSES do not depend on E; 100 GPa is used
for the displacements only. The allowable is flat-pulleys.md's 15 MPa.

Run:  .venv/bin/python 05-CAD/studies/P1_flat_pulley.py
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import mesh_step, save_field, save_summary  # noqa: E402
from _spec import EXPORTS, spec  # noqa: E402

E, NU, RHO = 100_000.0, 0.26, 7.2e-6           # N/mm2, -, kg/mm3, grey cast iron
SIGMA_ALLOW = 15.0                             # flat-pulleys.md, arm, cast iron
FB = "drives.flat_belt."
D = spec(FB + "driver_pulley_mm")
R = D / 2
B = spec(FB + "pulley_face_width_mm")
T_RIM = spec(FB + "driver_rim_thickness_mm")
A1, B1 = spec(FB + "driver_arm_major_axis_mm"), spec(FB + "driver_arm_minor_axis_mm")
N_ARM = spec(FB + "driver_arms")
HUB_R = spec(FB + "driver_hub_od_mm") / 2
T1, T2 = spec(FB + "tension_tight_N"), spec(FB + "tension_slack_N")
WRAP = math.radians(360 - spec(FB + "wrap_small_pulley_deg"))   # the driver is the large pulley
BORE_R = spec("lineshaft.diameter_mm") / 2
OMEGA = 2 * math.pi * spec(FB + "input_rpm") / 60
DYN = 1.75                                     # Khurmi, the exercise after Art. 19.5
MU_P = math.log(T1 / T2) / WRAP
MESHES = (6.0, 4.5)
MAX_TETS = 60_000


R_SEC = HUB_R + 6.0          # arm section for the comparison, clear of the sharp arm-hub corner


def run(char_len):
    """One mesh, one stiffness matrix, three load cases: spin, belt, both."""
    from scipy.sparse.linalg import LinearOperator, cg
    from skfem import (Basis, ElementTetP2, ElementVector, FacetBasis, LinearForm, MeshTet, asm,
                       condense)
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    pts, tets = mesh_step(EXPORTS / "flat_pulley_driver.step", char_len)
    if len(tets) > MAX_TETS:
        raise SystemExit(f"  {char_len} mm gives {len(tets):,} tets, over the {MAX_TETS:,} cap")
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    e = ElementVector(ElementTetP2())
    basis = Basis(m, e)
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)

    @LinearForm
    def centrifugal(v, w):
        return RHO * OMEGA ** 2 / 1000 * (w.x[0] * v[0] + w.x[1] * v[1])

    # the belt acts on the rim's OUTER face only. Without boundaries_only the
    # selection also took INTERIOR facets whose midpoints sit near the surface,
    # and applied about twice the torque, more on the finer mesh
    th0 = math.pi - WRAP / 2                     # wrap centred on theta = 180 deg, fan along +x
    rim = m.facets_satisfying(lambda x: (np.hypot(x[0], x[1]) > R - 1.0) & (x[2] > 0.5) & (x[2] < B - 0.5),
                              boundaries_only=True)
    fb = FacetBasis(m, e, facets=rim)

    @LinearForm
    def belt(v, w):
        th = np.mod(np.arctan2(w.x[1], w.x[0]), 2 * math.pi)
        inside = (th >= th0) & (th <= th0 + WRAP)
        Tq = np.where(inside, T2 * np.exp(MU_P * np.clip(th - th0, 0, WRAP)), 0.0)
        p = DYN * Tq / (R * B)                       # radial pressure, inward
        q = DYN * MU_P * Tq / (R * B)                # friction, dT/dtheta per unit area, +theta
        er = (np.cos(th), np.sin(th))
        et = (-np.sin(th), np.cos(th))
        return sum((-p * er[i] + q * et[i]) * v[i] for i in range(2))

    f_spin, f_belt = asm(centrifugal, basis), asm(belt, fb)
    x, y, _ = basis.doflocs
    comp = np.arange(basis.N) % 3
    torque = float(np.sum(f_belt[comp == 1] * x[comp == 1]) - np.sum(f_belt[comp == 0] * y[comp == 0]))
    fixed = basis.get_dofs(lambda x: np.hypot(x[0], x[1]) < BORE_R + 0.6).all()

    cent = pts[tets].mean(axis=1)
    r_e = np.hypot(cent[:, 0], cent[:, 1])
    th_e = np.arctan2(cent[:, 1], cent[:, 0])
    rim_band = np.abs(r_e - (R - T_RIM / 2)) < T_RIM / 2
    # mid-span of the rim between arms (arms at 0, 90, 180, 270 deg)
    mid = rim_band & (np.abs(np.mod(np.degrees(th_e), 90) - 45) < 4)
    sec = np.abs(r_e - R_SEC) < 1.5
    arm_id = np.round(np.mod(th_e, 2 * math.pi) / (2 * math.pi / N_ARM)).astype(int) % N_ARM
    out = {"tets": len(tets), "torque": torque}
    for case, f in (("spin", f_spin), ("belt", f_belt), ("both", f_spin + f_belt)):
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
        s_rr = S[:, 0, 0] * c ** 2 + 2 * S[:, 0, 1] * s_ * c + S[:, 1, 1] * s_ ** 2   # along the arm
        per_arm = [float(np.abs(s_rr[sec & (arm_id == k)]).max()) for k in range(N_ARM)]
        # the arm's BENDING MOMENT across the section, from the stress resultant:
        # M = int sigma_rr * t dA, t the in-plane offset from the arm's axis,
        # summed as sigma_rr t V / (band width). A resultant converges far faster
        # than a fibre stress read off element averages in a thin band.
        vols = np.abs(np.einsum("ij,ij->i", np.cross(pts[tets[:, 1]] - pts[tets[:, 0]],
                                                     pts[tets[:, 2]] - pts[tets[:, 0]]),
                                pts[tets[:, 3]] - pts[tets[:, 0]])) / 6
        arm_th = arm_id * 2 * math.pi / N_ARM
        t_off = r_e * np.sin(th_e - arm_th)
        m_arm = [float(abs(np.sum((s_rr * t_off * vols)[sec & (arm_id == k)]) / 3.0)) for k in range(N_ARM)]
        s1 = np.linalg.eigvalsh(Sq)[..., -1].max(axis=1)
        tr = np.trace(S, axis1=1, axis2=2) / 3
        dev = S - tr[:, None, None] * np.eye(3)
        out[case] = {"hoop_mean": float(hoop[rim_band].mean()), "hoop_mid": float(hoop[mid].mean()),
                     "arm_sec": max(per_arm), "per_arm": per_arm, "m_arm": m_arm, "peak_s1": float(s1.max()),
                     "field": (pts, tets, np.sqrt(1.5 * np.einsum("nij,nij->n", dev, dev)))}
        del A, b, Sq, sig
    return out


v_rim = OMEGA * (R - T_RIM / 2) / 1000
rho_v2 = RHO * 1e9 * v_rim ** 2 / 1e6                   # kg/m3 x (m/s)^2 -> Pa -> MPa
T_net = (T1 - T2) * R                                   # N.mm
M_arm = DYN * 2 * T_net / (R * N_ARM) * R               # Khurmi: W_T = 2T/(R n), at arm length R
Z_arm = math.pi * B1 * A1 ** 2 / 32                  # Khurmi Ex. 19.1, major axis in the plane of bending
S_KH = M_arm / Z_arm

bar = "=" * 78
print(bar)
print("  P1.  FLAT BELT DRIVER PULLEY, ARMS UNDER BELT TORQUE, RIM UNDER SPIN")
print(bar)
print(f"  {D:.0f} mm, face {B:.0f}, rim {T_RIM:.0f} mm, {N_ARM} elliptical arms {A1:.0f} x {B1:.0f}, "
      f"hub OD {2 * HUB_R:.0f}, bore {2 * BORE_R:.0f}; cast iron")
print(f"  {spec(FB + 'input_rpm'):.0f} rev/min, T1 {T1} N, T2 {T2} N over a {math.degrees(WRAP):.0f} deg wrap, "
      f"mu' = {MU_P:.3f}")
print(f"  HAND LC1  rho v^2 = 7200 x {v_rim:.2f}^2 = {rho_v2:.2f} MPa at the rim's mean radius")
print(f"  HAND LC2  Khurmi, half the arms: M = {DYN} x 2 T / (R n) x R = {M_arm / 1000:.2f} N.m, "
      f"Z = pi b1 a1^2/32 = {Z_arm:.1f} mm3, sigma = {S_KH:.2f} MPa")
print()
print(f"  {'mesh':>6}{'tets':>8}{'torque N.m':>12}{'spin: rim hoop mean / mid-span':>32}"
      f"{'belt: arm section':>19}{'both: arm section':>19}")
res = []
for h in MESHES:
    r_ = run(h)
    res.append(r_)
    print(f"  {h:>6.1f}{r_['tets']:>8,}{r_['torque'] / 1000:>12.2f}{r_['spin']['hoop_mean']:>16.2f}"
          f"{r_['spin']['hoop_mid']:>16.2f}{r_['belt']['arm_sec']:>19.2f}{r_['both']['arm_sec']:>19.2f}")
fine, coarse = res[-1], res[0]
spin, belt, both = fine["spin"], fine["belt"], fine["both"]
arm_change = abs(max(belt["m_arm"]) - max(coarse["belt"]["m_arm"])) / max(coarse["belt"]["m_arm"])
M_KH_SEC = M_arm * (R - R_SEC) / R          # Khurmi's cantilever, same load, at the FE section
hoop_change = abs(spin["hoop_mean"] - coarse["spin"]["hoop_mean"]) / coarse["spin"]["hoop_mean"]
print()
print(f"  spin  rim hoop mean {spin['hoop_mean']:.2f} MPa against rho v^2 {rho_v2:.2f} "
      f"({spin['hoop_mean'] / rho_v2:.2f}x); mid-span between arms {spin['hoop_mid']:.2f}")
print(f"  belt  arm at r {R_SEC:.0f} mm, along-arm stress {belt['arm_sec']:.2f} MPa against Khurmi {S_KH:.2f} "
      f"({belt['arm_sec'] / S_KH:.2f}x); per arm {', '.join(f'{a:.2f}' for a in belt['per_arm'])}")
print(f"  belt  arm moment at r {R_SEC:.0f} mm, worst arm {max(belt['m_arm']) / 1000:.2f} N.m against Khurmi's "
      f"{M_KH_SEC / 1000:.2f} there ({max(belt['m_arm']) / M_KH_SEC:.2f}x); per arm "
      f"{', '.join(f'{a / 1000:.2f}' for a in belt['m_arm'])} N.m, {arm_change * 100:.1f} percent between meshes")
print(f"  both  arm section {both['arm_sec']:.2f} MPa; element peak anywhere {both['peak_s1']:.1f} MPa, "
      f"at the sharp arm-hub corner, which has no finite peak (the casting has a fillet the CAD does not)")
print(f"  applied torque {fine['torque'] / 1000:.2f} N.m against {DYN} (T1 - T2) R = {DYN * T_net / 1000:.2f}")
save_field("P1_flat_pulley", *both["field"], f"P1 flat driver pulley, spin plus belt x {DYN}, {MESHES[-1]} mm mesh")
save_summary("P1_flat_pulley", rho_v2_MPa=rho_v2, rim_hoop_mean_MPa=spin["hoop_mean"],
             rim_hoop_midspan_MPa=spin["hoop_mid"], hoop_over_rho_v2=spin["hoop_mean"] / rho_v2,
             khurmi_arm_MPa=S_KH, fe_arm_belt_MPa=belt["arm_sec"], fe_over_khurmi=belt["arm_sec"] / S_KH,
             fe_arm_both_MPa=both["arm_sec"], arm_section_r_mm=R_SEC, arm_mesh_change=arm_change,
             hoop_mesh_change=hoop_change, tets=fine["tets"], torque_Nm=fine["torque"] / 1000,
             allowable_MPa=SIGMA_ALLOW, fe_arm_moment_Nm=max(belt["m_arm"]) / 1000,
             khurmi_moment_at_section_Nm=M_KH_SEC / 1000, moment_over_khurmi=max(belt["m_arm"]) / M_KH_SEC, fos_arm=SIGMA_ALLOW / both["arm_sec"])
checks = [("applied belt torque within 2 percent of 1.75 (T1 - T2) R",
           abs(fine["torque"] / (DYN * T_net) - 1) < 0.02),
          ("rim hoop and arm moment converged under 5 percent", arm_change < 0.05 and hoop_change < 0.05),
          ("rim mean hoop within 15 percent of rho v^2", abs(spin["hoop_mean"] / rho_v2 - 1) < 0.15),
          ("belt arm moment at or below Khurmi's half-the-arms figure", max(belt["m_arm"]) <= M_KH_SEC * 1.02),
          (f"arm section, spin plus belt, below the {SIGMA_ALLOW:.0f} MPa allowable", both["arm_sec"] < SIGMA_ALLOW)]
for name, ok in checks:
    print(f"    {'PASS' if ok else 'CHECK'}  {name}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
