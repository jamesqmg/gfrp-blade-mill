"""Diagonal bracing for the base frame, placed where study S4 says.

Written 2026-09-10, AFTER S4 ran on the unbraced frame. `frame.py` had left
bracing out on purpose, with the reason recorded: "S4 decides whether this
frame needs it and where. A guessed diagonal is geometry pretending to be
structure." This module is what S4 returned.

WHAT S4 FOUND. Strength is not the question: the worst member runs at 4.1 MPa,
61x below yield, and adding steel for strength would be adding it for nothing.
STIFFNESS is the question. The unbraced frame's first five modes are 47.7,
48.6, 54.0, 62.5 and 65.1 Hz against a 1x running line of 58.67 Hz. Three sit
BELOW the running speed, so the machine passes through them on every run-up,
and two sit just above it. The 1.3x guard band that M1 already holds the rotor
to is violated by all five.

Those are SWAY modes. An unbraced portal frame racks in its own vertical
planes, and a rotating unbalance force excites exactly that, once per
revolution. So the bracing goes in the four vertical panels and nowhere else:
a diagonal that does not close a sway panel is mass without stiffness.

PLAN BRACING IS DELIBERATELY OMITTED. The bottom plane already carries the
motor bedplate's two full-width cross members at the same height, so a plan
diagonal would run through them. Vertical bracing in all four panels closes
the box against torsion well enough that plan bracing has nothing left to do,
and S4 re-run with the bracing below is what confirms that rather than an
assertion here.

Section is `frame.brace_member`, 50 x 50 x 4 SHS, which `params.json` has
carried since 2026-09-06 at status `assumed` and which S4 is the verification
of.
"""
import numpy as np


def _vertical_legs(members, tol=1.0):
    """Every vertical member, grouped by the height band it spans.

    Deliberately tag-agnostic. The first version of this module looked only
    at members tagged "main" and braced the main frame's four panels, and S4
    then reported that its lowest mode had barely moved: 48.56 Hz unbraced,
    48.58 Hz braced. A mode that ignores the bracing is a mode somewhere
    else, and the shapes said where. It was the MOTOR BEDPLATE, a tall
    narrow four-legged table 400 x 260 mm on plan and 585 mm high, swaying
    in Y. Bracing the big frame and leaving that unbraced fixed nothing.
    """
    groups = {}
    for m in members:
        p0, p1 = m["p0"], m["p1"]
        if abs(p0[0] - p1[0]) > tol or abs(p0[1] - p1[1]) > tol:
            continue
        lo, hi = sorted((p0[2], p1[2]))
        if hi - lo < 100.0:
            continue
        key = (round(lo, 1), round(hi, 1))
        groups.setdefault(key, []).append(
            (round(p0[0], 1), round(p0[1], 1), m["outer_mm"], m["wall_mm"]))
    return groups


def bracing_members(members, outer, wall, tol=1.0):
    """Diagonals closing every bay of every vertical panel, in every leg group.

    A panel is a set of legs in one group sharing an x or a y. Each gap
    between successive legs in a panel is a bay, and each bay gets one
    diagonal. Sway is what S4 found and sway is what a diagonal in a vertical
    panel stops.

    PLAN BRACING IS DELIBERATELY OMITTED. The bottom plane already carries
    the motor bedplate's two full-width cross members at the same height, so
    a plan diagonal would run straight through them. Closing all four
    vertical panels of both structures leaves torsion with little to work on,
    and re-running S4 is what confirms that rather than an assertion here.
    """
    out = []

    def diag(p0, p1):
        out.append({"tag": "brace", "p0": list(p0), "p1": list(p1),
                    "outer_mm": outer, "wall_mm": wall})

    # BRACE THE PRIMARY STRUCTURE ONLY, and this is a measured decision
    # rather than a tidy-looking one. Bracing every leg group put four
    # diagonals in the motor bedplate as well, and S4 was re-run with each
    # subset to see what each one bought:
    #
    #     all 10 braces          mode 1  93.60 Hz   54.7 kg of brace steel
    #     main frame only (6)    mode 1  93.60 Hz   39.1 kg
    #     bedplate only (4)      mode 1  55.75 Hz   15.6 kg
    #     none                   mode 1  55.75 Hz    0.0 kg
    #
    # The bedplate diagonals change NOTHING, to two decimal places. They were
    # made redundant by the feet added under the bedplate posts, which is the
    # change that actually fixed it: once the motor's load goes straight into
    # the ground, its panels have nothing left to rack. Keeping them would
    # have been 15.6 kg of steel doing no work, and one of the four ran
    # straight through the line shaft (X 373 to 597, Z 213 to 437), which the
    # interference sweep caught.
    #
    # So: the tallest leg group, the one that carries the rotor.
    groups = _vertical_legs(members, tol)
    if not groups:
        return out
    primary = max(groups, key=lambda k: k[1] - k[0])
    for (z_bot, z_top), legs in [(primary, groups[primary])]:
        stations = sorted({(x, y) for x, y, _, _ in legs})
        if len(stations) < 2:
            continue
        xs = sorted({x for x, _ in stations})
        ys = sorted({y for _, y in stations})
        # Panels at the two extreme y values, bays along x.
        for y in ({min(ys), max(ys)} if len(ys) > 1 else set(ys)):
            row = sorted(x for x, yy in stations if abs(yy - y) < tol)
            for a, b in zip(row[:-1], row[1:]):
                diag((a, y, z_bot), (b, y, z_top))
        # Panels at the two extreme x values, bays along y.
        for x in ({min(xs), max(xs)} if len(xs) > 1 else set(xs)):
            col = sorted(yy for xx, yy in stations if abs(xx - x) < tol)
            for a, b in zip(col[:-1], col[1:]):
                diag((x, a, z_bot), (x, b, z_top))
    return out


def add_bracing(frame, members, seg_max, outer=None, wall=None):
    """Convenience for a study: bracing for an existing member list."""
    from _spec import spec
    outer = outer if outer is not None else float(
        spec("frame.brace_member.outer_mm"))
    wall = wall if wall is not None else float(
        spec("frame.brace_member.wall_mm"))
    return bracing_members(members, outer, wall)
