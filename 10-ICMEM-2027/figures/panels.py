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
SMALL = 8     # pt, the smallest text any panel prints (James, 8 Dec: 8 pt or more)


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
    screen = t3["SCREEN_MM"]
    ax.fill_between(L, eta(L, hi), eta(L, lo), color=STEEL["300"], lw=0)
    ax.plot(L, eta(L, mid), color=STEEL["900"], lw=1.1)
    # labels sit LEFT of their line, where the curve is clear of them
    for x, y, style, colour, text in ((mid, 0.60, ":", ACCENT, f"$l_c$ {mid:.2f} mm"),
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
    ax.set_yticks(range(len(rows)), [r[0].replace("(now)", "(checks)") for r in sorted(rows, key=lambda r: r[5])],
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
    ax.text(lo * 1.4, 0.5, f"{lo / mill:.0f} to {hi / mill:.0f}\nmill-years", ha="left",
            va="center", fontsize=SMALL, color=SUB, style="italic", linespacing=1.1)
    ax.set_yticks([0, 1, 2], ["one mill,\none year", "standing\nfleet", "pipeline,\n10% built"],
                  fontsize=SMALL)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(-0.6, 2.6)
    ax.set_xscale("log")
    ax.set_xlim(150, 2e6)
    ax.set_xlabel("blade mass, t")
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
    ax.set_ylabel("blade mass, t/yr")
    sec = ax.secondary_yaxis("right", functions=(lambda t: t / per_mill, lambda m: m * per_mill))
    sec.set_ylabel("mills needed")
    label(ax, "c", x=-0.12)


def grinding_energy(ax):
    """Cheng et al.'s means and error bars (read from their chart) against the design value and
    what the motor covers (03-CALCULATIONS/scripts/power_envelope.py)."""
    for y, (name, mean, top) in enumerate((("BIAX", 69, 81), ("TRIAX", 74, 86))):
        ax.errorbar(mean, y, xerr=top - mean, color=STEEL["900"], marker="o", ms=3.5, capsize=2,
                    lw=0.9)
        ax.text(mean - (top - mean) - 1.5, y, name, ha="right", va="center", fontsize=SMALL)
    for x, colour, ls, text in ((83, SUB, "--", "design\n83"),
                                (102, ACCENT, "-", "motor, still\nair: 102"),
                                (138, ACCENT, ":", "motor,\ns = 0.5: 138"),
                                (141, OCHRE, "-.", "trend\nillustration: 141")):
        ax.axvline(x, color=colour, lw=0.9, ls=ls)
        ha = "right" if x == 138 else "left"
        ax.text(x + (-1 if ha == "right" else 1), 1.75, text, fontsize=SMALL, color=colour,
                va="top", ha=ha, linespacing=1.1)
    ax.set_xlim(40, 165)
    ax.set_ylim(-0.4, 1.85)
    ax.set_yticks([])
    ax.set_xlabel("net specific energy, kJ/kg")
    label(ax, "d", x=-0.01)


# ── Fig. 6: three results of the arrangement ─────────────────────────────────────────
def bearing_minimum_load(ax):
    """NTN's minimum load for each 45 mm bearing (_min_load.py) against rotor bearing B's running
    load (params.json). The course report's script still checks itself on the older rating."""
    import _min_load
    P = json.loads((PROJ / "02-SPEC" / "params.json").read_text())
    W = _find(P, "bearing_B_radial_load_N")["running_N"]
    for i, name in enumerate(("6209", "6309", "6409")):
        m = _min_load.min_load_N(name)
        chosen = name == "6209"
        ax.barh(i, m, height=0.56, color=STEEL["700"] if chosen else STEEL["300"], lw=0)
        ax.text(max(m, W + 10 if chosen else m) + 25, i, f"{W / m:.2f}x", va="center", fontsize=SMALL, color=INK if chosen else SUB)
    ax.axvline(W, color=ACCENT, lw=1.0)
    ax.text(W + 25, -0.62, f"running {W:.0f} N", color=ACCENT, fontsize=SMALL, va="center")
    ax.set_yticks(range(3), ["6209 light", "6309 medium", "6409 heavy"])
    ax.set_ylim(2.6, -0.95)
    ax.set_xlim(0, 1400)
    ax.set_xlabel("minimum load needed, N")
    label(ax, "a", x=-0.05)


def _find(node, key):
    if isinstance(node, dict):
        if key in node:
            v = node[key]
            return v if "running_N" in v else v["value"]
        for child in node.values():
            found = _find(child, key)
            if found is not None:
                return found
    return None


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
    ax.plot([ours["rpm"]] * 2, [ours["hp"], 100], color=SUB, lw=0.5, ls=(0, (3, 2)))
    ax.plot(ours["rpm"], ours["hp"], "o", ms=4, color=ACCENT, zorder=5)
    ax.annotate(f"this design\n{ours['hp']:g} hp, {ch['selects'](ours)}", (ours["rpm"], ours["hp"]),
                xytext=(ours["rpm"], 0.32), textcoords="data", ha="center", va="top", fontsize=SMALL,
                color=ACCENT, arrowprops=dict(arrowstyle="-", lw=0.5, color=ACCENT, shrinkA=0, shrinkB=3))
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
    turn = np.asarray(view.get("to_machine", _fea.MACHINE), float)
    eye = view.get("eye", (1.0, -1.0, 1.0))
    sm, vmax, _ = _fea.draw_field(ax, m.points, m.cells_dict["tetra"], field, turn, eye)
    # where the element peak lies, in draw_field's own projection (it may be on a hidden face)
    screen = m.points @ turn.T
    screen = (screen - screen.mean(axis=0)) @ _fea.camera(eye).T
    peak = screen[m.cells_dict["tetra"][field.argmax()]].mean(axis=0)
    ax.plot(peak[0], peak[1], "x", ms=5, mew=1.8, color="white", clip_on=False, zorder=9)
    ax.plot(peak[0], peak[1], "x", ms=4.5, mew=0.9, color=INK, clip_on=False, zorder=10)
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
    order = np.argsort(err)
    names = [t6["PAIRS"][k][1].replace("Lame", "Lamé").replace("rho v^2", "ρv²") for k in order]
    y = np.arange(err.size)
    ax.axvline(0, color=INK, lw=0.6)
    for yi, k in zip(y, order):
        design = t6["kind"][k] == "study"
        colour = ACCENT if design else STEEL["700"]
        ax.plot([0, err[k]], [yi, yi], color="#9aa3ad", lw=0.6)
        ax.plot(err[k], yi, "s" if design else "o", ms=3.2, color=colour, mec=INK, mew=0.3)
    ax.set_yticks(y, names, fontsize=8)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(-0.7, err.size - 0.3)
    ax.set_xlim(-7.5, 7.5)
    ax.plot([], [], "s", ms=3.2, color=ACCENT, mec=INK, mew=0.3, ls="", label="design part")
    ax.plot([], [], "o", ms=3.2, color=STEEL["700"], mec=INK, mew=0.3, ls="", label="solver check")
    ax.legend(loc="lower right", frameon=False, fontsize=8, handletextpad=0.3,
              borderaxespad=0.2, bbox_to_anchor=(1.0, 0.06))
    ax.set_xlabel("finite element / hand − 1, %")
    ax.tick_params(labelsize=8)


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
    bw, bh, gap = 0.86, 0.58, 0.60
    rows = {"rotor": 1.48, "fan": 0.84, "cs": 0.20}
    trunk = 1.10
    col = [trunk + 0.42 + i * (bw + gap) for i in range(4)]
    place = {"motor": (0.02, 0.84), "rotor": (col[0], 1.48), "fan": (col[0], 0.84),
             "cs": (col[0], 0.20), "auger": (col[1], 0.20), "rollA": (col[2], 0.20),
             "rollB": (col[3], 0.20)}

    def box(key):
        name, rpm, tq, pw = st[key]
        x, y = place[key]
        edge = ACCENT if key == "motor" else INK
        ax.add_patch(Rectangle((x, y), bw, bh, fc="white", ec=edge, lw=0.9 if key == "motor" else 0.7))
        ax.text(x + bw / 2, y + bh - 0.06, name.title(),
                ha="center", va="top", fontsize=8, color=edge, fontweight="bold")
        ax.text(x + bw / 2, y + bh - 0.17, f"{rpm:,.0f} rev/min\n{tq:,.2f} N·m", ha="center",
                va="top", fontsize=SMALL, color=INK, linespacing=1.15)
        ax.text(x + bw / 2, y + 0.015, f"{pw:.2f} kW", ha="center", va="bottom", fontsize=SMALL,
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
            f"before no-load power, of {st['motor'][3]:.2f} rated.", fontsize=8, color=INK, va="center",
            linespacing=1.3)
    ax.set_xlim(0, col[3] + bw + 0.02)
    ax.set_ylim(0.15, 2.07)
    ax.set_aspect("equal")
    ax.set_axis_off()
