# gfrp-blade-mill

Code and data behind the paper *Composite-Driven Design of a Hammer Mill and Zigzag Air Classifier for
End-of-Life Wind Turbine Blades: Fibre-Bundle Separation, Drive Power and Hammer Containment at 200 kg/h*
(ICMEM 2027).

The machine is a 200 kg/h hammer mill and ten-stage zigzag air classifier for glass-fibre blade composite,
driven by one 11 kW motor through a V-belt, a flat belt, a roller chain, helical and spur gears, and a wire
rope hoist, with a cyclone and bag filter on the classifier air. Every dimension lives in one parameter file,
`02-SPEC/params.json`. The calculation scripts read it and write their checks back; the CAD scripts read the
same keys to build the model; the finite element studies solve the parts the model produces.
`10-ICMEM-2027/METHODS.md` holds the literature query and the hammer-drag derivation the paper points to.

## Layout

| Folder | Holds |
|---|---|
| `02-SPEC/params.json` | The parameter file. Each key carries its value, unit, status and source. |
| `03-CALCULATIONS/` | One hand calculation per machine element: a Markdown write-up and a script in `scripts/`. `run_all.py` runs all 37 scripts in power-flow order and writes `CALC-BOOK.md`; `checks/` holds each script's checks as (label, value, allowable, ratio). `sensitivity.py` moves the uncertain inputs across their bands. |
| `04-MATERIALS/mse/` | The materials studies (hammer material, fibre liberation, reliability, grinding energy, cost risk, blade waste). Outputs in `out/`. |
| `05-CAD/scripts/` | The parametric model (build123d). `assembly.py` builds the rotor, `machine_assembly.py` the machine and reports clashes. `blender_render.py` makes the renders. |
| `05-CAD/studies/` | Finite element studies (Gmsh + scikit-fem), each against a closed-form or hand result. `S0` and `S0b` validate the solver; `SIMULATION.md` describes them all. |
| `05-CAD/exports/` | Committed: the renders, the study and part JSONs, the STEP parts the FE studies mesh, and the six FE fields (`.vtu`) Fig. 7 is drawn from. The rest (other STEP files, meshes, drawings) is regenerated. |
| `05-CAD/pricing/` | The cost model and the catalogue prices it cites. |
| `06-PAPER/figures/`, `01-PROPOSAL/figures/` | Figure generators shared with the course report. |
| `10-ICMEM-2027/figures/` | `build_figures.py` assembles the paper's figures. `panels.py` draws the plot panels at the size they are printed: it runs each source script up to where that script starts drawing and plots the numbers it computed, so no design number is recomputed. |
| `_assets/plotstyle.py` | Shared plot style. |

## Paper figures and tables

| Paper | File | Made by |
|---|---|---|
| Fig. 1 | `fig1_context.png` | `panels.py`, data from `01-PROPOSAL/figures/fig_context.py` and `04-MATERIALS/mse/t9_blade_waste.py` |
| Fig. 2 | `fig5_material_results.png` | `panels.py`, data from `04-MATERIALS/mse/t3_liberation.py`, `t1_hammer_material.py`; (d) Cheng et al.'s means and `03-CALCULATIONS/scripts/power_envelope.py` |
| Fig. 3 | `fig_classifier.png` | `10-ICMEM-2027/figures/fig_classifier.py`, from `classifier_partition.py`, `classifier_lineup.py` and the Kaas et al. data in `06-PAPER/sources/classifier/kaas-2024-data/` (CC BY 4.0) |
| Fig. 4 | `fig2_machine.png` | `05-CAD/exports/render/render_set.sh` (Blender), then `build_figures.py` |
| Fig. 5 | `fig4_drives.png` | `panels.py`, data from `06-PAPER/figures/fig_drivetrain_map.py`; two renders |
| Fig. 6 | `fig6_findings.png` | `panels.py`: bearing minimum loads from `03-CALCULATIONS/scripts/_min_load.py`, `06-PAPER/figures/fig_clutch.py`, `fig_chain_selection.py` |
| Fig. 7 | `fig7a_fe_grid.png` | `panels.py`, the `.vtu` fields written by `05-CAD/studies/S1`, `S2`, `R1`, `G1`, `D2`, `S3` |
| Fig. 8 | `fig7b_pairs.png` | `panels.py`, data from `04-MATERIALS/mse/t6_hand_error.py` |
| Fig. 9 | `fig8_sensitivity_frame.png` | `03-CALCULATIONS/sensitivity.py`, `05-CAD/studies/S5_frame_lightening.py` |
| Table 1 | composite to specification | `classifier_partition.py`, `power_envelope.py`, `containment.py` (S5), `nip_contact.py` |
| Table 2 | installed power | Shuaib and Mativenga 2016, Table 3; `power_envelope.py` |
| Table 3 | drive selections | `v_belt.py`, `flat_belt.py`, `chain.py`, `helical_gear.py`, `spur_gear.py`, `wire_rope.py` |
| Table 4 | hand against FE | the study JSONs in `05-CAD/exports/studies/` |

## Running it

Python 3.13.

```sh
python -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python 03-CALCULATIONS/run_all.py          # all hand calculations, about 15 s
.venv/bin/python 05-CAD/studies/S1_rotor_shaft.py    # any one FE study

.venv/bin/python 10-ICMEM-2027/figures/build_figures.py # eight of the nine figures
.venv/bin/python 10-ICMEM-2027/figures/fig_classifier.py # the classifier figure
```

After a change to the model, rebuild in this order: the part scripts, `assembly.py`,
`machine_assembly.py` (must report no clashes), `export_render_meshes.py`, `render_set.sh`
(Blender 5.3, about 25 minutes; set `B=` at its top to your Blender), then `build_figures.py`.
`frame.py` takes more than ten minutes. `ross-rotordynamics` prints a REFPROP warning on import;
it is harmless. `t5_grinding_energy.py` also needs `pymc` and `arviz` (5.28 was used, seed 7); its output, including the samples Fig. 3 draws, is committed.
The figures use the STIX Two Text font; without it they fall back to another serif and look
slightly different from the paper's.

## Notes on the text

The comments and write-ups were kept as written during the design. They cite the project's working
records by name (OPEN-QUESTIONS item numbers, SPRINT-PLAN, DECISIONS, the rule book, the course
briefs), which are not part of this repository. They explain why a decision was made; nothing here
reads them.

## Credits

Designed as a Machine Design 2 course project by J. S. R. Benito, J. R. Ilio, K. C. P. Medina,
M. C. Mendoza, J. L. V. Montemayor and J. P. P. Velasco, with Dr. J. P. Honra as adviser.
`04-MATERIALS/mse/_halpin_tsai.py` is taken from the author's `pla-mwcnt-uq` package.

## License

MIT. See `LICENSE`.
