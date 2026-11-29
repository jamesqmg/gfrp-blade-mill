"""L1: machine frame, linear buckling under the S4 design loads, against Euler member by member.

WHY. S4 checked the frame's stresses and modes; nothing checked that no member
buckles. The frame is square hollow section with 5 mm walls, legs, rails and X
braces, and its compressive members are the legs under the mill, the feed train
and the hopper.

METHOD. The S4 model is built by S4 itself (as H1 does), so the loads and the
members cannot drift. S4's static solve gives every element's axial force N;
the element geometric stiffness K_g(N) is added here (the standard consistent
3D beam form, torsion term dropped), and the buckling load factor lambda solves
(K + lambda K_g) phi = 0: the multiple of the S4 design loads at which the frame
first buckles. The solver is VALIDATED first on two columns with closed forms,
a cantilever (Euler, K = 2) and a pinned-pinned column (K = 1).

HAND. Euler for every joint-to-joint member in compression, with its axial force
from the same static solve: lambda_i = pi^2 E I / ((K L_i)^2 P_i), bounded by
pinned ends (K = 1) and fixed ends (K = 0.5). A braced frame with welded joints
sits between the two for its weakest member.

Run:  .venv/bin/python 05-CAD/studies/L1_frame_buckling.py
"""
import contextlib
import io
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import save_summary  # noqa: E402
from _frame_fea import Frame, split_at_joints, add_lap_welds  # noqa: E402


def kg_local(L, N):
    """Consistent geometric stiffness, local dofs (u v w tx ty tz) x 2, N tension +."""
    k = np.zeros((12, 12))
    c = N / L
    a, b, d, e = 6 / 5, L / 10, 2 * L ** 2 / 15, -L ** 2 / 30
    for (i, j, s) in ((1, 5, 1.0), (2, 4, -1.0)):          # v with tz, w with ty (sign flips)
        idx = [i, j, 6 + i, 6 + j]
        m = np.array([[a, s * b, -a, s * b],
                      [s * b, d, -s * b, e],
                      [-a, -s * b, a, -s * b],
                      [s * b, e, -s * b, d]])
        for r in range(4):
            for q in range(4):
                k[idx[r], idx[q]] += c * m[r, q]
    return k


def axial_forces(fr):
    """Tension-positive axial force per element from the last static solve."""
    return [-s["axial_N"] for s in fr.member_stresses()]


def buckling(fr, fixed, n_modes=4):
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import eigsh
    K, _ = fr._assemble()
    N = axial_forces(fr)
    n = len(fr.nodes) * 6
    rows, cols, vals = [], [], []
    for e, Ne in zip(fr.elements, N):
        kg = e["T"].T @ kg_local(e["L"], Ne) @ e["T"]
        dofs = np.array([6 * e["a"] + i for i in range(6)] + [6 * e["b"] + i for i in range(6)])
        rows.append(np.repeat(dofs, 12))
        cols.append(np.tile(dofs, 12))
        vals.append(kg.ravel())
    Kg = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    free = np.ones(n, dtype=bool)
    for i in fixed:
        free[6 * i:6 * i + 6] = False
    idx = np.where(free)[0]
    Kf, Kgf = K[idx][:, idx].tocsc(), Kg[idx][:, idx].tocsc()
    mu, vec = eigsh(-Kgf, k=n_modes, M=Kf, which="LA")
    lam = sorted(1 / m for m in mu if m > 0)
    order = np.argsort(-mu)
    phi = np.zeros(n)
    phi[idx] = vec[:, order[0]]
    return lam, phi, N


def validate():
    """Two columns with closed forms: 60 x 5 SHS, 2 m, 10 kN axial."""
    E = 200_000.0
    out = []
    for name, K_eff, fix_top_lateral in (("cantilever", 2.0, False), ("pinned-pinned", 1.0, True)):
        fr = Frame(E=E)
        zs = np.linspace(0, 2000, 21)
        for a, b in zip(zs[:-1], zs[1:]):
            fr.member((0, 0, a), (0, 0, b), 60.0, 5.0)
        base, top = fr.node((0, 0, 0)), fr.node((0, 0, 2000))
        fr.solve([base], {top: (0, 0, -10_000.0)})
        if fix_top_lateral:
            # pinned: base holds translations only, top holds lateral only
            lam = _pinned(fr, base, top)
        else:
            lam, _, _ = buckling(fr, [base])
            lam = lam[0]
        I = fr.elements[0]["sec"]["Iy"]
        euler = math.pi ** 2 * E * I / ((K_eff * 2000) ** 2) / 10_000.0
        out.append((name, lam, euler))
    return out


def _pinned(fr, base, top):
    """Pinned-pinned by penalty on the dofs, since Frame.solve fixes whole nodes."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import eigsh
    K, _ = fr._assemble()
    N = axial_forces(fr)
    n = len(fr.nodes) * 6
    rows, cols, vals = [], [], []
    for e, Ne in zip(fr.elements, N):
        kg = e["T"].T @ kg_local(e["L"], Ne) @ e["T"]
        dofs = np.array([6 * e["a"] + i for i in range(6)] + [6 * e["b"] + i for i in range(6)])
        rows.append(np.repeat(dofs, 12))
        cols.append(np.tile(dofs, 12))
        vals.append(kg.ravel())
    Kg = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    held = [6 * base + i for i in (0, 1, 2, 5)] + [6 * top + i for i in (0, 1)]   # tz at the base stops the spin
    free = np.setdiff1d(np.arange(n), held)
    Kf, Kgf = K[free][:, free].tocsc(), Kg[free][:, free].tocsc()
    mu, _ = eigsh(-Kgf, k=3, M=Kf, which="LA")
    return min(1 / m for m in mu if m > 0)


bar = "=" * 78
print(bar)
print("  L1.  MACHINE FRAME, LINEAR BUCKLING UNDER THE S4 LOADS   3D beam frame, geometric stiffness")
print(bar)
print("  VALIDATION, 60 x 5 SHS, 2 m, 10 kN:")
vals = validate()
for name, lam, eu in vals:
    print(f"    {name:<14} FE lambda {lam:8.2f}   Euler {eu:8.2f}   ratio {lam / eu:.4f}")
val_ok = all(abs(lam / eu - 1) < 0.01 for _, lam, eu in vals)

s4 = {"__name__": "S4_for_L1", "__file__": str(HERE / "S4_frame.py")}
with contextlib.redirect_stdout(io.StringIO()):
    try:
        exec(compile((HERE / "S4_frame.py").read_text(), str(HERE / "S4_frame.py"), "exec"), s4)
    except SystemExit as e:
        if e.code not in (0, None):
            raise SystemExit("S4 fails its own checks; fix S4 before reading L1")
fr, feet, loads, raw = s4["fr"], s4["feet"], s4["loads"], s4["raw"]
E = s4["E"]
fr.solve(fixed_nodes=feet, loads=loads)
lam, phi, N = buckling(fr, feet)

# HAND: Euler on every joint-to-joint piece in compression
pieces = split_at_joints(raw + add_lap_welds(raw))
nodes = np.array(fr.nodes)
hand = []
for pc in pieces:
    p0, p1 = np.array(pc["p0"], float), np.array(pc["p1"], float)
    L = float(np.linalg.norm(p1 - p0))
    if L < 1.0:
        continue
    t = (p1 - p0) / L
    # the elements lying on this piece, and their largest compression
    comp_ = []
    for e, Ne in zip(fr.elements, N):
        mid = (nodes[e["a"]] + nodes[e["b"]]) / 2
        s = float(np.dot(mid - p0, t))
        if 0 < s < L and np.linalg.norm(mid - p0 - s * t) < 1.0:
            comp_.append((-Ne, e))
    if not comp_:
        continue
    P, e = max(comp_, key=lambda c: c[0])
    if P <= 1.0:
        continue
    I = e["sec"]["Iy"]
    hand.append({"tag": pc["tag"], "L": L, "P": P, "p0": p0, "p1": p1,
                 "lam_pinned": math.pi ** 2 * E * I / (L ** 2 * P),
                 "lam_fixed": math.pi ** 2 * E * I / ((0.5 * L) ** 2 * P)})
hand.sort(key=lambda h: h["lam_pinned"])
w = hand[0]
# the mode's weakest member: largest rotation amplitude, by element
amp = [max(np.abs(phi[6 * e["a"] + 3:6 * e["a"] + 6]).max(), np.abs(phi[6 * e["b"] + 3:6 * e["b"] + 6]).max())
       for e in fr.elements]
e_mode = fr.elements[int(np.argmax(amp))]
print()
print(f"  S4 design loads, {len(fr.elements)} elements, {len(feet)} feet fixed")
print(f"  FE   first buckling load factor lambda = {lam[0]:.1f}  (next {', '.join(f'{x:.1f}' for x in lam[1:3])});"
      f" the mode is largest in a '{e_mode['tag']}' member")
print(f"  HAND weakest member by Euler: '{w['tag']}', L {w['L']:.0f} mm, P {w['P']:.0f} N: "
      f"lambda {w['lam_pinned']:.1f} pinned (K 1) to {w['lam_fixed']:.1f} fixed (K 0.5)")
for h in hand[1:4]:
    print(f"       next: '{h['tag']}', L {h['L']:.0f} mm, P {h['P']:.0f} N, lambda {h['lam_pinned']:.1f} to "
          f"{h['lam_fixed']:.1f}")
legs = [h for h in hand if h["tag"] == "leg"]
if legs:
    lg = legs[0]
    print(f"  most loaded leg by Euler: L {lg['L']:.0f} mm, P {lg['P']:.0f} N, lambda {lg['lam_pinned']:.0f} "
          f"to {lg['lam_fixed']:.0f}")
# ── the first buckling mode as a picture, 2026-09-27 ──────────────────────
# The mode is local to one brace, so a whole-frame mode shape shows almost
# nothing. (a) the frame in grey with the weakest brace, where the mode sits; (b) the FE load factor against the
# Euler pinned-to-fixed band of the four weakest members.
import matplotlib                                                  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from _fea import STUDY_OUT, iso_elev_azim                          # noqa: E402

_fig = plt.figure(figsize=(12, 6.5))
_ax = _fig.add_subplot(1, 2, 1, projection="3d")
for e in fr.elements:
    _ax.plot(*zip(nodes[e["a"]], nodes[e["b"]]), color="0.8", lw=0.6)
_ax.plot(*zip(w["p0"], w["p1"]), color="#b5412c", lw=5, solid_capstyle="round")
_mid = (w["p0"] + w["p1"]) / 2
_ax.text(*(_mid + np.array([0, 0, 250])), "brace 1\nbuckles first", color="#b5412c", fontsize=11,
         ha="center")
_lo, _hi = nodes.min(axis=0), nodes.max(axis=0)
_ax.set_box_aspect(_hi - _lo)
_ax.view_init(*iso_elev_azim())
_ax.set_axis_off()
_ax.set_title("(a) Where the first mode buckles", loc="left", fontsize=12)
_bx = _fig.add_subplot(1, 2, 2)
_rows = hand[:4][::-1]
for i, h in enumerate(_rows):
    _bx.plot([h["lam_pinned"], h["lam_fixed"]], [i, i], color="#9fb8cc", lw=10, solid_capstyle="butt",
             label="Euler, pinned to fixed ends" if i == 0 else None)
    _bx.text(h["lam_fixed"] * 1.05, i, f"L {h['L']:.0f} mm, P {h['P']:.0f} N", va="center", fontsize=9)
_bx.axvline(lam[0], color="#b5412c", lw=2, label=f"frame model, {lam[0]:.0f}")
_bx.set_xscale("log")
_bx.set_yticks(range(len(_rows)), [f"brace {len(_rows) - i}" for i in range(len(_rows))])
_bx.set_xlim(1000, 30000)
_bx.set_xlabel("buckling load factor, multiple of the design loads")
_bx.set_title("(b) Frame model against Euler, weakest braces", loc="left", fontsize=12)
_bx.legend(loc="center right", fontsize=9, frameon=True)
_fig.tight_layout()
_fig.savefig(STUDY_OUT / "L1_frame_buckling.png", dpi=220, bbox_inches="tight")
plt.close(_fig)
print(f"  -> {STUDY_OUT / 'L1_frame_buckling.png'}")

save_summary("L1_frame_buckling", lambda_fe=lam[0], lambda_hand_pinned=w["lam_pinned"],
             lambda_hand_fixed=w["lam_fixed"], weakest_tag=w["tag"], weakest_L_mm=w["L"], weakest_P_N=w["P"],
             mode_member_tag=e_mode["tag"], validation_ok=val_ok,
             leg_lambda_pinned=legs[0]["lam_pinned"] if legs else None)  # null, not NaN: strict JSON
checks = [("solver validated on the cantilever and pinned column within 1 percent", val_ok),
          ("FE lambda inside the Euler bounds of the weakest member (0.9 x pinned to fixed)",
           0.9 * w["lam_pinned"] <= lam[0] <= w["lam_fixed"] * 1.05),
          ("first buckling above 10 times the design loads", lam[0] > 10)]
for name, ok in checks:
    print(f"    {'PASS' if ok else 'CHECK'}  {name}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
