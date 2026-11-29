"""K1 pictures for the paper: the slot end only, redrawn from K1's saved fields.

K1_keyway.py draws the whole 180 mm segment, where the slot end is a few
millimetres of a tall picture. This redraws the region round the refined slot
end, seen from above the keyway, without re-solving (K1 takes 2 to 18 minutes).

Run:  .venv/bin/python 05-CAD/studies/K1_zoom.py
"""
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import STUDY_OUT, plot_field  # noqa: E402

import meshio  # noqa: E402

Z_LO, Z_HI, Y_LO = 100.0, 124.0, 10.0      # slot end at z 120, keyway floor at y 17.5

for case in ("bending", "torsion"):
    m = meshio.read(STUDY_OUT / f"K1_keyway_{case}.vtu")
    tets = m.cells_dict["tetra"]
    field = np.asarray(next(iter(m.cell_data_dict.values()))["tetra"], float)
    cent = m.points[tets].mean(axis=1)
    keep = (cent[:, 2] > Z_LO) & (cent[:, 2] < Z_HI) & (cent[:, 1] > Y_LO)
    sub = tets[keep]
    used = np.unique(sub)
    remap = np.full(len(m.points), -1, dtype=np.int64)
    remap[used] = np.arange(used.size)
    # only the kept nodes, or the picture is framed on the whole 180 mm segment
    plot_field(f"K1_keyway_{case}_end", m.points[used], remap[sub], field[keep],
               f"K1 keyway end in {case}", label="max principal / nominal", eye=(0.35, 1.0, 0.25))
    print(f"  -> {STUDY_OUT / f'K1_keyway_{case}_end.png'}  ({keep.sum():,} of {len(tets):,} tets)")

# one panelled figure for the paper, bending left and torsion right
from PIL import Image  # noqa: E402

ims = [Image.open(STUDY_OUT / f"K1_keyway_{c}_end.png").convert("RGB") for c in ("bending", "torsion")]
h = max(i.height for i in ims)
ims = [i.resize((round(i.width * h / i.height), h)) for i in ims]
panel = Image.new("RGB", (sum(i.width for i in ims) + 60, h), "white")
panel.paste(ims[0], (0, 0))
panel.paste(ims[1], (ims[0].width + 60, 0))
panel.save(STUDY_OUT / "K1_keyway_end.png")
print(f"  -> {STUDY_OUT / 'K1_keyway_end.png'}")
