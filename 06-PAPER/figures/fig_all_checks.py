"""Figure slot 37: every check in the project, in one figure.

WHAT IT SHOWS. Every calculation script in `03-CALCULATIONS/scripts/` ends by
asserting a list of named checks and exiting non-zero if any fails. This figure
is the whole of that record: **277 checks across 33 scripts, all passing**, with
**153 of them carrying a computed margin** that can be put on a graded axis.
That is the verification argument made visible, and `00-COURSE/prior-art-review.md`
says no previous submission attempted one at all.

HOW IT READS ITS DATA, AND WHY THAT CHANGED. The first version of this figure
re-ran all twenty known scripts through `subprocess` and counted "  PASS" lines
in their stdout. That worked, cost about two minutes per build, and quietly
capped the figure at whatever scripts were named in a dict at the top of this
file: it showed 122 checks while the project had recorded far more. Since
`OPEN-QUESTIONS` 50 closed, every script records its checks to
`03-CALCULATIONS/checks/<script>.json` through `_checks.py`, so this figure now
reads that directory and nothing else. Adding a script to the project adds a row
here with no edit, which is the property the old version did not have.

WHAT IT DELIBERATELY DOES NOT SHOW, AND WHY. The obvious version plots every
check as a factor of safety on a log axis. Only checks that HAVE a margin are
plotted. A band, a standard-size lookup, a spec-agreement identity and a
completeness count are yes/no facts with no scale, and inventing a 1.0 for them
would put made-up points on a graded axis: they are counted in panel (a) as the
pale part of each bar and named nowhere else. `_checks.py` also guards the two
encodings that FAKE a margin, `1.0 if x in STD else 0.0` against `1.0`, and a
count against the count it must equal, because both sit at exactly 1.000 and
read on this axis as a part running at its limit.

An earlier attempt scraped margins out of script prose with a regex. It found
223 candidate "Nx" tokens of which 24 were below 1.0, none of them failing
safety factors, and would have published two dozen phantom failures. The fix was
never a better regex; it was that scripts emit structured records. This figure
is downstream of that decision and carries no parsing at all.

Width: designed for 7.0 in placement, per the register.

Run:  .venv/bin/python 06-PAPER/figures/fig_all_checks.py
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_assets"))
import matplotlib.pyplot as plt
import plotstyle as ps

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKS_DIR = ROOT / "03-CALCULATIONS" / "checks"

# The fourteen GRADED lecture elements, by the script that closes each. The
# distinction is the paper's, not the code's: these fourteen are what Dr. Honra
# grades, and everything else is a supporting analysis that earns no heading of
# its own but is the reason a graded number is trustworthy. Drawing the two in
# different tones is the only thing in panel (a) that is not a count.
GRADED = {
    "flat_belt", "pulleys", "chain", "wire_rope", "flywheel", "clutch",
    "brake", "sliding_bearing", "bearing_selection", "spur_gear",
    "helical_gear", "shaft_sizing", "key_sizing", "chamber_mount",
}

# ── read the record ─────────────────────────────────────────────────────────
rows, margins = [], []
n_fail = 0
for jf in sorted(CHECKS_DIR.glob("*.json")):
    rec = json.loads(jf.read_text())
    n_margin = n_fact = 0
    for c in rec["checks"]:
        if not c["ok"]:
            n_fail += 1
        r = c["ratio"]
        if r is None:
            n_fact += 1
        else:
            n_margin += 1
            if r != float("inf"):
                margins.append((r, c["label"], rec["script"]))
    rows.append({
        "script": rec["script"],
        "title": rec["title"],
        "section": rec["section"],
        "margins": n_margin,
        "facts": n_fact,
        "graded": rec["script"] in GRADED,
    })

# Paper order. The section letter is the Equations chapter heading each script
# publishes into, so sorting on it recovers document order and the reader can
# find any bar by walking the paper. Ties break on the larger count first.
rows.sort(key=lambda r: (r["section"], -(r["margins"] + r["facts"]), r["title"]))
margins.sort()

TOTAL = sum(r["margins"] + r["facts"] for r in rows)
TOTAL_MARGIN = sum(r["margins"] for r in rows)
TOTAL_FACT = sum(r["facts"] for r in rows)
N_INF = TOTAL_MARGIN - len(margins)

ps.apply(box=True, grid=False)
ps.set_out(pathlib.Path(__file__).parent)

fig, (ax, ax2) = plt.subplots(
    2, 1, figsize=(7.0, 9.0),
    gridspec_kw={"height_ratios": [len(rows), 15], "hspace": 0.11})
fig.subplots_adjust(top=0.945, bottom=0.05)

# ── panel (a), what each script asserts ─────────────────────────────────────
n_unguarded = 0
for i, r in enumerate(rows):
    dark = ps.STEEL["700"] if r["graded"] else ps.STEEL["500"]
    pale = ps.STEEL["400"] if r["graded"] else ps.STEEL["300"]
    total = r["margins"] + r["facts"]
    if total == 0:
        n_unguarded += 1
        ax.text(0.25, i, "NO CHECKS ASSERTED", va="center", ha="left",
                fontsize=6.2, color=ps.ACCENT, style="italic")
        continue
    ax.barh(i, r["margins"], height=0.68, color=dark,
            edgecolor=ps.INK, linewidth=0.5, zorder=3)
    if r["facts"]:
        ax.barh(i, r["facts"], left=r["margins"], height=0.68, color=pale,
                edgecolor=ps.INK, linewidth=0.5, zorder=3)
    ax.text(total + 0.4, i, str(total), va="center", ha="left",
            fontsize=6.4, color=ps.INK)

ax.set_yticks(range(len(rows)))
ax.set_yticklabels([f"{r['section']}  {r['title']}" for r in rows], fontsize=6.3)
ax.set_ylim(len(rows) - 0.4, -0.7)
ax.set_xlim(0, max(r["margins"] + r["facts"] for r in rows) + 3.0)
ax.set_xlabel("Named checks asserted by the script", fontsize=7.4)
ax.tick_params(axis="x", labelsize=6.6)

# ONE legend, off to the side, per the in-figure word rules. Nothing that names
# a bar sits on it.
handles = [
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["700"], ec=ps.INK, lw=0.5),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["400"], ec=ps.INK, lw=0.5),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["500"], ec=ps.INK, lw=0.5),
    plt.Rectangle((0, 0), 1, 1, fc=ps.STEEL["300"], ec=ps.INK, lw=0.5),
]
ax.legend(handles,
          ["graded element, computed margin", "graded element, yes/no fact",
           "supporting analysis, margin", "supporting analysis, fact"],
          loc="lower right", fontsize=6.0, frameon=True, framealpha=1.0,
          edgecolor=ps.RULE, borderpad=0.5, handlelength=1.4)
ax.set_title("(a)  Checks asserted, by paper section", loc="left",
             fontsize=6.9, color=ps.SUB, pad=5)

# ── panel (b), the margin distribution ──────────────────────────────────────
xs = [m[0] for m in margins]
ax2.plot(xs, range(len(xs)), "o", ms=2.8, mfc=ps.STEEL["700"],
         mec=ps.INK, mew=0.35, ls="none", zorder=3)
ax2.axvline(1.0, color=ps.ACCENT, lw=1.0, zorder=2)
ax2.text(1.0, len(xs) * 1.03, "  allowable", color=ps.ACCENT, fontsize=6.0,
         va="bottom", ha="left")
ax2.set_xscale("log")
ax2.set_xlabel("Margin, value against allowable, 1.0 being the limit", fontsize=7.4)
ax2.set_ylabel("checks, ranked", fontsize=7.0)
ax2.tick_params(labelsize=6.6)

# The interesting region is the decade above 1.0. A handful of checks run
# thousands of times inside their limit (a shaft deflection against an L/3000
# rule, for one), and letting them set the axis squashes everything that matters
# into the left edge. They are counted at the right-hand edge rather than
# dropped, because a check running 1,000x inside its limit is itself worth
# seeing: it says that limit is not what sized the part.
X_CAP = 1e3
over = sum(1 for x in xs if x > X_CAP)
ax2.set_xlim(0.86, X_CAP * 1.6)
ax2.set_ylim(-len(xs) * 0.10, len(xs) * 1.10)
if over:
    ax2.text(X_CAP * 1.45, len(xs) * 0.80,
             f"{over} checks run\nbeyond {X_CAP:.0g}x",
             fontsize=5.8, color=ps.SUB, ha="right", va="center", style="italic")


def _clip(s, n=54):
    """Trim on a word boundary. A label cut mid-word reads as a rendering bug."""
    if len(s) <= n:
        return s
    return s[:s.rfind(" ", 0, n)] + "..."


# Name the five tightest. The ranked curve climbs steeply from the origin, so
# the whole region BELOW and RIGHT of it is empty: the labels are stacked there
# and lead back to their points, rather than lying across the data, which is the
# second of the two in-figure word rules. The left end of this distribution is
# the point of the panel, because "152 checks pass" says nothing at all about
# how close the nearest one runs.
for j, (r, label, script) in enumerate(margins[:5]):
    ps.callout(ax2, (r, j), (5.2, len(xs) * (0.52 - 0.105 * j)),
               f"{_clip(label)}  ({r:.2f}x)", fontsize=5.7, color=ps.SUB,
               wrap=40)
ax2.set_title(f"(b)  Margin distribution, {len(margins)} of {TOTAL} checks",
              loc="left", fontsize=6.9, color=ps.SUB, pad=5)

ps.save(fig, "fig_all_checks", dpi=600)
print(f"  {TOTAL} checks across {len(rows)} scripts, {n_fail} failing")
print(f"  {TOTAL_MARGIN} with a computed margin ({len(margins)} finite, "
      f"{N_INF} unbounded), {TOTAL_FACT} yes/no facts")
print(f"  tightest: " + ", ".join(f"{m[0]:.2f}x" for m in margins[:5]))
print(f"  {n_unguarded} script(s) assert NO checks at all")
print()
print("  CAPTION MUST CARRY:")
print(f"    - HEADLINE: {TOTAL} checks, and all of them pass")
print(f"    - {TOTAL} checks, {TOTAL_MARGIN} with a computed margin, "
      f"{TOTAL_FACT} yes/no facts with no scale to plot")
print(f"    - panel (b) plots only the {len(margins)} finite margins; facts are "
      "the pale part of each bar in (a)")
print(f"    - the tightest margin in the project is "
      f"{margins[0][1]} at {margins[0][0]:.2f}x")
if n_fail:
    raise SystemExit("  a project check is FAILING, the figure must not be used")
