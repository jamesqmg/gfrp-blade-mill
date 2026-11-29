"""Tessellate machine_assembly_render.step into one STL per labelled part, for Blender.

Writes exports/render/meshes/<label>.stl and exports/render/meshes/manifest.json
(label -> module colour key from module_palette.json). The frame's 219 members go
out as one mesh. Geometry is unchanged: this only re-encodes the assembly the
calculations already placed.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python export_render_meshes.py
"""
import json
import pathlib

from build123d import Compound, export_stl, import_step

HERE = pathlib.Path(__file__).resolve().parent
EXPORTS = HERE.parent / "exports"
OUT = EXPORTS / "render" / "meshes"
PALETTE = json.loads((HERE / "module_palette.json").read_text())

OUT.mkdir(parents=True, exist_ok=True)
assembly = import_step(str(EXPORTS / "parts" / "machine_assembly_render.step"))

manifest = {}
for child in assembly.children:
    label = child.label
    module = PALETTE["module"].get(label)
    if module is None:
        raise SystemExit(f"{label!r} has no module in module_palette.json; add it there first")
    shape = child if not child.children else Compound(children=list(child.children))
    path = OUT / f"{label}.stl"
    export_stl(shape, str(path), tolerance=0.15, angular_tolerance=0.15)
    manifest[label] = module
    print(f"  {label:28s} -> {module}")

(OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
print(f"{len(manifest)} meshes in {OUT}")
