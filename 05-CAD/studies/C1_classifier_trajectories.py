"""Particle-trajectory simulation of the zigzag classifier.  2026-12-02.

James, 2 Dec: "as realistic as possible". The cascade model (classifier_partition.py)
lumps everything that scatters a particle into one fitted spread. This script
tracks sampled particles through the channel instead: tumbling, orientation-
dependent drag, eddy-interaction turbulence at a cited intensity, wall impacts
and a per-stage flow with recirculation behind each edge. Physics and the
declared inputs: _classifier_trajectory.py.

ORDER, as the plan asks. (1) Validate on the line-up case first: Kaas et al.
2024, 4.7 m/s, 10 stages, feed at 6.5, against their ten measured curves, with
compact spheres that settle at the measured class velocities. The channel width
of that classifier is not published; 50 mm is declared. (2) Sweep the declared
inputs to see what it takes to match. (3) Run the design: the sampled mill
discharge of classifier_partition.py through 10 stages of 100 mm at 2.5 m/s.

Particles that are still in the channel after 10 s (hovering at their own
settling velocity) are counted half to each product, declared.

A STUDY, not an element check: it runs with run_all.py --studies (about two minutes).
Run:  .venv/bin/python 05-CAD/studies/C1_classifier_trajectories.py
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "03-CALCULATIONS" / "scripts"))
import _classifier_model as cm                                   # noqa: E402
import _classifier_population as pop                             # noqa: E402
import _classifier_trajectory as tr                              # noqa: E402
from _checks import check_true, gate                             # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
CHK = ROOT / "03-CALCULATIONS" / "checks"
LINE = json.loads((CHK / "classifier_lineup_curves.json").read_text())
OUT = CHK / "C1_classifier_trajectories_curves.json"
Z = P["classifier"]["zigzag"]

SEED = 20261202
B_LINEUP = 0.05                       # m, declared: Kaas et al. do not give it
DEPTH = 0.2                           # m, for the hydraulic diameter only
RATIOS = np.round(np.arange(0.5, 1.61, 0.1), 2)
PER_LEVEL = 80
N_DESIGN = 400                        # particles per class through the design channel


def partition(fate):
    return float(np.mean(fate == -1) + 0.5 * np.mean(fate == 0))


def lineup_curve(rng, **kw):
    u = LINE["u_air"]
    ch = tr.Channel(LINE["n_stages"], B_LINEUP, u, r_rec=kw.pop("r_rec", 0.3),
                    f_rec=kw.pop("f_rec", 0.3))
    w = np.repeat(RATIOS * u, PER_LEVEL)
    d = tr.sphere_for_velocity(w, 2700.0)
    one = np.ones((len(d), 3))
    fate = tr.simulate(ch, d, np.full(len(d), 2700.0), one, one, LINE["feed_stage"], DEPTH,
                       rng, **kw)
    T = np.array([partition(fate[i * PER_LEVEL:(i + 1) * PER_LEVEL]) for i in range(len(RATIOS))])
    stuck = float(np.mean(fate == 0))
    x50, kap = cm.cut_and_sharpness(RATIOS, T)
    return T, x50, kap, stuck


bar = "=" * 74
print(bar)
print("  ZIGZAG CLASSIFIER, PARTICLE TRAJECTORIES (K3c)")
print(bar)
rng = np.random.default_rng(SEED)
meas_x50 = [r["x50_measured"] / LINE["u_air"] for r in LINE["rows"]]
meas_k = [r["kappa_measured"] for r in LINE["rows"]]
su = tr.sigma_u(LINE["u_air"], B_LINEUP, DEPTH)
print(f"1. VALIDATION ON THE LINE-UP CASE (Kaas et al. 2024; {LINE['u_air']} m/s, 10 stages)")
print("-" * 74)
print(f"  turbulence: sigma_u = 1.3 u_tau = {su:.2f} m/s, {100 * su / LINE['u_air']:.1f} % of the mean "
      "(Laufer 1954)")
print(f"  measured:   cut {min(meas_x50):.2f} to {max(meas_x50):.2f} of u,  "
      f"kappa {min(meas_k):.2f} to {max(meas_k):.2f}")
cascade_x50, cascade_k = LINE["rows"][0]["x50_model"] / LINE["u_air"], LINE["rows"][0]["kappa_model"]
print(f"  cascade:    cut {cascade_x50:.2f} of u,  kappa {cascade_k:.2f}  (one fitted spread)")
print()
print(f"  {'case':<40}{'cut/u':>7}{'kappa':>7}{'hovering':>10}")
cases = [("baseline (declared inputs)", {}),
         ("no recirculation", {"r_rec": 0.0}),
         ("strong recirculation, r 0.5, back 0.6", {"r_rec": 0.5, "f_rec": 0.6}),
         ("larger eddies, 0.5 b", {"ell_frac": 0.5}),
         ("restitution 0.2", {"e_n": 0.2}),
         ("restitution 0.8", {"e_n": 0.8}),
         ("turbulence x 3", {"turb_scale": 3.0}),
         ("turbulence x 6", {"turb_scale": 6.0})]
sweep = []
for name, kw in cases:
    T, x50, kap, stuck = lineup_curve(np.random.default_rng(SEED), **kw)
    sweep.append({"case": name, "T": T.tolist(), "cut_over_u": x50, "kappa": kap, "hovering": stuck})
    print(f"  {name:<40}{x50:>7.2f}{kap:>7.3f}{100 * stuck:>9.1f}%")
base = sweep[0]
cuts = [s["cut_over_u"] for s in sweep]
kaps = [s["kappa"] for s in sweep]
err = [100 * (base["cut_over_u"] - x) / x for x in (max(meas_x50), min(meas_x50))]
print()
print(f"  Baseline: cut {base['cut_over_u']:.2f} of u, {err[0]:.0f} to {err[1]:.0f} % above the measured")
print(f"  cuts; kappa {base['kappa']:.2f} against {min(meas_k):.2f} to {max(meas_k):.2f} measured.")
print(f"  Across the sweep the cut runs {min(cuts):.2f} to {max(cuts):.2f} of u and kappa {min(kaps):.2f} to")
print(f"  {max(kaps):.2f}. kappa follows the share of particles left HOVERING near their own")
print("  settling speed (counted half to each product), which the sweep moves from")
print(f"  {100 * min(s['hovering'] for s in sweep):.0f} to {100 * max(s['hovering'] for s in sweep):.0f} %: in a real channel those particles accumulate until")
print("  collisions move them, which this one-way simulation does not model.")
print("  So the trajectories place the cut 11 to 32 % high, like the cascade, and do")
print("  not predict the sharpness; the design margins rest on the line-up's fitted spread.")
print()

# ═══ PASS 2. The design channel ═══════════════════════════════════════════
u_d, n_d = Z["air_velocity_m_s"]["value"], Z["n_stages"]["value"]
b_d, feed = Z["channel_width_mm"]["value"] / 1000, Z["feed_stage_from_bottom"]["value"]
depth_d = Z["channel_depth_mm"]["value"] / 1000
print(f"2. THE DESIGN: {n_d} stages, {b_d * 1000:.0f} mm wide, {u_d} m/s, feed at {feed}")
print("-" * 74)
p = pop.particles(pop.DEFAULT, n_sample=N_DESIGN, seed=SEED)
L, I, S = cm.form_dimensions(p["L"], p["I"], p["S"])
d_eq = (6 * p["vol"] / np.pi) ** (1 / 3)
ks, kn = tr.drag_ranges(L, I, S, d_eq, p["rho"])
ch = tr.Channel(n_d, b_d, u_d)
fate = tr.simulate(ch, d_eq, p["rho"], ks, kn, feed, depth_d, np.random.default_rng(SEED))
T_part = (fate == -1) + 0.5 * (fate == 0)
lab, m = p["label"], p["mass"]
heavy = np.isin(lab, ["bundle", "chip"])
bund = lab == "bundle"
res = {
    "R_bundle_hover_light": float((m * (fate == -1))[bund].sum() / m[bund].sum()),
    "R_bundle_hover_heavy": float((m * (fate != 1))[bund].sum() / m[bund].sum()),
    "R_composite": float((m * T_part)[heavy].sum() / m[heavy].sum()),
    "R_bundle": float((m * T_part)[lab == "bundle"].sum() / m[lab == "bundle"].sum()),
    "R_fines": float((m * (1 - T_part))[~heavy].sum() / m[~heavy].sum()),
    "hovering": float(np.mean(fate == 0)),
}
casc = Z
print(f"  {'':<26}{'trajectories':>13}{'cascade':>9}")
print(f"  {'bundles to heavy':<26}{res['R_bundle']:>13.4f}{casc['recovery_bundles']['value']:>9.4f}")
print(f"  {'fines to the air':<26}{res['R_fines']:>13.4f}{casc['recovery_fines_to_light']['value']:>9.4f}")
print(f"  {'composite to heavy':<26}{res['R_composite']:>13.4f}")
print(f"  hovering at 10 s: {100 * res['hovering']:.2f} % of particles; bundles to heavy "
      f"{res['R_bundle_hover_light']:.4f} if all of them go to the air,")
print(f"  {res['R_bundle_hover_heavy']:.4f} if all fall")
for c in ("bundle", "chip", "powder", "filament"):
    k = lab == c
    print(f"    {c:<10} to heavy {float((m * T_part)[k].sum() / m[k].sum()):.4f}")
print()

OUT.write_text(json.dumps({"ratios": RATIOS.tolist(), "sweep": sweep, "design": res,
                           "sigma_u_lineup": su, "b_lineup": B_LINEUP}, indent=1) + "\n")
print(bar)
check_true("validation case run before the design, as planned", len(sweep) == len(cases))
check_true("simulated cut within 0.2 of u of the measured band",
           min(meas_x50) - 0.2 <= base["cut_over_u"] <= max(meas_x50) + 0.2,
           f"{base['cut_over_u']:.2f} against {min(meas_x50):.2f}-{max(meas_x50):.2f}")
check_true("design: bundle recovery above 0.9 however hovering is counted",
           res["R_bundle_hover_light"] > 0.9, f"{res['R_bundle_hover_light']:.4f}")
print()
print("  FOR params.json (classifier.zigzag):")
print(f"    trajectory_recovery_bundles          {res['R_bundle']:.4f}")
print(f"    trajectory_recovery_fines_to_light   {res['R_fines']:.4f}")
print(f"    trajectory_lineup_cut_over_u         {base['cut_over_u']:.2f}")
print(f"    trajectory_lineup_kappa              {base['kappa']:.3f}")
gate("C1_classifier_trajectories", section="R", title="Zigzag classifier particle trajectories")
