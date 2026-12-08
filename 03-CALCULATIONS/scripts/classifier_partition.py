"""Zigzag classifier: partition, air speed, stages, channel and fan duty.
written 2026-12-02.  Supersedes flat_belt.py part A.

WHAT CHANGED AND WHY (DECISIONS 2026-12-02, K2). flat_belt.py sized a 763 mm
elutriator at 0.127 m/s to carry a 15 x 500 um FILAMENT over and drop a 75 um
resin grain. Palmer's measured zigzag separation of hammer-milled GFRP through an
8 mm screen (thesis 2009, s. 4.4, Table 4.1 [@palmer2009thesis]) shows the
fibre leaves as resin-bound BUNDLES about 9 mm long and 1 to 1.7 mm wide, and is
collected as the HEAVY product. So this classifier keeps the bundles in the
falling stream and lifts the powder and loose filaments to the cyclone.

THE PARTICLES (mass shares of the mill discharge, each declared):
  bundles, two grades  Palmer Table 4.1, number statistics, lognormal, truncated
                       to his min and max. Thickness NOT measured (particles
                       imaged lying flat): taken as 0.3 to 1.0 of the width.
  chips                Palmer's 'reprocess' grade, 28 wt%, unmeasured: compact
                       pieces 2 to 8 mm, bounded by the 8 mm aperture.
  resin powder         compact grains, lognormal, MASS median 60 um, sigma_g 2.5.
                       No measured powder size from an 8 mm screen exists in the
                       sources; Wang et al. 2025 [@wang2025sieving] (3 mm screen)
                       put at most 35.4 wt% below 150 um. Swept in the
                       sensitivity.
  loose filaments      15 to 17.5 um, NUMBER median 180 um long (Wang et al.:
                       means 130 to 234 um), sigma_g 2.0.
  Composite 70 wt%, fines 30 wt% (Palmer: reprocess 28 + fibre 21 + 21, powder
  30). Fines split half powder, half filaments: declared, swept.
  Bundle density by mixture rule at fibre volume fraction 0.5, swept 0.4 to 0.6.

THE MODEL. _classifier_model.py: orientation-averaged drag [@bagheri2016],
gambler's-ruin cascade, stage spread sigma from the line-up (classifier_lineup.py,
fitted on measured zigzag curves [@kaas2024]). Feed two thirds of the way up the
channel, as Palmer's classifier.

DESIGN RULES, all from Kaas et al. 2022 [@kaas2022]: 120 deg stages; air at
least 2 m/s (the industrial lower limit; 1 m/s is the laboratory one);
specific throughput 5 to 15 t/(m2 h); solids to air at most 2 kg/m3; channel
width to depth b/d at most 1. Air speed chosen for the best Newton separation
efficiency E = R_composite + R_fines - 1 [@wills2016].

FAN. Q dp / (eta_fan eta_mech), the efficiencies flat_belt.py used. dp = the
zigzag channel + the 3 kPa duct allowance classifier_duct.py gates against +
the dust-collection system, 5 to 20 in. of water by the EPA Cost Manual
[@epa2002baghouse], designed at 10 and checked at 20.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/classifier_partition.py
"""
import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import _classifier_model as cm                                   # noqa: E402
from _checks import check, check_true, gate                      # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
OUT = ROOT / "03-CALCULATIONS" / "checks" / "classifier_partition_curves.json"


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


THROUGHPUT = spec("duty.throughput_kg_per_h")                 # 200 kg/h
P_FAN_ALLOC = spec("classifier.fan_power_kW")                 # 1.1 kW, SPEC 37
SIGMA = json.loads((ROOT / "03-CALCULATIONS" / "checks" / "classifier_lineup_curves.json")
                   .read_text())["sigma_fitted"]
from _classifier_population import (DEFAULT, RHO_GLASS, RHO_RESIN,  # noqa: E402
                                  population)

# Kaas et al. 2022 design rules
U_MIN = 2.0               # m/s, industrial lower limit
ST_BAND = (5.0, 15.0)     # t/(m2 h)
ST_DESIGN = 10.0          # mid band
LOAD_MAX = 2.0            # kg solids per m3 air
STAGE_ANGLE = 120.0
DEPTH_MM = 200.0          # channel depth d; width b follows from the area
K_STAGE = 1.5             # loss per stage in velocity heads, declared, swept 0.5 to 3
DP_DUCT = 3000.0          # Pa, the allowance classifier_duct.py checks its ducts against
IN_WC = 249.09            # Pa per inch of water
DP_DUST = (5 * IN_WC, 10 * IN_WC, 20 * IN_WC)   # EPA band; design at 10 in.
ETA_FAN, ETA_MECH = 0.55, 0.95
STAGE_CHOICES = (4, 6, 8, 10, 12)
N_CALIBRATED = 10        # the stage count of the line-up case
U_GRID = np.round(np.arange(0.5, 8.001, 0.05), 3)

def performance(w, m, lab, u, n, sigma=None, bias=1.0):
    """Recoveries at air speed u. bias scales the cut: the line-up found the
    real cut at 0.81 to 0.96 of the model's."""
    T = cm.heavy_fraction(w / bias, u, SIGMA if sigma is None else sigma, n, 2 * n / 3)
    heavy = (lab == "bundle") | (lab == "chip")
    r_comp = float((m * T)[heavy].sum() / m[heavy].sum())
    bund = lab == "bundle"
    r_bund = float((m * T)[bund].sum() / m[bund].sum())
    r_fines = float((m * (1 - T))[~heavy].sum() / m[~heavy].sum())
    heavy_mass = float((m * T).sum())
    purity = float((m * T)[heavy].sum() / heavy_mass)
    return dict(u=u, n=n, R_composite=r_comp, R_bundle=r_bund, R_fines=r_fines,
                purity=purity, E=r_comp + r_fines - 1)


def best_speed(w, m, lab, n, **kw):
    rows = [performance(w, m, lab, u, n, **kw) for u in U_GRID if u >= U_MIN]
    return max(rows, key=lambda r: r["E"])


bar = "=" * 74
print(bar)
print("  ZIGZAG CLASSIFIER: PARTITION, AIR SPEED, STAGES, CHANNEL, FAN (K3, K4)")
print(bar)

# ═══ PASS 0. The old numbers, reproduced ══════════════════════════════════
v_fil_old = cm.stokes_velocity(cm.cylinder_volume_diameter(15e-6, 500e-6), RHO_GLASS, chi=3.0)
v_res_old = cm.stokes_velocity(75e-6, RHO_RESIN)
print("0. THE OLD SINGLE-PARTICLE NUMBERS, REPRODUCED IN THE STOKES LIMIT")
print("-" * 74)
print(f"  15 x 500 um filament, shape factor 3:   {v_fil_old:.4f} m/s   (flat_belt.py 0.0785)")
print(f"  75 um resin grain:                      {v_res_old:.4f} m/s   (flat_belt.py 0.2042)")
vol_f = math.pi / 4 * 15e-6 ** 2 * 500e-6
print(f"  The same filament by the drag law here: "
      f"{float(cm.settling_velocity(500e-6, 15e-6, 15e-6, vol_f, RHO_GLASS)):.4f} m/s")
print()

# ═══ PASS 1. The particles ════════════════════════════════════════════════
w, m, lab = population(DEFAULT)
print("1. SETTLING VELOCITIES OF THE MILL DISCHARGE, BY CLASS (orientation averaged)")
print("-" * 74)
print(f"  {'class':<10}{'mass %':>7}{'w10':>8}{'w50':>8}{'w90':>8}  m/s, mass weighted")
for c in ("bundle", "chip", "powder", "filament"):
    k = lab == c
    order = np.argsort(w[k])
    cum = np.cumsum(m[k][order]) / m[k].sum()
    q = [float(w[k][order][np.searchsorted(cum, x)]) for x in (0.1, 0.5, 0.9)]
    print(f"  {c:<10}{100 * m[k].sum():>7.1f}{q[0]:>8.3f}{q[1]:>8.3f}{q[2]:>8.3f}")
print("  The bundles settle at metres per second, the fines at tenths: a gap of")
print("  about an order of magnitude, which is what a zigzag channel separates.")
print()

# ═══ PASS 2. Air speed and stage count ════════════════════════════════════
print(f"2. AIR SPEED AND STAGES (feed two thirds up, sigma {SIGMA:.2f} from the line-up)")
print("-" * 74)
print(f"  {'stages':>6}{'u, m/s':>8}{'R comp':>8}{'R bundle':>9}{'R fines':>8}{'purity':>8}{'E':>7}")
best = {}
for n in STAGE_CHOICES:
    r = best_speed(w, m, lab, n)
    best[n] = r
    print(f"  {n:>6}{r['u']:>8.2f}{r['R_composite']:>8.3f}{r['R_bundle']:>9.3f}"
          f"{r['R_fines']:>8.3f}{r['purity']:>8.3f}{r['E']:>7.3f}")
N_DES = N_CALIBRATED
U_OPT = best[N_DES]["u"]
U_DES = max(U_MIN, round(U_OPT * 2) / 2)
design = performance(w, m, lab, U_DES, N_DES)
print(f"  Best E at {U_OPT:.2f} m/s; E is flat there and the optimum moves 2.30 to 2.45 m/s")
print("  with the Monte Carlo sample (checked at 6,000 and 12,000 per class, three seeds),")
print(f"  so the design speed is rounded to the nearest 0.5 m/s, a damper setting: {U_DES:.1f} m/s,")
print(f"  E {design['E']:.4f} against {best[N_DES]['E']:.4f} at the optimum.")
print(f"  CHOSEN: {N_DES} stages, the configuration sigma was fitted on (Kaas et al. 2024,")
print(f"  10 stages, 120 deg), at {U_DES:.2f} m/s. Every stage count scores near E = 1 here")
print("  because the bundles and the fines sit a decade apart; fewer stages would be")
print("  an extrapolation of the fitted spread, and Kaas et al. found real channels")
print("  use only 1 to 3.5 of their 10 stages effectively.")
unconstrained = max((performance(w, m, lab, u, N_DES) for u in U_GRID), key=lambda r: r["E"])
print(f"  Without the 2 m/s floor the best speed would be {unconstrained['u']:.2f} m/s, "
      f"E {unconstrained['E']:.3f}.")
w_grid = np.logspace(-2, 1.3, 600)
T_des = cm.heavy_fraction(w_grid, U_DES, SIGMA, N_DES, 2 * N_DES / 3)
w50, kappa = cm.cut_and_sharpness(w_grid, T_des)
print(f"  Predicted cut (settling velocity) {w50:.2f} m/s, sharpness kappa {kappa:.3f}.")
lost = (lab == "bundle")
T_part = cm.heavy_fraction(w, U_DES, SIGMA, N_DES, 2 * N_DES / 3)
lost_mass = float((m * (1 - T_part))[lost].sum() / m[lost].sum())
print(f"  Bundle mass lifted with the fines: {100 * lost_mass:.1f} %; these are the thinnest,")
print("  narrowest bundles, the least useful as reinforcement.")
print("  'Purity' below counts FREE fines in the heavy product only. Resin still bound")
print("  in a bundle, and fines stuck to bundles, are invisible to this model: Palmer's")
print("  fibre grades still carried resin and filler. It is an upper bound.")
print()

# ═══ PASS 3. Channel, loading, height ═════════════════════════════════════
m_dot = THROUGHPUT / 3600
area = THROUGHPUT / 1000 / ST_DESIGN
q_air = U_DES * area
load = m_dot / q_air
if load > LOAD_MAX:
    area = m_dot / (LOAD_MAX * U_DES)
    q_air, load = U_DES * area, LOAD_MAX
width = area / (DEPTH_MM / 1000) * 1000
stage_h = 2 * width          # 120 deg stages with the edges in line: h = 2 b
height = N_DES * stage_h
st = THROUGHPUT / 1000 / area
print("3. CHANNEL AND SOLIDS LOADING (the whole 200 kg/h discharge enters)")
print("-" * 74)
print(f"  area at {ST_DESIGN:.0f} t/(m2 h), mid band:  {area:.4f} m2, "
      f"{width:.0f} x {DEPTH_MM:.0f} mm (b/d {width / DEPTH_MM:.2f})")
print(f"  air flow Q = u A                {q_air:.4f} m3/s  ({q_air * 3600:.0f} m3/h)")
print(f"  solids to air                   {load:.2f} kg/m3 against {LOAD_MAX:.0f} (Kaas 2022)")
print(f"  stage height, 120 deg, edges in line: h = 2 b = {stage_h:.0f} mm; "
      f"channel {height / 1000:.2f} m tall")
print("  The old throat (0.457 m2 at 0.127 m/s) carried 0.20 kg/kg on the fines only;")
print(f"  this channel carries the whole discharge at {load / 1.2:.2f} kg/kg.")
print()

# ═══ PASS 4. Fan duty ═════════════════════════════════════════════════════
dp_stage = K_STAGE * 0.5 * cm.RHO_AIR * U_DES ** 2 * N_DES
dp_lift = load * cm.G * height / 1000
fan = {}
print("4. FAN DUTY AT THE NEW AIR FLOW")
print("-" * 74)
for dp_d in DP_DUST:
    dp = dp_stage + dp_lift + DP_DUCT + dp_d
    fan[dp_d] = (dp, q_air * dp / (ETA_FAN * ETA_MECH))
print(f"  zigzag stages, {K_STAGE} heads each      {dp_stage:7.0f} Pa")
print(f"  suspended solids, upper bound     {dp_lift:7.0f} Pa")
print(f"  ducts, classifier_duct allowance  {DP_DUCT:7.0f} Pa")
for dp_d in DP_DUST:
    dp, pw = fan[dp_d]
    print(f"  dust system {dp_d / IN_WC:4.0f} in. w.c. ({dp_d:5.0f} Pa): total {dp:5.0f} Pa, "
          f"fan {pw / 1000:.3f} kW")
fan_design = fan[DP_DUST[1]][1] / 1000
fan_worst = fan[DP_DUST[2]][1] / 1000
print(f"  DESIGN FAN DUTY {fan_design:.3f} kW (10 in.); {fan_worst:.3f} kW at 20 in.; "
      f"SPEC 37 allows {P_FAN_ALLOC} kW.")
print(f"  The fan must deliver {q_air * 3600:.0f} m3/h at about {fan[DP_DUST[1]][0] / 1000:.1f} kPa:"
      " a radial high-pressure blower, a purchasing requirement.")
print()

# ═══ PASS 5. Sensitivity (K4) ═════════════════════════════════════════════
print(f"5. SENSITIVITY AT THE DESIGN POINT ({U_DES:.2f} m/s, {N_DES} stages)")
print("-" * 74)
cases = [("design", {}, "avg", {}),
         ("orientation: max drag", {}, "slow", {}),
         ("orientation: min drag", {}, "fast", {}),
         ("cut 0.81 of model (line-up)", {}, "avg", {"bias": 0.81}),
         ("sigma 0.30", {}, "avg", {"sigma": 0.30}),
         ("sigma 0.80", {}, "avg", {"sigma": 0.80}),
         ("bundle width x 0.5", {"width_scale": 0.5}, "avg", {}),
         ("bundle thickness 0.15-0.5 W", {"flat": (0.15, 0.5)}, "avg", {}),
         ("powder median 30 um", {"powder_mmd": 30e-6}, "avg", {}),
         ("powder median 150 um", {"powder_mmd": 150e-6}, "avg", {}),
         ("powder is glass, 2550", {"powder_rho": RHO_GLASS}, "avg", {}),
         ("fines 20 % of feed", {"fines": 0.20}, "avg", {}),
         ("fines 40 % of feed", {"fines": 0.40}, "avg", {}),
         ("fines all filaments", {"fines_powder": 0.0}, "avg", {}),
         ("fibre volume 0.4", {"vf": 0.4}, "avg", {}),
         ("fibre volume 0.6", {"vf": 0.6}, "avg", {})]
print(f"  {'case':<30}{'R comp':>8}{'R bundle':>9}{'R fines':>8}{'purity':>8}{'E':>7}")
sens = []
for name, cfg_over, orient, kw in cases:
    ww, mm, ll = population({**DEFAULT, **cfg_over}, orient)
    r = performance(ww, mm, ll, U_DES, N_DES, **kw)
    sens.append({"case": name, **r})
    print(f"  {name:<30}{r['R_composite']:>8.3f}{r['R_bundle']:>9.3f}{r['R_fines']:>8.3f}"
          f"{r['purity']:>8.3f}{r['E']:>7.3f}")
worst = min(sens, key=lambda r: r["E"])
print(f"  Worst case: '{worst['case']}', E {worst['E']:.3f}.")
print()

curve = [performance(w, m, lab, u, N_DES) for u in U_GRID]
edges = np.logspace(-3, 1.5, 61)
hist = {c: np.histogram(w[lab == c], bins=edges, weights=m[lab == c])[0].tolist()
        for c in ("bundle", "chip", "powder", "filament")}
OUT.write_text(json.dumps({"sigma": SIGMA, "n_stages": N_DES, "u_design": U_DES,
                           "u_min": U_MIN, "curve": curve, "sensitivity": sens,
                           "partition": {"w": w_grid.tolist(), "T": T_des.tolist()},
                           "w50": w50, "kappa": kappa,
                           "histogram": {"edges": edges.tolist(), "mass": hist}},
                          indent=1) + "\n")

# ═══ CHECKS ═══════════════════════════════════════════════════════════════
print(bar)
check_true("Stokes limit, shape factor 3, reproduces 0.0785 m/s", abs(v_fil_old - 0.0785) < 1e-4,
           f"{v_fil_old:.4f}")
check_true("Stokes limit reproduces the 0.2042 m/s resin grain", abs(v_res_old - 0.2042) < 1e-4,
           f"{v_res_old:.4f}")
check_true("air speed at or above the 2 m/s industrial floor", U_DES >= U_MIN,
           f"{U_DES:.2f} m/s")
check("solids loading at or below the zigzag limit", load, LOAD_MAX, False, "kg/m3", "Kaas 2022")
check("specific throughput inside 5 to 15 t/(m2 h)", st, ST_BAND[1], False, "t/m2h")
check_true("specific throughput above the band's floor", st >= ST_BAND[0], f"{st:.1f}")
check_true("channel width no more than its depth", width <= DEPTH_MM, f"b/d {width / DEPTH_MM:.2f}")
check("fan duty at 20 in. w.c. within the SPEC 37 allocation", fan_worst * 1000,
      P_FAN_ALLOC * 1000, False, "W")
check_true("composite recovery above 0.9 in every sensitivity case",
           min(r["R_composite"] for r in sens) > 0.9,
           f"min {min(r['R_composite'] for r in sens):.3f}")
print()
print("  FOR params.json (classifier.zigzag unless named):")
for k, v in (("air_velocity_m_s", f"{U_DES:.2f}"), ("n_stages", N_DES),
             ("feed_stage_from_bottom", f"{2 * N_DES / 3:.2f}"), ("stage_angle_deg", STAGE_ANGLE),
             ("channel_width_mm", f"{width:.0f}"), ("channel_depth_mm", f"{DEPTH_MM:.0f}"),
             ("stage_height_mm", f"{stage_h:.0f}"), ("channel_height_mm", f"{height:.0f}"),
             ("cut_settling_velocity_m_s", f"{w50:.2f}"), ("kappa", f"{kappa:.3f}"),
             ("recovery_composite", f"{design['R_composite']:.4f}"),
             ("recovery_bundles", f"{design['R_bundle']:.4f}"),
             ("recovery_fines_to_light", f"{design['R_fines']:.4f}"),
             ("heavy_purity", f"{design['purity']:.4f}"),
             ("separation_efficiency_E", f"{design['E']:.4f}"),
             ("solids_loading_kg_m3", f"{load:.2f}"),
             ("specific_throughput_t_m2h", f"{st:.1f}"),
             ("classifier.air_flow_m3_s", f"{q_air:.4f}"),
             ("classifier.fan_power_derived_kW", f"{fan_design:.3f}"),
             ("fan_power_at_20in_kW", f"{fan_worst:.3f}"),
             ("fan_static_pressure_Pa", f"{fan[DP_DUST[1]][0]:.0f}")):
    print(f"    {k:<36} {v}")
gate("classifier_partition", section="C", title="Zigzag classifier partition and fan duty")
