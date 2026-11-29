"""Draw M3's bush pressure profile in the paper's house style, from M3_pivot_pin.json.

M3_pivot_pin.py saves the profile (net force per unit length over d, ten stations
along each of the three bushes); this redraws it without re-solving.

Run:  .venv/bin/python 05-CAD/studies/M3_profile_plot.py
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

OUT = ROOT / "05-CAD" / "exports" / "studies"
d = json.loads((OUT / "M3_pivot_pin.json").read_text())
prof = np.array(d["profile"])
zs = np.linspace(-12.5, 12.5, 11)
zc = (zs[:-1] + zs[1:]) / 2
ps.apply()
fig, ax = plt.subplots(figsize=(6.5, 3.6))
for k, (row, col, mk) in enumerate(zip(prof, (ps.STEEL["800"], ps.STEEL["600"], ps.STEEL["400"]), "osD")):
    ax.plot(zc, row, marker=mk, ms=4, color=col, label=f"gap {k + 1}")
ax.axhline(d["p_uniform"], color=ps.SUB, ls="--", lw=1.0, label=f"uniform, (M.6), {d['p_uniform']:.2f} N/mm$^2$")
ax.axhline(25.0, color=ps.ACCENT, ls=":", lw=1.1, label="Khurmi, lever safety valve, 25 N/mm$^2$")
ax.set_xlim(-12.5, 12.5)
ax.set_ylim(0, 65)
ax.set_xlabel("position along the bush from its centre, mm")
ax.set_ylabel("projected pressure, net force / $d$, N/mm$^2$")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False, fontsize=8.5)
fig.savefig(OUT / "M3_pivot_profile.png", dpi=300, bbox_inches="tight", facecolor="white")
print(f"  -> {OUT / 'M3_pivot_profile.png'}")
