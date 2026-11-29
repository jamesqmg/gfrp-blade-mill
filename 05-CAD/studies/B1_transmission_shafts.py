"""B1: line shaft, countershaft and auger shaft, bending against the two-plane beam, quadratic tets.

WHY. Each transmission shaft is sized by a two-plane beam solve in its own
script (lineshaft.py, countershaft.py, auger_shaft.py): point loads, point
couples, simply supported bearings. S1 checked that method on the rotor shaft.
B1 checks it on the three shafts that carry helical thrust couples and several
loads, on the CAD solids themselves, keyways included.

WHAT IS COMPARED. The bending moment diagram, station by station. The FE moment
at a station is the stress resultant over a thin slab of the section,
M = int sigma_zz (y, -x) dA, which does not depend on keyways or load patches
the way a peak stress does. It is compared with each script's own M(x), read
from the script itself, at every station clear of the hub seats and bearings.

THE LOADS ARE THE SCRIPTS' OWN, read from their namespaces, so the two cannot
drift. Horizontal-plane loads act along -x and vertical-plane loads along -y,
the same sense the scripts stack them in (a design envelope, not one physical
instant). Each load is spread over its hub seat as a surface traction.

THE THRUST COUPLE IS NOT TAKEN FROM THE SCRIPTS' PLANE ASSIGNMENT. It is built
as r x F: the axial tooth force at the pitch point, which lies on the line of
the radial tooth force. Until 2026-09-26 both scripts carried it with W_T; if
they still did, the diagrams would disagree here.

TORQUE is not applied. It adds uniform shear between the input and output
seats and does not change sigma_zz; the scripts combine it by the ASME code.

HOLDING. Both bearing seats restrained radially over the bearing width, bearing
A axially (the located bearing).

Run:  .venv/bin/python 05-CAD/studies/B1_transmission_shafts.py
"""
import contextlib
import io
import math
import pathlib
import runpy
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(ROOT / "_assets"))

from _fea import mesh_step, save_field, save_summary  # noqa: E402
from _spec import EXPORTS, spec  # noqa: E402

E, NU = 200_000.0, 0.3
END = 15.0                         # shaft end to bearing A, all three CAD scripts
BRG_W = {"6206": 16.0, "6209": 19.0}
MAX_TETS = 60_000
SLAB = 2.5                         # half-width of the section slab, mm
SCRIPTS = ROOT / "03-CALCULATIONS" / "scripts"


def script_ns(name):
    sys.path.insert(0, str(SCRIPTS))
    # _checks keeps its records in a module-level list, and the module stays
    # imported between these runs; without the clear, each script's checks JSON
    # would also carry the previous script's checks.
    if "_checks" in sys.modules:
        sys.modules["_checks"]._RECORDS.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        return runpy.run_path(str(SCRIPTS / f"{name}.py"))


OLD_PLANE = {}


def shaft_cases():
    """(name, step, d, span, bearing, seats [(x, length)], h loads, v loads,
    couples [(x, c_h, c_v)], hand xs, hand |M|)."""
    ks = "keys."
    ls = script_ns("lineshaft")
    cs = script_ns("countershaft")
    au = script_ns("auger_shaft")
    j1 = au["j1"]
    # THE OLD PLANE, for the record: the couple carried with W_T, as both
    # scripts did until 2026-09-26. The FE is compared against this too.
    b = cs["beam"]
    _, _, _, oh = b([(cs["X_SPROCKET"], cs["f_chain"]), (cs["X_PINION"], cs["w_r"])], [])
    _, _, _, ov = b([(cs["X_PINION"], cs["w_t"])], [(cs["X_PINION"], cs["COUPLE_SIGN"] * cs["m_axial"])])
    OLD_PLANE["countershaft"] = (cs["xs"], np.hypot(oh, ov))
    b = au["beam"]
    _, _, xo, oh = b([(au["X_GEAR"], au["w_r_g"]), (au["X_SPUR"], au["w_r_s_j1"])], [])
    _, _, _, ov = b([(au["X_GEAR"], au["w_t_g"] + au["w_gear"]), (au["X_SPUR"], au["w_spur"]),
                     (au["X_SPUR"], au["w_t_s_j1"])], [(au["X_GEAR"], au["m_axial"])])
    OLD_PLANE["auger shaft, J1"] = (xo, np.hypot(oh, ov))
    out = [
        ("line shaft", "lineshaft", ls["D_SEL"] if "D_SEL" in ls else spec("lineshaft.diameter_mm"),
         ls["L"], "6206",
         [(ls["X_SHEAVE"], spec(ks + "lineshaft_sheave_key_length_mm")),
          (ls["X_FLAT"], spec(ks + "lineshaft_flat_pulley_key_length_mm")),
          (ls["X_CHAIN"], spec(ks + "lineshaft_sprocket_key_length_mm"))],
         [(ls["X_SHEAVE"], ls["f_sheave"]), (ls["X_FLAT"], ls["FLAT_PULL"]), (ls["X_CHAIN"], ls["CHAIN_PULL"])],
         [], [], ls["xs"], np.abs(ls["m_worst"])),
        ("countershaft", "countershaft", spec("countershaft.diameter_mm"), cs["L"], "6206",
         [(cs["X_SPROCKET"], spec(ks + "countershaft_sprocket_key_length_mm")),
          (cs["X_PINION"], spec(ks + "countershaft_pinion_key_length_mm"))],
         [(cs["X_SPROCKET"], cs["f_chain"]), (cs["X_PINION"], cs["w_r"])],
         [(cs["X_PINION"], cs["w_t"])],
         # the pinion's axial force at the pitch point, the hand the script kept
         [(cs["X_PINION"], cs["w_a"], cs["PINION_PD"] / 2, cs["COUPLE_SIGN"])],
         cs["xs"], cs["m_res"]),
        ("auger shaft, J1", "auger_shaft", spec("auger_shaft.diameter_mm"), au["L"], "6209",
         [(au["X_GEAR"], spec(ks + "auger_shaft_wheel_key_length_mm")),
          (au["X_SPUR"], spec(ks + "auger_shaft_pinion_key_length_mm"))],
         [(au["X_GEAR"], au["w_r_g"]), (au["X_SPUR"], au["w_r_s_j1"])],
         [(au["X_GEAR"], au["w_t_g"] + au["w_gear"]), (au["X_SPUR"], au["w_spur"]), (au["X_SPUR"], au["w_t_s_j1"])],
         [(au["X_GEAR"], spec("auger_shaft.gear_axial_N"), au["m_axial"] / spec("auger_shaft.gear_axial_N"), 1)],
         j1["xs"], j1["m"]),
    ]
    return out


def mesh_split(step, h, cuts):
    """Tet mesh of the STEP with the solid SPLIT by planes at the bearing
    centres, so a circle of nodes lies exactly on each. A support held on that
    circle is a pin; any band of nodes spread over even a millimetre of shaft
    held the section's tilt and read up to 15 N.m of moment at bearing A."""
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        vols = occ.importShapes(str(step))
        tools = [(2, occ.addDisk(0, 0, z, 60, 60)) for z in cuts]
        occ.fragment(vols, tools)
        occ.synchronize()
        # drop the parts of the cutting disks outside the shaft
        for dim, tag in gmsh.model.getEntities(2):
            if not gmsh.model.getAdjacencies(dim, tag)[0].size:
                occ.remove([(dim, tag)], recursive=True)
        occ.synchronize()
        gmsh.option.setNumber("Mesh.CharacteristicLengthMax", h)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMin", h / 4)
        gmsh.option.setNumber("Mesh.Optimize", 1)
        gmsh.model.mesh.generate(3)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        P = np.array(xyz).reshape(-1, 3)
        remap = np.zeros(int(tags.max()) + 1, dtype=np.int64)
        remap[tags.astype(np.int64)] = np.arange(len(tags))
        etypes, _, enodes = gmsh.model.mesh.getElements(dim=3)
        T = np.vstack([remap[np.array(en, dtype=np.int64)].reshape(-1, 4)
                       for et, en in zip(etypes, enodes) if et == 4])
        used = np.unique(T)
        keep = np.full(P.shape[0], -1, dtype=np.int64)
        keep[used] = np.arange(used.size)
        return P[used], keep[T]
    finally:
        gmsh.finalize()


def couple_vector(w_a, r_p, sign):
    """The thrust couple as r x F. Horizontal loads act along -x, so the radial
    tooth force on the gear, which points from the pitch point to the gear's
    centre, is along -x and the pitch point sits at +r_p x. The axial force
    there, sigma_a W_A z, gives r_p x x sigma_a W_A z = -sigma_a r_p W_A y, a
    moment about y: bending in the x-z plane, the plane of W_R. In the beam
    scripts' convention a couple c in the h plane is the vector c y (derivation
    in the module docstring of auger_shaft.py's correction), so the script's
    +c corresponds to sigma_a = -1, the thrust toward bearing A."""
    sigma_a = -sign
    return np.array([0.0, -sigma_a * r_p * w_a, 0.0]), sigma_a * w_a


def solve(case, char_len):
    from scipy.sparse.linalg import LinearOperator, cg
    from skfem import (Basis, ElementTetP2, ElementVector, FacetBasis, LinearForm, MeshTet, asm,
                       condense)
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    name, stem, d, span, brg, seats, h_loads, v_loads, couples, _, _ = case
    R = d / 2
    pts, tets = mesh_split(EXPORTS / f"{stem}.step", char_len, [END, END + span])
    if len(tets) > MAX_TETS:
        raise SystemExit(f"  {name}: {char_len} mm gives {len(tets):,} tets, over the cap")
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    e = ElementVector(ElementTetP2())
    basis = Basis(m, e)
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)

    seat_len = dict(seats)
    # per seat: force vector and moment vector about the seat centre
    loads = {x: [np.zeros(3), np.zeros(3)] for x, _ in seats}
    for x, f in h_loads:
        loads[x][0] += np.array([-f, 0.0, 0.0])
    for x, f in v_loads:
        loads[x][0] += np.array([0.0, -f, 0.0])
    for x, w_a, r_p, sign in couples:
        mvec, fz = couple_vector(w_a, r_p, sign)
        loads[x][1] += mvec
        loads[x][0] += np.array([0.0, 0.0, fz])

    f = np.zeros(basis.N)
    for x, (F, Mv) in loads.items():
        z0, L = END + x, seat_len[x]
        fac = m.facets_satisfying(lambda p, z0=z0, L=L: (np.hypot(p[0], p[1]) > R - 0.3)
                                  & (np.abs(p[2] - z0) < L / 2), boundaries_only=True)
        fb = FacetBasis(m, e, facets=fac)
        # the seat's area and second moments as MESHED, not 2 pi R L: the
        # faceted, midpoint-selected seat is a percent or two larger
        from skfem import Functional

        A = Functional(lambda w: 1.0 + 0 * w.x[0]).assemble(fb)
        xb = Functional(lambda w: w.x[0]).assemble(fb) / A
        yb = Functional(lambda w: w.x[1]).assemble(fb) / A
        # second moments about the seat surface's own centroid: the keyway makes
        # the seat unsymmetric, and about the axis the couple leaked into Fz
        Sxx = Functional(lambda w: (w.x[0] - xb) ** 2).assemble(fb)
        Syy = Functional(lambda w: (w.x[1] - yb) ** 2).assemble(fb)
        Sxy = Functional(lambda w: (w.x[0] - xb) * (w.x[1] - yb)).assemble(fb)
        # tz = Fz/A + a (y - yb) + b (x - xb):  Mx = a Syy + b Sxy,  My = -(a Sxy + b Sxx)
        a_, b_ = np.linalg.solve(np.array([[Syy, Sxy], [-Sxy, -Sxx]]), np.array([Mv[0], Mv[1]]))

        @LinearForm
        def trac(v, w, F=F, A=A, a_=a_, b_=b_, xb=xb, yb=yb):
            tz = F[2] / A + a_ * (w.x[1] - yb) + b_ * (w.x[0] - xb)
            return (F[0] / A) * v[0] + (F[1] / A) * v[1] + tz * v[2]

        f += asm(trac, fb)
    comp_ = np.arange(basis.N) % 3
    applied = np.array([f[comp_ == c].sum() for c in range(3)])
    wanted = sum(F for F, _ in loads.values())
    if np.max(np.abs(applied - wanted)) > 1e-3 * max(1.0, np.max(np.abs(wanted))):
        raise RuntimeError(f"{name}: applied load {applied} against {wanted}")

    wb = BRG_W[brg]

    # restraints picked on the dof locations and components directly (P2
    # carries edge dofs, so a node/facet split would miss half of them)
    x_, y_, z_ = basis.doflocs
    comp = np.arange(basis.N) % 3
    # PINS, not the bearing's width: the first run held the whole 16 to 19 mm
    # seat and the shaft behaved as CLAMPED, a third of the simply supported
    # moment mid-span. A deep groove ball bearing gives almost no rotational
    # restraint, so the support is the circle of nodes on the split plane.
    on_a = np.abs(z_ - END) < 1e-6
    on_b = np.abs(z_ - END - span) < 1e-6
    rim = np.hypot(x_, y_) > R - 0.3                     # the circle, edge midpoints included
    D_rad = np.where((on_a | on_b) & rim & (comp < 2))[0]
    # axial: ONE dof, the one nearest the centre of bearing A's plane. A disc of
    # held nodes, even 5 mm across, clamps the section's tilt as the ring did.
    cand = np.where(on_a & (comp == 2))[0]
    D_ax = cand[[int(np.argmin(np.hypot(x_[cand], y_[cand])))]]
    # the shaft is free to spin: hold y at the +x point of bearing A's circle
    spin = np.where(on_a & (comp == 1) & (x_ > R - 0.3))[0]
    Dall = np.unique(np.concatenate([D_rad, D_ax, spin]))
    Am, b, _, free = condense(K, f, D=Dall)
    dinv = 1.0 / Am.diagonal()
    uf, info = cg(Am, b, M=LinearOperator(Am.shape, matvec=lambda r_: dinv * r_), rtol=1e-10, maxiter=30_000)
    if info != 0:
        raise RuntimeError(f"{name}: CG did not converge (info {info})")
    u = np.zeros(basis.N)
    u[free] = uf
    sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
    szz = np.asarray(sig[2][2]).mean(axis=1)
    tr = sum(np.asarray(sig[i][i]).mean(axis=1) for i in range(3)) / 3
    vm = np.sqrt(1.5 * sum((np.asarray(sig[i][j]).mean(axis=1) - (tr if i == j else 0)) ** 2
                           for i in range(3) for j in range(3)))
    cent = pts[tets].mean(axis=1)
    a, bb, c, dd = (pts[tets[:, k]] for k in range(4))
    vol = np.abs(np.einsum("ij,ij->i", np.cross(bb - a, c - a), dd - a)) / 6

    # the section's moment from QUADRATURE POINTS inside the slab, each with its
    # own weight: element averages over a slab thinner than the elements read
    # the moment a third low
    szz_q = np.asarray(sig[2][2])
    xq = basis.mapping.F(basis.quadrature[0])            # (3, elements, points)
    wq = np.asarray(basis.dx)                              # (elements, points)

    def fe_moment(x):
        sl = np.abs(xq[2] - (END + x)) < SLAB
        mx = np.sum((szz_q * xq[1] * wq)[sl]) / (2 * SLAB)
        my = -np.sum((szz_q * xq[0] * wq)[sl]) / (2 * SLAB)
        return math.hypot(mx, my)

    reac = K @ u - f
    za, zb = on_a, on_b
    reactions = {k: [float(reac[sel & (comp == c)].sum()) for c in range(3)] for k, sel in (("A", za), ("B", zb))}

    def fe_sigma(x):
        sl = np.abs(cent[:, 2] - (END + x)) < SLAB
        return float(szz[sl].min()), float(szz[sl].max())

    return {"tets": len(tets), "fe_moment": fe_moment, "fe_sigma": fe_sigma, "reactions": reactions,
            "field": (pts, tets, vm)}


def stations(case):
    name, stem, d, span, brg, seats, *_ = case
    xs = np.arange(8.0, span - 8.0 + 1e-9, 4.0)
    keep = np.ones_like(xs, dtype=bool)
    for x, L in seats:
        keep &= np.abs(xs - x) > L / 2 + 4
    keep &= (xs > BRG_W[brg] / 2 + 8) & (xs < span - BRG_W[brg] / 2 - 8)
    return xs[keep]


bar = "=" * 78
print(bar)
print("  B1.  TRANSMISSION SHAFTS, BENDING MOMENT AGAINST THE TWO-PLANE BEAM   quadratic tets")
print(bar)
cases = shaft_cases()
summary, checks, plots = {}, [], []
MESH = {"line shaft": (4.0, 3.0), "countershaft": (4.0, 3.0), "auger shaft, J1": (5.0, 4.0)}
for case in cases:
    name = case[0]
    xs_hand, m_hand = case[9], case[10]
    st = stations(case)
    hand = np.interp(st, xs_hand, m_hand)
    m_peak = float(np.max(m_hand))
    res = []
    for h in MESH[name]:
        r_ = solve(case, h)
        fe = np.array([r_["fe_moment"](x) for x in st])
        r_["err"] = float(np.max(np.abs(fe - hand)) / m_peak)
        r_["fe"] = fe
        res.append(r_)
    fine = res[-1]
    k = int(np.argmax(hand))
    print(f"  {name:<18} d {case[2]:.0f} mm, span {case[3]:.0f}, {len(st)} stations clear of seats and bearings")
    for h, r_ in zip(MESH[name], res):
        print(f"    mesh {h:.1f} mm  {r_['tets']:>7,} tets  worst |FE - hand| / hand peak {r_['err'] * 100:5.2f} percent")
    print(f"    largest clear station x {st[k]:.0f} mm: FE {fine['fe'][k] / 1000:.2f} N.m against hand "
          f"{hand[k] / 1000:.2f} N.m; hand peak {m_peak / 1000:.2f} N.m")
    if name in OLD_PLANE:
        xo, mo = OLD_PLANE[name]
        old_err = float(np.max(np.abs(fine["fe"] - np.interp(st, xo, mo))) / m_peak)
        print(f"    against the couple in W_T's plane, as before 2026-09-26: worst {old_err * 100:5.2f} percent")
    plots.append((name, xs_hand, m_hand, st, fine["fe"], OLD_PLANE.get(name)))
    key = name.split(",")[0].replace(" ", "_")
    if name in OLD_PLANE:
        summary[f"{key}_old_plane_err_pct"] = old_err * 100
        checks.append((f"{name}: the old plane disagrees with the FE more than the corrected one", old_err > fine["err"]))
    summary[f"{key}_err_pct"] = fine["err"] * 100
    summary[f"{key}_fe_at_clear_Nm"] = float(fine["fe"][k]) / 1000
    summary[f"{key}_hand_at_clear_Nm"] = float(hand[k]) / 1000
    summary[f"{key}_hand_peak_Nm"] = m_peak / 1000
    checks.append((f"{name}: FE moment within 3 percent of the hand peak at every clear station", fine["err"] < 0.03))
    save_field(f"B1_{key}", *fine["field"], f"B1 {name}, {MESH[name][-1]} mm mesh")
save_summary("B1_transmission_shafts", **summary)

# THE PICTURE IS THE COMPARISON: each script's M(x) as a line, the FE section
# moments as points, and the couple's old plane as a ghost where there was one.
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

ps.apply(grid=True)
fig, axes = plt.subplots(1, 3, figsize=(6.5, 2.6))
for ax, (name, xh, mh, st_, fe_, old_) in zip(axes, plots):
    if old_ is not None:
        ax.plot(old_[0], old_[1] / 1000, color=ps.RULE, lw=1.0, ls=(0, (4, 2)), label="couple with $W_T$, before")
    ax.plot(xh, mh / 1000, color=ps.INK, lw=1.3, label="two-plane beam, script")
    ax.plot(st_, fe_ / 1000, "o", ms=2.6, color=ps.ACCENT, label="FE section resultant")
    ax.set_title(name, fontsize=8)
    ax.set_xlabel("x from bearing A, mm", fontsize=7)
    ax.tick_params(labelsize=6.5)
    ax.set_ylim(bottom=0)
axes[0].set_ylabel(r"bending moment, N$\cdot$m", fontsize=7)
handles, labels = [], []
for ax in axes:
    for h_, l_ in zip(*ax.get_legend_handles_labels()):
        if l_ not in labels:
            handles.append(h_)
            labels.append(l_)
fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=7, frameon=False, bbox_to_anchor=(0.5, -0.04))
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(HERE.parent / "exports" / "studies" / "B1_moment_diagrams.png", dpi=300, facecolor="white")
print(f"  -> {HERE.parent / 'exports' / 'studies' / 'B1_moment_diagrams.png'}")
for n_, ok in checks:
    print(f"    {'PASS' if ok else 'CHECK'}  {n_}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
