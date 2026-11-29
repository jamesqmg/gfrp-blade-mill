"""Shared machining features: keyways, and the checks that they cut something.

Written 2026-09-10 alongside `_gears.py`. Until today no shaft in this project
except the rotor shaft carried a keyway, because `keys.md` sized keys for the
rotor shaft only. `keys-drivetrain.md` closed that gap for all six shafts and
fifteen joints, so the geometry can now follow.

THE SLOT IS CUT PAST THE SHAFT SURFACE ON PURPOSE. A subtracting box whose top
face sits exactly on the cylinder is a tangent boolean, and a tangent boolean
is the classic way to leave a sliver face or fail outright. The box here runs
well outside the surface, exactly as `rotor_shaft.py` already does it, and the
volume check below is what proves the cut landed.
"""
from build123d import Align, Box, Locations, Mode


def keyway(shaft_dia: float, key_w: float, key_t: float, key_l: float,
           z: float, angle_deg: float = 90.0) -> None:
    """Cut one sunk keyway. Call inside a BuildPart context.

    Half the key sits in the shaft, which is Khurmi Art. 13.9's sunk key, so
    the slot depth is key_t / 2. `angle_deg` places the slot around the shaft;
    the default puts it on +Y so that a drawing section through XZ misses it
    and a section through YZ shows it.
    """
    depth = key_t / 2.0
    bottom = shaft_dia / 2.0 - depth
    outside = shaft_dia                      # well clear of the surface
    mid = (bottom + outside) / 2.0
    if angle_deg == 90.0:
        loc = (0, mid, z)
        box = (key_w, outside - bottom, key_l)
    elif angle_deg == 0.0:
        loc = (mid, 0, z)
        box = (outside - bottom, key_w, key_l)
    else:
        raise ValueError("only 0 and 90 degree keyway placement is supported")
    with Locations(loc):
        Box(*box, mode=Mode.SUBTRACT)


def assert_cut(part, before_volume: float, what: str) -> None:
    """A boolean that removed nothing is a boolean that silently did not run."""
    if part.volume >= before_volume - 1.0:
        raise RuntimeError(
            f"{what} removed nothing: {part.volume:,.0f} mm3 against "
            f"{before_volume:,.0f} mm3 before the cut")
