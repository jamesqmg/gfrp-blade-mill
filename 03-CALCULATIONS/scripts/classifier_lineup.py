"""Classifier line-up check: the stage-cascade model against MEASURED zigzag
partition curves.  written 2026-12-02.

WHY THIS CASE. The plan asked for a published, measured separation of milled
GFRP in an air classifier, with its air speed. The search (Scopus, December 2026) found ONE measured
zigzag separation of hammer-milled GFRP: Palmer (thesis 2009, s. 4.4), whose
mass splits and grade dimensions are used in classifier_partition.py, but whose
air settings were set by valve "empirically" and are NOT reported. So it cannot
test a model that predicts from air speed.

The closest measured case that can: Kaas et al. 2024 [@kaas2024], data CC BY
[@kaas2023data]. Ten partition curves (anode and cathode foil fragments from
five battery cells) in a 120 deg, 10-stage zigzag classifier at 4.7 m/s mean
air, fed between stages 6 and 7, with each particle class's settling velocity
MEASURED in a standpipe. Because the curves are given against measured settling
velocity, this tests the CASCADE (air speed and stages to partition) on its own,
free of any drag law. Non-spherical recyclate in a zigzag classifier: the nearest
thing to our duty with numbers attached. It is foil, not glass fibre.

WHAT IS FITTED AND WHAT IS PREDICTED. One parameter, the stage spread sigma, is
fitted on the five CATHODE curves and then held fixed for the five ANODE curves,
which test it. The cut x50 is predicted, not fitted, on both.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/classifier_lineup.py
"""
import json
import pathlib
import sys

import numpy as np
import openpyxl

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import _classifier_model as cm                                   # noqa: E402
from _checks import check_true, fact, gate                       # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "06-PAPER" / "sources" / "classifier" / "kaas-2024-data"
OUT = ROOT / "03-CALCULATIONS" / "checks" / "classifier_lineup_curves.json"

U_AIR = 4.7            # m/s, Kaas et al. 2024 s. 2
N_STAGES = 10          # Kaas et al. 2024 s. 2
FEED = 6.5             # fed between stages 6 and 7
SIGMA_GRID = np.round(np.arange(0.02, 1.501, 0.01), 2)
CELLS = ("C2", "C3", "P1", "P2", "P6")


def read_curves():
    """{(cell, 'Anode'|'Cathode'): (v array, T array)} from 4_partition_curves.xlsx."""
    wb = openpyxl.load_workbook(DATA / "4_partition_curves.xlsx", data_only=True)
    curves = {}
    for cell in CELLS:
        rows = [r for r in wb[cell].iter_rows(values_only=True)]
        start = next(i for i, r in enumerate(rows) if r[0] == "partition curve") + 2
        for col, name in ((0, "Anode"), (2, "Cathode")):
            pts = [(r[col], r[col + 1]) for r in rows[start:]
                   if isinstance(r[col], (int, float)) and isinstance(r[col + 1], (int, float))]
            v, T = (np.array(x, float) for x in zip(*pts))
            curves[(cell, name)] = (v, T)
    return curves


def read_x50():
    wb = openpyxl.load_workbook(DATA / "5_sep_eff_cut.xlsx", data_only=True)
    rows = [r for r in wb.worksheets[0].iter_rows(values_only=True)]
    x50, kap, block = {}, {}, None
    for r in rows:
        if r[0] == "x50":
            block = x50
        elif r[0] == "κ":
            block = kap
        if block is not None and r[1] in CELLS:
            block[(r[1], "Anode")], block[(r[1], "Cathode")] = float(r[2]), float(r[3])
        if r[0] == "separation efficiency":
            block = None
    return x50, kap


def model(v, sigma):
    return cm.heavy_fraction(v, U_AIR, sigma, N_STAGES, FEED)


def sse(curves, keys, sigma):
    return sum(float(np.sum((model(v, sigma) - T) ** 2)) for v, T in (curves[k] for k in keys))


bar = "=" * 74
print(bar)
print("  CLASSIFIER LINE-UP (K3b): stage cascade against measured zigzag curves")
print(bar)
curves = read_curves()
x50_meas, kap_meas = read_x50()
cath = [k for k in curves if k[1] == "Cathode"]
anod = [k for k in curves if k[1] == "Anode"]
print(f"  Kaas et al. 2024: {len(curves)} measured curves, {U_AIR} m/s, {N_STAGES} stages, "
      f"feed at stage {FEED}")
print()

# ═══ PASS 1. Fit sigma on the cathodes ════════════════════════════════════
costs = [sse(curves, cath, s) for s in SIGMA_GRID]
sigma = float(SIGMA_GRID[int(np.argmin(costs))])
print("1. FIT: ONE PARAMETER, THE STAGE SPREAD, ON THE FIVE CATHODE CURVES")
print("-" * 74)
print(f"  sigma = {sigma:.2f}  (grid {SIGMA_GRID[0]} to {SIGMA_GRID[-1]}, least squares on T)")
print("  sigma is the scatter of the local air speed a particle meets, as a")
print("  fraction of the mean. It lumps turbulence, wall impacts, vortex rolls and")
print("  particle contacts. A spread this wide is the finding: the cascade with")
print("  turbulence alone would be far sharper than any measured zigzag curve.")
print()

# ═══ PASS 2. Hold it and test on the anodes; predict every cut ════════════
v_fine = np.linspace(0.5, 10, 2000)
print("2. TEST: SIGMA HELD, ANODES PREDICTED. CUTS PREDICTED ON ALL TEN")
print("-" * 74)
print(f"  {'curve':<12}{'set':<6}{'x50 meas':>9}{'x50 model':>10}{'err %':>7}"
      f"{'kappa meas':>11}{'kappa model':>12}{'RMS dT':>8}")
rows_out, errs = [], {"fit": [], "test": []}
x50_model, kap_model = cm.cut_and_sharpness(v_fine, model(v_fine, sigma))
for key in sorted(curves):
    v, T = curves[key]
    rms = float(np.sqrt(np.mean((model(v, sigma) - T) ** 2)))
    err = 100 * (x50_model - x50_meas[key]) / x50_meas[key]
    tag = "fit" if key in cath else "test"
    errs[tag].append((err, rms, kap_model - kap_meas[key]))
    rows_out.append({"curve": f"{key[0]} {key[1]}", "set": tag, "x50_measured": x50_meas[key],
                     "x50_model": x50_model, "x50_error_pct": err,
                     "kappa_measured": kap_meas[key], "kappa_model": kap_model, "rms_T": rms})
    print(f"  {key[0] + ' ' + key[1]:<12}{tag:<6}{x50_meas[key]:>9.2f}{x50_model:>10.2f}"
          f"{err:>7.1f}{kap_meas[key]:>11.2f}{kap_model:>12.2f}{rms:>8.3f}")
print()
for tag in ("fit", "test"):
    e = np.array(errs[tag])
    print(f"  {tag:<5} x50 error {e[:, 0].min():+.1f} to {e[:, 0].max():+.1f} %, "
          f"mean |err| {np.abs(e[:, 0]).mean():.1f} %;  RMS dT {e[:, 1].mean():.3f};  "
          f"kappa error {e[:, 2].min():+.2f} to {e[:, 2].max():+.2f}")
x50_ratio = np.array([x50_meas[k] for k in curves]) / U_AIR
print()
print(f"  Measured cut sits at {x50_ratio.min():.2f} to {x50_ratio.max():.2f} of the mean air speed;")
print(f"  the model puts it at {x50_model / U_AIR:.2f}. The authors name false air drawn in at")
print("  the feed opening as the likely reason their stages are under-used; the")
print("  model has no false air in it.")
print()

# ═══ PASS 3. What the spread does to sharpness ═════════════════════════════
print("3. SHARPNESS AGAINST SPREAD, SAME CLASSIFIER")
print("-" * 74)
for s in (0.05, 0.10, 0.20, sigma, 0.80):
    x, k = cm.cut_and_sharpness(v_fine, model(v_fine, s))
    print(f"  sigma {s:4.2f}:  x50 {x:5.2f} m/s,  kappa {k:.3f}")
print(f"  Measured kappa: {min(kap_meas.values()):.2f} to {max(kap_meas.values()):.2f}"
      " (Kaas et al. 2022 quote 0.59 to 0.8 across studies).")
print()

OUT.write_text(json.dumps({"source": "kaas2024 / kaas2023data", "u_air": U_AIR,
                           "n_stages": N_STAGES, "feed_stage": FEED, "sigma_fitted": sigma,
                           "rows": rows_out}, indent=1) + "\n")

print(bar)
test = np.array(errs["test"])
check_true("ten measured curves read from the CC BY data set", len(curves) == 10)
check_true("fitted spread lies inside its grid, not on a bound",
           SIGMA_GRID[0] < sigma < SIGMA_GRID[-1], f"sigma {sigma:.2f}")
check_true("held-out anode curves scored with sigma fixed", len(test) == 5,
           f"RMS dT {test[:, 1].mean():.3f}")
fact("line-up reported, not tuned to pass", True,
     note=f"anode x50 error {test[:, 0].min():+.1f} to {test[:, 0].max():+.1f} %")
print()
print("  FOR params.json:")
print(f"    classifier.zigzag.stage_spread_sigma         {sigma:.2f}")
print(f"    classifier.zigzag.lineup_x50_error_pct       {np.abs(test[:, 0]).mean():.1f} (anodes, mean |err|)")
gate("classifier_lineup", section="C", title="Classifier line-up against measured zigzag data")
