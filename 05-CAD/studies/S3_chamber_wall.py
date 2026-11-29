"""S3: chamber wall against a released hammer, and what a linear study can say about it.  SPRINT-PLAN C3.

THE PART. chamber.step, machine coordinates, 6 mm shoulder panels tied by two
6 mm end plates, each end plate bolted to two mount brackets by four M12.

THE CONTAINMENT CASE, AS SIMULATION.md DEFINES IT. A hammer that loses its pin
leaves at its CG speed, 67.27 m/s, carrying 823.6 J, and strikes the wall end-on.
The hand model is a SHEAR PLUG the size of the hammer's end, 50 x 6 mm, through
the 6 mm plate: 991.9 J at sigma_u 410 N/mm2, 1.20x.

WHAT THIS STUDY IS, AND IS NOT. SIMULATION.md fixes the scope at static linear
studies and forbids adding a transient one. A linear study cannot follow a plate
through plasticity to perforation, so it cannot replace the plug energy. What it
CAN answer is the question the 1.20x hides: how much of the 823.6 J could the
wall absorb ELASTICALLY, before it yields at all? It loads the hammer's 50 x 6 mm
end footprint radially outward on the inner face of a shoulder panel, holds the
chamber at its sixteen bolt holes, finds the load at first yield by linearity,
and reports the elastic strain energy stored at that load, 1/2 P delta.

If that energy is a small fraction of 823.6 J, containment is decided entirely
in the plastic range, the linear study cannot improve on the plug model, and the
1.20x stands as the verdict and must be treated as the thin margin it is.

THE STRIKE POINT. 45 degrees up the +X shoulder, mid width: the shoulder panels
are the only wall a hammer can reach (below the horizontal is the screen, the
crown is the open throat), and mid width and mid panel is furthest from the end
plates that stiffen it, which is the least elastic energy per unit of stress.

MATERIAL. Mild steel plate, sigma_y 250 MPa, E 200 GPa, nu 0.3.

Run:  .venv/bin/python 05-CAD/studies/S3_chamber_wall.py
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import save_field, save_summary, mesh_step                                        # noqa: E402
from _spec import EXPORTS, spec                                   # noqa: E402

E, NU, SIGMA_Y = 200_000.0, 0.3, 250.0
CL = spec("frame.rotor_centreline_height_mm")
R_IN = spec("rotor.diameter_mm") / 2 + spec("chamber.tip_clearance_mm")
T_WALL = spec("chamber.wall_thickness_mm")
Y_C = spec("rotor_shaft.stations_mm")["rotor_centre"]
W_IN = spec("chamber.internal_width_mm")
HAM_W, HAM_T = spec("rotor.hammer_width_mm"), spec("rotor.hammer_thickness_mm")
KE = 0.5 * spec("rotor.hammer_mass_kg") * (2 * math.pi * spec("rotor.speed_rpm") / 60
                                            * spec("rotor.pivot_cg_radius_mm") / 1000) ** 2
PLUG_J = 991.9
# A released hammer also keeps its SPIN about its own centroid, which the plug
# model in SIMULATION.md ignores. Measured off hammer.step, axis normal to the plate.
from build123d import import_step                                 # noqa: E402
_ham = import_step(str(EXPORTS / "hammer.step"))
I_OWN = _ham.matrix_of_inertia[2][2] * 7.85e-6 / 1e6               # kg.m2
KE_SPIN = 0.5 * I_OWN * (2 * math.pi * spec("rotor.speed_rpm") / 60) ** 2
STRIKE_DEG = 45.0
P_TRIAL = 1000.0
MNT_X = spec("chamber_mount.bracket_x_offset_mm")
GAUGE = spec("chamber_mount.bolt_gauge_x_mm")
BOLT_Z = (992.0, 1042.0)                          # chamber-mounting.md pass 2, printed by chamber_mount.py
BOLT_R = 13.0 / 2
PLATE_Y = ((Y_C - W_IN / 2 - T_WALL, Y_C - W_IN / 2), (Y_C + W_IN / 2, Y_C + W_IN / 2 + T_WALL))

bar = "=" * 78
print(bar)
print("  S3.  CHAMBER WALL, ELASTIC CAPACITY AGAINST A RELEASED HAMMER")
print(bar)
print(f"  released hammer kinetic energy {KE:.1f} J; plug shear capacity {PLUG_J} J, {PLUG_J / KE:.2f}x")
print(f"  plus spin about its own centroid, I = {I_OWN * 1e6:.0f} kg.mm2: {KE_SPIN:.1f} J, "
      f"total {KE + KE_SPIN:.1f} J, {PLUG_J / (KE + KE_SPIN):.2f}x")
print(f"  strike: {HAM_W:.0f} x {HAM_T:.0f} mm footprint on the inner face, {STRIKE_DEG:.0f} deg up the +X shoulder")
print()


def run(char_len):
    from skfem import Basis, ElementTetP2, ElementVector, MeshTet, asm, condense
    from skfem import solve as sk_solve
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    pts, tets = mesh_step(EXPORTS / "chamber.step", char_len)
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    basis = Basis(m, ElementVector(ElementTetP2()))
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)
    x, y, z = basis.doflocs
    comp = np.arange(basis.N) % 3
    r = np.hypot(x, z - CL)
    ang = np.degrees(np.arctan2(z - CL, x))
    half_arc_deg = math.degrees(HAM_W / 2 / R_IN)
    patch = (np.abs(r - R_IN) < 0.3) & (np.abs(ang - STRIKE_DEG) <= half_arc_deg) & (np.abs(y - Y_C) <= HAM_T / 2)
    f = np.zeros(basis.N)
    ux, uz = math.cos(math.radians(STRIKE_DEG)), math.sin(math.radians(STRIKE_DEG))
    for c_, share in ((0, ux), (2, uz)):
        sel = np.where(patch & (comp == c_))[0]
        if sel.size == 0:
            raise RuntimeError("strike patch selected no dofs; refine or widen the patch")
        f[sel] += P_TRIAL * share / sel.size

    in_plate = np.zeros(basis.N, dtype=bool)
    for y0, y1 in PLATE_Y:
        in_plate |= (y >= y0 - 0.1) & (y <= y1 + 0.1)
    near_bolt = np.zeros(basis.N, dtype=bool)
    for sx in (-1, 1):
        for bx in (MNT_X - GAUGE / 2, MNT_X + GAUGE / 2):
            for bz in BOLT_Z:
                near_bolt |= np.hypot(x - sx * bx, z - bz) < BOLT_R + 0.3
    fixed = np.where(in_plate & near_bolt)[0]
    if fixed.size == 0:
        raise RuntimeError("no bolt hole dofs found to restrain")
    u = sk_solve(*condense(K, f, D=fixed))

    sel_x = np.where(patch & (comp == 0))[0]
    sel_z = np.where(patch & (comp == 2))[0]
    delta = float(np.mean(u[sel_x]) * ux + np.mean(u[sel_z]) * uz)       # mm, along the strike
    sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
    tr = (sig[0][0] + sig[1][1] + sig[2][2]) / 3.0
    vm = np.sqrt(sum(1.5 * (sig[i][j] - (tr if i == j else 0.0)) ** 2 for i in range(3) for j in range(3)))
    vm_e = np.asarray(vm.mean(axis=1))
    cent = pts[tets].mean(axis=1)
    c_ang = np.degrees(np.arctan2(cent[:, 2] - CL, cent[:, 0]))
    c_r = np.hypot(cent[:, 0], cent[:, 2] - CL)
    # the patch's own elements carry the St Venant artefact of a load spread over
    # dofs, so first yield is read one plate thickness out from its edge
    arc_from_patch = np.abs(c_ang - STRIKE_DEG) * math.pi / 180 * R_IN - HAM_W / 2
    ring = (c_r > R_IN - 1) & (c_r < R_IN + T_WALL + 1) & (np.abs(cent[:, 1] - Y_C) < W_IN / 2)
    outside = ring & ((arc_from_patch > T_WALL) | (np.abs(cent[:, 1] - Y_C) > HAM_T / 2 + T_WALL))
    sigma_1k = float(vm_e[outside].max())
    return {"elems": len(tets), "fixed": fixed.size, "delta": delta, "sigma": sigma_1k,
            "peak": float(vm_e.max()), "field": (pts, tets, vm_e)}


res = []
MESHES = (10.0, 7.0)
print(f"  {'mesh mm':>8}{'elems':>9}{'delta mm':>10}{'sigma MPa':>11}{'P_y kN':>9}{'U_e J':>9}")
for cl in MESHES:
    r_ = run(cl)
    p_y = P_TRIAL * SIGMA_Y / r_["sigma"]
    d_y = r_["delta"] * p_y / P_TRIAL
    r_["P_y"], r_["U"] = p_y, 0.5 * p_y * d_y / 1000
    res.append(r_)
    print(f"  {cl:>8.1f}{r_['elems']:>9,}{r_['delta']:>10.4f}{r_['sigma']:>11.2f}{p_y / 1000:>9.2f}{r_['U']:>9.3f}")
coarse, fine = res
_p, _t, _vm = fine["field"]
save_field("S3_chamber_wall", _p, _t, _vm * fine["P_y"] / P_TRIAL,
           f"S3 chamber wall at first yield, {fine['P_y'] / 1000:.1f} kN over the hammer footprint")
share = fine["U"] / KE
change = abs(fine["U"] - coarse["U"]) / coarse["U"]
print()
print("  READING THE RESULT")
print("-" * 78)
print(f"  At first yield the wall carries {fine['P_y'] / 1000:.2f} kN over the hammer's footprint and stores")
print(f"  {fine['U']:.3f} J elastically, {share * 100:.2f} percent of the {KE:.1f} J a released hammer brings")
print(f"  ({change * 100:.0f} percent between meshes, and the conclusion does not depend on it).")
print(f"  CONTAINMENT IS DECIDED IN THE PLASTIC RANGE. A linear study cannot improve on the")
print(f"  shear plug model there, so the {PLUG_J / KE:.2f}x plug margin stands as the verdict and is")
print(f"  the thinnest margin in the machine that rests on a hand model alone. Counting the")
print(f"  hammer's spin it is {PLUG_J / (KE + KE_SPIN):.2f}x. DECIDED 2026-09-16 (OPEN-QUESTIONS 72): the 6 mm")
print(f"  wall is kept and this margin is stated as a limitation, with containment argued by")
print(f"  pin retention, inspection interval and keep-out while running (OPEN-QUESTIONS 18).")
checks = [
    ("elastic capacity is a small fraction of the hammer energy, so the plug model governs", share < 0.05),
    ("plug shear capacity exceeds the released hammer energy", PLUG_J > KE),
    ("plug shear capacity exceeds translational plus spin energy", PLUG_J > KE + KE_SPIN),
]
save_summary("S3_chamber_wall", first_yield_kN=fine["P_y"] / 1000, elastic_J=fine["U"], share=share,
             ke_J=KE, ke_spin_J=KE_SPIN, plug_J=PLUG_J, margin=PLUG_J / KE, margin_with_spin=PLUG_J / (KE + KE_SPIN),
             passed=all(ok for _, ok in checks),
             # Both meshes, so a convergence figure reads the record.
             mesh=[{"cl_mm": cl, "elems": r_["elems"], "sigma_MPa": float(r_["sigma"]),
                    "first_yield_kN": float(r_["P_y"]) / 1000, "elastic_J": float(r_["U"])}
                   for cl, r_ in zip(MESHES, res)])
print()
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
