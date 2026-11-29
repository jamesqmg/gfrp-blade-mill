"""One check convention for every element script, and the record figure 37 plots.

OPEN-QUESTIONS 50. A check used to be `(label, bool)`, or more often an ad-hoc
`f"{'PASS' if ok else 'FAIL'}"` print, so the project could say "143 checks pass"
and could not say HOW CLOSE the tightest one runs. Only 6 of the check lines
carried a margin inline, so figure slot 37 would have had to scrape the rest out
of prose. That was tried: it found 223 candidate `Nx` tokens of which 24 sat
below 1.0, and those are not failing safety factors, they are ratios that happen
to share the notation. A graded figure built on that regex would have published
two dozen phantom failures.

So a check now carries its VALUE, its ALLOWABLE and which direction is safe, and
the margin is COMPUTED here instead of being read back out of a string.

Two kinds, and the difference is honest rather than cosmetic:

  check()       a quantity against a limit. Has a margin, and plots.
  check_true()  a fact with no scale to it, such as "a standard size exists" or
                "the table was read correctly". It has NO margin, and forcing a
                1.0 onto it would invent a number. These are counted and named,
                never plotted as if they were margins.

The printed line keeps the leading two spaces and the PASS or FAIL token that
run_all.py's gate regex looks for, so the existing count is unaffected.
"""
import json
import pathlib

_RECORDS: list[dict] = []
_OUT = pathlib.Path(__file__).resolve().parent.parent / "checks"


def check(label, value, allowable, higher_is_better=True, unit="", note=""):
    """A quantity against its allowable. Returns the pass flag.

    higher_is_better=True means value must be at or above allowable (a factor of
    safety, a margin, a clearance). False means at or below (a stress, a
    pressure, a deflection). The ratio is always oriented so that 1.0 is the
    limit and larger is safer, which is what lets every check in the project
    share one axis. Records through margin() and prints the check line.
    """
    ratio = margin(label, value, allowable, higher_is_better, unit, note)
    ok = ratio >= 1.0
    sense = ">=" if higher_is_better else "<="
    print(f"  {'PASS' if ok else 'FAIL'}  {label:<52} {float(value):>11.4g} {sense} "
          f"{float(allowable):<11.4g} {unit:<8} {ratio:>6.2f}x")
    return ok


def check_true(label, ok, detail="", note=""):
    """A fact with no margin: a standard size exists, a table row was read, a
    part is present. Recorded so it can be COUNTED and named, never plotted as a
    margin it does not have. Records through fact() and prints the check line."""
    ok = fact(label, ok, note)
    print(f"  {'PASS' if ok else 'FAIL'}  {label:<52} {detail}")
    return ok


# SILENT RECORDERS, and they are the point of this module for scripts that
# already print a good check line of their own. Several element scripts print a
# proper value/allowable/margin table already; they were never the problem, they
# just had nowhere to put the numbers. These record WITHOUT printing, so a script
# can be made machine-readable by adding one call beside its existing print
# instead of having its console output rewritten. That keeps run_all.py's PASS
# count and every script's transcript byte for byte what it was, which matters
# when the transcript is the graded working.
def margin(label, value, allowable, higher_is_better=True, unit="", note=""):
    """Record a check that has a margin. Returns the ratio, 1.0 being the limit."""
    value, allowable = float(value), float(allowable)
    if allowable == 0:
        raise ValueError(f"check '{label}' has a zero allowable, so its margin is "
                         f"undefined; use check_true() or fact() for a yes/no fact")
    if higher_is_better:
        ratio = value / allowable
    elif value == 0:
        ratio = float("inf")     # zero of a thing that must stay small is perfect
    else:
        ratio = allowable / value
    _RECORDS.append({"label": label, "value": value, "allowable": allowable,
                     "higher_is_better": bool(higher_is_better), "ratio": ratio,
                     "unit": unit, "note": note, "ok": bool(ratio >= 1.0)})
    return ratio


def fact(label, ok, note=""):
    """Record a check that has no margin: a band, a standard size, a table read."""
    ok = bool(ok)
    _RECORDS.append({"label": label, "value": None, "allowable": None,
                     "higher_is_better": None, "ratio": None,
                     "unit": "", "note": note, "ok": ok})
    return ok


def records():
    return list(_RECORDS)


def failed():
    return [r for r in _RECORDS if not r["ok"]]


def write(stem, section=None, title=None):
    """Write this script's checks to 03-CALCULATIONS/checks/<stem>.json so figure
    37 reads numbers instead of parsing the console."""
    _OUT.mkdir(parents=True, exist_ok=True)
    (_OUT / f"{stem}.json").write_text(json.dumps(
        {"script": stem, "section": section, "title": title,
         "checks": _RECORDS}, indent=1) + "\n")


def gate(stem, section=None, title=None):
    """Write the record, then fail the script if any check failed. Every element
    script already ended in a guard like this; this is the shared one."""
    write(stem, section, title)
    bad = failed()
    n_margin = sum(1 for r in _RECORDS if r["ratio"] is not None)
    print()
    print(f"  {len(_RECORDS) - len(bad)} of {len(_RECORDS)} checks pass "
          f"({n_margin} with a computed margin)")
    if bad:
        raise SystemExit("FAILED: " + "; ".join(r["label"] for r in bad))
