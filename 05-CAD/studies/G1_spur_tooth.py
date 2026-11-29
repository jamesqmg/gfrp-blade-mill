"""G1: spur pinion tooth root bending against the Lewis equation, quadratic tets.

WHY. The gears are graded elements and their strength rests on Lewis alone
(spur-gear.md, lecture 11). Lewis treats a tooth as a cantilever with the whole
load at the tip and no stress concentration at the root, so an FE root stress
ABOVE the Lewis figure is expected, and the ratio is the fillet's stress
concentration, which is exactly what the later AGMA geometry factor adds. This
study measures it on the tooth as modelled.

WHAT. The reduction pinion (18 teeth, module 6, 20 degrees, the weaker member
of its pair) at its design tangential load, W_T = 3,079.4 N (spur-gear.md, C_s
folded in). One tooth is cut out as a +/-15 degree sector, 6 mm of the 60 mm
face, and loaded with the same share of W_T at the tip, along the pressure line:
W_T tangential and W_T tan 20 radially inward, the two components of the normal
tooth force. Lewis is per unit face width, so a slice with the matching share of
load is the same problem. The sector (r 38 to 62, 6 mm thick) is held below the root circle, r < 42 mm,
which stands in for the rim; the rim is 4.5 mm deep under the root, so the hold
is slightly stiffer than the real rim and flatters the root a little.

HAND CHECK. sigma = W_T / (b pi m y), y = 0.154 - 0.912 / T for 20 degree full depth
(Khurmi Art. 28.17, the form spur-gear.md uses). The FE figure is the peak
maximum principal (tensile) stress in the loaded tooth's tension-side fillet.
The study tooth carries a 0.30 m root fillet that the CAD gear does not (tooth_step).

Run:  .venv/bin/python 05-CAD/studies/G1_spur_tooth.py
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
from _spec import EXPORTS, spec  # noqa: E402

E, NU = 200_000.0, 0.3
T_TEETH = spec("spur_gear.reduction_pinion_teeth")
MOD = spec("spur_gear.module_mm")
PHI = math.radians(spec("spur_gear.pressure_angle_deg"))
B_FACE = spec("spur_gear.face_width_mm")
W_T = 3079.4                          # spur-gear.md, reduction pair, WT_design (C_s folded in)
SLICE = 6.0
R_TIP = (T_TEETH + 2) * MOD / 2
R_ROOT = (T_TEETH * MOD) / 2 - 1.25 * MOD
R_HOLD = 42.0
HALF = 15.0                           # degrees either side of the loaded tooth
FILLET_R = 0.30 * spec("spur_gear.module_mm")   # root fillet added to the study tooth, see tooth_step()
MESHES = (0.8, 0.55)  # at least three elements across the 1.8 mm root fillet

y_lewis = 0.154 - 0.912 / T_TEETH
F_SLICE = W_T * SLICE / B_FACE
S_LEWIS = W_T / (B_FACE * math.pi * MOD * y_lewis)   # sigma = W_T / (b P_c y), P_c = pi m (Lec 11 slide 42)


def tooth_step():
    gear = import_step(str(EXPORTS / "spur_pinion.step"))
    # an ANNULAR sector, r 38 to 62: only the tooth and the rim under it, so the
    # fillet can be meshed fine without meshing the hub
    angles = np.radians(np.linspace(-HALF, HALF, 25))
    pts = ([(62 * math.cos(a), 62 * math.sin(a)) for a in angles]
           + [(38 * math.cos(a), 38 * math.sin(a)) for a in angles[::-1]])
    pts.append(pts[0])
    wedge = Pos(0, 0, B_FACE / 2 - SLICE / 2) * extrude(make_face(Polyline(*pts)), amount=SLICE)
    piece = gear & wedge
    # THE ROOT FILLET. _gears.py models the root as a SHARP corner (it says so:
    # "wrong for a stress concentration"), and a sharp re-entrant corner has no
    # finite peak stress: the first runs climbed 17 and 20 percent per mesh
    # refinement and never settled. The fillet a hob cuts is added here, to this
    # study's tooth only. The basic rack's 0.38 m does not fit the 4.6 mm root
    # gap of an 18-tooth pinion twice over, so 0.30 m is used and declared.
    root_edges = [e for e in piece.edges().filter_by(Axis.Z)
                  if abs(math.hypot(e.center().X, e.center().Y) - R_ROOT) < 0.05]
    piece = fillet(root_edges, radius=FILLET_R)
    out = pathlib.Path(tempfile.gettempdir()) / "G1_tooth.step"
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
    f = np.zeros(basis.N)
    tip = (r > R_TIP - 0.8) & (np.abs(th) < 6.0)
    # normal tooth force along the pressure line: tangential -y (tension in the
    # +y fillet) and radial inward -x, W_T tan(phi)
    for c, share in ((1, -F_SLICE), (0, -F_SLICE * math.tan(PHI))):
        sel = np.where(tip & (comp == c))[0]
        f[sel] += share / max(sel.size, 1)
    u = sk_solve(*condense(K, f, D=fixed))
    sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
    # principal stress at every quadrature point, the element keeps its worst:
    # an element AVERAGE flattens a fillet peak that spans two or three elements
    Sq = np.stack([np.stack([np.asarray(sig[i][j]) for j in range(3)], -1) for i in range(3)], -2)
    s1 = np.linalg.eigvalsh(Sq)[..., -1].max(axis=1)
    S = Sq.mean(axis=1)
    tr = np.trace(S, axis1=1, axis2=2) / 3
    dev = S - tr[:, None, None] * np.eye(3)
    vm = np.sqrt(1.5 * np.einsum("nij,nij->n", dev, dev))
    cent = pts[tets].mean(axis=1)
    rc = np.hypot(cent[:, 0], cent[:, 1])
    thc = np.degrees(np.arctan2(cent[:, 1], cent[:, 0]))
    # the tension-side fillet of the loaded tooth: +y side, just above the root circle
    fillet = (rc > R_ROOT - 0.5) & (rc < R_ROOT + 0.35 * MOD) & (thc > 0) & (thc < HALF - 1.5)
    k = np.where(fillet)[0][np.argmax(s1[fillet])]
    return {"elems": len(tets), "s1_root": float(s1[k]), "r_at": float(rc[k]), "th_at": float(thc[k]),
            "vm_peak": float(vm.max()), "field": (pts, tets, vm)}


step = tooth_step()
bar = "=" * 78
print(bar)
print("  G1.  SPUR PINION TOOTH, ROOT BENDING AGAINST LEWIS   quadratic tets")
print(bar)
print(f"  pinion {T_TEETH} teeth, m {MOD:.0f}, {math.degrees(PHI):.0f} deg, b {B_FACE:.0f} mm; tip r {R_TIP:.1f}, root r {R_ROOT:.1f}")
print(f"  W_T {W_T:.1f} N; slice {SLICE:.0f} mm carries {F_SLICE:.1f} N tangential, "
      f"{F_SLICE*math.tan(PHI):.1f} N radial")
print(f"  HAND  Lewis y = 0.154 - 0.912/{T_TEETH} = {y_lewis:.4f};  "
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
print(f"  root stress {fine['s1_root']:.1f} MPa, {change*100:.1f} percent between meshes; "
      f"FE / Lewis = {kf:.2f}, the fillet concentration Lewis leaves out")
save_field("G1_spur_tooth", *fine["field"], f"G1 spur pinion tooth at W_T, {MESHES[-1]} mm mesh",
           to_machine=LOCAL_Z_ALONG_ROTOR)
save_summary("G1_spur_tooth", W_T_N=W_T, y_lewis=y_lewis, lewis_MPa=S_LEWIS, fe_root_MPa=fine["s1_root"],
             fe_over_lewis=kf, mesh_change=change, elems=fine["elems"], fillet_mm=FILLET_R,
             fos_to_So=230.0 / fine["s1_root"])
# THE BAND. A HOBBED 18-tooth pinion reads 1.2 to 2.0 times Lewis at the root.
# This tooth reads higher, and the geometry says why: _gears.py runs the flank
# RADIALLY below the base circle (50.7 mm, above the 46.5 mm root), where a hob
# generates a trochoid that thickens the root, so the modelled root is thinner
# than the tooth Lewis's y describes. The band is reported, not gated: the gate
# is that the FE is converged and above Lewis, and that the tooth clears its
# allowable with the FE figure itself.
S_O = 230.0                            # Khurmi Table 28.4, as spur-gear.md
checks = [("root stress converged under 5 percent", change <= 0.05),
          ("FE above Lewis, as a fillet concentration must make it", kf >= 1.0),
          (f"FE root stress below the allowable static stress S_o = {S_O:.0f} MPa", fine["s1_root"] < S_O),
          ("FE / Lewis inside the 1.2 to 2.0 band of a HOBBED tooth (reported only)", 1.2 <= kf <= 2.0)]
for name, ok in checks:
    print(f"    {'PASS' if ok else 'CHECK'}  {name}")
sys.exit(0 if all(ok for _, ok in checks[:3]) else 1)
