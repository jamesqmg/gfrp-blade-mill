"""S1: rotor shaft, static stress, against shafting.md.  SPRINT-PLAN C1.

THE PART. rotor_shaft.step, the plain 45 mm 50 C 4 shaft with both keyways cut,
03-CALCULATIONS/shafting.md. A solid part, so the validated quadratic tetrahedra
of _fea.py (S0), not the beam solver.

THE LOAD CASE, IN WORDS. The DESIGN belt pull of paper equation B.25, 1,840.9 N
horizontal (the motor is beside the rotor, shafting.md), spread over the sheave
hub seat; the rotor's 40 kg weight down, spread over the rotor hub seat; and the
20.35 N.m rotor torque as a tangential couple on the sheave seat reacted on the
rotor seat. HOLDING: both bearing seats restrained radially over their bearing
width, and bearing A axially, which is the located bearing.

WHY IT IS THE WORST CASE. It is shafting.md's own design case: the 1.5 overload
is inside the belt pull, and bending at bearing A governs the diameter.

MATERIAL. 50 C 4, Khurmi Table 14.1, sigma_y 370 MPa (rotor_shaft.material).
E 200 GPa, nu 0.3.

WHAT IS COMPARED, AND WHY NOT THE PEAK. Hand bending stress sigma = 32M/(pi d^3)
is exact for a plain round section away from load patches, restraints and
keyways, and a FE peak at a restraint edge or keyway end is either an artefact
(SIMULATION.md) or a stress concentration the hand method ignores. So the check
is made at a REFERENCE SECTION between the sheave seat and bearing A, clear of
both, where only the belt pull's moment acts; the peak is reported with its
location and its change between two meshes, and explained rather than compared.

Run:  .venv/bin/python 05-CAD/studies/S1_rotor_shaft.py
"""
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import (LOCAL_Z_ALONG_ROTOR, save_field, save_summary, element_volumes,  # noqa: E402
                  mesh_step, summarise)
from _spec import EXPORTS, spec                                  # noqa: E402

E, NU = 200_000.0, 0.3
D = spec("rotor_shaft.diameter_mm")
R = D / 2
F_BELT = spec("vbelt.overhung_pull_N")
W_ROTOR = 40.0 * 9.81                          # rotor_shaft_reactions.py's rotor mass
TORQUE = spec("rotor.torque_Nm") * 1000        # N.mm
SIGMA_Y = 370.0
STATIONS = spec("rotor_shaft.stations_mm")
Z_SHEAVE, Z_A, Z_ROTOR, Z_B = (STATIONS[k] for k in ("sheave_centre", "bearing_A", "rotor_centre", "bearing_B"))
SHEAVE_SEAT = spec("vbelt.sheave_width_mm") / 2
ROTOR_SEAT = spec("keys.rotor_key_length_mm") / 2
W_A, W_B = 29.0, 19.0                           # 6409 and 6209 widths, bearings.envelopes
Z_REF = Z_SHEAVE + SHEAVE_SEAT + 28.0          # reference section, clear of the seat and of bearing A
SURF = R - 1.0

M_REF = F_BELT * (Z_REF - Z_SHEAVE)
SIGMA_REF = 32 * M_REF / (math.pi * D ** 3)
M_A = F_BELT * (Z_A - Z_SHEAVE)
SIGMA_A = 32 * M_A / (math.pi * D ** 3)

bar = "=" * 78
print(bar)
print("  S1.  ROTOR SHAFT, STATIC STRESS   quadratic tets, validated in S0")
print(bar)
print(f"  belt pull {F_BELT} N +x on z {Z_SHEAVE - SHEAVE_SEAT:.1f} to {Z_SHEAVE + SHEAVE_SEAT:.1f}")
print(f"  rotor weight {W_ROTOR:.1f} N +y (gravity, local) on z {Z_ROTOR - ROTOR_SEAT:.1f} to {Z_ROTOR + ROTOR_SEAT:.1f}")
print(f"  torque {TORQUE / 1000:.2f} N.m, sheave seat to rotor seat")
print(f"  restrained radially over bearing A (z {Z_A}, {W_A:.0f} wide) and B (z {Z_B}, {W_B:.0f} wide), axially at A")
print()
print(f"  HAND, at the reference section z = {Z_REF:.1f} mm, {Z_REF - Z_SHEAVE:.1f} mm from the sheave centre:")
print(f"    M = F a = {F_BELT} x {Z_REF - Z_SHEAVE:.1f} = {M_REF / 1000:.2f} N.m")
print(f"    sigma = 32 M / (pi d^3) = {SIGMA_REF:.2f} MPa")
print(f"  HAND, at bearing A (inside its restraint band, reported not compared): "
      f"M = {M_A / 1000:.1f} N.m, sigma = {SIGMA_A:.2f} MPa")
print()


def solve(char_len):
    from skfem import (Basis, ElementTetP2, ElementVector, MeshTet, asm, condense, solve as sk_solve)
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    pts, tets = mesh_step(EXPORTS / "rotor_shaft.step", char_len)
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    basis = Basis(m, ElementVector(ElementTetP2()))
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)
    x, y, z = basis.doflocs
    r = np.hypot(x, y)
    idx = np.arange(basis.N)
    comp = idx % 3
    f = np.zeros(basis.N)

    def patch(z0, z1):
        return (r > SURF) & (z >= z0) & (z <= z1)

    sheave = patch(Z_SHEAVE - SHEAVE_SEAT, Z_SHEAVE + SHEAVE_SEAT)
    rotor = patch(Z_ROTOR - ROTOR_SEAT, Z_ROTOR + ROTOR_SEAT)
    for mask, comp_i, force in ((sheave, 0, F_BELT), (rotor, 1, W_ROTOR)):
        sel = np.where(mask & (comp == comp_i))[0]
        f[sel] += force / sel.size
    # torque as a tangential couple, T / (n r) per node, equal and opposite
    for mask, sign in ((sheave, 1.0), (rotor, -1.0)):
        xs = np.where(mask & (comp == 0))[0]
        ys = xs + 1
        rr = r[xs]
        f[xs] += sign * TORQUE * (-y[xs] / rr) / (xs.size * rr)
        f[ys] += sign * TORQUE * (x[xs] / rr) / (xs.size * rr)

    ring_a = (r > SURF) & (np.abs(z - Z_A) <= W_A / 2)
    ring_b = (r > SURF) & (np.abs(z - Z_B) <= W_B / 2)
    fixed = np.where(((ring_a | ring_b) & (comp < 2)) | (ring_a & (comp == 2)))[0]
    u = sk_solve(*condense(K, f, D=fixed))

    sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
    tr = (sig[0][0] + sig[1][1] + sig[2][2]) / 3.0
    vm = np.sqrt(sum(1.5 * (sig[i][j] - (tr if i == j else 0.0)) ** 2 for i in range(3) for j in range(3)))
    vm_e = np.asarray(vm.mean(axis=1))
    cent = pts[tets].mean(axis=1)
    vols = element_volumes(pts, tets)
    peak, p99 = summarise(vm_e, vols)
    at = cent[int(np.argmax(vm_e))]
    ref = (np.abs(cent[:, 2] - Z_REF) < 3.0)
    ref_peak = float(vm_e[ref].max())
    return {"cl": char_len, "nodes": len(pts), "elems": len(tets), "peak": peak, "p99": p99,
            "at": at, "ref": ref_peak, "field": (pts, tets, vm_e)}


results = []
print(f"  {'mesh mm':>8}{'nodes':>9}{'elems':>9}{'peak MPa':>10}{'at z':>8}{'r':>6}{'ref MPa':>10}{'ref/hand':>10}")
for cl in (6.0, 4.0):
    res = solve(cl)
    results.append(res)
    rr = math.hypot(res["at"][0], res["at"][1])
    print(f"  {cl:>8.1f}{res['nodes']:>9,}{res['elems']:>9,}{res['peak']:>10.2f}{res['at'][2]:>8.1f}"
          f"{rr:>6.1f}{res['ref']:>10.2f}{res['ref'] / SIGMA_REF:>9.3f}x")

coarse, fine = results
# The shaft is a build123d Cylinder, so it is extruded along its local z, and in
# the machine that axis IS the rotor axis, which is machine Y. Saying so draws
# it in the same machine frame as the other three studies.
#
# AND IT TAKES THE ONE VIEW OVERRIDE IN THE SET. At the true isometric a 611 mm
# shaft 45 mm across lies on a 30 degree diagonal, so the picture is mostly
# white and the shaft itself renders small at the width the paper places it. The
# override keeps the machine frame, the same +X, -Y, +Z octant and Z up the
# page, and only lowers the eye until the rotor axis is about 7 degrees off
# horizontal. It is the same convention seen from a shallower angle, not a
# different one, and the keyway hot spot at the sheave seat still faces the eye.
save_field("S1_rotor_shaft", *fine["field"], f"S1 rotor shaft, design load, {fine['cl']:.0f} mm mesh",
           to_machine=LOCAL_Z_ALONG_ROTOR, eye=(1.0, -0.3, 0.5))
peak_change = abs(fine["peak"] - coarse["peak"]) / coarse["peak"]
ref_change = abs(fine["ref"] - coarse["ref"]) / coarse["ref"]
z_peak = fine["at"][2]
where = ("inside bearing A's restraint band" if abs(z_peak - Z_A) <= W_A / 2 + 3 else
         "inside bearing B's restraint band" if abs(z_peak - Z_B) <= W_B / 2 + 3 else
         "at a load patch edge" if min(abs(z_peak - (Z_SHEAVE + SHEAVE_SEAT)), abs(z_peak - (Z_ROTOR - ROTOR_SEAT)),
                                         abs(z_peak - (Z_ROTOR + ROTOR_SEAT))) < 5 else
         "in the body of the shaft")
print()
print("  READING THE RESULT")
print("-" * 78)
print(f"  REFERENCE SECTION: {fine['ref']:.2f} MPa against the hand {SIGMA_REF:.2f} MPa, "
      f"{fine['ref'] / SIGMA_REF:.3f}x, changing {ref_change * 100:.1f} percent between meshes.")
print(f"  The coarse and fine meshes read {coarse['ref'] / SIGMA_REF:.3f}x and {fine['ref'] / SIGMA_REF:.3f}x of the hand figure.")
print(f"  PEAK: {fine['peak']:.2f} MPa at z = {z_peak:.1f} mm, {where}, changing {peak_change * 100:.1f} percent")
print(f"  between meshes. A peak inside a fully restrained band is the over-stiff restraint")
print(f"  SIMULATION.md warns of, not a finding; the design stress is the hand {SIGMA_A:.2f} MPa at A.")
fos = SIGMA_Y / max(fine["ref"], SIGMA_A)
print(f"  AGAINST YIELD: 50 C 4 sigma_y {SIGMA_Y:.0f} MPa over the larger of the reference")
print(f"  section and the hand stress at A, {fos:.1f}x. shafting.md's fatigue FS 2.02 governs, not this.")
print()
checks = [
    ("reference section within 10 percent of the hand bending stress", abs(fine["ref"] / SIGMA_REF - 1) <= 0.10),
    ("reference section converged, under 5 percent between meshes", ref_change <= 0.05),
    ("static stress below yield", fos >= 1.0),
]
save_summary("S1_rotor_shaft", ref_MPa=fine["ref"], hand_MPa=SIGMA_REF, ratio=fine["ref"] / SIGMA_REF,
             mesh_change=ref_change, peak_MPa=fine["peak"], fos_yield=fos, passed=all(ok for _, ok in checks),
             # BOTH meshes, not just the change between them, so a convergence
             # figure can be drawn from the record instead of re-solving.
             mesh=[{"cl_mm": r["cl"], "nodes": r["nodes"], "elems": r["elems"],
                    "peak_MPa": float(r["peak"]), "ref_MPa": float(r["ref"])} for r in results])
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
