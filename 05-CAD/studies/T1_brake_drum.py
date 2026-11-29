"""T1: band brake drum, temperature over one emergency stop, axisymmetric transient conduction.

WHY. brake.md bounds the drum's temperature with the lumped heat balance of
lecture 7 slide 12, dt = H / (m c) = 49 C, all 42.6 kJ into the 1.75 kg drum. A
lumped figure is the MEAN. The band heats the rim's outer face, so the surface
under the band runs hotter than the mean while the stop lasts. This study
measures how much, and checks the energy balance the lumped figure rests on.

THE DRUM. brake.md fixes it by its mass (1.75 kg), not by a drawing, and the
drum is bolted to the sheave's inboard face (DECISIONS 2026-09-26). So the study
drum is an 8 mm rim of the band's width plus 4 mm a side on a web from a 40 mm
bolt radius, the web thickness SOLVED so the drum has brake.md's mass. (Its
listed inertia was corrected after this study found it; see drum_sections.)

THE STOP. The rotor decelerates at the constant braking torque, so the friction
power falls linearly from 2 H / t_s to zero over t_s = 10 s. At 29.5 m/s rim speed
the drum turns 58 times a second under the band, so the heat is averaged round
the circumference: an axisymmetric (r, z) problem, quadratic triangles, implicit
Euler. NO cooling during the stop (adiabatic): conservative, and it makes the
mean temperature at t_s a pure energy check against H / (m c).

MATERIAL. Steel or cast iron: rho 7,850, c 500 J/kg K (brake.md's figure: 42.6
kJ / (1.75 x 500) = 48.7 C), k 50 W/m K. Lining ceiling 550 C (brake.md).

Run:  .venv/bin/python 05-CAD/studies/T1_brake_drum.py
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import save_summary  # noqa: E402
from _spec import spec  # noqa: E402

RHO, C, K = 7850.0, 500.0, 50.0
H = spec("brake.heat_per_stop_kJ") * 1000.0
T_S = spec("brake.target_stopping_time_s")
M_DRUM = spec("brake.drum_mass_kg")
R_O = spec("brake.drum_diameter_mm") / 2000.0
W_BAND = spec("brake.band_width_mm") / 1000.0
W_RIM = W_BAND + 0.008
R_I = 0.040                               # bolt radius on the sheave face
CEILING = 550.0
LUMPED = H / (M_DRUM * C)


T_RIM = 0.008                              # rim thickness, a plausible band-brake rim


def drum_sections():
    """Rim of T_RIM, and the web thickness that gives brake.md's mass.

    brake.md listed the drum's inertia as 0.00432 kg.m2, which no 1.75 kg,
    160 mm drum can have (a SOLID disc of that mass has 0.0056): it counted the
    rim's mass only. This study found it; brake.py now carries rim plus web and
    hub, 0.00794 (OPEN-QUESTIONS 85, closed 2026-09-26). The thermal study needs
    the mass only."""
    rm = R_O - T_RIM
    t_w = (M_DRUM / (RHO * math.pi) - (R_O ** 2 - rm ** 2) * W_RIM) / (rm ** 2 - R_I ** 2)
    mass = RHO * math.pi * ((R_O ** 2 - rm ** 2) * W_RIM + (rm ** 2 - R_I ** 2) * t_w)
    inertia = RHO * math.pi / 2 * ((R_O ** 4 - rm ** 4) * W_RIM + (rm ** 4 - R_I ** 4) * t_w)
    return T_RIM, t_w, mass, inertia


def mesh(t_r, t_w, h):
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ
        rim = occ.addRectangle(R_O - t_r, -W_RIM / 2, 0, t_r, W_RIM)
        web = occ.addRectangle(R_I, -t_w / 2, 0, R_O - t_r - R_I + 1e-6, t_w)
        occ.fuse([(2, rim)], [(2, web)])
        occ.synchronize()
        gmsh.option.setNumber("Mesh.CharacteristicLengthMax", h)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMin", h / 3)
        gmsh.model.mesh.generate(2)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        P = np.array(xyz).reshape(-1, 3)[:, :2]
        remap = np.zeros(int(tags.max()) + 1, dtype=np.int64)
        remap[tags.astype(np.int64)] = np.arange(len(tags))
        et, _, en = gmsh.model.mesh.getElements(dim=2)
        T = np.vstack([remap[np.array(n, dtype=np.int64)].reshape(-1, 3) for e, n in zip(et, en) if e == 2])
        used = np.unique(T)
        keep = np.full(P.shape[0], -1, dtype=np.int64)
        keep[used] = np.arange(used.size)
        return P[used], keep[T]
    finally:
        gmsh.finalize()


def run(t_r, t_w, h, dt, keep=0.0):
    """keep > 0 also keeps a vertex snapshot of the field every `keep` seconds (for the video)."""
    from scipy.sparse.linalg import splu
    from skfem import Basis, BilinearForm, ElementTriP2, FacetBasis, Functional, LinearForm, MeshTri, asm
    from skfem.helpers import dot, grad

    P, T = mesh(t_r, t_w, h)
    m = MeshTri(P.T.astype(float), T.T.astype(np.int64))
    b = Basis(m, ElementTriP2())

    @BilinearForm
    def cap(u, v, w):
        return RHO * C * u * v * w.x[0]          # axisymmetric: weight by r

    @BilinearForm
    def cond(u, v, w):
        return K * dot(grad(u), grad(v)) * w.x[0]

    Mm, Kk = asm(cap, b), asm(cond, b)
    band = m.facets_satisfying(lambda x: (x[0] > R_O - 1e-6) & (np.abs(x[1]) <= W_BAND / 2 + 1e-9),
                               boundaries_only=True)
    fb = FacetBasis(m, ElementTriP2(), facets=band)
    area = 2 * math.pi * Functional(lambda w: w.x[0]).assemble(fb)

    @LinearForm
    def unit_flux(v, w):
        return v * w.x[0]

    f1 = asm(unit_flux, fb)                     # times q [W/m2] gives the load
    vol = 2 * math.pi * Functional(lambda w: w.x[0]).assemble(b)
    A = (Mm / dt + Kk).tocsc()
    lu = splu(A)
    u = np.zeros(b.N)                           # temperature RISE, C
    times, peak, mean, energy = [], [], [], 0.0
    t = 0.0
    surf = np.where((b.doflocs[0] > R_O - 1e-6) & (np.abs(b.doflocs[1]) < 1e-9))[0]
    n_steps = int(round(3 * T_S / dt))
    nv, snaps, every = m.p.shape[1], [], (max(1, int(round(keep / dt))) if keep else 0)
    for step in range(n_steps):
        t_mid = t + dt / 2
        power = 2 * H / T_S * max(0.0, 1 - t_mid / T_S)       # W, linear fall to zero
        q = power / area
        u = lu.solve(Mm @ u / dt + q * f1)
        t += dt
        energy += power * dt
        times.append(t)
        if every and (step + 1) % every == 0:
            snaps.append((t, u[:nv].tolist()))         # P2: the first nv dofs are the vertices
        peak.append(float(u.max()))
        mean.append(float(Functional(lambda w: w["u"] * w.x[0]).assemble(b, u=b.interpolate(u)) * 2 * math.pi
                          / vol))
    i_s = int(round(T_S / dt)) - 1
    return {"elems": m.t.shape[1], "vol": vol, "area": area, "times": np.array(times),
            "peak": np.array(peak), "mean": np.array(mean), "energy": energy,
            "peak_max": max(peak), "t_peak": times[int(np.argmax(peak))], "mean_ts": mean[i_s],
            "surf_band_mid_ts": float(u[surf].max()) if surf.size else float("nan"),
            "p": m.p.tolist(), "tri": m.t.tolist(), "snaps": snaps}


t_r, t_w, m_chk, i_chk = drum_sections()
bar = "=" * 78
print(bar)
print("  T1.  BAND BRAKE DRUM, ONE STOP   axisymmetric transient conduction, quadratic triangles")
print(bar)
print(f"  drum {2000 * R_O:.0f} mm, rim {1000 * W_RIM:.0f} mm wide x {1000 * t_r:.2f} mm, web {1000 * t_w:.2f} mm "
      f"from r {1000 * R_I:.0f} mm: {m_chk:.3f} kg, {i_chk:.5f} kg.m2 (brake.md 1.75 kg, 0.00794 kg.m2 since OQ85)")
print(f"  stop {H / 1000:.1f} kJ over {T_S:.0f} s, power falling linearly from {2 * H / T_S / 1000:.2f} kW; "
      f"band {1000 * W_BAND:.0f} mm wide; adiabatic")
print(f"  HAND  lumped, lecture 7 slide 12: dt = H / (m c) = {H:.0f} / ({M_DRUM} x {C:.0f}) = {LUMPED:.1f} C")
print()
res = []
for h, dt in ((0.0015, 0.05), (0.0008, 0.025)):
    r_ = run(t_r, t_w, h, dt, keep=0.25 if dt < 0.04 else 0.0)
    res.append(r_)
    print(f"  mesh {1000 * h:.1f} mm, dt {dt} s, {r_['elems']:,} triangles: mean at t_s {r_['mean_ts']:.2f} C, "
          f"peak {r_['peak_max']:.1f} C at {r_['t_peak']:.2f} s; energy in {r_['energy'] / 1000:.2f} kJ")
fine, coarse = res[-1], res[0]
m_fe = RHO * fine["vol"]
change = abs(fine["peak_max"] - coarse["peak_max"]) / coarse["peak_max"]
print()
print(f"  mean rise at the end of the stop {fine['mean_ts']:.2f} C against the lumped {LUMPED:.2f} C "
      f"({fine['mean_ts'] / LUMPED:.3f}x); model drum {m_fe:.3f} kg")
print(f"  peak surface rise {fine['peak_max']:.1f} C at {fine['t_peak']:.1f} s, {fine['peak_max'] / LUMPED:.2f} "
      f"times the mean; {CEILING / (25 + fine['peak_max']):.1f}x below the {CEILING:.0f} C lining ceiling from 25 C")
# the rise history, for the paper
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
sys.path.insert(0, str(HERE.parents[1] / "_assets"))
import plotstyle as ps  # noqa: E402

ps.apply(grid=True)
fig, ax = plt.subplots(figsize=(6.5, 3.0))
ax.plot(fine["times"], fine["peak"], color=ps.ACCENT, lw=1.4, label="hottest point, rim face under the band")
ax.plot(fine["times"], fine["mean"], color=ps.INK, lw=1.4, label="drum mean")
ax.axhline(LUMPED, color=ps.RULE, lw=0.9, ls=(0, (4, 2)), label=f"lumped H / (m c), {LUMPED:.1f} C")
ax.axvline(T_S, color=ps.GRID, lw=0.8)
ax.set_xlabel("time from the start of the stop, s")
ax.set_ylabel("temperature rise, C")
ax.set_xlim(0, 3 * T_S)
ax.set_ylim(bottom=0)
ax.legend(loc="lower right", fontsize=7.5, frameon=False)
fig.tight_layout()
out = HERE.parent / "exports" / "studies"
fig.savefig(out / "T1_brake_drum.png", dpi=300, facecolor="white")
print(f"  -> {out / 'T1_brake_drum.png'}")
# the series and the section snapshots, for the presentation video (08-PRESENTATION/video)
import json  # noqa: E402
(out / "T1_brake_drum_series.json").write_text(json.dumps(
    {"times": fine["times"].tolist(), "peak": fine["peak"].tolist(), "mean": fine["mean"].tolist(),
     "lumped_C": LUMPED, "t_s": T_S, "r_o_m": R_O, "p": fine["p"], "tri": fine["tri"], "snaps": fine["snaps"]}))
save_summary("T1_brake_drum", H_J=H, lumped_C=LUMPED, fe_mean_ts_C=fine["mean_ts"], fe_peak_C=fine["peak_max"],
             t_peak_s=fine["t_peak"], peak_over_mean=fine["peak_max"] / LUMPED, rim_mm=1000 * t_r,
             web_mm=1000 * t_w, drum_kg=m_fe, peak_mesh_change=change, energy_J=fine["energy"],
             margin_to_ceiling=CEILING / (25 + fine["peak_max"]))
checks = [("model drum has brake.md's mass within 0.5 percent", abs(m_fe / M_DRUM - 1) < 0.005),
          ("heat put in equals H within 0.5 percent", abs(fine["energy"] / H - 1) < 0.005),
          ("mean rise at t_s equals the lumped H / (m c) within 1 percent", abs(fine["mean_ts"] / LUMPED - 1) < 0.01),
          ("peak converged under 3 percent between mesh and step", change < 0.03),
          ("peak surface temperature below the lining ceiling", 25 + fine["peak_max"] < CEILING)]
for name, ok in checks:
    print(f"    {'PASS' if ok else 'CHECK'}  {name}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
