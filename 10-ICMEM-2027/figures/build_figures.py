"""Compose the ICMEM MD2 paper's figures from what the project already produces.

Inputs (regenerate those first; this script never computes a design number):
  05-CAD/exports/render/*.png and *.anchors.json   blender_render.py (render_set.sh)
  05-CAD/exports/studies/*.vtu, *.view.json, S5_frame_lightening.json
  the data of the report's figure scripts, read by panels.py (it runs each script up to
    where that script starts drawing, then draws the panel at its printed size)
  03-CALCULATIONS/SENSITIVITY.md values, quoted below with their source

Outputs: fig1_context.png ... fig8_*.png in this folder, drawn at the width they are placed
(TTP text width 17 cm = 6.69 in), Times-like serif, 400 dpi.

Run:  python 10-ICMEM-2027/figures/build_figures.py
"""
import json
import pathlib

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image

import panels

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parents[1]
REN = PROJ / "05-CAD" / "exports" / "render"
STU = PROJ / "05-CAD" / "exports" / "studies"
REP = PROJ / "06-PAPER" / "figures"
W = 6.69  # in, TTP text width
RENDER_W = 5.0  # in, renders: almost no text in them, so they print narrower to save the page
INK, ACCENT = "#1f2328", "#a8452a"

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "legend.fontsize": 7, "savefig.dpi": 400, "axes.linewidth": 0.6,
    "mathtext.fontset": "stix",
})


def img(path):
    return Image.open(path).convert("RGB")






def show(ax, im, label=None, title=None):
    ax.imshow(im)
    ax.set_axis_off()
    if label:
        ax.text(0.0, 1.0, f"({label})", transform=ax.transAxes, ha="left", va="bottom",
                fontsize=9, color=INK)
    if title:
        ax.text(0.06 if label else 0.0, 1.0, title, transform=ax.transAxes, ha="left",
                va="bottom", fontsize=8, color=INK)




def save(fig, name):
    fig.savefig(HERE / name, bbox_inches="tight", pad_inches=0.02, facecolor="white")
    plt.close(fig)
    print("wrote", name)


# ── Fig. 2: the machine, with numbered callouts on the frameless view ─────────────────
CALLOUTS = [  # (part label in the render, key text); key numbers follow this order
    ("hoist_sheave", "Wire rope sack hoist"), ("hopper", "Hopper"),
    ("feed_roll_driven", "Counter-rotating feed rolls"), ("feed_auger", "Screw auger"),
    ("helical_wheel", "Helical pair"), ("spur_gear", "Spur train"),
    ("driven_sprocket", "Chain and torque limiter"), ("motor", "7.5 kW motor"),
    ("belt_main_vbelt", "V-belt to rotor"), ("chute", "Mill chamber and screen"),
    ("classifier", "Air classifier"), ("fan", "Classifier fan"),
]


def spread(ys, lo, hi, gap):
    """Label heights in anchor order, at least gap apart, kept inside [lo, hi]."""
    out = []
    for y in ys:
        out.append(max(y, out[-1] + gap) if out else max(y, lo))
    over = out[-1] - hi if out else 0
    if over > 0:
        out = [v - over for v in out]
        for i in range(len(out) - 2, -1, -1):  # push back up without breaking the gap
            out[i] = min(out[i], out[i + 1] - gap)
    return out


def fig_machine():
    """(a) assembly; (b) without the frame, numbered; the key is in the caption."""
    a = img(REN / "machine_iso.png")
    b = img(REN / "machine_noframe_iso.png")
    anchors = json.loads((REN / "machine_noframe_iso.anchors.json").read_text())
    bw, bh = b.size
    m = int(0.10 * bw)  # white margin either side of (b) for the labels
    wide = Image.new("RGB", (bw + 2 * m, bh), "white")
    wide.paste(b, (m, 0))
    ra, rb = a.width / a.height, wide.width / wide.height
    h = RENDER_W / (ra + rb)
    fig = plt.figure(figsize=(RENDER_W, h + 0.2))
    tot = h + 0.2
    ax_a = fig.add_axes([0, 0, ra * h / RENDER_W * 0.98, h / tot])
    ax_b = fig.add_axes([ra * h / RENDER_W, 0, rb * h / RENDER_W, h / tot])
    show(ax_a, a, "a")
    show(ax_b, wide, "b")
    pts = [(n, anchors[p][0] + m, anchors[p][1]) for n, (p, _) in enumerate(CALLOUTS, 1)
           if p in anchors]
    centre = m + bw / 2
    for side in ("left", "right"):
        group = sorted([q for q in pts if (q[1] < centre) == (side == "left")], key=lambda q: q[2])
        ys = spread([q[2] for q in group], 0.06 * bh, 0.96 * bh, 0.075 * bh)
        tx = 0.45 * m if side == "left" else wide.width - 0.45 * m
        for (n, x, y), ly in zip(group, ys):
            ax_b.annotate(str(n), (x, y), xytext=(tx, ly), textcoords="data", ha="center",
                          va="center", fontsize=7, color=INK, annotation_clip=False,
                          bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec=INK, lw=0.5),
                          arrowprops=dict(arrowstyle="-", lw=0.4, color=INK, shrinkA=4,
                                          shrinkB=0))
    save(fig, "fig2_machine.png")
    key = "; ".join(f"{n} {t}" for n, (_, t) in enumerate(CALLOUTS, 1))
    (HERE / "fig2_key.txt").write_text(key + ".")


# ── Fig. 1: the fleet, its composite, and when it arrives ─────────────────────────────
def fig_context():
    """(a) the fleet, (b) its composite against one mill, (c) the yearly flow (T9)."""
    fig = row_of_panels([panels.fleet_bars, panels.inventory, panels.blade_flow], 2.35,
                        widths=[0.95, 1.05, 1.45])
    save(fig, "fig1_context.png")


# ── Fig. 3: from material to machine ──────────────────────────────────────────────────
MAP = [  # (material fact, design decision, number that results); sources in master.md
    ("Thermoset matrix: cannot be\nremelted; measured shredding\nenergy 23.1 kWh/t",
     "Mechanical size reduction,\npower from the measured energy",
     "6.61 kW on a 7.5 kW motor"),
    ("Fibre critical length\n0.24 to 0.65 mm\n(interface strength 54 MPa)",
     "Liberate, do not grind fine:\n8 mm screen",
     "97% of fibre strength efficiency\nat 8 mm, 6% at 60 µm"),
    ("Fibre fragment: 2.1x denser\nthan resin, settles 2.6x slower\n(shape factor 3, declared)",
     "Air classifier at the geometric\nmean of the two settling velocities",
     "0.1266 m/s air, 60 µm cut,\n1.61x margin each way"),
    ("Transverse compressive\nstrength 103 MPa",
     "Feed-roll nip sized to grip\nwithout crushing the rolls",
     "Hertz contact 2.04x"),
    ("E-glass hardness 5.5 to 6.5 GPa:\nharder than plain steel",
     "Hammer face chosen for wear,\nnot only for strength",
     "5% Ni case hardened:\n3.8x the life of Fe E 400"),
    ("Shredding load swings 1.71 to\n1.87x its mean (measured)",
     "Rotor inertia checked as the\nflywheel; centrifugal clutch",
     "Rotor 2.28x the inertia needed;\n42.1 kJ per start"),
]


def fig_material_map():
    fig, ax = plt.subplots(figsize=(W, 4.0))
    ax.set_xlim(0, 3)
    ax.set_ylim(0, len(MAP) + 0.6)
    ax.set_axis_off()
    heads = ("Material (MSE)", "Design decision (ME)", "Result")
    for i, hd in enumerate(heads):
        ax.text(i + 0.5, len(MAP) + 0.35, hd, ha="center", va="center", fontsize=8.5,
                fontweight="bold", color=INK)
    colours = ("#e6efe9", "#e8edf4", "#f6ede4")
    for r, row in enumerate(MAP):
        y = len(MAP) - 1 - r
        for c, text in enumerate(row):
            box = FancyBboxPatch((c + 0.04, y + 0.08), 0.92, 0.84,
                                 boxstyle="round,pad=0.0,rounding_size=0.06",
                                 fc=colours[c], ec="#8a9099", lw=0.5)
            ax.add_patch(box)
            ax.text(c + 0.5, y + 0.5, text, ha="center", va="center", fontsize=7, color=INK,
                    linespacing=1.15)
            if c < 2:
                ax.annotate("", (c + 1.04, y + 0.5), (c + 0.96, y + 0.5),
                            arrowprops=dict(arrowstyle="-|>", lw=0.7, color=INK))
    save(fig, "fig3_material_map.png")


# ── Fig. 4: the drive train ───────────────────────────────────────────────────────────
def fig_drives():
    """(a) the drive map, drawn here at its printed size; (b) and (c) renders below it."""
    b, c = img(REN / "main_drive_iso.png"), img(REN / "feed_train_iso.png")
    rbc = b.width / b.height + c.width / c.height
    ha, hbc = 1.85, RENDER_W / rbc
    fig = plt.figure(figsize=(W, ha + hbc + 0.3))
    tot = ha + hbc + 0.3
    ax_a = fig.add_axes([0, (hbc + 0.15) / tot, 1, ha / tot])
    panels.drive_map(ax_a)
    ax_a.text(0.0, 1.0, "(a)", transform=ax_a.transAxes, fontsize=9, va="top")
    x0 = (W - RENDER_W) / 2 / W                     # the renders row, centred
    wb = (b.width / b.height) * hbc / W
    show(fig.add_axes([x0, 0, wb * 0.97, hbc / tot]), b, "b")
    show(fig.add_axes([x0 + wb, 0, (RENDER_W / W - wb) * 0.97, hbc / tot]), c, "c")
    save(fig, "fig4_drives.png")


# ── Fig. 5: the material lens, quantified ─────────────────────────────────────────────
def row_of_panels(draws, height, widths=None, w_pad=1.6):
    """One row of native panels across the text width (panels.py), each drawn by its function."""
    fig, axes = plt.subplots(1, len(draws), figsize=(W, height), layout="constrained",
                             gridspec_kw=dict(width_ratios=widths) if widths else None)
    fig.get_layout_engine().set(w_pad=w_pad / 72, wspace=0.02)
    for ax, draw in zip(axes, draws):
        draw(ax)
    return fig


def fig_material_results():
    """Top row: fibre, interface, hammer steel. Bottom row: the grinding energy as data."""
    fig = plt.figure(figsize=(W, 3.95), layout="constrained")
    top, bottom = fig.subfigures(2, 1, height_ratios=[2.05, 1.9], hspace=0.02)
    for sub, draws, widths in ((top, [panels.length_efficiency, panels.interface_strength,
                                      panels.hammer_life], [1, 1, 1.15]),
                               (bottom, [panels.grinding_energy, panels.motor_exceedance], [1.55, 1])):
        axes = sub.subplots(1, len(draws), gridspec_kw=dict(width_ratios=widths))
        for ax, draw in zip(axes, draws):
            draw(ax)
    save(fig, "fig5_material_results.png")


# ── Fig. 6: three design results ──────────────────────────────────────────────────────
def fig_findings():
    fig = row_of_panels([panels.bearing_minimum_load, panels.clutch_capacity,
                         panels.chain_selection], 1.95, widths=[1.05, 1, 1])
    save(fig, "fig6_findings.png")


# ── Fig. 7: verification ──────────────────────────────────────────────────────────────
FE = ["S1_rotor_shaft", "S2_hammer_LC2", "R1_rotor_disc_LC2", "G1_spur_tooth",
      "D2_clutch_drum", "S3_chamber_wall"]


def fig_verification():
    fig, axes = plt.subplots(2, 3, figsize=(W, 3.4), layout="constrained")
    for ax, stem, letter in zip(axes.flat, FE, "abcdef"):
        panels.fe_field(fig, ax, stem, letter)
    save(fig, "fig7a_fe_grid.png")
    fig = row_of_panels([panels.pair_errors, panels.bias_scatter], 2.55, widths=[1.55, 1])
    save(fig, "fig7b_pairs.png")


# ── Fig. 8: sensitivity and the frame ─────────────────────────────────────────────────
# Margins at both band ends, from 03-CALCULATIONS/SENSITIVITY.md (params revision 50).
SENS = [("Hammer mass ±5%", "pivot bushing", 1.11, 1.17, 1.06),
        ("Feed transverse strength ±20%", "feed-roll nip", 2.04, 1.64, 2.45),
        ("Peak-to-mean ratio 1.71 to 1.95", "rotor as flywheel", 2.28, 2.54, 1.90)]
NONE = ["Specific grinding energy ±20%", "Throughput ±25%", "Bulk density 320 to 641 kg/m³",
        "Coefficient of fluctuation 0.1 to 0.3"]


def fig_sensitivity_frame():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 2.5), gridspec_kw=dict(width_ratios=[1.35, 1]))
    labels, lo, hi = [], [], []
    for name, check, m0, m_lo, m_hi in SENS:
        labels.append(f"{name}\n({check}, {m0:.2f}x)")
        lo.append(100 * (m0 - m_lo) / (m0 - 1))
        hi.append(100 * (m0 - m_hi) / (m0 - 1))
    labels += [f"{n}\n(no margin moves)" for n in NONE]
    lo += [0] * len(NONE)
    hi += [0] * len(NONE)
    y = range(len(labels))[::-1]
    a1.barh(list(y), lo, color="#2c6e8f", height=0.36, align="edge", label="low end of band")
    a1.barh([v - 0.36 for v in y], hi, color="#8fb8cc", height=0.36, align="edge",
            label="high end of band")
    a1.axvline(0, color=INK, lw=0.6)
    a1.axvline(100, color=ACCENT, lw=0.8)
    a1.text(98, len(labels) - 0.6, "check fails", color=ACCENT, ha="right", fontsize=7)
    a1.set_yticks(list(y))
    a1.set_yticklabels(labels, fontsize=6.3)
    a1.set_xlim(-70, 105)
    a1.set_xlabel("share of the margin's headroom spent, %")
    a1.legend(loc="lower right", frameon=False, fontsize=6.5)
    a1.text(-0.02, 1.02, "(a)", transform=a1.transAxes, fontsize=9, ha="right")

    s5 = json.loads((STU / "S5_frame_lightening.json").read_text())["cases"]
    pts = [c for c in s5 if "error" not in c]
    for c in pts:
        base = c["case"].startswith("baseline")
        a2.scatter(c["frame_kg"], c["ratio_1x"], s=22 if base else 14,
                   color=INK if base else ("#2c6e8f" if c["pass"] else "#b9c2cc"), zorder=3)
    a2.axhline(1.3, color=ACCENT, lw=0.8)
    a2.text(0.03, 1.3, "1.3x rule", color=ACCENT, fontsize=7, va="bottom",
            transform=a2.get_yaxis_transform())
    base = next(c for c in pts if c["case"].startswith("baseline"))
    a2.annotate("as built, the only\ncase that passes", (base["frame_kg"], base["ratio_1x"]),
                xytext=(-95, -38), textcoords="offset points", fontsize=7,
                arrowprops=dict(arrowstyle="-", lw=0.5, color=INK))
    a2.set_ylim(0.88, 1.36)
    a2.set_xlabel("frame mass, kg (centreline)")
    a2.set_ylabel("first mode / running speed")
    a2.text(-0.18, 1.02, "(b)", transform=a2.transAxes, fontsize=9)
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig8_sensitivity_frame.png")


if __name__ == "__main__":
    fig_context()
    fig_material_map()
    fig_material_results()
    fig_findings()
    fig_verification()
    fig_sensitivity_frame()
    if (REN / "machine_noframe_iso.anchors.json").exists():
        fig_machine()
        fig_drives()
    else:
        print("renders not finished: run 05-CAD/exports/render/render_set.sh, then this again")
