"""K1: rotor shaft keyway stress concentration, torsion and bending, against Shigley.

WHY. The keyway is the only stress raiser on the rotor shaft (there is no
shoulder, params rotor_shaft.rigidity.SHOULDER_FILLET), and shaft_fatigue.py
carries it at Kfb = 1.6 and Kfs = 1.3, Khurmi Ex. 6.14's figures for a keyway
at a pulley. Those are FATIGUE factors lifted from a worked example, not
measured on this keyway. This study measures the THEORETICAL factors on the
keyway as specified, 16 x 10 key, 5 mm deep in the 45 mm shaft.

WHAT. Two parts, each sized to run in well under 1 GB on this 8 GB machine
(R1's 130k quadratic tets ran past 40 minutes, and a study of that size is the
likely cause of the 2026-09-26 freeze):
  (a) TORSION, in 2D. Torsion of a prismatic keyed shaft is exactly the Prandtl
      stress-function problem on its cross-section, -lap(phi) = 2 G theta,
      phi = 0 on the boundary, T = 2 int(phi) dA, tau = |grad phi|. Quadratic
      triangles, graded to 0.02 mm at the keyway floor fillets. The plain
      45 mm circle is solved first as the validation: it must return
      J = pi d^4/32 and Kts = 1.
  (b) BENDING, in 3D. The rotor keyway is closed at both ends, so it is cut by
      an end mill: a 16 mm slot with round ends, 60 mm long, in the middle of a
      180 mm (4d) shaft segment, clamped at one end with pure moment applied as
      linear traction at the other. The peak is at the keyway END, where the
      floor fillet turns round the end wall. Quadratic tets, refined only near
      that end, capped at MAX_TETS, solved by preconditioned conjugate
      gradients rather than a direct factorisation to keep memory down.

THE FILLET. The CAD keyways are square boxes with sharp floor corners, which
have no finite peak stress (G1 met the same problem at the gear root). A cutter
leaves a corner radius; r/d = 0.02 (0.9 mm) is the value Shigley's Table 7-1
assumes, so the study keyway carries it, declared, and part (a) sweeps r/d to
show how much the answer depends on it.

HAND CHECK. Shigley's Mechanical Engineering Design, Table 7-1, first-iteration
estimates for an end-milled keyseat at r/d = 0.02: Kt = 2.14 bending,
Kts = 3.0 torsion. Nominal stresses on the GROSS section, sigma = 32M/(pi d^3),
tau = 16T/(pi d^3), as Shigley defines them. Shigley's proportions are
b/d = 0.25, t/d = 0.125; this key is wider, b/d = 0.356, and shallower,
t/d = 0.111, so agreement is expected to be close, not exact.

Run:  .venv/bin/python 05-CAD/studies/K1_keyway.py
"""
import math
import pathlib
import sys
import tempfile

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import save_field, save_summary  # noqa: E402
from _spec import spec  # noqa: E402

E, NU = 200_000.0, 0.3
D = spec("rotor_shaft.diameter_mm")
R = D / 2
W = spec("keys.section_w_mm")
H = spec("keys.section_t_mm") / 2          # keyway depth in the shaft, t/2 (keys.md)
R_FIL = 0.02 * D                           # Shigley Table 7-1's r/d
KT_SHIG, KTS_SHIG = 2.14, 3.0              # Shigley Table 7-1, end-milled keyseat
MAX_TETS = 60_000
TMP = pathlib.Path(tempfile.gettempdir())


# ---------------------------------------------------------------- (a) torsion
def section_mesh(r_fil, h_fine, keyed=True):
    """Triangle mesh of the shaft cross-section, fine at the keyway floor corners."""
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        if keyed:
            # the section is built and filleted in build123d: gmsh's fillet2D
            # returned without rounding anything, and the first run's peak sat
            # exactly on the sharp corner, climbing with every refinement
            from build123d import Circle, Pos, Rectangle, Unit, export_step, fillet
            sec = Circle(R) - Pos(0, R) * Rectangle(W, 2 * H)
            floor = [v for v in sec.vertices() if abs(v.Y - (R - H)) < 1e-6]
            sec = fillet(floor, radius=r_fil)
            step = TMP / f"K1_section_{r_fil:.3f}.step"
            export_step(sec, str(step), unit=Unit.MM)
            occ.importShapes(str(step))
        else:
            occ.addDisk(0, 0, 0, R, R)
        occ.synchronize()
        gmsh.option.setNumber("Mesh.ElementOrder", 1)
        if keyed:
            f = gmsh.model.mesh.field
            pts = [occ.addPoint(cx, cy, 0) for cx, cy in ((-W / 2, R - H), (W / 2, R - H))]
            occ.synchronize()
            f.add("Distance", 1)
            f.setNumbers(1, "PointsList", pts)
            f.add("Threshold", 2)
            f.setNumber(2, "InField", 1)
            f.setNumber(2, "SizeMin", h_fine)
            f.setNumber(2, "SizeMax", 1.0)
            f.setNumber(2, "DistMin", 2 * r_fil)
            f.setNumber(2, "DistMax", 8.0)
            f.setAsBackgroundMesh(2)
            gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
            gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
        else:
            gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.6)
        gmsh.model.mesh.generate(2)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        P = np.array(xyz).reshape(-1, 3)[:, :2]
        remap = np.zeros(int(tags.max()) + 1, dtype=np.int64)
        remap[tags.astype(np.int64)] = np.arange(len(tags))
        tris = []
        for et, en in zip(*gmsh.model.mesh.getElements(dim=2)[::2]):
            if et == 2:
                tris.append(remap[np.array(en, dtype=np.int64)].reshape(-1, 3))
        return P, np.vstack(tris)
    finally:
        gmsh.finalize()


def prandtl(P, tris):
    """Returns (J_eff mm4 = T/(G theta), tau_max per unit T, where)."""
    from skfem import Basis, ElementTriP2, MeshTri, asm, condense, solve
    from skfem.models.poisson import laplace, unit_load
    from skfem.helpers import grad

    m = MeshTri(P.T.astype(float), tris.T.astype(np.int64))
    # drop nodes gmsh left unused (the helper points of the size field)
    used = np.unique(tris)
    if used.size != P.shape[0]:
        keep = np.zeros(P.shape[0], dtype=np.int64) - 1
        keep[used] = np.arange(used.size)
        m = MeshTri(P[used].T.astype(float), keep[tris].T.astype(np.int64))
    b = Basis(m, ElementTriP2())
    A = asm(laplace, b)
    f = 2.0 * asm(unit_load, b)
    phi = solve(*condense(A, f, D=b.get_dofs()))       # G theta = 1
    # T = 2 int(phi) dA; with f = 2 int(v) dA, f.phi = 2 int(phi) dA exactly
    J_eff = float(f @ phi)
    g = b.interpolate(phi).grad
    tau = np.sqrt(g[0] ** 2 + g[1] ** 2)                  # (elements, quad points)
    k = np.unravel_index(np.argmax(tau), tau.shape)
    xq = b.mapping.F(b.quadrature[0])                     # quadrature point coordinates
    where = (float(xq[0][k]), float(xq[1][k]))
    return J_eff, float(tau.max()) / J_eff, where, m.t.shape[1]


def torsion():
    Pc, Tc = section_mesh(0, 0, keyed=False)
    J_c, tau_c, _, n_c = prandtl(Pc, Tc)
    J_exact = math.pi * D ** 4 / 32
    kts_circle = tau_c / (16 / (math.pi * D ** 3))
    print(f"  validation, plain circle: J {J_c:,.0f} against pi d^4/32 = {J_exact:,.0f} mm4 "
          f"({(J_c / J_exact - 1) * 100:+.2f} percent), Kts {kts_circle:.4f}, {n_c:,} triangles")
    rows = []
    for r_over_d in (0.01, 0.02, 0.04):
        res = []
        for h_fine in (r_over_d * D / 6, r_over_d * D / 12):
            P, T = section_mesh(r_over_d * D, h_fine)
            J_k, tau_k, xy, n = prandtl(P, T)
            res.append((tau_k / (16 / (math.pi * D ** 3)), J_k, xy, n))
        (k0, *_), (k1, J_k, xy, n) = res
        rows.append({"r_over_d": r_over_d, "kts": k1, "change": abs(k1 - k0) / k0, "J_ratio": J_k / J_exact,
                     "at": xy, "tris": n})
        print(f"  r/d {r_over_d:<5} Kts {k1:5.2f}  mesh change {abs(k1 - k0) / k0 * 100:4.1f} percent  "
              f"J_keyed/J {J_k / J_exact:.3f}  peak at ({xy[0]:+.1f}, {xy[1]:.1f}) mm  {n:,} triangles")
    return J_c / J_exact, kts_circle, rows


# ---------------------------------------------------------------- (b) bending
L_SEG, KEY_Z0, KEY_Z1 = 4 * D, 60.0, 120.0     # slot ends are the end mill's semicircles


def bending_step(W=W, H=H):
    from build123d import Box, Cylinder, Pos, Rot, Unit, export_step, fillet
    shaft = Pos(0, 0, L_SEG / 2) * Cylinder(R, L_SEG)
    rs = W / 2
    tall = 2 * H + 4
    cutter = (Pos(0, R - H + tall / 2, (KEY_Z0 + KEY_Z1) / 2) * Box(W, tall, KEY_Z1 - KEY_Z0 - 2 * rs)
              + Pos(0, R - H + tall / 2, KEY_Z0 + rs) * Rot(90, 0, 0) * Cylinder(rs, tall)
              + Pos(0, R - H + tall / 2, KEY_Z1 - rs) * Rot(90, 0, 0) * Cylinder(rs, tall))
    part = shaft - cutter
    floor = [e for e in part.edges() if abs(e.center().Y - (R - H)) < 1e-3
             and abs(e.bounding_box().min.Y - (R - H)) < 1e-3 and abs(e.bounding_box().max.Y - (R - H)) < 1e-3]
    part = fillet(floor, radius=R_FIL)
    out = TMP / f"K1_keyway_{W:.2f}_{H:.2f}.step"
    export_step(part, str(out), unit=Unit.MM)
    return out


def bending_mesh(step, h_fine, W=W, H=H):
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.importShapes(str(step))
        gmsh.model.occ.synchronize()
        f = gmsh.model.mesh.field
        # FINE ONLY ON THE FLOOR FILLET AT ONE SLOT END (z > KEY_Z1 - 12), where
        # the peak is. The first try refined a 9.5 mm ball round both ends and
        # made 269k tets; a distance to the fillet faces themselves is a thin
        # shell of fine mesh instead.
        fil = []
        for _, sf in gmsh.model.getEntities(2):
            x0, y0, z0, x1, y1, z1 = gmsh.model.getBoundingBox(2, sf)
            # the ROUND END only, floor fillet and end wall (z0 at the end mill's
            # centre): the straight-run fillets are 44 mm long and meshing them fine
            # doubled the count. The end wall is in because the torsion peak sits on
            # it, 1 mm under the surface, at about 50 degrees round the end
            if y0 > R - H - 0.05 and z0 > KEY_Z1 - W / 2 - 1.0 and y1 - y0 > 0.5 * R_FIL:
                fil.append(sf)
        if not fil:
            raise RuntimeError("no floor fillet faces found at the slot end")
        f.add("Distance", 1)
        f.setNumbers(1, "SurfacesList", fil)
        f.setNumber(1, "Sampling", 60)
        f.add("Threshold", 2)
        f.setNumber(2, "InField", 1)
        f.setNumber(2, "SizeMin", h_fine)
        f.setNumber(2, "SizeMax", 5.0)
        f.setNumber(2, "DistMin", 0.6)
        f.setNumber(2, "DistMax", 8.0)
        f.setAsBackgroundMesh(2)
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
        gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
        gmsh.option.setNumber("Mesh.Optimize", 1)
        gmsh.model.mesh.generate(3)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        P = np.array(xyz).reshape(-1, 3)
        remap = np.zeros(int(tags.max()) + 1, dtype=np.int64)
        remap[tags.astype(np.int64)] = np.arange(len(tags))
        etypes, _, enodes = gmsh.model.mesh.getElements(dim=3)
        tets = np.vstack([remap[np.array(en, dtype=np.int64)].reshape(-1, 4)
                          for et, en in zip(etypes, enodes) if et == 4])
        used = np.unique(tets)
        keep = np.full(P.shape[0], -1, dtype=np.int64)
        keep[used] = np.arange(used.size)
        return P[used], keep[tets]
    finally:
        gmsh.finalize()


def bending_solve(P, tets, M=1.0e5, T=1.0e5):
    """Both load cases on one stiffness matrix: pure moment M and pure torque T
    applied as tractions on the free end face. Returns Kt and the 3D Kts, both
    as peak max principal stress over the gross nominal (Peterson's definition
    of Kts for a keyseat is sigma_max / tau, and at a free surface in pure shear
    the two are the same number, so (a) and this are comparable)."""
    from scipy.sparse.linalg import LinearOperator, cg
    from skfem import (Basis, ElementTetP2, ElementVector, FacetBasis, LinearForm, MeshTet, asm,
                       condense)
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    m = MeshTet(P.T.astype(float), tets.T.astype(np.int64))
    e = ElementVector(ElementTetP2())
    basis = Basis(m, e)
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)
    I_, J_ = math.pi * D ** 4 / 64, math.pi * D ** 4 / 32
    fb = FacetBasis(m, e, facets=m.facets_satisfying(lambda x: x[2] > L_SEG - 1e-6))

    @LinearForm
    def bend(v, w):
        return (M * w.x[1] / I_) * v[2]          # sigma_z = M y / I, tension on the keyway side

    @LinearForm
    def twist(v, w):
        return (T / J_) * (-w.x[1] * v[0] + w.x[0] * v[1])

    fixed = basis.get_dofs(lambda x: x[2] < 1e-6).all()
    cent = P[tets].mean(axis=1)
    zone = (cent[:, 2] > KEY_Z1 - 12) & (cent[:, 2] < KEY_Z1 + 6) & (cent[:, 1] > R - H - 3)
    far = (np.abs(cent[:, 2] - L_SEG / 2) < 6) & (cent[:, 1] < -(R - 2.5))
    out = {"tets": len(tets)}
    A = None
    for case, form, nom in (("bend", bend, 32 * M / (math.pi * D ** 3)),
                            ("twist", twist, 16 * T / (math.pi * D ** 3))):
        A, b, _, I_free = condense(K, asm(form, fb), D=fixed)
        dinv = 1.0 / A.diagonal()
        uf, info = cg(A, b, M=LinearOperator(A.shape, matvec=lambda r: dinv * r), rtol=1e-9, maxiter=20_000)
        if info != 0:
            raise RuntimeError(f"CG did not converge on {case} (info {info})")
        u = np.zeros(basis.N)
        u[I_free] = uf
        sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
        Sq = np.stack([np.stack([np.asarray(sig[i][j]) for j in range(3)], -1) for i in range(3)], -2)
        s1_el = np.linalg.eigvalsh(Sq)[..., -1].max(axis=1)
        k = np.where(zone)[0][np.argmax(s1_el[zone])]
        # far-side validation at mid-span: bending fibre stress, or surface shear magnitude
        if case == "bend":
            far_val = -float(Sq[far][..., 2, 2].mean())
        else:
            far_val = float(np.sqrt(Sq[far][..., 0, 2] ** 2 + Sq[far][..., 1, 2] ** 2).mean())
        out[case] = {"k": float(s1_el[k]) / nom, "at": cent[k].tolist(), "far_over_nom": far_val / nom,
                     "field": s1_el / nom}
        del A, b, Sq, sig
    return out


def bending():
    step = bending_step()
    res = []
    for h in (0.35, 0.25):
        P, T = bending_mesh(step, h)
        if len(T) > MAX_TETS:
            print(f"  mesh {h} mm gives {len(T):,} tets, over the {MAX_TETS:,} cap: not solved")
            break
        r_ = bending_solve(P, T)
        r_["P"], r_["T"], r_["h"] = P, T, h
        res.append(r_)
        bd, tw = r_["bend"], r_["twist"]
        print(f"  mesh {h:.2f} mm at the slot end  {r_['tets']:>7,} tets  "
              f"bending Kt {bd['k']:.2f} (far fibre {bd['far_over_nom']:.3f}x)  "
              f"torsion Kts {tw['k']:.2f} (far surface {tw['far_over_nom']:.3f}x)")
    return res


bar = "=" * 78
print(bar)
print("  K1.  ROTOR SHAFT KEYWAY, STRESS CONCENTRATION IN TORSION AND BENDING")
print(bar)
print(f"  shaft d {D:.0f} mm, key {W:.0f} x {2 * H:.0f}, keyway {W:.0f} wide x {H:.0f} deep "
      f"(b/d {W / D:.3f}, t/d {H / D:.3f}); floor fillet r {R_FIL:.2f} mm (r/d 0.02)")
print(f"  HAND  Shigley Table 7-1, end-milled keyseat, r/d 0.02: Kt {KT_SHIG}, Kts {KTS_SHIG}")
print("\n  (a) TORSION, Prandtl stress function on the section, quadratic triangles")
j_ratio_circle, kts_circle, trows = torsion()
t02 = next(r for r in trows if r["r_over_d"] == 0.02)
print("\n  (b) END-MILLED KEYSEAT END, 3D, 4d segment, quadratic tets, PCG, bending and torsion")
bres = bending()
if not bres:
    sys.exit("  3D model not solved")
print("\n  (c) THE SAME MODEL AT SHIGLEY'S PROPORTIONS, b/d 0.25, t/d 0.125, 0.35 mm mesh")
Pr, Tr = bending_mesh(bending_step(0.25 * D, 0.125 * D), 0.35, 0.25 * D, 0.125 * D)
ref = bending_solve(Pr, Tr)
print(f"  {len(Tr):,} tets  Kt {ref['bend']['k']:.2f} against {KT_SHIG} ({ref['bend']['k'] / KT_SHIG:.2f}x)  "
      f"Kts {ref['twist']['k']:.2f} against {KTS_SHIG} ({ref['twist']['k'] / KTS_SHIG:.2f}x)")
fine = bres[-1]
kt, kts3 = fine["bend"]["k"], fine["twist"]["k"]
if len(bres) > 1:
    kt_change = abs(kt - bres[0]["bend"]["k"]) / bres[0]["bend"]["k"]
    kts3_change = abs(kts3 - bres[0]["twist"]["k"]) / bres[0]["twist"]["k"]
else:
    kt_change = kts3_change = float("nan")
print()
print(f"  bending  Kt  {kt:.2f} at the slot end against Shigley {KT_SHIG}  ({kt / KT_SHIG:.2f}x), "
      f"{kt_change * 100:.1f} percent between meshes")
print(f"  torsion  Kts {kts3:.2f} at the slot end against Shigley {KTS_SHIG}  ({kts3 / KTS_SHIG:.2f}x), "
      f"{kts3_change * 100:.1f} percent between meshes; mid-length section {t02['kts']:.2f}")

for case, label in (("bend", "bending"), ("twist", "torsion")):
    save_field(f"K1_keyway_{label}", fine["P"], fine["T"], fine[case]["field"],
               f"K1 keyway end in {label}, max principal / nominal, {fine['h']} mm mesh",
               label="max principal / nominal", eye=(1.0, 1.2, 0.6))
save_summary("K1_keyway", d_mm=D, keyway_w_mm=W, keyway_h_mm=H, fillet_mm=R_FIL,
             kt_fe=kt, kt_shigley=KT_SHIG, kt_mesh_change=kt_change,
             kts_end_fe=kts3, kts_shigley=KTS_SHIG, kts_end_mesh_change=kts3_change,
             kts_section_fe=t02["kts"], kts_section_mesh_change=t02["change"],
             kts_section_r_d_001=trows[0]["kts"], kts_section_r_d_004=trows[2]["kts"],
             j_keyed_over_j=t02["J_ratio"], tets=fine["tets"],
             circle_J_ratio=j_ratio_circle, circle_kts=kts_circle,
             far_fibre_over_nominal=fine["bend"]["far_over_nom"],
             far_surface_shear_over_nominal=fine["twist"]["far_over_nom"],
             ref_kt_shigley_proportions=ref["bend"]["k"], ref_kts_shigley_proportions=ref["twist"]["k"])
checks = [("validation circle: J and Kts within 0.5 percent of pi d^4/32 and 1",
           abs(j_ratio_circle - 1) < 0.005 and abs(kts_circle - 1) < 0.005),
          ("validation 3D: far-side bending and shear within 3 percent of nominal",
           abs(fine["bend"]["far_over_nom"] - 1) < 0.03 and abs(fine["twist"]["far_over_nom"] - 1) < 0.03),
          ("section Kts converged under 3 percent", t02["change"] < 0.03),
          ("slot-end Kt and Kts converged under 5 percent", kt_change < 0.05 and kts3_change < 0.05),
          ("slot end at least as severe in torsion as mid-length", kts3 >= t02["kts"] * 0.98),
          ("reference proportions reproduce Shigley's Kts 3.0 within 5 percent",
           abs(ref["twist"]["k"] / KTS_SHIG - 1) < 0.05),
          ("Kt within 20 percent of Shigley 2.14 (reported, proportions differ)", abs(kt / KT_SHIG - 1) < 0.20),
          ("Kts within 20 percent of Shigley 3.0 (reported, proportions differ)", abs(kts3 / KTS_SHIG - 1) < 0.20)]
for name, ok in checks:
    print(f"    {'PASS' if ok else 'CHECK'}  {name}")
sys.exit(0 if all(ok for _, ok in checks[:6]) else 1)
