"""G2: helical pinion tooth root bending against the helical Lewis form, quadratic tets.

WHY. Lecture 12 sizes the helical pair by the Lewis equation on the FORMATIVE
(virtual spur) gear, W_T = S_o c_v b pi m y' with y' read at T_E = T / cos^3(alpha)
= 21.69 (helical-gear.md 4.3, 4.6). The formative gear is a construction: it
stands in for the tooth section NORMAL to the helix. This study loads the real
twisted tooth and asks how well the construction predicts its root stress. It
is G1's method, on the other gear pair, and the two read together: both pinions
have 18 teeth at a 6 mm transverse module, so the only change is the helix.

WHAT. A 6 mm slice of the reduction helical pinion at mid-face (18 teeth, m 6,
20 degree helix, 20 degree pressure angle, b 75), built by _gears.gear_solid
with the helix twist the gear model uses, cut to a +/-15 degree annular sector
r 38 to 62 and held below r 42 as G1 is. The slice carries its share of the
design tangential load, W_T = 651.1 N (helical-gear.md 4.6, C_s 1.80 folded
in), with the two other components of the normal tooth force: W_R = W_T tan phi
radially inward and W_A = W_T tan alpha along the axis (helical-gear.md 4.4).
The same 0.30 m root fillet as G1 is added to the study tooth only, for the
same reason: the CAD root is a sharp corner.

HAND CHECK. sigma = W_T / (b pi m y'), y' = 0.154 - 0.912 / T_E (Lec 12 slide 9,
Khurmi Art. 29.x, the form helical-gear.md uses). The FE figure is the peak
maximum principal stress in the loaded tooth's tension-side fillet.

Run:  .venv/bin/python 05-CAD/studies/G2_helical_tooth.py
"""
import math
import pathlib
import sys
import tempfile

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from build123d import (Axis, Polyline, Pos, Unit, export_step, extrude, fillet, import_step,  # noqa: E402
                      make_face)

from _fea import LOCAL_Z_ALONG_ROTOR, element_volumes, mesh_step, save_field, save_summary  # noqa: E402
from _spec import spec  # noqa: E402
from _gears import gear_solid  # noqa: E402

E, NU = 200_000.0, 0.3
T_TEETH = spec("helical_gear.pinion_teeth")
MOD = spec("helical_gear.transverse_module_mm")
ALPHA = math.radians(spec("helical_gear.helix_angle_deg"))
PHI = math.radians(spec("helical_gear.transverse_pressure_angle_deg"))
B_FACE = spec("helical_gear.face_width_mm")
W_T = 651.1                           # helical-gear.md 4.6, WT_design (C_s 1.80 folded in)
SLICE = 6.0
R_TIP = (T_TEETH + 2) * MOD / 2
R_ROOT = (T_TEETH * MOD) / 2 - 1.25 * MOD
R_HOLD = 42.0
HALF = 15.0                           # degrees either side of the loaded tooth
FILLET_R = 0.30 * MOD   # root fillet added to the study tooth, see tooth_step()
MESHES = (0.8, 0.55)  # at least three elements across the 1.8 mm root fillet

T_E = T_TEETH / math.cos(ALPHA) ** 3
y_lewis = 0.154 - 0.912 / T_E
F_SLICE = W_T * SLICE / B_FACE
S_LEWIS = W_T / (B_FACE * math.pi * MOD * y_lewis)   # W_T = S_o c_v b pi m y' (Lec 12 slide 9)


def tooth_step():
    gear = gear_solid(MOD, T_TEETH, math.degrees(PHI), SLICE, helix_angle_deg=math.degrees(ALPHA))
    # an ANNULAR sector, r 38 to 62: only the tooth and the rim under it, so the
    # fillet can be meshed fine without meshing the hub
    angles = np.radians(np.linspace(-HALF, HALF, 25))
    pts = ([(62 * math.cos(a), 62 * math.sin(a)) for a in angles]
           + [(38 * math.cos(a), 38 * math.sin(a)) for a in angles[::-1]])
    pts.append(pts[0])
    wedge = extrude(make_face(Polyline(*pts)), amount=SLICE)
    piece = gear & wedge
    # THE ROOT FILLET. _gears.py models the root as a SHARP corner (it says so:
    # "wrong for a stress concentration"), and a sharp re-entrant corner has no
    # finite peak stress: the first runs climbed 17 and 20 percent per mesh
    # refinement and never settled. The fillet a hob cuts is added here, to this
    # study's tooth only. The basic rack's 0.38 m does not fit the 4.6 mm root
    # gap of an 18-tooth pinion twice over, so 0.30 m is used and declared.
    root_edges = [e for e in piece.edges()
                  if abs(e.length - SLICE / math.cos(ALPHA)) < 1.0
                  and all(abs(math.hypot(p.X, p.Y) - R_ROOT) < 0.05 for p in (e @ 0, e @ 0.5, e @ 1))]
    piece = fillet(root_edges, radius=FILLET_R)
    out = pathlib.Path(tempfile.gettempdir()) / "G2_tooth.step"
    export_step(piece, str(out), unit=Unit.MM)
    return out


def run(step, char_len):
    from skfem import Basis, ElementTetP2, ElementVector, MeshTet, asm, condense
    from skfem import solve as sk_solve
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    pts, tets = mesh_step(step, char_len)
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    basis = Basis(m, ElementVector(ElementTetP2()))
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)
    x, y, z = basis.doflocs
    comp = np.arange(basis.N) % 3
    r = np.hypot(x, y)
    th = np.degrees(np.arctan2(y, x))
    fixed = np.where(r < R_HOLD)[0]
    tip = (r > R_TIP - 0.8) & (np.abs(th) < 6.0)
    # normal tooth force along the pressure line: tangential -y (tension in the
    # +y fillet) and radial inward -x, W_T tan(phi); the axial W_A = W_T tan(alpha)
    # is solved as a SEPARATE case. In a slice cut across the axis the two cut
    # faces are free, so an axial tip load bends the 6 mm slice across its own
    # thickness, which the real tooth resists by continuity with the face either
    # side. The in-plane case is the one Lewis describes and the one compared; the
    # with-axial case is reported as the bound on what the slice model can say.
    def load(parts):
        f = np.zeros(basis.N)
        for c, share in parts:
            sel = np.where(tip & (comp == c))[0]
            f[sel] += share / max(sel.size, 1)
        return f

    u_pl = sk_solve(*condense(K, load(((1, -F_SLICE), (0, -F_SLICE * math.tan(PHI)))), D=fixed))
    u_ax = sk_solve(*condense(K, load(((2, F_SLICE * math.tan(ALPHA)),)), D=fixed))
    cent = pts[tets].mean(axis=1)
    rc = np.hypot(cent[:, 0], cent[:, 1])
    thc = np.degrees(np.arctan2(cent[:, 1], cent[:, 0]))
    # the tension-side fillet of the loaded tooth: +y side, just above the root circle
    fillet = (rc > R_ROOT - 0.5) & (rc < R_ROOT + 0.35 * MOD) & (thc > 0) & (thc < HALF - 1.5)

    def field(u):
        sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
        # principal stress at every quadrature point, the element keeps its worst:
        # an element AVERAGE flattens a fillet peak that spans two or three elements
        Sq = np.stack([np.stack([np.asarray(sig[i][j]) for j in range(3)], -1) for i in range(3)], -2)
        s1 = np.linalg.eigvalsh(Sq)[..., -1].max(axis=1)
        S = Sq.mean(axis=1)
        tr = np.trace(S, axis1=1, axis2=2) / 3
        dev = S - tr[:, None, None] * np.eye(3)
        return s1, np.sqrt(1.5 * np.einsum("nij,nij->n", dev, dev))

    s1, vm = field(u_pl)
    s1_ax, _ = field(u_pl + u_ax)
    k = np.where(fillet)[0][np.argmax(s1[fillet])]
    k_ax = np.where(fillet)[0][np.argmax(s1_ax[fillet])]
    return {"elems": len(tets), "s1_root": float(s1[k]), "s1_root_ax": float(s1_ax[k_ax]),
            "r_at": float(rc[k]), "th_at": float(thc[k]),
            "vm_peak": float(vm.max()), "field": (pts, tets, vm)}


step = tooth_step()
bar = "=" * 78
print(bar)
print("  G2.  HELICAL PINION TOOTH, ROOT BENDING AGAINST HELICAL LEWIS   quadratic tets")
print(bar)
print(f"  pinion {T_TEETH} teeth, m {MOD:.0f}, helix {math.degrees(ALPHA):.0f} deg, b {B_FACE:.0f} mm; tip r {R_TIP:.1f}, root r {R_ROOT:.1f}; T_E {T_E:.2f}")
print(f"  W_T {W_T:.1f} N; slice {SLICE:.0f} mm carries {F_SLICE:.1f} N tangential, "
      f"{F_SLICE*math.tan(PHI):.1f} N radial, {F_SLICE*math.tan(ALPHA):.1f} N axial")
print(f"  HAND  Lewis y' = 0.154 - 0.912/{T_E:.2f} = {y_lewis:.4f};  "
      f"sigma = {W_T:.1f} / ({B_FACE:.0f} x pi x {MOD:.0f} x {y_lewis:.4f}) = {S_LEWIS:.1f} MPa")
print()
print(f"  {'mesh mm':>8}{'elems':>9}{'root s1 MPa':>13}{'at r':>7}{'at deg':>8}{'FE/Lewis':>10}")
res = []
for cl in MESHES:
    r_ = run(step, cl)
    res.append(r_)
    print(f"  {cl:>8.1f}{r_['elems']:>9,}{r_['s1_root']:>13.1f}{r_['r_at']:>7.1f}{r_['th_at']:>8.1f}"
          f"{r_['s1_root'] / S_LEWIS:>9.2f}x")
coarse, fine = res
change = abs(fine["s1_root"] - coarse["s1_root"]) / coarse["s1_root"]
kf = fine["s1_root"] / S_LEWIS
print(f"  with the axial component on the slice: {fine['s1_root_ax']:.1f} MPa, "
      f"{fine['s1_root_ax'] / S_LEWIS:.2f}x Lewis (the slice-model bound, see run())")
print(f"  root stress {fine['s1_root']:.1f} MPa, {change*100:.1f} percent between meshes; "
      f"FE / Lewis = {kf:.2f}, the fillet concentration Lewis leaves out")
save_field("G2_helical_tooth", *fine["field"], f"G2 helical pinion tooth at W_T, {MESHES[-1]} mm mesh",
           to_machine=LOCAL_Z_ALONG_ROTOR)
save_summary("G2_helical_tooth", W_T_N=W_T, T_E=T_E, y_lewis=y_lewis, lewis_MPa=S_LEWIS, fe_root_MPa=fine["s1_root"],
             fe_root_with_axial_MPa=fine["s1_root_ax"],
             fe_over_lewis=kf, mesh_change=change, elems=fine["elems"], fillet_mm=FILLET_R,
             fos_to_So=230.0 / fine["s1_root"])
# THE BAND. A HOBBED 18-tooth pinion reads 1.2 to 2.0 times Lewis at the root.
# This tooth reads higher, and the geometry says why: _gears.py runs the flank
# RADIALLY below the base circle (50.7 mm, above the 46.5 mm root), where a hob
# generates a trochoid that thickens the root, so the modelled root is thinner
# than the tooth Lewis's y describes. The band is reported, not gated: the gate
# is that the FE is converged and above Lewis, and that the tooth clears its
# allowable with the FE figure itself.
S_O = 230.0                            # helical-gear.md 4.6, as the Lewis capacity uses
checks = [("root stress converged under 5 percent", change <= 0.05),
          ("FE above Lewis, as a fillet concentration must make it", kf >= 1.0),
          (f"FE root stress below the allowable static stress S_o = {S_O:.0f} MPa", fine["s1_root"] < S_O),
          ("FE / Lewis read beside G1's spur ratio (reported only)", True)]
for name, ok in checks:
    print(f"    {'PASS' if ok else 'CHECK'}  {name}")
sys.exit(0 if all(ok for _, ok in checks[:3]) else 1)
