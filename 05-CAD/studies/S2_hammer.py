"""S2: one swing hammer, static stress.  SPRINT-PLAN C2.

THE PART. hammer.step: 135 x 50 x 6 mm bar, bossed eye bored 22 mm, pivot at the
origin, bar along +X, turning in the XY plane about a shaft 130 mm in -X.
03-CALCULATIONS/sliding-bearing.md and SIMULATION.md's S2 section own its loads.

THE LOAD CASES, IN WORDS.
  LC1 CENTRIFUGAL. Every gram of the hammer pulled outward at 3,520 rev/min, as a
      body force rho omega^2 r with r measured from the SHAFT axis, which is what
      publishes rotor.pivot_load_N = 9,026 N. Held by the inboard half of the eye
      bore, the half the pin bears on when the hammer is pulled outward.
  LC2 LC1 PLUS THE FOLD-BACK BOUND. A 3,949 N tangential force at the tip, the
      largest a free-swinging hammer can transmit before it folds back
      (SIMULATION.md: 9,026 N x 52.5 mm / 120 mm). Held by the WHOLE eye bore, as
      SIMULATION.md defines the case, "with the eye bore restrained".

MATERIAL. rotor.hammer_material, Fe E 400 from Khurmi Table 2.5, sigma_y 400 MPa,
DECIDED 2026-09-16 (OPEN-QUESTIONS 69). Until then this study ran at plain mild
steel, 250 MPa, and raised the boss corner as a finding. The Fe 410 margin is
still printed beside it so the reason for the choice stays visible.

THE BOSS CORNER. hammer.step now carries the rotor.pivot_boss_fillet_radius_mm
fillet. The hand check at that section is Kt x (P/A + M/Z), Kt from Khurmi
Table 6.4 by double interpolation, bracketing rows printed.

WHAT IS COMPARED. Two REFERENCE SECTIONS in the plain bar, clear of the boss and
of the tip patch, where the hand stress is exact:
  LC1 at x = 60: the tension carried is the centrifugal force of the bar
      outboard of that section.
  LC2 at x = 30: the same tension plus the bending moment of the tip force about
      that section, sigma = P/A + M/Z with Z = t w^2 / 6 = 2,500 mm3.
The peak is reported with its location and how it moves between two meshes.

Run:  .venv/bin/python 05-CAD/studies/S2_hammer.py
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

E, NU, RHO = 200_000.0, 0.3, 7.85e-6          # kg/mm3
SIGMA_Y = spec("rotor.hammer_material.yield_N_mm2")
SIGMA_Y_FE410 = 250.0                           # Khurmi Table 2.5, Fe 410, for comparison
FILLET_R = spec("rotor.pivot_boss_fillet_radius_mm")
BOSS_L = spec("rotor.pivot_bearing_length_mm")

# Khurmi Table 6.4, stepped shaft with a shoulder fillet in bending, the
# bracketing rows D/d 3.00 and 6.00 and columns r/d 0.24 and 0.28.
KT_TABLE_6_4 = {3.00: {0.24: 1.38, 0.28: 1.34}, 6.00: {0.24: 1.41, 0.28: 1.35}}


def kt_boss():
    """Kt at the boss-to-plate step by double linear interpolation in Table 6.4."""
    dd, rd = BOSS_L / T, FILLET_R / T
    if not (3.00 <= dd <= 6.00 and 0.24 <= rd <= 0.28):
        raise ValueError(f"D/d {dd:.2f}, r/d {rd:.3f} outside the transcribed rows; transcribe more of Table 6.4")
    at = {row: cols[0.24] + (cols[0.28] - cols[0.24]) * (rd - 0.24) / 0.04 for row, cols in KT_TABLE_6_4.items()}
    return dd, rd, at, at[3.00] + (at[6.00] - at[3.00]) * (dd - 3.00) / 3.00
L, W, T = (spec(f"rotor.hammer_{k}_mm") for k in ("length", "width", "thickness"))
EDGE = spec("rotor.hammer_pivot_edge_distance_mm")
PIN_R = spec("rotor.pin_circle_radius_mm")
EYE_R = spec("rotor.hammer_eye_bore_mm") / 2
OMEGA = 2 * math.pi * spec("rotor.speed_rpm") / 60
P_PIVOT = spec("rotor.pivot_load_N")
P_TIP = P_PIVOT * 52.5 / 120.0                  # SIMULATION.md fold-back bound
X_TIP = L - EDGE                                # tip face x
TIP_PATCH = 5.0
Z_MOD = T * W ** 2 / 6


def outboard_tension(x):
    """Centrifugal force of the plain bar outboard of section x, N."""
    length = X_TIP - x
    mass = RHO * length * W * T
    return mass * OMEGA ** 2 * (PIN_R + x + length / 2) / 1000


X_REF1, X_REF2 = 60.0, 30.0
S_REF1 = outboard_tension(X_REF1) / (W * T)
M_REF2 = P_TIP * (X_TIP - TIP_PATCH / 2 - X_REF2)
S_REF2 = outboard_tension(X_REF2) / (W * T) + M_REF2 / Z_MOD
S_FOLD = P_TIP * (X_TIP) / Z_MOD                # SIMULATION.md's hand check at the pin

bar = "=" * 78
print(bar)
print("  S2.  SWING HAMMER, STATIC STRESS   quadratic tets, validated in S0")
print(bar)
print(f"  omega {OMEGA:.1f} rad/s; published pivot load {P_PIVOT} N; fold-back tip force {P_TIP:.0f} N")
print(f"  HAND LC1 at x = {X_REF1:.0f}: outboard tension {outboard_tension(X_REF1):.0f} N / {W * T:.0f} mm2 "
      f"= {S_REF1:.2f} MPa")
print(f"  HAND LC2 at x = {X_REF2:.0f}: {outboard_tension(X_REF2):.0f} N / {W * T:.0f} + "
      f"{M_REF2 / 1000:.1f} N.m / {Z_MOD:.0f} = {S_REF2:.1f} MPa")
print(f"  SIMULATION.md hand at the pin: M = {P_TIP:.0f} x {X_TIP:.0f} = {P_TIP * X_TIP / 1000:.0f} N.m, "
      f"sigma = {S_FOLD:.1f} MPa, {SIGMA_Y / S_FOLD:.2f}x to {SIGMA_Y:.0f}")
print()


def run(char_len, with_tip):
    from skfem import Basis, ElementTetP2, ElementVector, LinearForm, MeshTet, asm, condense
    from skfem import solve as sk_solve
    from skfem.helpers import sym_grad
    from skfem.models.elasticity import lame_parameters, linear_elasticity, linear_stress

    pts, tets = mesh_step(EXPORTS / "hammer.step", char_len)
    m = MeshTet(pts.T.astype(float), tets.T.astype(np.int64))
    basis = Basis(m, ElementVector(ElementTetP2()))
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), basis)

    @LinearForm
    def centrifugal(v, w):
        return RHO * OMEGA ** 2 * (PIN_R + w.x[0]) / 1000 * v[0]

    f = asm(centrifugal, basis)
    x, y, z = basis.doflocs
    idx = np.arange(basis.N)
    comp = idx % 3
    r_eye = np.hypot(x, y)
    on_bore = (r_eye < EYE_R + 0.2)
    if with_tip:
        tip = np.where((x > X_TIP - TIP_PATCH) & (comp == 1))[0]
        f[tip] += -P_TIP / tip.size
        fixed = np.where(on_bore)[0]
    else:
        fixed = np.where(on_bore & (x < 0.0))[0]
    u = sk_solve(*condense(K, f, D=fixed))

    sig = linear_stress(lam, mu)(sym_grad(basis.interpolate(u)))
    tr = (sig[0][0] + sig[1][1] + sig[2][2]) / 3.0
    vm = np.sqrt(sum(1.5 * (sig[i][j] - (tr if i == j else 0.0)) ** 2 for i in range(3) for j in range(3)))
    vm_e = np.asarray(vm.mean(axis=1))
    cent = pts[tets].mean(axis=1)
    peak, p99 = summarise(vm_e, element_volumes(pts, tets))
    x_ref = X_REF2 if with_tip else X_REF1
    band = np.abs(cent[:, 0] - x_ref) < 2.0
    ref = float(vm_e[band].max()) if with_tip else float(np.average(vm_e[band], weights=element_volumes(pts, tets)[band]))
    return {"elems": len(tets), "peak": peak, "at": cent[int(np.argmax(vm_e))], "ref": ref,
            "field": (pts, tets, vm_e)}


checks = []
summary = {"sigma_y_MPa": SIGMA_Y}
for label, with_tip, hand in (("LC1 centrifugal", False, S_REF1), ("LC2 centrifugal + fold-back tip", True, S_REF2)):
    print(f"  {label}")
    print(f"  {'mesh mm':>8}{'elems':>9}{'peak MPa':>10}{'at x':>8}{'at y':>7}{'ref MPa':>10}{'ref/hand':>10}")
    res = []
    MESHES = (3.0, 2.0)
    for cl in MESHES:
        r_ = run(cl, with_tip)
        res.append(r_)
        print(f"  {cl:>8.1f}{r_['elems']:>9,}{r_['peak']:>10.1f}{r_['at'][0]:>8.1f}{r_['at'][1]:>7.1f}"
              f"{r_['ref']:>10.2f}{r_['ref'] / hand:>9.3f}x")
    coarse, fine = res
    # Both meshes are recorded, so a convergence figure reads the record.
    summary[("LC2" if with_tip else "LC1") + "_mesh"] = [
        {"cl_mm": cl, "elems": r_["elems"], "peak_MPa": float(r_["peak"]), "ref_MPa": float(r_["ref"])}
        for cl, r_ in zip(MESHES, res)]
    # The hammer is a flat bar in its local xy turning about a pivot on the rotor
    # axis, so its local z, the 6 mm thickness, runs ALONG that axis, which is
    # machine Y. The bar then lies along machine X, which is one real phase of
    # its swing, and the picture shares the other three studies' isometric.
    save_field("S2_hammer_" + ("LC2" if with_tip else "LC1"), *fine["field"], f"S2 hammer, {label}, 2 mm mesh",
               to_machine=LOCAL_Z_ALONG_ROTOR)
    ref_change = abs(fine["ref"] - coarse["ref"]) / coarse["ref"]
    peak_change = abs(fine["peak"] - coarse["peak"]) / coarse["peak"]
    r_peak = math.hypot(fine["at"][0], fine["at"][1])
    boss_r = spec("rotor.pivot_boss_od_mm") / 2
    where = ("at the restrained eye bore" if r_peak < EYE_R + 2 else
             f"at the boss-to-plate corner, R{FILLET_R} fillet" if r_peak < boss_r + 3 else "in the bar")
    print(f"    reference {fine['ref']:.2f} MPa against hand {hand:.2f}, {fine['ref'] / hand:.3f}x, "
          f"{ref_change * 100:.1f} percent between meshes")
    print(f"    peak {fine['peak']:.1f} MPa at ({fine['at'][0]:.1f}, {fine['at'][1]:.1f}), "
          f"{where}, {peak_change * 100:.1f} percent between meshes")
    checks.append((f"{label}: reference section within 10 percent of hand", abs(fine["ref"] / hand - 1) <= 0.10))
    checks.append((f"{label}: reference section converged under 5 percent", ref_change <= 0.05))
    if with_tip:
        fos_ref = SIGMA_Y / fine["ref"]
        x_boss = boss_r
        s_boss = outboard_tension(x_boss) / (W * T) + P_TIP * (X_TIP - TIP_PATCH / 2 - x_boss) / Z_MOD
        dd, rd, at, kt = kt_boss()
        s_peak_hand = kt * s_boss
        print(f"    against {SIGMA_Y:.0f} MPa: reference section {fos_ref:.2f}x.")
        print(f"    BOSS CORNER, hand: plate meets the boss at x = {x_boss:.0f} mm, nominal {s_boss:.1f} MPa.")
        print(f"      Khurmi Table 6.4, D/d = {BOSS_L:.0f}/{T:.0f} = {dd:.2f}, r/d = {FILLET_R}/{T:.0f} = {rd:.3f}")
        print(f"        D/d    r/d 0.24  r/d 0.28  at r/d {rd:.3f}")
        for row, cols in KT_TABLE_6_4.items():
            print(f"        {row:4.2f}   {cols[0.24]:7.2f}  {cols[0.28]:8.2f}  {at[row]:10.3f}")
        print(f"      Kt at D/d {dd:.2f} = {kt:.3f};  Kt x nominal = {s_peak_hand:.1f} MPa")
        print(f"      Fe E 400 ({SIGMA_Y:.0f} MPa): {SIGMA_Y / s_peak_hand:.2f}x   "
              f"Fe 410 ({SIGMA_Y_FE410:.0f} MPa): {SIGMA_Y_FE410 / s_peak_hand:.2f}x, which is why it was not chosen")
        print(f"      FE peak with the R{FILLET_R} fillet modelled: {fine['peak']:.1f} MPa, "
              f"{fine['peak'] / s_peak_hand:.2f}x the hand Kt value")
        checks.append((f"{label}: filleted boss section, Kt x nominal below yield", SIGMA_Y / s_peak_hand >= 1.0))
        summary.update(LC2_ref_MPa=fine["ref"], LC2_hand_MPa=hand, LC2_ratio=fine["ref"] / hand,
                       boss_nominal_MPa=s_boss, kt=kt, boss_hand_peak_MPa=s_peak_hand,
                       fos_boss_hand=SIGMA_Y / s_peak_hand, fos_boss_fe410=SIGMA_Y_FE410 / s_peak_hand,
                       boss_fe_peak_MPa=fine["peak"], fos_boss_fe=SIGMA_Y / fine["peak"], fos_ref=fos_ref)
        checks.append((f"{label}: reference section below yield", fos_ref >= 1.0))
    else:
        summary.update(LC1_ref_MPa=fine["ref"], LC1_hand_MPa=hand, LC1_ratio=fine["ref"] / hand)
    print()
save_summary("S2_hammer", passed=all(ok for _, ok in checks), **summary)
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
