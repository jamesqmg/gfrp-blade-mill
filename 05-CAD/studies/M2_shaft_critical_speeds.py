"""M2: first bending critical speeds of the feed-train shafts, beam model against Dunkerley.

WHY. M1 swept the rotor's first bending mode against bearing stiffness. The three
feed-train shafts were never checked at all: the line shaft turns at motor speed,
1,760 rev/min, and carries a sheave, a flat pulley and a sprocket, which is the
combination that puts a shaft's whirl near its running speed.

WHAT. Each shaft as the element files size it: a round solid bar of its
published diameter between two bearings at its published span, simply supported
(the bearings are deep groove ball bearings, which carry no useful moment), with
every sheave, pulley, sprocket and gear as a point mass at its published station.
The masses are measured off the placed solids (machine_manifest.json). Beam
elements with a consistent mass matrix (_frame_fea.py, validated in S0b), 40 per
span, solved for the first bending mode.

The auger shaft is modelled as auger-shaft.md models it, carrying the helical
wheel and the spur pinion; the auger flighting runs on its own tail bearing.

HAND CHECK. Dunkerley: 1/w^2 = 1/w_s^2 + sum 1/w_i^2, w_s = (pi/L)^2 sqrt(EI/rho A)
for the bare shaft simply supported, w_i^2 = k_i / m_i with k_i = 3 E I L / (a^2 b^2)
for a mass at a from one bearing and b from the other. Dunkerley is a LOWER
bound, so the beam model must come out at or above it.

Run:  .venv/bin/python 05-CAD/studies/M2_shaft_critical_speeds.py
"""
import json
import math
import pathlib
import sys

import numpy as np
from scipy.linalg import eigh

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import save_summary  # noqa: E402
from _frame_fea import Frame  # noqa: E402
from _spec import EXPORTS, spec  # noqa: E402

E, NU, RHO = 200_000.0, 0.3, 7.85e-6         # N/mm2, -, kg/mm3
N_EL = 40
MASS = json.loads((EXPORTS / "machine_manifest.json").read_text())["parts"]

SHAFTS = {
    "line shaft": ("lineshaft", [("feed_sheave_ls", "sheave_station_mm"),
                                 ("flat_pulley_driver", "flat_pulley_station_mm"),
                                 ("driver_sprocket", "sprocket_station_mm")]),
    "countershaft": ("countershaft", [("driven_sprocket", "sprocket_station_mm"),
                                      ("torque_limiter", "sprocket_station_mm"),
                                      ("helical_pinion", "pinion_station_mm")]),
    "auger shaft": ("auger_shaft", [("helical_wheel", "gear_station_mm"),
                                    ("spur_pinion", "spur_pinion_station_mm")]),
}


def round_section(d):
    A = math.pi * d ** 2 / 4
    I = math.pi * d ** 4 / 64
    return {"A": A, "Iy": I, "Iz": I, "J": 2 * I}


def beam_first_mode(key, masses):
    d, L = spec(f"{key}.diameter_mm"), spec(f"{key}.bearing_span_mm")
    stations = sorted({0.0, float(L)} | {float(a) for a, _ in masses} |
                      {L * i / N_EL for i in range(N_EL + 1)})
    fr = Frame(E, NU, RHO)
    ids = [fr.node((x, 0.0, 0.0)) for x in stations]
    sec = round_section(d)
    for a, b in zip(ids[:-1], ids[1:]):
        fr.elements.append({"a": a, "b": b, "tag": "shaft", "sec": sec, "outer": d, "wall": d / 2,
                            "L": math.dist(fr.nodes[a], fr.nodes[b])})
    K, M = fr._assemble()
    K, M = K.toarray(), M.toarray()
    for a, kg in masses:
        i = fr.node((a, 0.0, 0.0))
        for c in range(3):
            M[6 * i + c, 6 * i + c] += kg
    n = len(fr.nodes) * 6
    fixed = set()
    for x in (0.0, float(L)):
        i = fr.node((x, 0.0, 0.0))
        fixed |= {6 * i, 6 * i + 1, 6 * i + 2}           # pinned: translations only
    fixed.add(6 * fr.node((0.0, 0.0, 0.0)) + 3)          # and the shaft's spin about its axis
    free = [k for k in range(n) if k not in fixed]
    vals, vecs = eigh(K[np.ix_(free, free)], M[np.ix_(free, free)], subset_by_index=[0, 5])
    f = np.sqrt(1000.0 * np.abs(vals)) / (2 * math.pi)   # K N/mm, M kg: see _frame_fea units note
    full = np.zeros(n)
    full[free] = vecs[:, 0]
    u = full.reshape(-1, 6)
    x = np.array([p[0] for p in fr.nodes])
    shape = np.hypot(u[:, 1], u[:, 2])                    # the pair's two planes are degenerate
    o = np.argsort(x)
    return f, d, L, (x[o], shape[o] / shape.max())


def dunkerley(d, L, masses):
    """SI throughout: E Pa, I m^4, L m, rho A kg/m."""
    Ei, Ii = E * 1e6, math.pi * (d / 1000) ** 4 / 64
    Lm = L / 1000
    rhoA = RHO * 1e9 * math.pi * (d / 1000) ** 2 / 4
    ws = (math.pi / Lm) ** 2 * math.sqrt(Ei * Ii / rhoA)
    inv = 1 / ws ** 2
    terms = [("bare shaft", ws / (2 * math.pi))]
    for a, kg in masses:
        am, bm = a / 1000, Lm - a / 1000
        k = 3 * Ei * Ii * Lm / (am ** 2 * bm ** 2)
        wi = math.sqrt(k / kg)
        inv += 1 / wi ** 2
        terms.append((f"{kg:.2f} kg at {a:.0f} mm", wi / (2 * math.pi)))
    return math.sqrt(1 / inv) / (2 * math.pi), terms


bar = "=" * 78
print(bar)
print("  M2.  FEED-TRAIN SHAFT CRITICAL SPEEDS   beam model against Dunkerley")
print(bar)
summary, checks, plot_rows = {}, [], []
for label, (key, parts) in SHAFTS.items():
    masses = [(float(spec(f"{key}.{st}")), float(MASS[p]["mass_kg"])) for p, st in parts]
    f_fe, d, L, mode = beam_first_mode(key, masses)
    # bending comes in identical pairs in the two planes; the first distinct one
    f1 = float(f_fe[0])
    f_hand, terms = dunkerley(d, L, masses)
    n_run = spec(f"{key}.speed_rpm")
    f_run = n_run / 60
    print(f"  {label}: {d:.0f} mm, span {L:.0f} mm, {n_run:.0f} rev/min ({f_run:.2f} Hz)")
    for name, fi in terms:
        print(f"      Dunkerley term, {name:<22} {fi:>10.1f} Hz")
    print(f"    Dunkerley (lower bound)   {f_hand:>9.1f} Hz = {f_hand*60:>8.0f} rev/min")
    print(f"    beam model, first mode    {f1:>9.1f} Hz = {f1*60:>8.0f} rev/min   "
          f"{f1/f_hand:.3f}x Dunkerley, {f1/f_run:.1f}x running speed")
    tag = key
    plot_rows.append((label, L, masses, mode, f_run, f_hand, f1))
    summary.update({f"{tag}_fe_Hz": f1, f"{tag}_dunkerley_Hz": f_hand, f"{tag}_run_Hz": f_run,
                    f"{tag}_ratio_to_run": f1 / f_run})
    checks.append((f"{label}: beam model at or above Dunkerley, within 15 percent", 1.0 <= f1 / f_hand <= 1.15))
    checks.append((f"{label}: first critical at least 1.3x running speed", f1 / f_run >= 1.3))
    print()
print("  CHECKS")
for name, ok in checks:
    print(f"    {'PASS' if ok else 'FAIL'}  {name}")

# ── the three shafts as a picture, 2026-09-27 ─────────────────────────────
# (a) each shaft's first bending mode along its span, its masses marked;
# (b) running speed, Dunkerley and the beam model on one frequency axis.
import matplotlib                                                  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from _fea import STUDY_OUT                                         # noqa: E402

_fig, (_ax, _bx) = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1.1, 1]})
for i, (lab, L, masses, (x, sh), f_run, f_hand, f1) in enumerate(plot_rows):
    y0 = -1.6 * i
    _ax.plot([0, L], [y0, y0], color="0.75", lw=5, solid_capstyle="butt")
    _ax.plot(x, y0 + 0.9 * sh, color="#2f6690", lw=2)
    for a, kg in masses:
        _ax.plot(a, y0 + 0.9 * np.interp(a, x, sh), "s", color="#b5412c", ms=4 + 2 * math.sqrt(kg))
    _ax.plot([0, L], [y0 - 0.12] * 2, "^", color="k", ms=9)
    _ax.text(0, y0 + 1.05, f"{lab}, {f1:.0f} Hz", fontsize=10)
_ax.set_yticks([])
_ax.set_xlabel("position along the shaft from bearing A, mm")
_ax.set_title("(a) First bending mode, masses as squares", loc="left", fontsize=12, pad=18)
for s_ in ("left", "right", "top"):
    _ax.spines[s_].set_visible(False)
for i, (lab, L, masses, mode, f_run, f_hand, f1) in enumerate(plot_rows):
    _bx.plot([f_run, f1], [i, i], color="0.8", lw=1)
    _bx.plot(f_run, i, "o", color="0.3", ms=8, label="running speed" if i == 0 else None)
    _bx.plot(f_hand, i, "D", color="#9fb8cc", ms=9, mec="#2f6690", label="Dunkerley" if i == 0 else None)
    _bx.plot(f1, i, "s", color="#b5412c", ms=9, label="beam model" if i == 0 else None)
    _bx.text(f1 * 1.2, i, f"{f1 / f_run:.0f}x running", va="center", fontsize=10)
_bx.set_xscale("log")
_bx.set_xlim(1, 3000)
_bx.set_ylim(len(plot_rows) - 0.5, -0.8)
_bx.set_yticks(range(len(plot_rows)), [r[0] for r in plot_rows])
_bx.set_xlabel("frequency, Hz")
_bx.set_title("(b) First critical against running speed", loc="left", fontsize=12, pad=18)
_bx.legend(loc="upper left", fontsize=9, frameon=True, ncol=3)
_fig.tight_layout()
_fig.savefig(STUDY_OUT / "M2_shaft_critical_speeds.png", dpi=220, bbox_inches="tight")
plt.close(_fig)
print(f"  -> {STUDY_OUT / 'M2_shaft_critical_speeds.png'}")
save_summary("M2_shaft_critical_speeds", **summary)
sys.exit(0 if all(ok for _, ok in checks) else 1)
