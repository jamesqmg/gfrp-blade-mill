"""Panels drawn at the size they are printed, for the ICMEM MD2 paper.

The course report's figures are drawn 5.5 to 7 in wide; shrunk into a third of a 6.69 in
row their 8 pt lettering prints at 2 to 4 pt. These panels are drawn instead at their
printed size, so text set at 6.5 to 8 pt prints at 6.5 to 8 pt.

No design number is computed here. Each panel runs its source script up to the point
where that script starts drawing (harvest), and plots the variables it has computed.
"""
import contextlib
import io
import json
import pathlib
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from scipy import stats

PROJ = pathlib.Path(__file__).resolve().parents[2]
REP = PROJ / "06-PAPER" / "figures"
MSE = PROJ / "04-MATERIALS" / "mse"
STU = PROJ / "05-CAD" / "exports" / "studies"
for p in (PROJ / "_assets", PROJ / "03-CALCULATIONS" / "scripts", PROJ / "05-CAD" / "scripts",
          MSE, REP):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

INK, SUB, ACCENT = "#1f2328", "#57606a", "#a8452a"
STEEL = {"300": "#b7cde0", "500": "#5f8fb4", "700": "#2c6e8f", "900": "#173b52"}
OCHRE, OCHRE_PALE = "#a8741f", "#e9d6b4"
SMALL = 6.5   # pt, the smallest text any panel prints


def harvest(path, stop):
    """Run a project script up to `stop` (the line where its drawing starts) and return its
    variables. Nothing it prints is shown; a script that ends by raising SystemExit(0) is fine."""
    src = path.read_text()
    if stop not in src:
        raise RuntimeError(f"{path.name} no longer contains {stop!r}; update the cut point")
    ns = {"__name__": "__harvest__", "__file__": str(path)}
    # rc_context: the scripts apply the course report's plot style when they import it,
    # which would otherwise replace the print sizes set by build_figures.
    with contextlib.redirect_stdout(io.StringIO()), plt.rc_context():
        try:
            exec(compile(src[:src.index(stop)], str(path), "exec"), ns)
        except SystemExit as done:
            if done.code:
                raise RuntimeError(f"{path.name} stopped: {done.code}") from done
    plt.close("all")
    return ns


def label(ax, text, x=-0.02):
    ax.text(x, 1.03, f"({text})", transform=ax.transAxes, ha="right", va="bottom", fontsize=8.5)


# ── Fig. 3: the composite's side of the design ───────────────────────────────────────
def length_efficiency(ax):
    t3 = harvest(MSE / "t3_liberation.py", "# ── figure T3a")
    L, eta = np.logspace(-2.3, 1.3, 400), t3["eta_len"]
    lo, mid, hi = t3["lc_lo"], t3["lc_mid"], t3["lc_hi"]
    cut, screen = t3["CUT_UM"] / 1000, t3["SCREEN_MM"]
    ax.fill_between(L, eta(L, hi), eta(L, lo), color=STEEL["300"], lw=0)
    ax.plot(L, eta(L, mid), color=STEEL["900"], lw=1.1)
    # labels sit LEFT of their line, where the curve is clear of them
    for x, y, style, colour, text in ((cut, 0.16, "-", OCHRE, f"cut {cut * 1000:.0f} µm"),
                                      (mid, 0.60, ":", ACCENT, f"$l_c$ {mid:.2f} mm"),
                                      (screen, 0.06, "--", STEEL["700"], f"screen {screen:.0f} mm")):
        ax.axvline(x, color=colour, lw=0.9, ls=style)
        ax.text(x / 1.12, y, text, rotation=90, fontsize=SMALL, color=colour, va="bottom",
                ha="right")
    ax.set_xscale("log")
    ax.set_xlim(L[0], L[-1])
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("fibre length, mm")
    ax.set_ylabel("strength efficiency")
    label(ax, "a")


def interface_strength(ax):
    t3 = harvest(MSE / "t3_liberation.py", "# ── figure T3a")
    ax.axvspan(t3["T_lo"], t3["T_hi"], color=OCHRE_PALE, alpha=0.8, lw=0, zorder=0)
    ax.axvspan(60, 80, facecolor="none", edgecolor=STEEL["500"], hatch="////", lw=0, zorder=1)
    ax.errorbar(t3["IFSS_T"], t3["IFSS"], yerr=t3["IFSS_ERR"], color=STEEL["900"], marker="o",
                ms=3, capsize=1.5, lw=0.9, zorder=3)
    ax.axvline(t3["T_mid"], color=OCHRE, lw=0.9, ls="--", zorder=2)
    ax.text(70, 63, "$T_g$", ha="center", va="bottom", fontsize=SMALL + 0.5, color=STEEL["700"])
    ax.text(t3["T_hi"] - 2, 57, "product", ha="right", fontsize=SMALL, color=OCHRE)
    ax.set_xlim(0, 160)
    ax.set_ylim(0, 62)
    ax.set_xlabel("temperature, °C")
    ax.set_ylabel("interfacial strength, MPa")
    label(ax, "b")


def hammer_life(ax):
    t1 = harvest(MSE / "t1_hammer_material.py", "fig, axes = plt.subplots(2, 1")
    rows, best = t1["rows"], t1["best"]
    for n, r in enumerate(sorted(rows, key=lambda r: r[5])):
        colour = OCHRE if r[0] == best[0] else (STEEL["500"] if r[4] else STEEL["300"])
        ax.barh(n, r[5], color=colour, height=0.66, lw=0)
        ax.text(r[5] + 0.06, n, f"{r[5]:.1f}", va="center", fontsize=SMALL)
    ax.set_yticks(range(len(rows)), [r[0] for r in sorted(rows, key=lambda r: r[5])],
                  fontsize=SMALL)
    ax.tick_params(axis="y", length=0)
    ax.axvline(1, color=INK, lw=0.6)
    ax.text(4.85, 0, "pale: core\ntoo weak", ha="right", va="bottom", fontsize=SMALL, color=SUB)
    ax.set_xlim(0, 4.9)
    ax.set_xlabel("life relative to Fe E 400")
    label(ax, "c", x=-0.04)


# ── Fig. 1: the fleet, its composite, and when it arrives ─────────────────────────────
def _context():
    return harvest(PROJ / "01-PROPOSAL" / "figures" / "fig_context.py", "fig, (axL, axR) = plt.subplots")


def fleet_bars(ax):
    c = _context()
    names, caps = [n for n, _ in c["FLEET"]], [m for _, m in c["FLEET"]]
    ax.bar(range(len(caps)), caps, width=0.7, lw=0,
           color=[ACCENT if n.startswith("Bangui") else STEEL["500"] for n in names])
    ax.set_xticks(range(len(names)), names, rotation=50, ha="right", fontsize=SMALL)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 165)
    ax.set_ylabel("installed capacity, MW")
    ax.text(0.97, 0.95, f"8 plants\n{c['total_mw']:.2f} MW", transform=ax.transAxes, ha="right",
            va="top", fontsize=SMALL)
    label(ax, "a")


def inventory(ax):
    c = _context()
    mill, lo, hi, pipe = c["mill_year"], c["fleet_lo"], c["fleet_hi"], c["pipe_10"]
    ax.plot([mill], [0], "D", ms=4, color=STEEL["700"])
    ax.text(mill * 1.5, 0, f"{mill:,.0f} t", va="center", fontsize=SMALL)
    ax.plot([lo, hi], [1, 1], color=ACCENT, lw=2.4, solid_capstyle="butt")
    ax.text(hi * 1.5, 1, f"{lo:,.0f} to\n{hi:,.0f} t", va="center", fontsize=SMALL, linespacing=1.15)
    ax.plot([pipe], [2], "D", ms=4, color=STEEL["700"])
    ax.text(pipe / 1.5, 2, f"{pipe:,.0f} t", va="center", ha="right", fontsize=SMALL)
    ax.annotate("", (lo, 0.5), (mill, 0.5), arrowprops=dict(arrowstyle="<->", color=SUB, lw=0.6,
                                                             shrinkA=0, shrinkB=0))
    ax.text((mill * lo) ** 0.5, 0.58, f"{lo / mill:.0f} to {hi / mill:.0f} mill-years", ha="center",
            va="bottom", fontsize=SMALL, color=SUB, style="italic")
    ax.set_yticks([0, 1, 2], ["one mill,\none year", "standing\nfleet", "pipeline,\n10% built"],
                  fontsize=SMALL)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(-0.6, 2.6)
    ax.set_xscale("log")
    ax.set_xlim(150, 2e6)
    ax.set_xlabel("blade composite, t")
    label(ax, "b", x=-0.05)


def blade_flow(ax):
    t9 = harvest(MSE / "t9_blade_waste.py", "fig, axes = plt.subplots(2, 1")
    years, per_mill = t9["YEARS"], t9["T_PER_MACHINE"]
    for key, colour, pale, text in (("high", "#6b4f8a", "#d8cfe0", "+ 40 GW offshore"),
                                    ("low", OCHRE, OCHRE_PALE, "+ 5 GW offshore"),
                                    ("existing", STEEL["900"], STEEL["300"], "operating fleet, 442 MW")):
        data = t9["sims"][key]
        ax.fill_between(years, np.percentile(data, 5, axis=0), np.percentile(data, 95, axis=0),
                        color=pale, alpha=0.6, lw=0)
        median = np.median(data, axis=0)
        ax.plot(years, median, color=colour, lw=1.1)
        if key == "existing":   # under its rising arm, where nothing else is drawn
            ax.text(2021, np.percentile(data, 5, axis=0)[years == 2026][0] * 0.45, text,
                    fontsize=SMALL, color=colour, ha="left", va="top")
        else:
            ax.text(2052, median[years == 2052][0] * 1.4, text, fontsize=SMALL, color=colour,
                    ha="center", va="bottom")
    ax.axhline(per_mill, color=ACCENT, lw=0.9, ls="--")
    ax.text(2062, per_mill * 0.85, f"one mill, {per_mill:.0f} t/yr", fontsize=SMALL, color=ACCENT,
            va="top", ha="center")
    ax.set_yscale("log")
    ax.set_ylim(10, 1e5)
    ax.set_xlim(2020, 2075)
    ax.set_xlabel("year")
    ax.set_ylabel("blade composite, t/yr")
    sec = ax.secondary_yaxis("right", functions=(lambda t: t / per_mill, lambda m: m * per_mill))
    sec.set_ylabel("mills needed")
    label(ax, "c")


def _t5():
    """Samples saved by t5_grinding_energy.py (it needs pymc; the figure does not)."""
    return np.load(MSE / "out" / "T5_samples.npz")


def grinding_energy(ax):
    s = _t5()
    bins = np.linspace(20, 140, 121)
    for key, colour, alpha, text in (("boot", STEEL["900"], 0.25, "bootstrap, mean of 8 runs"),
                                     ("mean_cell", STEEL["500"], 0.25, "Bayesian, cell mean"),
                                     ("new_fab", OCHRE, 0.2, "Bayesian, a new fabric")):
        h, _ = np.histogram(s[key], bins, density=True)
        ax.fill_between(bins[:-1], h, step="post", color=colour, alpha=alpha, lw=0)
        ax.step(bins[:-1], h, where="post", color=colour, lw=0.9, label=text)
    ax.axvline(float(s["e_design"]), color=SUB, lw=0.9, ls="--")
    ax.axvline(float(s["e_motor"]), color=ACCENT, lw=1.0)
    top = ax.get_ylim()[1]
    ax.text(float(s["e_design"]) + 1.5, top * 0.55, f"design\n{float(s['e_design']):.0f}", fontsize=SMALL,
            color=SUB, va="bottom")
    ax.text(float(s["e_motor"]) + 1.5, top * 0.55, f"motor\n{float(s['e_motor']):.0f}", fontsize=SMALL,
            color=ACCENT, va="bottom")
    ax.set_xlim(20, 140)
    ax.set_ylim(bottom=0)
    ax.set_yticks([])
    ax.legend(loc="upper right", frameon=False, fontsize=SMALL, handlelength=1.2, borderaxespad=0.2)
    ax.set_xlabel("specific energy at 6 mm and 60 kg/h, kJ/kg")
    ax.set_ylabel("probability density")
    label(ax, "d")


def motor_exceedance(ax):
    s = _t5()
    motor = float(s["motor_kw"])
    for key, colour, text, side in (("power6", STEEL["900"], "6 mm screen", 1),
                                    ("power8", OCHRE, "8 mm, this mill", -1)):
        p = np.sort(s[key])
        exceed = 1 - np.arange(p.size) / p.size
        ax.plot(p, exceed, color=colour, lw=1.1, label=text)
        at = float(np.mean(s[key] > motor))
        ax.plot(motor, at, "o", ms=3, color=colour, zorder=5)
        ax.text(motor + 0.3 * side, at, f"{at * 100:.1f}%", fontsize=SMALL, color=colour,
                va="center", ha="left" if side > 0 else "right")
    ax.axvline(motor, color=ACCENT, lw=1.0)
    ax.set_yscale("log")
    ax.set_ylim(1e-3, 1)
    ax.set_xlim(3, 14)
    ax.legend(loc="lower left", frameon=False, fontsize=SMALL, handlelength=1.2, borderaxespad=0.2)
    ax.set_xlabel("mill power, kW")
    ax.set_ylabel("probability of exceeding")
    label(ax, "e")


# ── Fig. 6: three results of the arrangement ─────────────────────────────────────────
def bearing_minimum_load(ax):
    b = harvest(REP / "fig_bearing_life.py", "fig = plt.figure(figsize=(7.0, 5.7))")
    names, run = list(b["CATALOGUE"]), b["W_B_RUN"]
    for i, name in enumerate(names):
        m = b["min_load_N"](name)
        chosen = name == b["PICK_B"]
        ax.barh(i, m, height=0.56, color=STEEL["700"] if chosen else STEEL["300"], lw=0)
        ax.text(m + 25, i, f"{run / m:.2f}x", va="center", fontsize=SMALL,
                color=INK if chosen else SUB)
    ax.axvline(run, color=ACCENT, lw=1.0)
    ax.text(run + 25, -0.5, f"running {run:.0f} N", color=ACCENT, fontsize=SMALL, va="center")
    ax.set_yticks(range(len(names)), [f"{n} {b['CATALOGUE'][n]['series']}" for n in names])
    ax.set_ylim(len(names) - 0.4, -0.6)
    ax.set_xlim(0, 1500)
    ax.set_xlabel("minimum load needed, N")
    label(ax, "a", x=-0.05)


def clutch_capacity(ax):
    c = harvest(REP / "fig_clutch.py", "# ── the drawing")
    n_motor, n_eng, t_des = c["N_MOTOR"], c["N_ENGAGE"], c["T_DESIGN"]
    n = np.linspace(0, n_motor * 1.08, 400)
    ax.axvspan(0, n_eng, color="#e3ebf2", lw=0)
    ax.plot(n, c["capacity"](n), color=INK, lw=1.2)
    ax.axhline(t_des, color=ACCENT, lw=0.9, ls=(0, (4, 2)))
    ax.text(60, t_des + 2, f"design {t_des:.2f} N·m", fontsize=SMALL, color=ACCENT, va="bottom")
    ax.plot([n_eng], [0], "o", ms=3.5, color=ACCENT, clip_on=False, zorder=5)
    ax.annotate(f"engages\n{n_eng:,.0f} rev/min", (n_eng, 0), xytext=(n_eng * 0.5, t_des * 0.45),
                fontsize=SMALL, ha="center", arrowprops=dict(arrowstyle="-", lw=0.5, color=INK))
    ax.plot([n_motor], [c["T_AT_RATED"]], "D", ms=3.5, color=ACCENT, zorder=5)
    ax.set_xlim(0, n_motor * 1.08)
    ax.set_ylim(0, c["T_AT_RATED"] * 1.3)
    ax.set_xlabel("motor speed, rev/min")
    ax.set_ylabel("capacity, N·m")
    label(ax, "b")


def chain_selection(ax):
    ch = harvest(REP / "fig_chain_selection.py", "ps.apply(box=True, grid=False)")
    failed = [name for name, ok in ch["checks"] if not ok]
    if failed:
        raise RuntimeError(f"fig_chain_selection.py checks failed: {failed}")
    tones = [STEEL["900"], STEEL["700"], STEEL["500"], STEEL["300"]]
    for name, colour in zip(ch["PIXELS"], tones):
        r, h = ch["curve"](name)
        ax.plot(r, h, color=colour, lw=1.0, label=name)
    ax.legend(loc="upper left", frameon=False, fontsize=SMALL, handlelength=1.4,
              labelspacing=0.25, borderaxespad=0.3)
    ours = ch["OURS"]
    ax.axvline(ours["rpm"], color=SUB, lw=0.5, ls=(0, (3, 2)))
    ax.plot(ours["rpm"], ours["hp"], "o", ms=4, color=ACCENT, zorder=5)
    ax.annotate(f"this design\n{ours['hp']:g} hp, {ch['selects'](ours)}", (ours["rpm"], ours["hp"]),
                xytext=(5, -5), textcoords="offset points", ha="left", va="top", fontsize=SMALL,
                color=ACCENT)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(10, 10_000)
    ax.set_ylim(0.1, 100)
    ax.set_xlabel("small sprocket speed, rev/min")
    ax.set_ylabel("rated power, hp")
    label(ax, "c")


# ── Fig. 7: finite element stress ────────────────────────────────────────────────────
def fe_field(fig, ax, stem, letter):
    import meshio
    import _fea
    m = meshio.read(STU / f"{stem}.vtu")
    view_file = STU / f"{stem}.view.json"
    view = json.loads(view_file.read_text()) if view_file.exists() else {}
    field = m.cell_data_dict["von Mises"]["tetra"]
    sm, vmax, _ = _fea.draw_field(ax, m.points, m.cells_dict["tetra"], field,
                                  view.get("to_machine", _fea.MACHINE),
                                  view.get("eye", (1.0, -1.0, 1.0)))
    bar = fig.colorbar(sm, ax=ax, shrink=0.78, pad=0.03, aspect=16)
    bar.ax.tick_params(labelsize=SMALL, length=2, width=0.4)
    bar.outline.set_linewidth(0.4)
    bar.ax.set_title("MPa", fontsize=SMALL, pad=3)
    ax.set_title(f"({letter})", loc="left", fontsize=8.5, pad=2)
    ax.text(1.0, -0.02, f"peak {field.max():.3g}, scale to {vmax:.3g}", transform=ax.transAxes,
            fontsize=SMALL, ha="right", va="top", color=SUB)


# ── Fig. 8: hand calculation against finite element, with its statistics ─────────────
def _t6():
    return harvest(MSE / "t6_hand_error.py", "# ── T6a: every pair")


def pair_errors(ax):
    t6 = _t6()
    err = np.expm1(t6["e"]) * 100
    band = np.expm1(t6["results"]["study"]["pi95"]) * 100
    order = np.argsort(err)
    names = [t6["PAIRS"][k][1].replace("Lame", "Lamé").replace("rho v^2", "ρv²") for k in order]
    y = np.arange(err.size)
    ax.axvspan(-band, band, color="#e3ebf2", lw=0)
    ax.axvline(0, color=INK, lw=0.6)
    for yi, k in zip(y, order):
        design = t6["kind"][k] == "study"
        colour = ACCENT if design else STEEL["700"]
        ax.plot([0, err[k]], [yi, yi], color="#9aa3ad", lw=0.6)
        ax.plot(err[k], yi, "s" if design else "o", ms=3.2, color=colour, mec=INK, mew=0.3)
    ax.set_yticks(y, names, fontsize=SMALL)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(-0.7, err.size - 0.3)
    ax.set_xlim(-7.5, 7.5)
    ax.text(band - 0.2, err.size - 1.2, f"next part, 95%:\n±{band:.1f}%", ha="right", va="top",
            fontsize=SMALL, color=STEEL["700"])
    ax.plot([], [], "s", ms=3.2, color=ACCENT, mec=INK, mew=0.3, ls="", label="design part")
    ax.plot([], [], "o", ms=3.2, color=STEEL["700"], mec=INK, mew=0.3, ls="", label="solver check")
    ax.legend(loc="lower right", frameon=False, fontsize=SMALL, handletextpad=0.3,
              borderaxespad=0.2, bbox_to_anchor=(1.0, 0.06))
    ax.set_xlabel("finite element / hand − 1, %")
    label(ax, "a", x=-0.02)


def bias_scatter(ax):
    t6 = _t6()
    r = t6["results"]["study"]
    xb, yb = np.expm1(r["mb"]) * 100, r["sb"] * 100
    rng = np.random.default_rng(6)
    pick = rng.choice(xb.size, 6000, replace=False)
    kde = stats.gaussian_kde(np.vstack([xb[pick], yb[pick]]))
    gx, gy = np.meshgrid(np.linspace(-2.5, 3.5, 140), np.linspace(0.5, 4.2, 140))
    dens = kde(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
    lv = np.sort(dens.ravel())[::-1]
    cum = np.cumsum(lv) / lv.sum()
    l95, l50 = lv[np.searchsorted(cum, 0.95)], lv[np.searchsorted(cum, 0.50)]
    ax.contourf(gx, gy, dens, levels=12, cmap="Blues")
    ax.contour(gx, gy, dens, levels=[l95, l50], colors=[STEEL["700"], STEEL["900"]],
               linewidths=[0.7, 1.0])
    ax.axvline(0, color=ACCENT, lw=0.9)
    bias, sd = np.expm1(r["bias"]) * 100, r["sd"] * 100
    ax.plot(bias, sd, "+", color=OCHRE, ms=8, mew=1.6)
    lo, hi = np.expm1(r["bias_lo"]) * 100, np.expm1(r["bias_hi"]) * 100
    ax.text(-2.35, 4.05, (f"{r['n']} design parts\nbias {bias:+.1f}% ({lo:+.1f} to {hi:+.1f})\n"
                          f"scatter {sd:.1f}%").replace("-", "−"),
            fontsize=SMALL, va="top", linespacing=1.25)
    ax.text(0.08, 0.62, "no bias", rotation=90, fontsize=SMALL, color=ACCENT, va="bottom")
    ax.set_xlabel("bias, %")
    ax.set_ylabel("scatter, %")
    label(ax, "b")


# ── Fig. 5(a): the drive train map ───────────────────────────────────────────────────
def drive_map(ax):
    d = harvest(REP / "fig_drivetrain_map.py", "ps.apply(box=False)")
    st = {k: (name, rpm, tq, pw) for k, name, _, _, rpm, tq, pw, _ in d["STATIONS"]}
    bw, bh, gap = 0.86, 0.54, 0.46
    rows = {"rotor": 1.40, "fan": 0.80, "cs": 0.20}
    trunk = 1.08
    col = [trunk + 0.42 + i * (bw + gap) for i in range(4)]
    place = {"motor": (0.02, 0.80), "rotor": (col[0], 1.40), "fan": (col[0], 0.80),
             "cs": (col[0], 0.20), "auger": (col[1], 0.20), "rollA": (col[2], 0.20),
             "rollB": (col[3], 0.20)}

    def box(key):
        name, rpm, tq, pw = st[key]
        x, y = place[key]
        edge = ACCENT if key == "motor" else INK
        ax.add_patch(Rectangle((x, y), bw, bh, fc="white", ec=edge, lw=0.9 if key == "motor" else 0.7))
        ax.text(x + bw / 2, y + bh - 0.06, name.title(),
                ha="center", va="top", fontsize=7, color=edge, fontweight="bold")
        ax.text(x + bw / 2, y + bh - 0.19, f"{rpm:,.0f} rev/min\n{tq:,.2f} N·m", ha="center",
                va="top", fontsize=SMALL, color=INK, linespacing=1.15)
        ax.text(x + bw / 2, y + 0.03, f"{pw:.2f} kW", ha="center", va="bottom", fontsize=SMALL,
                color=STEEL["700"])

    def arrow(x0, x1, y, name, ratio):
        ax.annotate("", (x1, y), (x0, y), arrowprops=dict(arrowstyle="-|>", lw=0.9, color=INK,
                                                          mutation_scale=7, shrinkA=0, shrinkB=0))
        ax.text((x0 + x1) / 2, y + 0.04, name.capitalize(), ha="center", va="bottom", fontsize=SMALL,
                color=STEEL["700"])
        ax.text((x0 + x1) / 2, y - 0.04, ratio, ha="center", va="top", fontsize=SMALL, color=SUB)

    for key in place:
        box(key)
    mx, my = place["motor"]
    ax.plot([mx + bw, trunk], [my + bh / 2] * 2, color=INK, lw=0.9)
    ax.plot([trunk, trunk], [rows["cs"] + bh / 2, rows["rotor"] + bh / 2], color=INK, lw=0.9)
    for key, name, ratio, _ in d["FANOUT"]:
        arrow(trunk, place[key][0], place[key][1] + bh / 2, name, ratio)
    for a, b, name, ratio, _ in d["CASCADE"]:
        arrow(place[a][0] + bw, place[b][0], place[b][1] + bh / 2, name, ratio)
    used = sum(st[k][3] for k in ("rotor", "fan", "cs"))
    ax.text(col[1], 1.15, "Speed rises once and falls four times. The branches never rejoin:\n"
            f"{st['rotor'][3]:.2f} + {st['fan'][3]:.2f} + {st['cs'][3]:.2f} = {used:.2f} kW "
            f"drawn of {st['motor'][3]:.2f} rated.", fontsize=7, color=INK, va="center",
            linespacing=1.3)
    ax.set_xlim(0, col[3] + bw + 0.02)
    ax.set_ylim(0.15, 1.95)
    ax.set_aspect("equal")
    ax.set_axis_off()
