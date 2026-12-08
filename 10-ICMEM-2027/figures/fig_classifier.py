"""The classifier figure: what the zigzag channel separates, where it runs,
and how far its model sits from measured curves.

Computes no design number. Reads what the calculation scripts wrote:
  03-CALCULATIONS/checks/classifier_partition_curves.json   classifier_partition.py
  03-CALCULATIONS/checks/classifier_lineup_curves.json      classifier_lineup.py
  06-PAPER/sources/classifier/kaas-2024-data/4_partition_curves.xlsx (measured points)
and redraws the model curve of panel (c) with _classifier_model.py at the fitted spread.

Drawn at the TTP text width, 6.69 in. Run after run_all.py:
  .venv/bin/python 10-ICMEM-2027/figures/fig_classifier.py
"""
import json
import pathlib
import sys

import matplotlib.pyplot as plt
import numpy as np
import openpyxl

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parents[1]
CHK = PROJ / "03-CALCULATIONS" / "checks"
sys.path.insert(0, str(PROJ / "03-CALCULATIONS" / "scripts"))
import _classifier_model as cm                                   # noqa: E402

W = 6.69
INK, SUB, ACCENT = "#1f2328", "#57606a", "#a8452a"
STEEL = {"300": "#b7cde0", "500": "#5f8fb4", "700": "#2c6e8f", "900": "#173b52"}
OCHRE, OCHRE_PALE = "#a8741f", "#e9d6b4"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8, "savefig.dpi": 400, "axes.linewidth": 0.6, "mathtext.fontset": "stix",
})

part = json.loads((CHK / "classifier_partition_curves.json").read_text())
line = json.loads((CHK / "classifier_lineup_curves.json").read_text())


def label(ax, s):
    ax.text(-0.02, 1.03, f"({s})", transform=ax.transAxes, ha="right", va="bottom",
            fontsize=9, color=INK)


def panel_a(ax):
    """Mass distribution of settling velocity by class, with the design partition curve."""
    h = part["histogram"]
    e = np.array(h["edges"])
    mid = np.sqrt(e[1:] * e[:-1])
    dlog = np.diff(np.log10(e))
    styles = {"bundle": (STEEL["700"], "Fibre bundles"), "chip": (STEEL["300"], "Chips"),
              "powder": (OCHRE, "Resin powder"), "filament": (OCHRE_PALE, "Loose filaments")}
    bottom = np.zeros_like(mid)
    for c, (col, name) in styles.items():
        dens = np.array(h["mass"][c]) / dlog
        ax.fill_between(mid, bottom, bottom + dens, color=col, lw=0, label=name, step="mid")
        bottom = bottom + dens
    ax.set_xscale("log")
    ax.set_xlim(3e-3, 25)
    ax.set_xlabel("Settling velocity, m/s")
    ax.set_ylabel("Mass per log unit")
    ax.set_yticks([])
    t = ax.twinx()
    t.plot(part["partition"]["w"], part["partition"]["T"], color=INK, lw=1.0,
           label="To heavy product")
    t.axvline(part["w50"], color=ACCENT, lw=0.8, ls="--", label=f"Cut {part['w50']:.2f} m/s")
    t.set_ylim(0, 1.02)
    t.set_ylabel("Fraction to heavy product")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = t.get_legend_handles_labels()
    return h1 + h2, l1 + l2


def panel_b(ax):
    """Recoveries against air speed, the floor and the chosen point."""
    cur = part["curve"]
    u = np.array([r["u"] for r in cur])
    lost_b = 100 * (1 - np.array([r["R_bundle"] for r in cur]))
    lost_f = 100 * (1 - np.array([r["R_fines"] for r in cur]))
    ax.axvspan(u.min(), part["u_min"], color="#eeeeee", lw=0, label="Below 2 m/s floor")
    ax.plot(u, lost_b, color=STEEL["700"], lw=1.1, label="Bundles lost to the air")
    ax.plot(u, lost_f, color=OCHRE, lw=1.1, label="Fines left in the product")
    ud = part["u_design"]
    i = int(np.argmin(np.abs(u - ud)))
    ax.plot([ud], [lost_b[i]], "o", ms=4, color=ACCENT, label=f"Design, {ud:.1f} m/s")
    ax.set_yscale("log")
    ax.set_ylim(1e-2, 100)
    ax.set_xlim(u.min(), u.max())
    ax.set_xlabel("Air speed in the channel, m/s")
    ax.set_ylabel("Mass misplaced, %")
    return ax.get_legend_handles_labels()


def panel_c(ax):
    """Measured zigzag curves (Kaas et al. 2024) against the model at the fitted spread."""
    wb = openpyxl.load_workbook(PROJ / "06-PAPER" / "sources" / "classifier" / "kaas-2024-data"
                                / "4_partition_curves.xlsx", data_only=True)
    u = line["u_air"]
    for cell in ("C2", "C3", "P1", "P2", "P6"):
        rows = list(wb[cell].iter_rows(values_only=True))
        s = next(i for i, r in enumerate(rows) if r[0] == "partition curve") + 2
        for col, fill in ((0, "none"), (2, STEEL["500"])):
            pts = [(r[col], r[col + 1]) for r in rows[s:]
                   if isinstance(r[col], (int, float)) and isinstance(r[col + 1], (int, float))]
            v, T = np.array(pts).T
            ax.plot(v / u, T, "o", ms=2.6, mfc=fill, mec=STEEL["700"], mew=0.5, ls="none")
    x = np.linspace(0.2, 2.0, 400)
    ax.plot(x, cm.heavy_fraction(x * u, u, line["sigma_fitted"], line["n_stages"],
                                 line["feed_stage"]),
            color=INK, lw=1.0)
    ax.plot([], [], "o", ms=2.6, mfc=STEEL["500"], mec=STEEL["700"], ls="none",
            label="Cathodes, fitted")
    ax.plot([], [], "o", ms=2.6, mfc="none", mec=STEEL["700"], ls="none",
            label="Anodes, held out")
    ax.plot([], [], color=INK, lw=1.0, label=f"Model, spread {line['sigma_fitted']:.2f}")
    ax.set_xlim(0.2, 2.0)
    ax.set_ylim(-0.02, 1.02)
    ax.set_xlabel("Settling velocity / air speed")
    ax.set_ylabel("Fraction to heavy product")
    return ax.get_legend_handles_labels()


fig, axes = plt.subplots(1, 3, figsize=(W, 2.1), layout="constrained",
                         gridspec_kw=dict(width_ratios=[1.25, 1, 1], wspace=0.08))
handles, labels = [], []
for a, f, s in zip(axes, (panel_a, panel_b, panel_c), "abc"):
    h, lab = f(a)
    handles += h
    labels += [f"({s}) {x}" if i == 0 else x for i, x in enumerate(lab)]
    label(a, s)
# One key, off the plots (house rule: nothing that names a line sits on it)
fig.legend(handles, labels, loc="outside lower center", ncol=5, frameon=False,
           handlelength=1.4, columnspacing=1.2)
fig.savefig(HERE / "fig_classifier.png", bbox_inches="tight", pad_inches=0.02, facecolor="white")
print("wrote fig_classifier.png")
