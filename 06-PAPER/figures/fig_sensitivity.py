"""Figure slot 16: seven declared inputs moved to both ends of their bands, and what it costs.

WHAT IT SHOWS. Every input this project declared rather than computed, moved to
both ends of the band it was declared with, one at a time, with the whole
calculation chain re-run at each end. The bar is the movement it causes in the
tightest margin any script reports. The line far outside the bars is where a
margin would have to fall for a check to change its verdict.

THE FINDING IS A NEGATIVE ONE AND IT IS WORTH A FIGURE ANYWAY. No verdict in
the chain flips anywhere inside any of these bands. Several of the inputs move
no margin at all, which is why their bars have no width: the number that looked
like it was load bearing, Cheng et al.'s specific grinding energy, moves
nothing, and neither does the bulk density that blocked two element files for a
week. Prior-art-review names absent treatment of uncertainty as one of three
things missing from every previous submission; this is that treatment, and a
null result honestly obtained is the strongest form it can take.

WHY THE AXIS IS NORMALISED AND NOT IN MARGIN UNITS. The inputs that DO move
something move margins that start in different places: one script sits at 2.04x,
another at 2.28x, another at 1.11x. A tornado in percent-of-margin would make
the 2.04x script look the most exposed when it is the least, because it has the
furthest to fall. Each bar is therefore drawn as the fraction of ITS OWN
distance to a failed check that the excursion consumes, so minus 100 is a
changed verdict for every row and the rows are comparable. The asymmetry stays
visible: plus or minus the same percentage on an input is not symmetric in its
effect, because no margin is linear in the input that moves it.

WHAT THAT REORDERING SHOWS, and it is the reason the axis matters. The largest
raw movement is not the largest exposure. A plus or minus 5 percent allowance on
hammer mass, declared for hardfacing and wear, is the smallest band in the set
and it spends the largest share of any margin's headroom, because the margin it
moves is the hammer pivot bushing's, which starts at 1.11x. That margin is the
one slot 33 is about.

Data: 03-CALCULATIONS/SENSITIVITY.md, which sensitivity.py generates, and the
checks/*.json baselines it moved. The parser below is strict on purpose: it
refuses on any row it does not fully understand rather than dropping it, because
a sensitivity figure that quietly omits an input is worse than none.

THE STALENESS GATE IS THE IMPORTANT ONE. sensitivity.py records the params.json
revision it ran against. If params has moved on since, the bands, the baselines
or the scripts may all have changed, and the figure would be drawing a claim
about a machine that no longer exists. It refuses rather than drawing it. This
is the same failure the figure register was audited for on 2026-09-09.

Width: designed for 6.5 in placement.

Run:  .venv/bin/python 06-PAPER/figures/fig_sensitivity.py
"""
import json
import pathlib
import re
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_assets"))
import matplotlib.pyplot as plt  # noqa: E402
import plotstyle as ps  # noqa: E402

P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())
SENS = ROOT / "03-CALCULATIONS" / "SENSITIVITY.md"
CHECKS = ROOT / "03-CALCULATIONS" / "checks"
text = SENS.read_text()

# ── THE STALENESS GATE, before anything is parsed ─────────────────────────
stamp = re.search(r"Generated ([0-9\- :]+) against params\.json revision "
                  r"(\d+)\.", text)
if not stamp:
    raise SystemExit(
        f"{SENS.name} has no generation stamp. It is machine written, so a "
        f"missing stamp means the format changed; fix the parser rather than "
        f"guessing.")
GENERATED, REVISION = stamp.group(1).strip(), int(stamp.group(2))
if REVISION != P["meta"]["revision"]:
    raise SystemExit(
        f"THE SENSITIVITY PASS IS STALE AND THIS FIGURE WILL NOT DRAW IT.\n"
        f"  SENSITIVITY.md ran against params.json revision {REVISION}, "
        f"generated {GENERATED}.\n"
        f"  params.json is now at revision {P['meta']['revision']}.\n"
        f"  The bands, the baselines and the scripts may all have moved, so "
        f"the bars\n"
        f"  below would be a claim about a machine that is no longer the one "
        f"in the paper.\n"
        f"  Re-run 03-CALCULATIONS/sensitivity.py and draw again. NOTE that it "
        f"rewrites\n"
        f"  02-SPEC/params.json in place while it runs and restores it in a "
        f"finally block,\n"
        f"  so it is not a background job to leave unattended.")

# ── the rows ──────────────────────────────────────────────────────────────
MOVE = re.compile(r"`(\w+)`\s+([\d.]+)x to ([\d.]+)x")
rows = []
for line in text.splitlines():
    if not line.startswith("| `"):
        continue
    cells = [c.strip() for c in line.strip("|").split("|")]
    if len(cells) != 6:
        raise SystemExit(
            f"a SENSITIVITY.md row has {len(cells)} cells, not 6. The table "
            f"format changed; fix this parser rather than dropping the row:\n"
            f"  {line}")
    key, end, value, band, flips, moved = cells
    if end not in ("low", "high"):
        raise SystemExit(f"unexpected band end '{end}' in: {line}")
    rows.append(dict(key=key.strip("`"), end=end, value=float(value),
                     band=band, flips=flips.replace("*", ""),
                     moves=MOVE.findall(moved) if moved != "none" else []))

inputs = []
for r in rows:
    if r["key"] not in inputs:
        inputs.append(r["key"])
for key in inputs:
    ends = sorted(r["end"] for r in rows if r["key"] == key)
    if ends != ["high", "low"]:
        raise SystemExit(
            f"{key} was not moved to both ends: SENSITIVITY.md has {ends}. "
            f"A tornado needs both.")

# ── THE REST OF THE GATE ──────────────────────────────────────────────────
# 1. Every baseline named in a "margins that moved" cell must match the
#    checks JSON the chain published. If it does not, the sensitivity run and
#    the current checks disagree, whatever the revision stamp says.
for r in rows:
    for script, base, _moved in r["moves"]:
        f = CHECKS / f"{script}.json"
        if not f.exists():
            raise SystemExit(
                f"SENSITIVITY.md names a script with no checks file, "
                f"{script}.json.")
        ratios = [c["ratio"] for c in json.loads(f.read_text())["checks"]
                  if c["ratio"] is not None]
        if abs(min(ratios) - float(base)) > 5e-3 * float(base):
            raise SystemExit(
                f"{script}: SENSITIVITY.md moved a baseline of {base}x, "
                f"{script}.json's tightest margin is now {min(ratios):.4f}x.")

# 2. The per-row verdict cells and the summary line have to agree. A table
#    that says 'none' on every row under a summary that says something flipped
#    (or the reverse) is a generator bug, not a result.
summary_clean = "no verdict in the calculation chain flips" in text
rows_clean = all(r["flips"] == "none" for r in rows)
if summary_clean != rows_clean:
    raise SystemExit(
        f"SENSITIVITY.md contradicts itself: summary says "
        f"{'no flips' if summary_clean else 'flips'}, the rows say "
        f"{'no flips' if rows_clean else 'flips'}.")

# ── what each input does to the margin it touches ─────────────────────────
bars = []
for key in inputs:
    lo = next(r for r in rows if r["key"] == key and r["end"] == "low")
    hi = next(r for r in rows if r["key"] == key and r["end"] == "high")
    scripts = {s for r in (lo, hi) for s, _, _ in r["moves"]}
    if len(scripts) > 1:
        raise SystemExit(
            f"{key} moves margins in more than one script, {scripts}. This "
            f"figure draws one margin per input and would have to choose.")
    if not scripts:
        bars.append(dict(key=key, script=None, base=None, lo_pct=0.0,
                         hi_pct=0.0, lo_val=lo["value"], hi_val=hi["value"],
                         band=lo["band"]))
        continue
    script = scripts.pop()
    base = float(next(b for r in (lo, hi) for s, b, _ in r["moves"]
                      if s == script))

    def pct(r):
        m = [mv for s, _, mv in r["moves"] if s == script]
        return (float(m[0]) / base - 1.0) * 100.0 if m else 0.0

    bars.append(dict(key=key, script=script, base=base, lo_pct=pct(lo),
                     hi_pct=pct(hi), lo_val=lo["value"], hi_val=hi["value"],
                     band=lo["band"]))

live = [b for b in bars if b["script"]]
if not live:
    raise SystemExit(
        "no input moves any margin at all. That is a stronger result than "
        "this figure is drawn for, and it should be redrawn as a statement "
        "rather than as a tornado with seven empty rows.")

# Each live script has its OWN distance from its baseline to a failed check,
# which is baseline minus 1.00x. Every excursion is expressed as a fraction of
# that distance, so the rows are comparable and minus 100 is a flipped verdict
# on every one of them.
for b in live:
    head = b["base"] - 1.0
    if head <= 0:
        raise SystemExit(
            f"{b['script']} has a baseline margin of {b['base']}x, at or "
            f"below its allowable. The normalisation this figure uses has no "
            f"meaning there.")
    b["lo_used"] = (b["lo_pct"] / 100.0) * b["base"] / head * 100.0
    b["hi_used"] = (b["hi_pct"] / 100.0) * b["base"] / head * 100.0
for b in bars:
    b.setdefault("lo_used", 0.0)
    b.setdefault("hi_used", 0.0)

worst = min(live, key=lambda b: min(b["lo_used"], b["hi_used"]))
WORST_USED = min(worst["lo_used"], worst["hi_used"])
WORST_PCT = worst["lo_pct"] if worst["lo_used"] < worst["hi_used"] else worst["hi_pct"]

# ── the drawing ───────────────────────────────────────────────────────────
ps.apply(box=True)
fig, ax = plt.subplots(figsize=(6.5, 4.2))

order = sorted(bars, key=lambda b: abs(b["hi_used"] - b["lo_used"]))
y = np.arange(len(order))

for yy, b in zip(y, order):
    if b["script"] is None:
        ax.plot([0], [yy], "|", ms=11, color=ps.STEEL["500"], mew=1.4,
                zorder=5)
        continue
    for used, colour in ((b["lo_used"], ps.STEEL["700"]),
                         (b["hi_used"], ps.STEEL["500"])):
        ax.barh(yy, used, height=0.52, color=colour, edgecolor=ps.INK,
                lw=0.6, zorder=4)
    ax.text(max(b["lo_used"], b["hi_used"]) + 2.5, yy,
            f"{b['script']}, {b['base']:.2f}x", fontsize=6.4, color=ps.SUB,
            ha="left", va="center")

ax.axvline(0, color=ps.INK, lw=0.9, zorder=6)

# a changed verdict, which is what every bar is measured against
ax.axvline(-100, color=ps.ACCENT, lw=1.2, zorder=6)
ax.axvspan(-100, -125, color=ps.WARM["pale"], alpha=0.55, lw=0, zorder=1)
ps.callout(ax, (-100, len(order) - 1.3), (-92, len(order) - 2.0),
           "the check changes its verdict here, whatever margin it started at",
           wrap=26, fontsize=6.6, color=ps.ACCENT)

ax.set_yticks(y)
ax.set_yticklabels([b["key"] for b in order], fontsize=6.4)
ax.set_ylim(-0.7, len(order) - 0.3)
ax.set_xlim(-125, 95)
ax.set_xlabel("share of that margin's own distance to a failed check, "
              "consumed by moving\nthe input to the end of its declared band  "
              "[percent]")
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color=ps.GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)

handles = [plt.Line2D([], [], color=ps.STEEL["700"], lw=6),
           plt.Line2D([], [], color=ps.STEEL["500"], lw=6),
           plt.Line2D([], [], color=ps.STEEL["500"], marker="|", ls="none",
                      ms=11, mew=1.4)]
ax.legend(handles, ["input at the low end of its band",
                    "input at the high end",
                    "moves no margin anywhere"],
          loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=3,
          fontsize=6.6, frameon=True, framealpha=1.0, edgecolor=ps.RULE,
          borderpad=0.6, columnspacing=1.6, handlelength=2.0)
ps.note(ax, f"params.json revision {REVISION}, {GENERATED}", loc="lower right")

fig.subplots_adjust(top=0.985, bottom=0.30, left=0.335, right=0.985)
ps.save(fig, "fig_sensitivity", out=pathlib.Path(__file__).resolve().parent)

print()
print("  CAPTION MUST CARRY")
print(f"    Each of the {len(inputs)} declared inputs moved to both ends of "
      f"its band, one at a")
print(f"    time, with the whole calculation chain re-run at each end. NO "
      f"VERDICT IN THE")
print(f"    CHAIN FLIPS ANYWHERE INSIDE ANY OF THESE BANDS. "
      f"{len(bars) - len(live)} of the {len(inputs)} inputs move no")
print(f"    margin at all, including the specific grinding energy the whole "
      f"power budget")
print(f"    rests on and the bulk density that blocked two element files. Each "
      f"bar is")
print(f"    the share of ITS OWN margin's distance to a failed check that the")
print(f"    excursion consumes, because the {len(live)} margins that move start "
      f"in different")
print(f"    places and percent-of-margin would rank them wrongly. The most "
      f"exposed is")
print(f"    {worst['key']},")
print(f"    the SMALLEST band in the set at plus or minus 5 percent, which "
      f"moves")
print(f"    {worst['script']} by {WORST_PCT:+.1f} percent and so spends "
      f"{abs(WORST_USED):.0f} percent of that margin's")
print(f"    headroom, because {worst['script']} starts at "
      f"{worst['base']:.2f}x and has little to spend.")
print()
print(f"  GATED: SENSITIVITY.md ran against params.json revision {REVISION} "
      f"and params")
print(f"  is at revision {P['meta']['revision']}; every moved baseline "
      f"reconciled against its")
print(f"  checks file; row verdicts and the summary line agree; both band ends "
      f"present")
print(f"  for all {len(inputs)} inputs.")
