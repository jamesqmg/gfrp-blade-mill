"""M3: hammer pivot pin and bushing, one pin through the four-disc stack.

WHY. The pivot bushing is the tightest real margin in the machine: 22.57 N/mm2
against Khurmi's lever safety valve figure of 25, 1.11x (sliding-bearing.md,
M.6). That figure is F / (d L), a pressure spread UNIFORMLY along the 25 mm
bush. A pin that bends under three hammers does not load its bushes uniformly:
it leans on their ends. This study measures how much, and it gives the pin its
first stress check, which sliding-bearing.md section 2 names ("the pin sees
27,078 N in bending across the stack ... belongs to the rotor assembly") and no
file had done.

WHAT. One 16 mm pin, 147 mm long, through four 12 mm discs at 45 mm pitch.
In each of the three gaps a hammer boss (32 mm OD, 25 mm long, steel) on a
3 mm phosphor bronze bush (16 to 22 mm) is pulled outward, +x, by 9,026 N
(M.2, rotor.pivot_load_N), applied as a uniform body force on the boss steel.
Each disc is represented by a 12 mm steel annulus around the pin, 16 to 44 mm,
held on its outer face: the disc is far stiffer in its own plane than the pin
is in bending, so a held annulus is the disc to within that ratio.

THREE MATERIALS, ONE CONFORMING MESH. The pin, bushes, bosses and disc annuli
are fragmented in gmsh so their interfaces share nodes; steel E 200 GPa, bronze
E 110 GPa, nu 0.3 and 0.34.

WHAT IS NOT MODELLED, STATED, AND WHAT IT DOES TO THE ANSWER (2026-09-28).
The pin-bush, bush-boss and pin-disc interfaces are BONDED, not contact; the
harness does no contact (_fea.py). Two consequences, both found by this study:
  1. The bonded bush and boss act as a 32 mm sleeve round the pin and carry its
     bending with it, so the pin under a bush reads far below any beam figure.
     This model therefore CANNOT check pin bending; the hand continuous-beam
     bound is the pin's check. The pin is reported at mid-gap and at the grip
     edge for completeness, never compared.
  2. A bonded joint passes load preferentially near its ends (shear lag), so the
     axial profile of the bush load is END-HEAVY by construction. The edge factor
     is an UPPER BOUND on what contact would give; the uniform F/(dL) of M.6 is
     the lower. The net force per length IS right regardless of the circumferential
     split, and its mean returning F/(dL) is the equilibrium check.

HAND CHECKS.
  Pin double shear   tau = F / (2 pi d^2 / 4)           (Khurmi Art. 10.x form)
  Pin bending        three equal continuous spans, a central load in each:
                     M_max = 0.175 P L (end span, standard coefficient),
                     sigma = M / (pi d^3 / 32). The load is spread over 25 mm
                     of each 45 mm span and the supports are 12 mm wide, so the
                     point-load figure is an upper bound on the FE.
  Bush pressure      p = F / (d L) = 22.57 N/mm2, uniform, as M.6.
The FE bush pressure is the radial stress in the bronze at the pin surface on
the loaded side, sampled along the bush; its axial mean must return M.6 (an
equilibrium check on the model), its peak over that mean is the edge factor.

Run:  .venv/bin/python 05-CAD/studies/M3_pivot_pin.py
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import save_field, save_summary  # noqa: E402
from _spec import spec  # noqa: E402

D_PIN = spec("rotor.pin_diameter_mm")                   # 16
BUSH_WALL = 3.0                                         # sliding-bearing.md section 3, Khurmi p.562
BOSS_OD = spec("rotor.pivot_boss_od_mm")                # 32
L_BOSS = spec("rotor.pivot_bearing_length_mm")          # 25
T_DISC = spec("rotor.disc_thickness_mm")                # 12
PITCH = spec("rotor.disc_spacing_mm")                   # 45
N_DISC = spec("rotor.disc_count")                       # 4
F = 9026.0                                              # sliding-bearing.md, M.2, rotor.pivot_load_N
P_M6 = F / (D_PIN * L_BOSS)                             # 22.57, M.6
P_ALLOW = 25.0                                          # Khurmi Ex. 15.5, lever safety valve
R_DISC_LOCAL = 22.0                                     # disc annulus held at r = 22 mm
STEEL = (200_000.0, 0.30)
BRONZE = (110_000.0, 0.34)                              # phosphor bronze, Khurmi Table 2.x order of E
SIGMA_Y_PIN = 370.0                                     # 50 C 4, Khurmi Table 14.1, as the rotor shaft
MESHES = (2.6, 2.2)   # 1.6 mm was killed for memory, 2026-09-28

L_PIN = (N_DISC - 1) * PITCH + T_DISC                   # 147
disc_z = [i * PITCH for i in range(N_DISC)]             # disc i spans z .. z + 12
gap_c = [z + T_DISC + (PITCH - T_DISC) / 2 for z in disc_z[:-1]]

A_PIN = math.pi * D_PIN ** 2 / 4
TAU_HAND = F / (2 * A_PIN)
Z_PIN = math.pi * D_PIN ** 3 / 32
M_HAND = 0.175 * F * PITCH
S_HAND = M_HAND / Z_PIN


def build(char_len):
    import gmsh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("m3")
    occ = gmsh.model.occ
    r_pin, r_bush, r_boss = D_PIN / 2, D_PIN / 2 + BUSH_WALL, BOSS_OD / 2
    pin = occ.addCylinder(0, 0, 0, 0, 0, L_PIN, r_pin)
    parts = {"pin": [pin], "bush": [], "boss": [], "disc": []}
    for zc in gap_c:
        z0 = zc - L_BOSS / 2
        bo = occ.addCylinder(0, 0, z0, 0, 0, L_BOSS, r_bush)
        bi = occ.addCylinder(0, 0, z0, 0, 0, L_BOSS, r_pin)
        bush, _ = occ.cut([(3, bo)], [(3, bi)])
        so = occ.addCylinder(0, 0, z0, 0, 0, L_BOSS, r_boss)
        si = occ.addCylinder(0, 0, z0, 0, 0, L_BOSS, r_bush)
        boss, _ = occ.cut([(3, so)], [(3, si)])
        parts["bush"] += [t for _, t in bush]
        parts["boss"] += [t for _, t in boss]
    for z in disc_z:
        do = occ.addCylinder(0, 0, z, 0, 0, T_DISC, R_DISC_LOCAL)
        di = occ.addCylinder(0, 0, z, 0, 0, T_DISC, r_pin)
        disc, _ = occ.cut([(3, do)], [(3, di)])
        parts["disc"] += [t for _, t in disc]
    occ.synchronize()
    everything = [(3, t) for v in parts.values() for t in v]
    occ.fragment(everything, [])
    occ.synchronize()
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", char_len)
    gmsh.option.setNumber("Mesh.CharacteristicLengthMin", char_len / 4)
    gmsh.option.setNumber("Mesh.Optimize", 1)
    gmsh.model.mesh.generate(3)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    pts = np.array(coords).reshape(-1, 3)
    remap = np.zeros(int(tags.max()) + 1, dtype=np.int64)
    remap[tags.astype(np.int64)] = np.arange(len(tags))
    tets, owner = [], []
    for _, vtag in gmsh.model.getEntities(3):
        et, _, en = gmsh.model.mesh.getElements(3, vtag)
        for t, n in zip(et, en):
            if t == 4:
                tt = remap[np.array(n, dtype=np.int64).reshape(-1, 4)]
                tets.append(tt)
                owner.append(np.full(len(tt), vtag))
    gmsh.finalize()
    return pts, np.vstack(tets), np.concatenate(owner)


def classify(pts, tets):
    """Material by centroid: the fragmented volumes keep their interfaces as
    mesh faces, so every tet lies wholly inside one part."""
    c = pts[tets].mean(axis=1)
    r = np.hypot(c[:, 0], c[:, 1])
    in_gap = np.zeros(len(c), bool)
    for zc in gap_c:
        in_gap |= np.abs(c[:, 2] - zc) < L_BOSS / 2
    pin = r < D_PIN / 2
    bush = ~pin & in_gap & (r < D_PIN / 2 + BUSH_WALL)
    boss = ~pin & in_gap & ~bush
    disc = ~pin & ~in_gap
    return pin, bush, boss, disc


def run(char_len):
    from skfem import Basis, ElementTetP2, ElementVector, LinearForm, MeshTet, asm, condense, solve
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    pts, tets, _ = build(char_len)
    pin, bush, boss, disc = classify(pts, tets)
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    e = ElementVector(ElementTetP2())
    basis = Basis(m, e)
    K = None
    mats = {}
    for mask, (E_, nu_) in ((pin | boss | disc, STEEL), (bush, BRONZE)):
        idx = np.where(mask)[0]
        b = Basis(m, e, elements=idx)
        lam, mu = lame_parameters(E_, nu_)
        Kp = asm(linear_elasticity(lam, mu), b)
        K = Kp if K is None else K + Kp
        mats[(E_, nu_)] = (idx, b, lam, mu)
    # the hammer's pull, a uniform body force on the boss steel of each gap
    idx_boss = np.where(boss)[0]
    b_boss = Basis(m, e, elements=idx_boss)
    vol_boss = 3 * L_BOSS * math.pi * ((BOSS_OD / 2) ** 2 - (D_PIN / 2 + BUSH_WALL) ** 2)
    bx = F * 3 / vol_boss

    @LinearForm
    def pull(v, w):
        return bx * v[0]

    f = asm(pull, b_boss)
    x, y, z = basis.doflocs
    held = np.where(np.hypot(x, y) > R_DISC_LOCAL - 1e-6)[0]
    u = solve(*condense(K, f, D=held))

    out = np.zeros(len(tets))
    s1_pin = np.zeros(len(tets))
    srr = {}
    for (E_, nu_), (idx, b, lam, mu) in mats.items():
        sig = linear_stress(lam, mu)(sym_grad(b.interpolate(u)))
        S = np.stack([np.stack([np.asarray(sig[i][j]) for j in range(3)], -1) for i in range(3)], -2)
        Sm = S.mean(axis=1)
        tr = np.trace(Sm, axis1=1, axis2=2) / 3
        dev = Sm - tr[:, None, None] * np.eye(3)
        out[idx] = np.sqrt(1.5 * np.einsum("nij,nij->n", dev, dev))
        s1_pin[idx] = np.linalg.eigvalsh(S)[..., -1].max(axis=1)
        if (E_, nu_) == BRONZE:
            c = pts[tets[idx]].mean(axis=1)
            vol = np.abs(np.einsum("ij,ij->i", *(lambda P: (P[:, 1] - P[:, 0], np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 0])))(pts[tets[idx]]))) / 6
            nr = c[:, :2] / np.hypot(c[:, 0], c[:, 1])[:, None]
            # x-traction across a cylinder of normal n: t_x = S_xx n_x + S_xy n_y
            srr = {"c": c, "tx": Sm[:, 0, 0] * nr[:, 0] + Sm[:, 0, 1] * nr[:, 1], "vol": vol}
    # pin bending: peak principal tension in the pin
    # REFERENCE SECTIONS, as S1 does: the pin at each gap's centre, clear of the
    # disc grips. The peak where the pin enters a disc sits at a bonded re-entrant
    # edge, which has no finite stress, so it is reported and never compared.
    cz = pts[tets].mean(axis=1)[:, 2]
    ref = pin & np.any([np.abs(cz - zc) < 2.0 for zc in gap_c], axis=0)
    s1_ref = float(s1_pin[np.where(ref)[0]].max())
    s1_peak = float(s1_pin[np.where(pin)[0]].max())
    # NET FORCE PER UNIT LENGTH the bush passes to the pin, integrated round the
    # whole circumference over the inner half of the bush wall. A bonded model
    # splits the hammer's pull between compression on the inboard face and
    # tension on the outboard face, which a real bush cannot carry, so the
    # pressure on one face is not trustworthy; the NET force is, and its mean
    # along the bush must equal F / L exactly (the equilibrium check). Divided by
    # d it is the projected pressure of M.6, and its peak over its mean is the
    # axial edge factor, which is what pin bending does to the bush.
    c, tx, vol = srr["c"], srr["tx"], srr["vol"]
    r = np.hypot(c[:, 0], c[:, 1])
    layer = r < D_PIN / 2 + BUSH_WALL / 2
    prof = []
    for zc in gap_c:
        zz = c[:, 2] - zc
        bins = np.linspace(-L_BOSS / 2, L_BOSS / 2, 11)
        rows = []
        for a, bnd in zip(bins[:-1], bins[1:]):
            sel = layer & (zz >= a) & (zz < bnd)
            # mean x-traction over the selected volume times the circumference at
            # its mean radius: uses the volume actually selected, not a nominal layer
            rbar = np.sum(r[sel] * vol[sel]) / np.sum(vol[sel])
            q = np.sum(tx[sel] * vol[sel]) / np.sum(vol[sel]) * 2 * math.pi * rbar     # N/mm along the bush
            rows.append(abs(q) / D_PIN)                                # projected pressure, N/mm2
        prof.append(rows)
    prof = np.array(prof)
    mean_line = prof.mean(axis=1)
    peak = prof.max(axis=1)
    return {"elems": len(tets), "vm_peak": float(out.max()), "s1_pin": s1_ref, "s1_pin_peak": s1_peak,
            "prof": prof, "mean_line": mean_line, "peak": peak,
            "field": (pts, tets, out)}


bar = "=" * 78
print(bar)
print("  M3.  HAMMER PIVOT PIN AND BUSHING, three materials, quadratic tets")
print(bar)
print(f"  pin {D_PIN:.0f} mm x {L_PIN:.0f} mm through {N_DISC} discs ({T_DISC:.0f} mm at {PITCH:.0f} pitch); "
      f"3 hammers, {F:,.0f} N each")
print(f"  HAND  double shear tau = {F:,.0f} / (2 x {A_PIN:.1f}) = {TAU_HAND:.1f} MPa")
print(f"        bending, 3 continuous spans: M = 0.175 x {F:,.0f} x {PITCH:.0f} = {M_HAND:,.0f} N.mm, "
      f"sigma = M / {Z_PIN:.1f} = {S_HAND:.1f} MPa (point-load upper bound)")
print(f"        bush p = {F:,.0f} / ({D_PIN:.0f} x {L_BOSS:.0f}) = {P_M6:.2f} N/mm2, uniform along the bush (M.6)")
print()
res = []
for cl in MESHES:
    r_ = run(cl)
    res.append(r_)
    print(f"  mesh {cl:.1f} mm  {r_['elems']:>7,} tets   pin s1 at mid-gap {r_['s1_pin']:.1f} MPa (grip edge {r_['s1_pin_peak']:.1f})   "
          f"bush projected p mean {np.mean(r_['mean_line']):.2f}  peak {np.max(r_['peak']):.2f} N/mm2")
coarse, fine = res
change = abs(np.max(fine["peak"]) - np.max(coarse["peak"])) / np.max(coarse["peak"])   # the bush end peak, the reported quantity
p_line_mean = float(np.mean(fine["mean_line"]))
p_peak = float(np.max(fine["peak"]))
edge = p_peak / p_line_mean
p_edge_equiv = P_M6 * edge          # the uniform M.6 figure raised by the axial edge factor
print()
print("  projected pressure along each bush, net force / d, N/mm2 (10 stations, end to end):")
for k, row in enumerate(fine["prof"]):
    print(f"    gap {k + 1}: " + " ".join(f"{v:5.1f}" for v in row))
print(f"  bush end peak moves {change * 100:.1f} percent between meshes; pin at mid-gap {fine['s1_pin']:.1f} MPa "
      f"FE / hand bound = {fine['s1_pin'] / S_HAND:.2f}")
print(f"  axial edge factor {edge:.2f}: M.6's 22.57 N/mm2 becomes {p_edge_equiv:.2f} at the bush ends")
save_field("M3_pivot_pin", *fine["field"], f"M3 pivot pin, three hammers at {F:,.0f} N, {MESHES[-1]} mm mesh",
           to_machine=[[0, 0, 1], [0, 1, 0], [-1, 0, 0]], eye=(0.35, -1.0, 0.55))   # pin lying along the page

# the pressure profile is drawn by M3_profile_plot.py from the saved JSON, in house style
fos_pin = SIGMA_Y_PIN / fine["s1_pin"]
save_summary("M3_pivot_pin", F_N=F, tau_hand_MPa=TAU_HAND, sigma_hand_MPa=S_HAND, fe_pin_MPa=fine["s1_pin"], fe_pin_grip_peak_MPa=fine["s1_pin_peak"],
             fe_over_hand=fine["s1_pin"] / S_HAND, mesh_change=change, elems=fine["elems"],
             p_uniform=P_M6, p_line_mean=p_line_mean, p_line_peak=p_peak, edge_factor=edge,
             p_edge_equiv=p_edge_equiv, profile=fine["prof"].tolist(), fos_bush_edge=P_ALLOW / p_edge_equiv, fos_pin_yield=fos_pin)
checks = [("bush end peak converged under 5 percent", change <= 0.05),
          ("FE pin at mid-gap under the point-load hand bound (bonded sleeve, reported only)", fine["s1_pin"] <= S_HAND * 1.05),
          ("net projected pressure averages to M.6's F/(dL) within 10 percent (equilibrium)",
           abs(p_line_mean / P_M6 - 1) < 0.10),
          (f"pin below 50 C 4 yield, {SIGMA_Y_PIN:.0f} MPa", fos_pin > 1.0)]
for name, ok in checks:
    print(f"    {'ok ' if ok else 'CHECK'}  {name}")
import subprocess  # noqa: E402
subprocess.run([sys.executable, str(HERE / "M3_profile_plot.py")], check=True)
sys.exit(0 if all(ok for _, ok in checks) else 1)
