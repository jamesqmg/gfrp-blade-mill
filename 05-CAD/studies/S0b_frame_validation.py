"""S0b: does the beam-frame solver give the right answer on known cases?

Same principle as S0 and for the same reason: S4's whole value is a finite
element result checked against a hand calculation, and that is worth nothing
if the solver is wrong. S0 validated the SOLID harness. This validates the
BEAM one, which is what S4 actually uses.

THREE CASES, each with a closed-form answer:

  A  cantilever tip deflection      delta = P L^3 / (3 E I)
  B  simply supported, central load delta = P L^3 / (48 E I)
     and                            M     = P L / 4
  C  cantilever first bending mode  f1 = (1.875^2 / 2 pi) sqrt(EI / (m L^4))

Run:  .venv/bin/python 05-CAD/studies/S0b_frame_validation.py
"""
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent
                       / "scripts"))
from _frame_fea import Frame, section_properties

E, NU, RHO = 200_000.0, 0.3, 7.85e-6
OUTER, WALL = 75.0, 5.0
SEC = section_properties(OUTER, WALL)
I, A = SEC["Iy"], SEC["A"]
L = 2000.0
P = 5000.0
N_EL = 10

bar = "=" * 74
print(bar)
print("  S0b.  BEAM-FRAME SOLVER VALIDATION")
print("  S4 uses this solver, so it is checked before S4 is believed.")
print(bar)
print()
print(f"  member {OUTER:.0f} x {OUTER:.0f} x {WALL:.0f} SHS, "
      f"A = {A:,.0f} mm2, I = {I:,.0f} mm4")
print(f"  span {L:.0f} mm in {N_EL} elements, load {P:.0f} N, "
      f"E {E/1000:.0f} GPa")
print()


def chain(fr, n=N_EL):
    for i in range(n):
        fr.member((L * i / n, 0, 0), (L * (i + 1) / n, 0, 0), OUTER, WALL)
    return fr


results = []

# ── A. Cantilever tip deflection ──────────────────────────────────────────
fr = chain(Frame(E, NU, RHO))
tip = fr.node((L, 0, 0))
fr.solve(fixed_nodes=[fr.node((0, 0, 0))], loads={tip: (0, 0, -P)})
d_fe = abs(fr.u[6 * tip + 2])
d_hand = P * L ** 3 / (3 * E * I)
results.append(("A  cantilever tip deflection, mm", d_fe, d_hand))

# ── B. Simply supported, central point load ───────────────────────────────
fr = chain(Frame(E, NU, RHO))
mid = fr.node((L / 2, 0, 0))
n0, n1 = fr.node((0, 0, 0)), fr.node((L, 0, 0))
K, _ = fr._assemble()
n = len(fr.nodes) * 6
f = np.zeros(n)
f[6 * mid + 2] = -P
free = np.ones(n, dtype=bool)
# Pinned both ends: restrain translations only, leave rotation free.
for nd in (n0, n1):
    free[6 * nd:6 * nd + 3] = False
free[6 * n0 + 3] = False          # one torsional restraint for stability
from scipy.sparse.linalg import spsolve
u = np.zeros(n)
u[free] = spsolve(K[free][:, free], f[free])
fr.u = u
d_fe = abs(u[6 * mid + 2])
d_hand = P * L ** 3 / (48 * E * I)
results.append(("B  simply supported central deflection, mm", d_fe, d_hand))
m_fe = max(s["M_max_Nmm"] for s in fr.member_stresses())
m_hand = P * L / 4
results.append(("B  simply supported central moment, N.mm", m_fe, m_hand))

# ── C. Cantilever first bending frequency ─────────────────────────────────
fr = chain(Frame(E, NU, RHO), n=20)
freqs = fr.modes(fixed_nodes=[fr.node((0, 0, 0))], n_modes=4)
# COMPUTED IN STRICT SI, deliberately, and this is not fussiness. The first
# version of this check was written in the project's mm/N/kg mixture, the
# same mixture the solver assembles in, and it was low by sqrt(1000) = 31.6x.
# The solver had the identical error, so the two agreed to four decimal
# places and the check passed while both were wrong. A validation written in
# the same units as the thing it validates can only catch arithmetic slips,
# never a shared unit convention. This one converts to metres, newtons and
# kilograms first so there is nothing left to share.
E_SI = E * 1e6                      # MPa -> Pa
I_SI = I * 1e-12                    # mm4 -> m4
A_SI = A * 1e-6                     # mm2 -> m2
L_SI = L * 1e-3                     # mm  -> m
RHO_SI = RHO * 1e9                  # kg/mm3 -> kg/m3
mass_per_len = RHO_SI * A_SI        # kg/m
f_hand = (1.875 ** 2 / (2 * math.pi)) * math.sqrt(
    E_SI * I_SI / (mass_per_len * L_SI ** 4))
results.append(("C  cantilever first bending mode, Hz", freqs[0], f_hand))

print(f"  {'case':46}{'FE':>13}{'hand':>13}{'ratio':>9}")
ok_all = True
for label, fe, hand in results:
    ratio = fe / hand
    ok = abs(ratio - 1.0) <= 0.03
    ok_all &= ok
    print(f"  {'PASS' if ok else 'FAIL'} {label:41}{fe:>13.4g}"
          f"{hand:>13.4g}{ratio:>8.4f}x")
print()
print("  Tolerance 3 percent on every case. The beam element is exact for")
print("  case A and B in the absence of shear deformation, so those should")
print("  agree to well within it; the mode shape in case C is approximated by")
print("  a consistent mass matrix on 20 elements and converges from above.")
print()

# Persist the record, added 2026-09-18 for the verification plate (figure slot
# 47). Four matched FE/hand pairs on cases with closed-form answers, which is
# the anchor end of that figure: the parity plot is only meaningful if the
# solver itself has been put on the same axes as an exact result.
import json as _json
_out = (pathlib.Path(__file__).resolve().parents[1] / "exports" / "studies"
        / "S0b_frame_validation.json")
_out.parent.mkdir(parents=True, exist_ok=True)
_out.write_text(_json.dumps({
    "study": "S0b",
    "title": "Beam solver, three closed-form cases",
    "pairs": [{"quantity": label, "unit": label.rsplit(",", 1)[-1].strip(),
               "hand": float(hand), "fe": float(fe)}
              for label, fe, hand in results],
    "passed": bool(ok_all),
}, indent=1))
print(f"  wrote {_out.relative_to(pathlib.Path(__file__).resolve().parents[2])}")

if not ok_all:
    raise SystemExit("  THE BEAM SOLVER IS NOT VALIDATED. Do not run S4.")
print("  BEAM SOLVER VALIDATED. S4 may use it.")
