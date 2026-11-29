"""R1: rotor disc under spin and hammer pull, quadratic tets.

WHY. The rotor discs are the flywheel of this machine (flywheel.md) and they
carry every hammer, yet their stress has only ever been checked with lecture 6's
free-rim relation, sigma = rho v^2 at the rim, 27.3 MPa. That relation is for a
thin rim with nothing inside it; a solid disc on a shaft sheds part of the load
radially and concentrates it at the bore, and the six pin holes add their own.

TWO LOAD CASES, one inner disc (the worst: its holes take half a hammer from
each side, so a full pivot load per hole; an end disc takes half):
  LC1  spin alone at the rotor speed. Checked against the LAME solution for a
       rotating disc with its bore held on the shaft (u = 0 at the bore, free
       rim), at a reference radius between the bore and the pin holes where the
       holes do not reach, and against lecture 6's rho v^2.
  LC2  spin plus the six pivot loads, rotor.pivot_load_N each, pushing radially
       out on the outer half of each pin hole. No clean closed form exists for a
       pin-loaded hole in a spinning disc, so its hand checks are the two a lug is
       sized by: bearing P / (d t) and shear-out P / (2 l t) over the ligament
       outboard of the hole. The FE peak is reported with its factor to yield.

The bore is restrained in all directions: the disc is keyed and clamped on the
shaft by the end nuts, and the shaft is not meshed (only parts we design get
meshed, and the shaft has its own study, S1).

Run:  .venv/bin/python 05-CAD/studies/R1_rotor_disc.py
"""
import math
import pathlib
import sys
import tempfile

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from build123d import Unit, export_step, import_step  # noqa: E402

from _fea import (LOCAL_Z_ALONG_ROTOR, element_volumes, mesh_step, save_field,  # noqa: E402
                  save_summary, summarise)
from _spec import EXPORTS, spec  # noqa: E402

E, NU, RHO = 200_000.0, 0.3, 7.85e-6            # N/mm2, -, kg/mm3
SIGMA_Y = 370.0                                 # 50 C 4, Khurmi Table 14.1, as flywheel.md uses
OMEGA = 2 * math.pi * spec("rotor.speed_rpm") / 60
B_OUT = spec("rotor.disc_diameter_mm") / 2
A_BORE = spec("rotor_shaft.diameter_mm") / 2
T = spec("rotor.disc_thickness_mm")
PIN_R = spec("rotor.pin_circle_radius_mm")
PIN_D = spec("rotor.pin_diameter_mm")
N_PIN = spec("rotor.pin_count")
P_PIVOT = spec("rotor.pivot_load_N")
RIM_HAND = spec("flywheel.disc_rim_stress_MPa")
R_REF = 0.5 * (A_BORE + (PIN_R - PIN_D / 2))    # clear of the bore and of the holes
MESHES = (6.0, 4.5)   # 3.5 mm ran past 40 min for ~130k quadratic tets; the disc is thin and loaded in plane


def lame(r):
    """Radial and hoop stress (MPa) in a disc spinning at OMEGA, u = 0 at the
    bore a, sigma_r = 0 at the rim b. General solution
      sigma_r = C1 - C2/r^2 - (3+nu)/8 q r^2,  sigma_t = C1 + C2/r^2 - (1+3nu)/8 q r^2,
    q = rho omega^2 in N/mm4 (rho kg/mm3 times omega^2, /1000 for N), and
    u = r/E (sigma_t - nu sigma_r)."""
    q = RHO * OMEGA ** 2 / 1000.0
    a, b = A_BORE, B_OUT
    # rim: C1 - C2/b^2 = (3+nu)/8 q b^2
    # bore u = 0: (1-nu) C1 + (1+nu) C2/a^2 = [(1+3nu) - nu(3+nu)]/8 q a^2
    A = np.array([[1.0, -1.0 / b ** 2], [1 - NU, (1 + NU) / a ** 2]])
    rhs = np.array([(3 + NU) / 8 * q * b ** 2, ((1 + 3 * NU) - NU * (3 + NU)) / 8 * q * a ** 2])
    C1, C2 = np.linalg.solve(A, rhs)
    sr = C1 - C2 / r ** 2 - (3 + NU) / 8 * q * r ** 2
    st = C1 + C2 / r ** 2 - (1 + 3 * NU) / 8 * q * r ** 2
    return sr, st


def inner_disc_step():
    """One disc from the stack, written to a temporary STEP, local axis Z."""
    discs = import_step(str(EXPORTS / "rotor_disc_stack.step")).solids()
    disc = sorted(discs, key=lambda s: s.center().Z)[1]            # an inner one
    disc = disc.translate((0, 0, -disc.center().Z))
    out = pathlib.Path(tempfile.gettempdir()) / "R1_disc.step"
    export_step(disc, str(out), unit=Unit.MM)
    return out


def run(step, char_len, with_pins):
    from skfem import Basis, ElementTetP2, ElementVector, LinearForm, MeshTet, asm, condense
    from skfem import solve as sk_solve
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    pts, tets = mesh_step(step, char_len)
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    basis = Basis(m, ElementVector(ElementTetP2()))
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)

    @LinearForm
    def centrifugal(v, w):
        return RHO * OMEGA ** 2 / 1000 * (w.x[0] * v[0] + w.x[1] * v[1])

    f = asm(centrifugal, basis)
    x, y, z = basis.doflocs
    comp = np.arange(basis.N) % 3
    r = np.hypot(x, y)
    fixed = np.where(r < A_BORE + 0.6)[0]              # bore and keyway flank
    if with_pins:
        # each pivot load pushes radially out on the OUTER half of its hole
        for k in range(N_PIN):
            th = 2 * math.pi * k / N_PIN
            cx, cy = PIN_R * math.cos(th), PIN_R * math.sin(th)
            d = np.hypot(x - cx, y - cy)
            outward = (x - cx) * math.cos(th) + (y - cy) * math.sin(th)
            on = (d < PIN_D / 2 + 0.3) & (outward > 0)
            for c, dirn in ((0, math.cos(th)), (1, math.sin(th))):
                sel = np.where(on & (comp == c))[0]
                f[sel] += P_PIVOT * dirn / max(sel.size, 1)
    u = sk_solve(*condense(K, f, D=fixed))
    sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
    tr = (sig[0][0] + sig[1][1] + sig[2][2]) / 3.0
    vm = np.sqrt(sum(1.5 * (sig[i][j] - (tr if i == j else 0.0)) ** 2 for i in range(3) for j in range(3)))
    vm_e = np.asarray(vm.mean(axis=1))
    # hoop stress per element, sigma_tt = s_xx sin^2 - 2 s_xy sin cos + s_yy cos^2
    cent = pts[tets].mean(axis=1)
    th_e = np.arctan2(cent[:, 1], cent[:, 0])
    sxx, syy, sxy = (np.asarray(sig[i][j].mean(axis=1)) for i, j in ((0, 0), (1, 1), (0, 1)))
    s_t = sxx * np.sin(th_e) ** 2 - 2 * sxy * np.sin(th_e) * np.cos(th_e) + syy * np.cos(th_e) ** 2
    r_e = np.hypot(cent[:, 0], cent[:, 1])
    vols = element_volumes(pts, tets)
    band = np.abs(r_e - R_REF) < 3.0
    hoop_ref = float(np.average(s_t[band], weights=vols[band]))
    peak, p99 = summarise(vm_e, vols)
    at = cent[int(np.argmax(vm_e))]
    return {"elems": len(tets), "peak": peak, "p99": p99, "hoop_ref": hoop_ref,
            "r_at": float(math.hypot(at[0], at[1])), "field": (pts, tets, vm_e)}


step = inner_disc_step()
sr_ref, st_ref = lame(R_REF)
sr_bore, st_bore = lame(A_BORE)
rim_v = OMEGA * B_OUT / 1000
bearing = P_PIVOT / (PIN_D * T)
lig = B_OUT - (PIN_R + PIN_D / 2)
shear_out = P_PIVOT / (2 * lig * T)

bar = "=" * 78
print(bar)
print("  R1.  ROTOR DISC, SPIN AND HAMMER PULL   quadratic tets, one inner disc")
print(bar)
print(f"  disc {2*B_OUT:.0f} OD x {T:.0f} mm, bore {2*A_BORE:.0f}, {N_PIN} pin holes of {PIN_D:.0f} on r {PIN_R:.0f}")
print(f"  omega {OMEGA:.1f} rad/s, rim speed {rim_v:.2f} m/s; 50 C 4 yield {SIGMA_Y:.0f} MPa")
print(f"  HAND LC1, Lame, bore held, rim free, at r = {R_REF:.1f} mm: hoop {st_ref:.2f}, radial {sr_ref:.2f} MPa")
print(f"           at the bore: hoop {st_bore:.2f}, radial {sr_bore:.2f} MPa")
print(f"           lecture 6 free rim, rho v^2 = {RIM_HAND:.1f} MPa (flywheel.md), an upper bound for a solid disc")
print(f"  HAND LC2, per hole P = {P_PIVOT:.0f} N: bearing P/(d t) = {bearing:.1f} MPa; "
      f"shear-out P/(2 l t), l = {lig:.0f} mm: {shear_out:.1f} MPa")
print()

checks, summary = [], {"sigma_y_MPa": SIGMA_Y, "lame_hoop_ref_MPa": st_ref, "r_ref_mm": R_REF,
                       "rho_v2_MPa": RIM_HAND, "bearing_MPa": bearing, "shear_out_MPa": shear_out}
for label, with_pins in (("LC1 spin", False), ("LC2 spin + pivot loads", True)):
    print(f"  {label}")
    print(f"  {'mesh mm':>8}{'elems':>9}{'peak MPa':>10}{'at r':>7}{'hoop ref':>10}{'ref/Lame':>10}")
    res = []
    for cl in MESHES:
        r_ = run(step, cl, with_pins)
        res.append(r_)
        print(f"  {cl:>8.1f}{r_['elems']:>9,}{r_['peak']:>10.1f}{r_['r_at']:>7.0f}{r_['hoop_ref']:>10.2f}"
              f"{r_['hoop_ref'] / st_ref:>9.3f}x")
    coarse, fine = res
    tag = "LC2" if with_pins else "LC1"
    save_field(f"R1_rotor_disc_{tag}", *fine["field"], f"R1 rotor disc, {label}, {MESHES[-1]} mm mesh",
               to_machine=LOCAL_Z_ALONG_ROTOR)
    change = abs(fine["peak"] - coarse["peak"]) / coarse["peak"]
    print(f"    peak {fine['peak']:.1f} MPa at r {fine['r_at']:.0f} mm, {change*100:.1f} percent between meshes; "
          f"{SIGMA_Y / fine['peak']:.2f}x to yield")
    summary[f"{tag}_peak_MPa"] = fine["peak"]
    summary[f"{tag}_peak_r_mm"] = fine["r_at"]
    summary[f"{tag}_hoop_ref_MPa"] = fine["hoop_ref"]
    summary[f"{tag}_fos"] = SIGMA_Y / fine["peak"]
    summary[f"{tag}_mesh_change"] = change
    if not with_pins:
        checks.append(("LC1 reference hoop within 10 percent of Lame", abs(fine["hoop_ref"] / st_ref - 1) <= 0.10))
        # The LC1 peak sits at the bore, on the keyway flank. Lecture 6's rho v^2
        # is a free-RIM relation and says nothing about a bore; the right
        # reference is Lame's von Mises at the bore, and the ratio is the
        # keyway's concentration.
        vm_bore = math.sqrt(st_bore ** 2 - st_bore * sr_bore + sr_bore ** 2)
        kt_key = fine["peak"] / vm_bore
        print(f"    bore: Lame von Mises {vm_bore:.2f} MPa; FE peak on the keyway flank {fine['peak']:.1f} MPa, "
              f"{kt_key:.2f}x, the keyway's concentration")
        summary["lame_vm_bore_MPa"] = vm_bore
        summary["LC1_keyway_kt"] = kt_key
        checks.append(("LC1 keyway concentration over Lame's bore stress in the 1.5 to 3 band of a keyway",
                       1.5 <= kt_key <= 3.0))
    checks.append((f"{label}: peak below yield", fine["peak"] < SIGMA_Y))
    print()

print("  CHECKS")
for name, ok in checks:
    print(f"    {'PASS' if ok else 'FAIL'}  {name}")
save_summary("R1_rotor_disc", **summary)
sys.exit(0 if all(ok for _, ok in checks) else 1)
