"""RRL funnel: the seven topics of the Review of Related Literature, broad to narrow.

WHY. James 2026-09-25: the groupmates drew their RRL as a funnel (INBOX/794817...png,
nine topics). We keep OUR seven topics and our order, and draw the same kind of
figure for them, so the reader sees in one picture how the review narrows from a
global waste stream to the one gap this design answers.

The titles match the ### headings of section A in master.md, shortened; the line
under each is the question that subsection answers. The last band, the gap, is the
one attention colour.

Run:  python3 06-PAPER/figures/fig_rrl_funnel.py
Out:  06-PAPER/figures/fig_rrl_funnel.png (placed at 6.0 in)
"""
import pathlib
import sys
import textwrap

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

import plotstyle as ps

TOPICS = [
    ("1. Blades as a Composite Waste Stream",
     "Why end-of-life wind turbine blades are a growing waste problem."),
    ("2. The Philippine Fleet",
     "When the country's blades reach end of life, and why they arrive together."),
    ("3. Recycling Routes for Thermoset GFRP",
     "Which routes can recycle a thermoset, and where mechanical recycling sits."),
    ("4. Shredding Energy and Drive Loading",
     "How much energy GFRP takes to shred, and what that load does to a drive."),
    ("5. Related Designs",
     "How shredders and hammer mills are built, and what controls their output."),
    ("6. Inputs Carried in from the Literature",
     "Which design inputs no course calculation supplies, and where each comes from."),
    ("7. The Gap This Design Answers",
     "What the literature leaves open, and how this machine closes it."),
]
W_TOP, W_BOTTOM = 1.0, 0.36     # funnel width at the rim and at the spout
BAND = 1.0
TITLE_PT, BODY_PT = 10.5, 9.0
CHARS_PER_WIDTH = 100           # characters of BODY_PT text across a width of 1.0
FONT = "Times New Roman"        # the paper's body face; the house serif has no bold here


def width_at(y, n):
    return W_BOTTOM + (W_TOP - W_BOTTOM) * y / n


def main():
    ps.apply(box=False)
    n = len(TOPICS)
    fig, ax = plt.subplots(figsize=(6.0, 6.2))
    for k, (title, question) in enumerate(TOPICS):
        y1, y0 = n - k, n - k - 1
        w1, w0 = width_at(y1, n), width_at(y0, n)
        last = k == n - 1
        ax.add_patch(Polygon([(-w1 / 2, y1), (w1 / 2, y1), (w0 / 2, y0), (-w0 / 2, y0)],
                             closed=True, facecolor=ps.WARM["pale"] if last else "white",
                             edgecolor=ps.INK, lw=0.9))
        body = textwrap.fill(question, int(CHARS_PER_WIDTH * w0 * 0.92))
        ax.text(0, y0 + BAND * 0.66, title, ha="center", va="center",
                fontsize=TITLE_PT, fontweight="bold", color=ps.INK, family=FONT)
        ax.text(0, y0 + BAND * 0.30, body, ha="center", va="center",
                fontsize=BODY_PT, color=ps.INK, linespacing=1.15, family=FONT)
    ax.set_xlim(-W_TOP / 2 - 0.01, W_TOP / 2 + 0.01)
    ax.set_ylim(-0.01, n + 0.01)
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    ps.save(fig, "fig_rrl_funnel", also_svg=False, out=pathlib.Path(__file__).parent)


if __name__ == "__main__":
    main()
