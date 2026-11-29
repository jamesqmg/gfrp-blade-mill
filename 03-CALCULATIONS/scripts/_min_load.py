"""Necessary minimum radial load for the machine's ball bearings.  OPEN-QUESTIONS 15.

THE RULE, CITED. NTN Ball and Roller Bearings, CAT. No. 2203/E, section 8.4
"Necessary minimum load", read 2026-09-16 (bib ntn2203e):

    "A rough standard for the necessary minimum radial loads for radial bearings
     ... Ball bearings (except self-aligning ball bearings): 0.023 C0r"

It replaces the 0.01C "catalogue practice" the project carried uncited since
2026-09-05. The NTN rule is on the STATIC rating and is more than twice as severe
for a 6209 (469 N against 255 N), so every minimum-load check was re-run on it.

THE RATINGS, CITED. C0r from the same catalogue's deep groove ball bearing tables
(section B-17), for the designations this machine uses. Lecture 10 Table 6 carries
C and C0 for three 45 mm bearings only, and its C0 differs from NTN's; since the
rule is NTN's, it is applied to NTN's own C0r.

WHAT HAPPENS WHEN A BEARING FALLS SHORT. NTN's remedy, section 8.3.1 "Purpose of
preload", is to preload the bearing so the rolling elements cannot slip. So a
shortfall is not silently passed and not a design failure either: it must be
matched by an entry in params.json bearings.preload_required, which a script
checks. A bearing short of its minimum load with no preload entry FAILS.
"""
import json
import pathlib

MIN_LOAD_FRACTION_BALL = 0.023

# designation: (bore, OD, width mm, Cr kN, C0r kN), NTN CAT. 2203/E section B-17
NTN = {
    "6206": (30, 62, 16, 21.6, 11.3),
    "6208": (40, 80, 18, 32.5, 17.8),
    "6209": (45, 85, 19, 36.0, 20.4),
    "6212": (60, 110, 22, 58.0, 36.0),
    "6309": (45, 100, 25, 58.5, 32.0),
    "6409": (45, 120, 29, 85.5, 45.0),
}

_P = json.loads((pathlib.Path(__file__).resolve().parents[2] / "02-SPEC" / "params.json").read_text())


def min_load_N(designation: str) -> float:
    return MIN_LOAD_FRACTION_BALL * NTN[designation][4] * 1000


def preloaded(station: str) -> bool:
    """True if params.json declares a preload requirement for this station."""
    return station in _P["bearings"].get("preload_required", {})


def verdict(station: str, designation: str, lightest_N: float) -> tuple[bool, str]:
    """(passes, text). Passes if the lightest running load clears 0.023 C0r, or if
    it does not and a preload requirement is declared for the station."""
    need = min_load_N(designation)
    ratio = lightest_N / need
    if ratio >= 1.0:
        return True, f"{lightest_N:.0f} N against 0.023 C0r = {need:.0f} N ({designation}), {ratio:.2f}x"
    if preloaded(station):
        return True, (f"{lightest_N:.0f} N against 0.023 C0r = {need:.0f} N ({designation}), {ratio:.2f}x, "
                      f"SHORT: preload declared at bearings.preload_required.{station}")
    return False, (f"{lightest_N:.0f} N against 0.023 C0r = {need:.0f} N ({designation}), {ratio:.2f}x, "
                   f"SHORT and no preload declared")
