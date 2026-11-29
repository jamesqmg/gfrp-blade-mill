"""S0: does the FEA harness produce the right answer on a problem we can solve by hand?

Written 2026-09-10, BEFORE any of S1 to S4. A finite element result is only
worth the confidence you have in the harness that produced it, and this
project's whole differentiator is checking a result a second way. Checking
S1's shaft against a hand calculation is worth nothing if the solver itself
is wrong, so the solver is checked first, on a case with a closed-form answer.

THE CASE. A 200 x 20 x 20 mm mild steel cantilever, built in at one end,
1,000 N transverse point load at the free end.

    I     = b h^3 / 12       = 13,333.3 mm4
    delta = P L^3 / (3 E I)  = 1.000 mm     Euler-Bernoulli
    sigma = P L c / I        = 150.0 MPa    at the built-in end

Both are exact for a slender beam. This one is L/h = 10, which is stocky
enough that shear deflection adds about 0.8 percent by Timoshenko, so the
finite element answer SHOULD come out slightly above 1.000 mm. A harness
that returns exactly 1.000 would be as suspicious as one that returns 2.

Run:  .venv/bin/python 05-CAD/studies/S0_validation.py
"""
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from build123d import Align, Box, BuildPart, Unit, export_step

from _fea import (element_volumes, mesh_step, solve_linear_elastic,
                  summarise)

L, B, H = 200.0, 20.0, 20.0
P = 1000.0
E, NU = 200_000.0, 0.3
RHO_UNUSED = 0.0

I = B * H ** 3 / 12
DELTA_HAND = P * L ** 3 / (3 * E * I)
SIGMA_HAND = P * L * (H / 2) / I
G = E / (2 * (1 + NU))
DELTA_TIMO = DELTA_HAND + P * L / ((5 / 6) * G * B * H)

bar = "=" * 74
print(bar)
print("  S0.  FEA HARNESS VALIDATION AGAINST A CLOSED-FORM CANTILEVER")
print("  Run before S1 to S4, because checking a study against a hand")
print("  calculation proves nothing if the solver is wrong.")
print(bar)
print()
print(f"  beam {L:.0f} x {B:.0f} x {H:.0f} mm, tip load {P:.0f} N, "
      f"E {E/1000:.0f} GPa, nu {NU}")
print(f"  I = b h^3/12                          {I:>12,.1f} mm4")
print(f"  Euler-Bernoulli  delta = PL^3/3EI     {DELTA_HAND:>12.4f} mm")
print(f"  Timoshenko, adding shear             {DELTA_TIMO:>12.4f} mm")
print(f"  bending stress   sigma = PLc/I        {SIGMA_HAND:>12.2f} MPa")
print()

with BuildPart() as beam:
    Box(L, B, H, align=(Align.MIN, Align.CENTER, Align.CENTER))
step = HERE / "_S0_beam.step"
export_step(beam.part, str(step), unit=Unit.MM)

print(f"  {'mesh mm':>9}{'nodes':>8}{'elems':>9}{'tip mm':>10}{'vs E-B':>9}"
      f"{'peak MPa':>11}{'vs hand':>9}{'p99 MPa':>10}")
results = []
for cl in (8.0, 5.0, 3.5):
    pts, tets = mesh_step(step, cl)
    basis, u, vm, m = solve_linear_elastic(
        pts, tets, E, NU,
        fixed_fn=lambda x: x[0] < 1e-6,
        load_fn=lambda x: np.array([
            np.zeros(x.shape[1:]), np.zeros(x.shape[1:]),
            np.where(x[0] > L - 1e-6, -P / (B * H), 0.0)]))
    nodal = u[basis.nodal_dofs]
    tip_defl = abs(nodal[2][pts[:, 0] > L - 1e-6].mean())
    peak, p99 = summarise(vm, element_volumes(pts, tets))
    results.append((cl, len(pts), len(tets), tip_defl, peak, p99))
    print(f"  {cl:>9.1f}{len(pts):>8,}{len(tets):>9,}{tip_defl:>10.4f}"
          f"{tip_defl/DELTA_HAND:>8.3f}x{peak:>11.1f}{peak/SIGMA_HAND:>8.2f}x"
          f"{p99:>10.1f}")

_, _, _, defl, peak, p99 = results[-1]
print()
print("  READING THE RESULT HONESTLY")
print("-" * 74)
print(f"  DEFLECTION converges to {defl:.4f} mm against Euler-Bernoulli's")
print(f"  {DELTA_HAND:.4f}, agreeing to "
      f"{abs(defl-DELTA_HAND)/DELTA_HAND*100:.2f} percent, and it is stable: the")
print(f"  last two meshes differ by "
      f"{abs(results[-1][3]-results[-2][3])/results[-2][3]*100:.2f} percent.")
print()
print(f"  THE FIRST VERSION OF THIS HARNESS FAILED HERE, and that is what S0")
print(f"  is for. It assembled its own 4-node constant-strain tetrahedra,")
print(f"  which are famously over-stiff in bending, and converged to only")
print(f"  0.95x of the closed-form deflection at 25,000 elements while still")
print(f"  climbing. Every stress in S1 to S4 would have been low by a similar")
print(f"  margin, in the flattering direction, and nothing inside the studies")
print(f"  themselves would have revealed it. ElementTetP2 fixed it.")
print()
print(f"  PEAK STRESS reaches {peak:.1f} MPa against the hand figure of "
      f"{SIGMA_HAND:.1f},")
print(f"  {peak/SIGMA_HAND:.2f}x, approaching it FROM BELOW "
      f"({results[0][4]:.0f} -> {results[1][4]:.0f} -> {results[2][4]:.0f}).")
print(f"  That direction is expected and is not a singularity: stress is")
print(f"  evaluated at element CENTROIDS, which lie inboard of the extreme")
print(f"  fibre, so a coarser mesh samples further from the surface and reads")
print(f"  lower. A singularity does the opposite and grows without limit.")
print()
print(f"  THE 99th PERCENTILE, {p99:.1f} MPa, is NOT comparable to the hand")
print(f"  maximum and this file first got that wrong. It is a bulk measure of")
print(f"  how hard the whole beam works, and most of a cantilever is nowhere")
print(f"  near its root stress. Quote the PEAK against a hand maximum; quote")
print(f"  the percentile to describe the body of the part.")
print()

checks = [
    ("tip deflection within 2 percent of Euler-Bernoulli",
     abs(defl - DELTA_HAND) / DELTA_HAND, 0.02, False),
    ("deflection converged, under 0.5 percent between the last two meshes",
     abs(results[-1][3] - results[-2][3]) / results[-2][3], 0.005, False),
    ("peak stress within 15 percent of the hand figure",
     abs(peak - SIGMA_HAND) / SIGMA_HAND, 0.15, False),
    ("peak stress approaches the hand figure from below, not past it",
     SIGMA_HAND * 1.02, peak, True),
    ("peak stress rises with refinement, as centroid sampling predicts",
     results[-1][4], results[0][4], True),
]
print(bar)
print(f"  {'check':60}{'value':>9}{'allow':>9}{'margin':>9}")
ok_all = True
for label, value, allowable, higher in checks:
    ratio = (value / allowable) if higher else (allowable / value)
    ok = ratio >= 1.0
    ok_all &= ok
    print(f"  {'PASS' if ok else 'FAIL'} {label:55}"
          f"{value:>9.4g}{allowable:>9.4g}{ratio:>8.2f}x")
print()

# Persist the record, added 2026-09-18 for the verification plate (figure slot
# 47). This study already computed matched hand/FE pairs and a three-level mesh
# refinement and then threw both away at exit, so the figure would have had to
# scrape them back out of the text above. Writing them is the same decision
# OPEN-QUESTIONS 50 made for the calculation scripts: record, do not rewrite.
import json as _json
_out = HERE.parent / "exports" / "studies" / "S0_validation.json"
_out.parent.mkdir(parents=True, exist_ok=True)
_out.write_text(_json.dumps({
    "study": "S0",
    "title": "Cantilever, solid quadratic tets",
    "pairs": [
        {"quantity": "tip deflection", "unit": "mm",
         "hand": float(DELTA_HAND), "fe": float(defl)},
        {"quantity": "root bending stress", "unit": "MPa",
         "hand": float(SIGMA_HAND), "fe": float(peak)},
    ],
    "mesh": [{"cl_mm": cl, "nodes": n, "elems": e,
              "tip_mm": float(d), "peak_MPa": float(pk), "p99_MPa": float(p9)}
             for cl, n, e, d, pk, p9 in results],
    "passed": bool(ok_all),
}, indent=1))
print(f"  wrote {_out.relative_to(HERE.parents[1])}")

step.unlink(missing_ok=True)
if not ok_all:
    raise SystemExit("  THE HARNESS IS NOT VALIDATED. Do not run S1 to S4.")
print("  HARNESS VALIDATED. S1 to S4 may use it.")
