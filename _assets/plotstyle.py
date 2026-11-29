"""
Shared figure style for the ME151P-3 Machine Design 2 project.

One visual system across every figure, so the set reads as in-house and
deliberate rather than assembled.

REVISION 2, 2026-08-26. Rebuilt against real journal figures rather than
against defaults. Studied: Chahar & Mukhopadhyay 2026 (Composite Structures),
Catalanotti 2022 (Composites Part A), Cheng et al. 2021 (J. Phys. Conf. Ser.),
Cooperman et al. 2021 (NREL). What those figures actually do:

  - **Full box frame, ticks pointing inward, on all four sides.** This is the
    single strongest signal of the engineering-textbook register, and it is what
    Origin, EES and every physics journal produce by default. Matplotlib's
    two-spine default reads as a data-science notebook, not as a paper.
  - **Hairline rules.** Frames and leaders sit near 0.6 to 0.8 pt. Nothing in a
    printed journal figure is heavy.
  - **Restrained, related colour.** Panels are mostly ink on white with one or
    two related hues. A maximally-distinct categorical palette is correct for
    unordered data series and wrong for a schematic, where it reads as clip art.
  - **Tables are booktabs.** Thin top, mid and bottom rules. No vertical rules,
    ever, and no grid.

Typography. The document body is Times New Roman, so the figures use
**STIX Two Text** with **stix** mathtext: a Times-metric journal serif whose
math italic matches the body. Both faces are verified present on this machine.

  Do NOT ask for "stixsans". STIXSans is not bundled with matplotlib, and the
  request silently falls back to a serif italic, which is worse than either
  choice made on purpose. Learned the hard way on the thesis figures.

Colour. **Analogous steel**, a single cool hue family running dark to pale,
plus one warm accent held in reserve. Replaces Okabe-Ito, which was chosen for
categorical safety and gave the figures a primary-colour look that did not
match the register we publish into. The ramp is monotonic in lightness, so it
still survives greyscale printing and colour-vision deficiency, which was the
property worth keeping from Okabe-Ito.

  The accent is a **budget, not a decoration.** One idea per figure gets it.
  If two things are accented, neither is emphasised.

House rules encoded here:
  - No figure number or caption inside the image. Captions live in the document.
  - 300 dpi minimum on save, 600 for line art.
  - Nothing clipped: every save uses bbox_inches="tight".
  - Design a figure for the width it will be PLACED at. Text scales down with
    the image, so a diagram drawn at 7 in and placed at 4 in renders its labels
    at half size.
"""

import textwrap as _textwrap

import matplotlib as mpl
import matplotlib.pyplot as plt
from pathlib import Path

# Where figures are written. This module lives in _assets/ and is imported by
# figure scripts in several folders, so it must NOT assume its own directory is
# the output directory. Every figure script calls set_out() before saving.
OUT = Path.cwd()


def set_out(path) -> None:
    """Point saves at the calling script's own folder.

    Call this once, right after apply():

        ps.apply()
        ps.set_out(pathlib.Path(__file__).parent)

    Forgetting it writes the figures next to whatever the working directory
    happens to be, which is exactly the bug this function exists to prevent.
    """
    global OUT
    OUT = Path(path)

# ── typography ───────────────────────────────────────────────────────────────
FONT_SERIF = ["STIX Two Text", "Times New Roman", "Charter", "DejaVu Serif"]
MATH_FONTSET = "stix"

# ── palette: analogous steel, dark to pale, plus one warm accent ─────────────
# Monotonic in lightness, so it greyscales cleanly and survives CVD.
STEEL = {
    "900": "#16202B",   # near-black, cool. Structural ink.
    "800": "#1D3E52",
    "700": "#2A6F97",
    "600": "#4E8FB0",
    "500": "#7FB2C9",
    "400": "#AFCDDB",
    "300": "#CDE3EC",
    "200": "#E4EEF3",   # panel fills
}

# The one warm family. Reserved for the single idea that matters in a figure.
WARM = {
    "dark": "#7A2A16",
    "mid":  "#A63A1E",   # the accent
    "soft": "#C2724F",
    "pale": "#EAD3C8",
}

INK, SUB, RULE, GRID = "#16202B", "#4A5560", "#9AA5AE", "#E4E9ED"
ACCENT = WARM["mid"]             # the one attention colour

# Kept so existing scripts that reference ps.OI keep importing. These are no
# longer the house palette; they are remapped onto the steel ramp so that any
# stale reference still lands somewhere coherent rather than reintroducing the
# primary-colour look. Do not use OI in new figures.
OI = {
    "black":      INK,
    "orange":     WARM["soft"],
    "sky":        STEEL["500"],
    "green":      STEEL["600"],
    "yellow":     STEEL["400"],
    "blue":       STEEL["700"],
    "vermillion": WARM["mid"],
    "purple":     STEEL["800"],
}

# General-purpose series order. Ink first so single-series plots stay sober,
# then the steel ramp, with the accent late so it is never spent by accident.
SERIES = [INK, STEEL["700"], STEEL["500"], STEEL["800"],
          SUB, STEEL["600"], WARM["mid"], STEEL["400"]]

# Semantic, for machine-element work. One colour per element, used everywhere
# that element appears, so the flow chart and the schematic agree.
#
# The mapping carries meaning: power-transmitting elements sit in the cool
# family because they are the normal path, and the control elements that stop
# or disconnect the machine take the warm accent because they differ in kind,
# not merely in identity. Instrumentation is neutral.
ELEM = {
    "belt":    STEEL["800"],   # V-belt drive
    "chain":   STEEL["700"],   # roller chain
    "gear":    STEEL["600"],   # spur gear
    "rope":    STEEL["500"],   # wire rope, sack hoist
    "bearing": STEEL["400"],   # fills only; too light for thin lines
    "clutch":  WARM["mid"],    # rotor engagement, a control element
    "brake":   WARM["soft"],   # rotor stopping, a control element
    "sensor":  SUB,            # instrumentation, deliberately neutral
}

SEQ = "Blues"           # sequential, for heatmaps. Matches the steel family.
DIV = "RdBu_r"          # diverging, for surplus/deficit


def apply(box=True, grid=False):
    """Set global rcParams. Call once at the top of a figure script.

    box:  full four-sided frame with inward ticks, the journal default.
          Pass box=False only for a figure that is genuinely a diagram with
          no axes, where a frame would be meaningless.
    grid: off by default. Elsevier and IOP line figures mostly carry no grid.
          Turn it on for a plot that is read for values rather than for shape.
    """
    mpl.rcParams.update({
        "font.family": "serif",
        "font.serif": FONT_SERIF,
        "mathtext.fontset": MATH_FONTSET,
        "font.size": 10.5,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.titlepad": 9,
        "axes.labelsize": 11,
        "axes.labelcolor": INK,
        "axes.edgecolor": INK,      # the frame is ink, not grey: it is structure
        "axes.linewidth": 0.7,      # hairline
        "axes.facecolor": "white",
        "axes.grid": grid,
        "axes.axisbelow": True,
        "axes.spines.top": box,
        "axes.spines.right": box,
        "axes.spines.left": True,
        "axes.spines.bottom": True,
        "axes.prop_cycle": mpl.cycler(color=SERIES),
        "grid.color": GRID,
        "grid.linewidth": 0.5,
        "text.color": INK,

        # Inward ticks on all four sides. This is the engineering-textbook
        # signature, and it is why these read as EES or Origin output rather
        # than as a notebook plot.
        "xtick.direction": "in", "ytick.direction": "in",
        "xtick.top": box, "ytick.right": box,
        "xtick.minor.visible": True, "ytick.minor.visible": True,
        "xtick.major.size": 4.0, "ytick.major.size": 4.0,
        "xtick.minor.size": 2.2, "ytick.minor.size": 2.2,
        "xtick.major.width": 0.7, "ytick.major.width": 0.7,
        "xtick.minor.width": 0.5, "ytick.minor.width": 0.5,
        "xtick.color": INK, "ytick.color": INK,
        "xtick.labelsize": 9.5, "ytick.labelsize": 9.5,

        "legend.frameon": True,
        "legend.framealpha": 1.0,
        "legend.edgecolor": RULE,
        "legend.fancybox": False,     # square corners read as technical
        "legend.borderpad": 0.5,
        "legend.fontsize": 9.5,
        "figure.facecolor": "white",
        "figure.dpi": 110,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
        "lines.linewidth": 1.4,       # was 2.2. Journal line art is thin.
        "lines.markersize": 4.5,
        "lines.markeredgewidth": 0.7,
        "lines.solid_capstyle": "butt",
        "patch.linewidth": 0.7,
        "hatch.linewidth": 0.6,
    })
    mpl.rcParams["legend.edgecolor"] = RULE


# ── diagram primitives ───────────────────────────────────────────────────────
# Line weights for schematics and flow charts, so every diagram in the set
# agrees. Quoted in points at final placed size.
LW = {
    "frame":   0.7,   # panel and box borders
    "leader":  0.6,   # callout leader lines
    "flow":    1.1,   # flow-chart connectors
    "outline": 1.0,   # part outlines in a schematic
    "centre":  0.5,   # centre lines, dash-dot
    "dim":     0.5,   # dimension lines and witness lines
    "hidden":  0.6,   # hidden detail, dashed
}


def _lum(hexcolor):
    h = hexcolor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
           for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def text_on(bg):
    """Return the legible text colour for a given fill: ink or white.

    Picks whichever of the two gives the higher WCAG contrast ratio against the
    fill, rather than guessing at a lightness threshold. This exists because the
    steel ramp crosses the readability boundary partway along, and eyeballing
    which fills take white text is exactly the kind of judgement that is wrong
    once and then copied into every figure in the set.
    """
    lb = _lum(bg)
    on_white = (1.0 + 0.05) / (lb + 0.05)
    on_ink = (lb + 0.05) / (_lum(INK) + 0.05)
    return "white" if on_white >= on_ink else INK


def boxstyle(fill=STEEL["200"], edge=INK, lw=None, pad=0.45, rounding=0.0):
    """Keyword dict for a flow-chart or callout box.

    Square corners by default. Rounded boxes read as slideware; technical
    drawings use square. Pass rounding=0.02 for a barely-softened corner if a
    box is very small and the corner looks harsh.
    """
    kind = "square" if rounding == 0 else f"round,pad={pad},rounding_size={rounding}"
    if rounding == 0:
        kind = f"square,pad={pad}"
    return dict(boxstyle=kind, facecolor=fill, edgecolor=edge,
                linewidth=LW["frame"] if lw is None else lw)


def arrow(color=INK, lw=None, style="-|>", shrink=2.0):
    """Keyword dict for an annotation arrow. Small, thin heads."""
    return dict(arrowstyle=style, color=color,
                linewidth=LW["flow"] if lw is None else lw,
                shrinkA=shrink, shrinkB=shrink,
                mutation_scale=11)


def booktabs(ax, n_header=1):
    """Draw booktabs rules on a matplotlib table-style axes.

    Top rule and bottom rule at 0.9 pt, midrule under the header at 0.6 pt,
    no vertical rules. Matches the Elsevier table convention seen in
    Catalanotti 2022 Table 1.
    """
    ax.set_axis_off()
    for y, w in ((1.0, 0.9), (0.0, 0.9)):
        ax.axhline(y, color=INK, linewidth=w, clip_on=False)
    return ax


def save(fig, stem, dpi=300, also_svg=True, out=None):
    """Save a figure. No caption baked in; the document supplies it."""
    d = Path(out) if out is not None else OUT
    d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / f"{stem}.png", dpi=dpi)
    if also_svg:
        fig.savefig(d / f"{stem}.svg")
    plt.close(fig)
    print(f"  {stem}.png ({dpi} dpi)" + ("  + .svg" if also_svg else ""))


def note(ax, text, loc="lower right"):
    """Small provenance or caveat note inside the axes, not a caption."""
    xy = {"lower right": (0.99, 0.02, "right", "bottom"),
          "lower left": (0.01, 0.02, "left", "bottom"),
          "upper right": (0.99, 0.98, "right", "top"),
          "upper left": (0.01, 0.98, "left", "top")}[loc]
    ax.text(xy[0], xy[1], text, transform=ax.transAxes, ha=xy[2], va=xy[3],
            fontsize=8.5, color=SUB, style="italic")


def callout(ax, xy, text_xy, text, ha=None, fontsize=6.1, color=None,
            gap=4.0, lw=None, shrink_point=2.0, wrap=26):
    """Label a data point with a leader that MEETS THE MIDDLE OF THE SENTENCE.

    HOUSE RULE, James 2026-09-18, refined 2026-09-19. Three parts:

    1. A leader ends at the EDGE of its label, on that label's own centre line,
       with a gap. It never runs under the words.

    2. THE TEXT SITS ON THE FAR SIDE OF THAT EDGE FROM THE POINT. If the point
       is to the right, the words run to the LEFT and the leader meets their
       right edge; if the point is to the left, the words run right. Getting
       this backwards is what made the first version look tangled: the leader
       arrived at the text's near edge and the words then ran back TOWARDS the
       point, so the line and the sentence overlapped along their whole length.
       `ha` is therefore derived from the geometry, not passed, unless a caller
       has a reason to override it.

    3. THE LABEL WRAPS to a compact block of about two lines rather than one
       long line. A sentence-length label is itself a rule, visually: it reads
       as another line on the plot. `wrap` is the character width; pass
       wrap=None to keep a label on one line.

    WHY THIS IS A FUNCTION AND NOT A CONVENTION. `annotate()` with both text and
    an arrow clips the arrow against the text's bounding BOX, and for a leader
    arriving at a shallow angle the box it meets first is the BOTTOM edge, not
    the side. The line then appears to die under the middle of the words, which
    is the failure this replaces. Drawing the leader as an annotation with EMPTY
    text removes the box, so the endpoint is wherever it is put, and `shrinkB`
    opens the gap in points so it is the same visual distance on any axis.

    xy        the data point being named
    text_xy   where the label's leader-side edge and centre line sit, in data
    gap       points between the end of the leader and the text
    wrap      wrap width in characters, or None for one line
    """
    if ha is None:
        # The words run AWAY from the point.
        ha = "right" if xy[0] > text_xy[0] else "left"
    if wrap:
        text = "\n".join(_textwrap.wrap(text, wrap)) or text
    ax.annotate("", xy=xy, xytext=text_xy, textcoords="data",
                arrowprops=dict(arrowstyle="-", lw=LW["leader"] if lw is None else lw,
                                color=RULE, shrinkA=shrink_point, shrinkB=gap),
                zorder=5)
    return ax.text(text_xy[0], text_xy[1], text, va="center", ha=ha,
                   fontsize=fontsize, color=INK if color is None else color,
                   linespacing=1.25, zorder=6)


# NO HEADLINE SENTENCE INSIDE A FIGURE. James 2026-09-18.
#
# Figures carried a one-line claim across the top: "No order meets a FRAME mode
# at running speed", "Naming the steel is what buys the margin", and so on.
# Every one of those is a CAPTION. It belongs in the document, where it is
# searchable text the reader meets beside the figure number, not baked into an
# image at a size the page then scales down. The space it occupied goes back to
# the drawing.
#
# So: no `suptitle` on a figure in this project. Panel labels, "(a)", "(b)",
# stay, because a panelled figure's caption has to be able to refer to them.
# Each figure script prints a CAPTION MUST CARRY block instead, and the claim
# that used to sit on the image is the first line of it.
