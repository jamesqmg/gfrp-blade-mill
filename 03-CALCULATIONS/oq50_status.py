"""OPEN-QUESTIONS 50: what still has to be migrated, generated rather than listed.

A hand-written worklist of "which scripts still need doing" is stale the moment
someone does one, and re-deriving it costs twenty minutes of grepping. This
prints the current state instead, so a cold start can see exactly where the
migration stands without reading a word of history.

THE METHOD, in one line: RECORD, DO NOT REWRITE. A script that already prints a
good value/allowable/margin line keeps its transcript byte for byte and gains one
silent `margin()` or `fact()` call from `_checks.py`. Only convert a script's
printed output when it has none of its own, as `v_belt.py` did.

  margin(label, value, allowable, higher_is_better)   has a margin, plots
  fact(label, ok)                                     yes/no, counted not plotted

TWO ENCODINGS FAKE A MARGIN and must go to fact(), not margin():
  1. `1.0 if x in STANDARD else 0.0` against `1.0`
  2. a count against the count it must equal, e.g. len(TABLE) against 26
Both land at exactly 1.000 and read on a safety axis as a part running AT its
limit, which is the opposite of what they mean. Three were caught this way.

AFTER EVERY SCRIPT, run:  .venv/bin/python 03-CALCULATIONS/run_all.py
It must stay at 33 scripts, 300 PASS lines, 0 non-zero exits, 0 drift items.

Run:  .venv/bin/python 03-CALCULATIONS/oq50_status.py
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
CHECKS = ROOT / "checks"

recorded = {}
for jf in sorted(CHECKS.glob("*.json")):
    d = json.loads(jf.read_text())
    n_margin = sum(1 for c in d["checks"] if c["ratio"] is not None)
    recorded[d["script"]] = (len(d["checks"]), n_margin)

rows = []
for p in sorted(SCRIPTS.glob("*.py")):
    if p.stem.startswith("_"):
        continue
    src = p.read_text()
    inline = len(re.findall(r"'PASS' if |\"PASS\" if ", src))
    uses = "_checks" in src
    rows.append((p.stem, inline, uses, recorded.get(p.stem)))

done = [r for r in rows if r[2]]
todo = [r for r in rows if not r[2] and r[1]]
none = [r for r in rows if not r[2] and not r[1]]

print("=" * 78)
print("  OPEN-QUESTIONS 50, migration status")
print("=" * 78)
print()
print(f"  DONE, recording to 03-CALCULATIONS/checks/  ({len(done)} scripts)")
for stem, inline, _, rec in done:
    n, m = rec if rec else (0, 0)
    print(f"    {stem:<34} {n:>3} checks, {m:>3} with a margin")
print()
print(f"  TO MIGRATE, still printing PASS inline  ({len(todo)} scripts)")
print(f"    {'script':<34} {'inline sites':>12}")
for stem, inline, _, _ in sorted(todo, key=lambda r: -r[1]):
    print(f"    {stem:<34} {inline:>12}")
print()
if none:
    print(f"  NO CHECKS EMITTED AT ALL  ({len(none)})")
    for stem, *_ in none:
        print(f"    {stem}")
    print()

tot_checks = sum(v[0] for v in recorded.values())
tot_margin = sum(v[1] for v in recorded.values())
print("-" * 78)
print(f"  {tot_checks} checks recorded, {tot_margin} of them with a computed margin.")
print(f"  {len(todo)} scripts left, roughly {sum(r[1] for r in todo)} inline sites.")
print()
print("  Figure 37's margin panel fills in automatically as scripts are")
print("  migrated, so there is no per-script figure work to do afterwards.")
