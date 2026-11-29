# CAD resources: where detail comes from without modelling it by hand

Compiled 2026-11-29 for the ICMEM detail pass. Rule unchanged: `02-SPEC/params.json` sets every
dimension; a library or vendor part is used only at the size the calculations chose.

## Installed in `.venv` (recreated 2026-11-29 from `requirements.txt` + `bd_warehouse`)

| Library | What it gives us | Where |
|---|---|---|
| build123d 0.11.1 | the code-CAD kernel every script here uses | github.com/gumyr/build123d |
| bd_warehouse | parametric gears (spur, helical), roller-chain sprockets and chain, ISO/ANSI fasteners (bolts, nuts, washers, heat-set inserts), deep-groove and other bearings, pipes, threads, flanges | github.com/gumyr/bd_warehouse |
| scikit-fem, gmsh, meshio | the FE pipeline already used for the studies | (already in requirements) |

## Worth adding if needed

| Tool | Use | Where |
|---|---|---|
| py_gearworks | involute gears with proper root fillets, helical and bevel | github.com/GarryBGoode/py_gearworks |
| ocp_vscode / Yet Another CAD Viewer | interactive viewing of build123d models | github.com/bernhard-42/vscode-ocp-cad-viewer, github.com/yeicor-3d/yet-another-cad-viewer |
| partcad | package manager for published part repositories | github.com/partcad/partcad |
| awesome-cadquery | curated index of CadQuery/build123d libraries | github.com/CadQuery/awesome-cadquery |

## Rendering (headless)

Blender 5.3 (`/Applications/Blender.app`, installed 2026-11-29 via Homebrew). Run as
`Blender -b -P script.py`: imports glTF/STL exported by build123d, assigns materials, renders with Cycles.
This is the route to SolidWorks/PhotoView-style images without a GUI.

## Vendor and catalogue CAD (STEP downloads, free account usually needed)

| Source | For | Note |
|---|---|---|
| McMaster-Carr | bolts, keys, bushings, pillow blocks, belts | STEP per part; also inside Fusion (Insert > McMaster-Carr) |
| CADENAS PARTcommunity / TraceParts | NTN and SKF bearings, Tsubaki chain and torque limiters, Gates sheaves | manufacturer-certified models |
| WEG CAD library | the 7.5 kW W22 motor (`wegW22` in the bib) | STEP by frame size, IEC 132M |
| 3D ContentCentral (Dassault) | SolidWorks-native supplier parts | free login |
| GrabCAD library | community models | quality and licence vary; check before use, credit the author |

Anything downloaded goes under `05-CAD/vendor/<supplier>/` with the page saved beside it, as
`06-PAPER/sources/vendor/` does for the report.
