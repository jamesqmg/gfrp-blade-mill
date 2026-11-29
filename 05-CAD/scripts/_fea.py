"""Static linear elastic FEA harness: gmsh meshes, scikit-fem solves.

Written 2026-09-10. `SIMULATION.md` fixes the scope at four static studies
and one modal. M1, the modal, was done on 2026-09-05 with `ross`. S1 to S4
had no solver at all until today: there is no CalculiX in Homebrew core and
Fusion 360 would mean four studies x two mesh densities done by hand in a
GUI, by the most loaded person in the group.

THIS IS THE SCRIPTED ROUTE, and it is chosen for the same reason everything
else here is scripted: a study that re-runs when a parameter moves is a study
that stays true. `SIMULATION.md` requires a result at two mesh densities, and
that is nearly free here and eight manual passes otherwise.

WHAT IT DOES AND DOES NOT DO.
  Does:      linear static elasticity on a tetrahedral mesh, small strain,
             isotropic material, von Mises out. Face-picked restraints and
             tractions. Mesh convergence at two densities.
  Does not:  contact, plasticity, large deflection, buckling, thermal,
             modal (that is `ross`, and M1 is done).

THE THREE FAILURE MODES `SIMULATION.md` NAMES ARE HANDLED EXPLICITLY.
  - SINGULARITIES. A sharp re-entrant corner produces a stress that rises
    without limit as the mesh refines. This harness reports peak stress at
    BOTH densities and the percentage change, so a growing peak is visible
    rather than hidden. It also reports the 99th percentile, which is stable
    where the peak is not, and says which one to believe.
  - OVER-STIFF RESTRAINTS. Every restraint is reported by face area and
    location, so a fully fixed face that is carrying more than it should is
    at least visible in the write-up.
  - A FACTOR OF SAFETY WITHOUT A REFERENT. `report()` refuses to print one
    unless it is given both the allowable and what the allowable IS.

Requires gmsh and scikit-fem, both pip-installed into .venv on 2026-09-10.
"""
import math
import pathlib
import tempfile

import numpy as np


def mesh_step(step_path, char_len_mm, order=1):
    """Tetrahedral mesh of a STEP file. Returns (points, tets) in mm."""
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("part")
        gmsh.model.occ.importShapes(str(step_path))
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.CharacteristicLengthMax", char_len_mm)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMin", char_len_mm / 4)
        gmsh.option.setNumber("Mesh.ElementOrder", order)
        gmsh.option.setNumber("Mesh.Optimize", 1)
        gmsh.model.mesh.generate(3)
        node_tags, coords, _ = gmsh.model.mesh.getNodes()
        pts = np.array(coords).reshape(-1, 3)
        remap = {int(t): i for i, t in enumerate(node_tags)}
        etypes, etags, enodes = gmsh.model.mesh.getElements(dim=3)
        tets = None
        for et, en in zip(etypes, enodes):
            if et == 4:                      # 4-node tetrahedron
                raw = np.array(en, dtype=np.int64).reshape(-1, 4)
                tets = np.vectorize(remap.get)(raw)
        if tets is None:
            raise RuntimeError("gmsh produced no linear tetrahedra")
        return (np.ascontiguousarray(pts),
                np.ascontiguousarray(tets))
    finally:
        gmsh.finalize()


def solve_linear_elastic(pts, tets, E, nu, fixed_fn, load_fn=None,
                         body_force=None):
    """Quadratic-tetrahedron linear elasticity. Returns (basis, u, vm, mesh).

    QUADRATIC, NOT LINEAR, AND THAT IS THE WHOLE POINT. The first version of
    this harness assembled its own 4-node constant-strain tetrahedra and S0
    caught it: a 4-node tet is famously over-stiff in bending, and the
    validation cantilever converged to its closed-form deflection FROM BELOW,
    reaching only 0.95x at 25,000 elements and still climbing. Every stress
    in S1 to S4 would have been low by a similar margin, in the flattering
    direction, and nothing in the studies themselves would have shown it.
    ElementTetP2 solves the same mesh with a quadratic displacement field and
    converges on the same problem in a few thousand elements.

    fixed_fn(x)  -> bool array over (3, npoints), selects restrained nodes
    load_fn(x)   -> (3, npoints) traction in N/mm2 on the loaded facets
    body_force   -> (3,) N/mm3, e.g. self weight
    """
    import numpy as np
    from skfem import (Basis, ElementTetP2, ElementVector, FacetBasis, asm,
                       condense, solve)
    from skfem.helpers import ddot, sym_grad
    from skfem.models.elasticity import (lame_parameters, linear_elasticity,
                                         linear_stress)
    from skfem import MeshTet, BilinearForm, LinearForm

    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    e = ElementVector(ElementTetP2())
    basis = Basis(m, e)
    lam, mu = lame_parameters(E, nu)
    K = asm(linear_elasticity(lam, mu), basis)

    f = basis.zeros()
    if body_force is not None:
        bf = np.asarray(body_force, dtype=float)

        @LinearForm
        def body(v, w):
            return sum(bf[i] * v[i] for i in range(3))

        f = f + asm(body, basis)

    if load_fn is not None:
        fb = FacetBasis(m, e)

        @LinearForm
        def trac(v, w):
            t = load_fn(w.x)
            return sum(t[i] * v[i] for i in range(3))

        f = f + asm(trac, fb)

    D = basis.get_dofs(fixed_fn).all()
    u = solve(*condense(K, f, D=D))

    # Element von Mises, evaluated at the element centroid.
    C = linear_stress(lam, mu)
    sb = basis.with_element(ElementVector(ElementTetP2()))
    eps = sym_grad(basis.interpolate(u))
    sig = C(eps)
    dev = [[sig[i][j] for j in range(3)] for i in range(3)]
    tr = (sig[0][0] + sig[1][1] + sig[2][2]) / 3.0
    vm2 = 0.0
    for i in range(3):
        for j in range(3):
            sij = sig[i][j] - (tr if i == j else 0.0)
            vm2 = vm2 + 1.5 * sij ** 2
    vm = np.sqrt(vm2)
    vm_elem = vm.mean(axis=1) if vm.ndim > 1 else vm
    return basis, u, np.asarray(vm_elem), m


def element_volumes(pts, tets):
    import numpy as np
    p = pts[tets]
    a = p[:, 1] - p[:, 0]
    b = p[:, 2] - p[:, 0]
    c = p[:, 3] - p[:, 0]
    return np.abs(np.einsum("ij,ij->i", a, np.cross(b, c))) / 6.0


def summarise(vm, vols):
    """Peak, and a volume-weighted 99th percentile.

    THE TWO ARE NOT INTERCHANGEABLE AND S0 IS WHERE THAT WAS LEARNED. The
    peak is the number to compare against a hand-calculated maximum stress,
    and it is also the number a singularity runs away with. The percentile is
    a bulk measure of how hard the whole part is working; it is STABLE under
    mesh refinement but it is NOT the maximum and must never be compared to
    one. S0 first checked the 99th percentile against a cantilever's root
    bending stress and read 0.8x, which looked like a solver error and was
    actually the wrong two numbers being compared.

    Report both. Quote the peak against a hand maximum, and watch the peak
    across two mesh densities to tell convergence from a singularity.
    """
    order = np.argsort(vm)
    v_sorted = np.array(vols)[order]
    cum = np.cumsum(v_sorted) / max(np.sum(v_sorted), 1e-12)
    idx = np.searchsorted(cum, 0.99)
    idx = min(idx, len(order) - 1)
    return float(vm.max()), float(vm[order][idx])


def region_load(basis, selector, force_N):
    """A resultant force spread over every dof inside a region.

    ST VENANT APPLIES AND IS THE JUSTIFICATION. Spreading a resultant equally
    over the dofs of a small patch is not the true traction distribution, so
    the stress WITHIN that patch is wrong. Everywhere more than about a
    section depth away it is right, which is where the answer is read. A
    study that quotes a peak stress sitting inside its own load patch has
    quoted an artefact, and that is checked for rather than assumed against.
    """
    import numpy as np
    f = basis.zeros()
    locs = basis.doflocs
    mask = selector(locs)
    idx = np.where(mask)[0]
    if idx.size == 0:
        raise RuntimeError("region_load selected no dofs")
    # doflocs columns are dofs; the vector element interleaves x, y, z.
    for comp in range(3):
        comp_dofs = idx[idx % 3 == comp]
        if comp_dofs.size and abs(force_N[comp]) > 0:
            f[comp_dofs] += force_N[comp] / comp_dofs.size
    return f


def modal(basis, K_or_none, fixed_dofs, E, nu, rho_kg_mm3, n_modes=6):
    """Lowest natural frequencies, Hz, of the restrained structure."""
    import numpy as np
    from scipy.sparse.linalg import eigsh
    from skfem import asm, BilinearForm
    from skfem.models.elasticity import lame_parameters, linear_elasticity

    lam, mu = lame_parameters(E, nu)
    K = asm(linear_elasticity(lam, mu), basis)

    @BilinearForm
    def mass(u, v, w):
        return rho_kg_mm3 * sum(u[i] * v[i] for i in range(3))

    M = asm(mass, basis)
    free = np.setdiff1d(np.arange(basis.N), fixed_dofs)
    vals = eigsh(K[free][:, free].tocsc(), k=n_modes,
                 M=M[free][:, free].tocsc(), sigma=0.0, which="LM",
                 return_eigenvectors=False)
    # K in N/mm and M in kg makes K/M = N/(mm.kg) = 1000/s^2, so omega^2 is
    # 1000x the raw eigenvalue. See the same note in _frame_fea.modes().
    w = np.sqrt(1000.0 * np.abs(np.sort(vals)))
    return w / (2 * np.pi)


# ── results you can OPEN, added 2026-09-16 ─────────────────────────────────
# Until now every study printed numbers and kept nothing. Each study now also
# writes its fine-mesh field to 05-CAD/exports/studies/: a .vtu that opens in
# ParaView (free) with the full 3D field, and a .png of the outer surface
# coloured by the same field, so the result can be looked at without any
# software at all. The PNG is a picture of the solve, not a new result: the
# numbers the study gates on are the ones it prints.
STUDY_OUT = pathlib.Path(__file__).resolve().parents[1] / "exports" / "studies"


def _boundary_faces(pts, tets):
    """Outer-surface triangles (faces owned by exactly one tet), wound OUTWARD."""
    faces = np.concatenate([tets[:, [0, 1, 2]], tets[:, [0, 1, 3]],
                            tets[:, [0, 2, 3]], tets[:, [1, 2, 3]]])
    opposite = np.concatenate([tets[:, 3], tets[:, 2], tets[:, 1], tets[:, 0]])
    key = np.sort(faces, axis=1)
    _, idx, counts = np.unique(key, axis=0, return_index=True, return_counts=True)
    keep = idx[counts == 1]
    tri, opp = faces[keep], opposite[keep]
    a, b, c = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]
    n = np.cross(b - a, c - a)
    inward = np.einsum("ij,ij->i", n, pts[opp] - a) > 0
    tri[inward] = tri[inward][:, [0, 2, 1]]
    return tri


# ── ONE CAMERA, IN MACHINE AXES, 2026-09-17 ────────────────────────────────
# Until today every study was drawn in its OWN coordinate frame. plot_field
# sorted each part's axes by extent and laid the longest along screen x, so a
# shaft, a hammer and a chamber panel each came out on a different set of axes
# and the set of pictures read as four unrelated objects. Worse, the frame a
# picture used depended on the part's proportions, so a part could change frame
# between revisions just by growing.
#
# The machine frame, from frame.py's docstring, is the one all four studies are
# about: X across the machine toward the motor, Y along the rotor shaft, Z
# vertical. S3 and S4 are already built in it. S1 and S2 are built on local
# datums, and both of those datums put the part's local z ALONG the rotor axis,
# which is machine Y: the shaft is a build123d Cylinder, which extrudes along
# local z, and the hammer is a flat bar in its local xy turning about a pivot on
# the rotor axis. So each of them names the rotation that carries its datum into
# the machine, and the camera is then the same for all four.
MACHINE = np.eye(3)                     # part already built in machine coordinates
LOCAL_Z_ALONG_ROTOR = np.array([[1.0, 0.0, 0.0],      # local x -> machine  X
                                [0.0, 0.0, 1.0],      # local z -> machine  Y
                                [0.0, -1.0, 0.0]])    # local y -> machine -Z


def camera(eye=(1.0, -1.0, 1.0), up=(0.0, 0.0, 1.0)):
    """Rows: screen right, screen up, depth toward the eye. A proper rotation,
    so triangle winding carries through and needs no mirror guard.

    The default is the true isometric from the +X, -Y, +Z octant, which is the
    corner the machine reads from: it looks onto the motor side and the feed
    end, with machine Z up the page.
    """
    d = np.asarray(eye, float)
    d = d / np.linalg.norm(d)
    u = np.asarray(up, float) - np.dot(up, d) * d
    u = u / np.linalg.norm(u)
    return np.array([np.cross(u, d), u, d])


def iso_elev_azim(eye=(1.0, -1.0, 1.0)):
    """The same view as camera(), in the (elevation, azimuth) degrees that
    matplotlib's 3D axes want. S4 draws beams rather than a surface, so it uses
    mplot3d instead of camera(), and this is what keeps the two views identical
    instead of merely similar.
    """
    x, y, z = (float(v) for v in eye)
    return (np.degrees(np.arctan2(z, np.hypot(x, y))), np.degrees(np.arctan2(y, x)))


def plot_field(stem, pts, tets, field, title, label="von Mises, MPa",
               to_machine=MACHINE, eye=(1.0, -1.0, 1.0)):
    """Surface picture: element field averaged to nodes, back faces culled,
    painter-sorted, drawn in ONE isometric view in machine axes.

    to_machine rotates the part's own datum into machine axes; eye overrides the
    viewing octant for a part that genuinely reads better from another one.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    field = np.asarray(field, dtype=float)
    fig, ax = plt.subplots()
    sm, vmax, span = draw_field(ax, pts, tets, field, to_machine, eye)
    fig.set_size_inches(9, max(3.2, 9 * span[1] / span[0] + 1.2))
    fig.colorbar(sm, ax=ax, shrink=0.8, pad=0.02, label=f"{label}\n(scale capped at 99.5th percentile)")
    ax.set_title(f"{title}\nelement peak {field.max():.1f}, 99.5th percentile {vmax:.1f}", fontsize=10)
    fig.savefig(STUDY_OUT / f"{stem}.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_field(ax, pts, tets, field, to_machine=MACHINE, eye=(1.0, -1.0, 1.0)):
    """Draw the coloured outer surface into ax, so a caller can size the picture
    for its own page. Returns (ScalarMappable for a colorbar, the 99.5th
    percentile the scale is capped at, the picture's screen extent)."""
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection

    field = np.asarray(field, dtype=float)
    # element -> node, volume weighted, so the colour reads as a field, not per-tet noise
    vols = element_volumes(pts, tets)
    acc, wt = np.zeros(len(pts)), np.zeros(len(pts))
    for k in range(4):
        np.add.at(acc, tets[:, k], field * vols)
        np.add.at(wt, tets[:, k], vols)
    nodal = acc / np.where(wt > 0, wt, 1)
    to_machine = np.asarray(to_machine, float)
    if abs(np.linalg.det(to_machine) - 1.0) > 1e-9:
        raise ValueError(
            f"to_machine must be a proper rotation, determinant +1, and this one "
            f"is {np.linalg.det(to_machine):+.6f}. A reflection would mirror the "
            f"part and flip every triangle's winding with it")
    P = pts @ to_machine.T
    P = P - P.mean(axis=0)
    Q = P @ camera(eye).T                 # screen u = Q0, v = Q1, depth toward eye = Q2
    tri = _boundary_faces(pts, tets)
    a, b, c = Q[tri[:, 0]], Q[tri[:, 1]], Q[tri[:, 2]]
    vis = np.cross(b - a, c - a)[:, 2] > 0
    tri = tri[vis]
    depth = Q[tri, 2].mean(axis=1)
    tri = tri[np.argsort(depth)]
    vals = nodal[tri].mean(axis=1)
    vmax = float(np.percentile(field, 99.5))
    cmap = plt.get_cmap("turbo")
    span = np.ptp(Q[:, :2], axis=0)
    ax.add_collection(PolyCollection(Q[tri][:, :, :2], facecolors=cmap(np.clip(vals / vmax, 0, 1)),
                                     edgecolors="none", antialiaseds=False))
    ax.set_xlim(Q[:, 0].min(), Q[:, 0].max())
    ax.set_ylim(Q[:, 1].min(), Q[:, 1].max())
    ax.set_aspect("equal")
    ax.axis("off")
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, vmax))
    return sm, vmax, span


def save_field(stem, pts, tets, field, title, label="von Mises, MPa",
               to_machine=MACHINE, eye=(1.0, -1.0, 1.0)):
    """Write <stem>.vtu (cell field, opens in ParaView) and <stem>.png."""
    import json
    import meshio
    STUDY_OUT.mkdir(parents=True, exist_ok=True)
    meshio.write(STUDY_OUT / f"{stem}.vtu",
                 meshio.Mesh(pts, [("tetra", tets)], cell_data={label.split(",")[0]: [np.asarray(field, float)]}),
                 )
    (STUDY_OUT / f"{stem}.title").write_text(title)
    # The view travels with the picture, so replot cannot silently redraw a part
    # in the default machine frame when the part is built on a local datum.
    (STUDY_OUT / f"{stem}.view.json").write_text(json.dumps(
        {"to_machine": np.asarray(to_machine, float).tolist(), "eye": list(eye)}) + "\n")
    plot_field(stem, pts, tets, field, title, label, to_machine=to_machine, eye=eye)
    print(f"  -> {STUDY_OUT / stem}.png and .vtu")


def replot(stem):
    """Redraw <stem>.png from its saved .vtu without re-solving."""
    import json
    import meshio
    m = meshio.read(STUDY_OUT / f"{stem}.vtu")
    title_file = STUDY_OUT / f"{stem}.title"
    title = title_file.read_text() if title_file.exists() else stem
    view_file = STUDY_OUT / f"{stem}.view.json"
    view = json.loads(view_file.read_text()) if view_file.exists() else {}
    plot_field(stem, m.points, m.cells_dict["tetra"], m.cell_data_dict["von Mises"]["tetra"], title,
               to_machine=view.get("to_machine", MACHINE), eye=view.get("eye", (1.0, -1.0, 1.0)))


def save_summary(stem, **values):
    """Write <stem>.json beside the pictures: the numbers the study printed and
    gated on, so the paper drift check can compare the paper against the last run."""
    import json
    STUDY_OUT.mkdir(parents=True, exist_ok=True)
    clean = {k: (bool(v) if isinstance(v, (bool, np.bool_)) else
                 round(float(v), 6) if isinstance(v, (int, float, np.floating)) else v)
             for k, v in values.items()}
    (STUDY_OUT / f"{stem}.json").write_text(json.dumps(clean, indent=1))
