"""Isometric renderer for STEP geometry.  A script, because the old ones were not.

WHY THIS EXISTS. `exports/parts/machine_iso.png`, `machine_section.png` and four
part renders are already in the repository and in TRACEABILITY C15, and NOTHING
IN THIS PROJECT PRODUCES THEM. They were made by hand through the MCP session
and cannot be regenerated, so the moment a part changes they are quietly wrong
and there is no command that fixes them. Every other artefact here re-runs from
params.json. These did not.

It also unblocks C16, the exploded view, which has to be LABELLED. A label is a
leader from a balloon to a part, and a leader can only land in the right place
if the code placing it knows the projection. Handing a STEP to somebody else's
renderer and then guessing where the parts ended up is how a balloon points at
the wrong component.

WHAT IT IS. A painter's-algorithm renderer, about forty lines of actual work:

  - every face of every solid is flattened to its outer wire, sampled, and
    projected through a fixed isometric matrix
  - each face is shaded by the angle between its normal and a light direction
  - all faces from all parts are sorted by depth and drawn back to front

Faces nearer the eye are drawn last and cover what is behind them, which is
hidden-line removal by brute force. It is not a ray tracer and it does not
pretend to be: coplanar faces can flicker and a strongly concave solid can show
an artefact. For orthographic assembly views of prismatic machine parts it is
correct, and the important property is that PROJECT() IS EXPORTED, so anything
that needs to annotate a view can ask where a point landed.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python render_iso.py <part.step>
"""
import math
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import PathPatch
from matplotlib.path import Path

from build123d import import_step

from _spec import EXPORTS

# ── the projection, fixed and shared ───────────────────────────────────────
# A true isometric: rotate 45 degrees about Z, then tilt by atan(1/sqrt(2)).
# Written out rather than pulled from a library so that project() below and any
# caller placing a label are using the same numbers by construction.
_AZ = math.radians(45.0)
_EL = math.atan(1 / math.sqrt(2))
_RZ = np.array([[math.cos(_AZ), -math.sin(_AZ), 0],
                [math.sin(_AZ), math.cos(_AZ), 0],
                [0, 0, 1]])
_RX = np.array([[1, 0, 0],
                [0, math.cos(_EL), -math.sin(_EL)],
                [0, math.sin(_EL), math.cos(_EL)]])
_M = _RX @ _RZ
LIGHT = np.array([-0.4, -0.5, 0.76])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

# depth = -(row 1 of M) . p, so the direction TOWARD the eye in world
# coordinates is -M[1]. A face is visible when its normal has a positive
# component along it. Exported because a balloon leader must land on material
# the reader can actually see.
EYE = -_M[1]


def project(p) -> tuple[float, float, float]:
    """(x, y, z) in machine coordinates -> (u, v, depth) on the sheet.

    depth increases toward the eye, so a larger depth is drawn later.
    """
    q = _M @ np.asarray(p, dtype=float)
    return float(q[0]), float(q[2]), float(-q[1])


def _wire_points(wire, n: int = 24) -> list[tuple[float, float, float]]:
    """Sample a wire densely enough for a curve to read as a curve."""
    pts = []
    for e in wire.edges():
        try:
            length = e.length
        except Exception:
            length = 0.0
        steps = 2 if length < 1.0 else min(n, max(2, int(length / 4)))
        try:
            for i in range(steps):
                v = e @ (i / steps)
                pts.append((v.X, v.Y, v.Z))
        except Exception:
            # OCCT cannot arc-length parameterise some swept edges (the hoist
            # rope, 2026-09-16). Fall back to the edge's own end points.
            pts.extend((v.X, v.Y, v.Z) for v in e.vertices())
    return pts


def visible_anchor(shape) -> tuple[float, float, float]:
    """A point on the largest face of this shape that the eye can actually see.

    A part's centroid is not a place: the frame's is empty air in the middle of
    the bay and the chamber's is on the rotor axis inside a shell. A leader
    ending there points at nothing. This returns the centre of the biggest
    front-facing face instead, so every balloon lands on material.
    """
    best, best_area = None, -1.0
    for f in shape.faces():
        try:
            c = f.center()
            nrm = f.normal_at(c)
            n = np.array([nrm.X, nrm.Y, nrm.Z], dtype=float)
            if float(np.dot(n, EYE)) <= 0:
                continue
            if f.area > best_area:
                best, best_area = c, f.area
        except Exception:
            continue
    if best is None:
        bb = shape.bounding_box()
        return bb.center().X, bb.center().Y, bb.center().Z
    return best.X, best.Y, best.Z


def faces_of(shape, colour: str):
    """Every face of a shape as (depth, polygon, shade, colour), unsorted."""
    out = []
    for f in shape.faces():
        pts = _wire_points(f.outer_wire())
        if len(pts) < 3:
            continue
        proj = [project(p) for p in pts]
        rings = [np.array([(u, v) for u, v, _ in proj])]
        depth = sum(d for _, _, d in proj) / len(proj)
        # INNER WIRES ARE HOLES AND HAVE TO BE PUNCHED OUT. Without this a
        # bored plate renders as a solid disc: the 60 mm shaft penetration in
        # the chamber end plate simply vanished, which is a drawing that lies
        # about the part. Matplotlib fills a compound path by the even-odd
        # rule, so an inner ring inside an outer one becomes a hole.
        for w in f.inner_wires():
            ipts = _wire_points(w)
            if len(ipts) >= 3:
                rings.append(np.array([(u, v) for u, v, _ in
                                       (project(q) for q in ipts)]))
        poly = rings
        try:
            c = f.center()
            nrm = f.normal_at(c)
            n = np.array([nrm.X, nrm.Y, nrm.Z], dtype=float)
            n = n / (np.linalg.norm(n) or 1.0)
            shade = abs(float(np.dot(n, LIGHT)))
        except Exception:
            shade = 0.6
        out.append((depth, poly, 0.35 + 0.65 * shade, colour))
    return out


def render(groups: dict, out_png, title: str = "", subtitle: str = "",
           labels: list | None = None, figsize=(13.0, 9.5), dpi=200, true_colour=False):
    """groups: name -> (shape, colour) or (shape, colour, "ghost").
    labels: (text, xyz_anchor, xyz_text).

    A GHOST group is drawn as faint translucent faces with light edges, so a
    datum part (the frame, in the exploded view) shows where things go without
    painting over them. Added 2026-09-23: the opaque frame was most of the
    exploded view and hid everything inside it.

    true_colour, added 2026-09-26: the default shading lifts every colour most of
    the way to white (colour x 0.45 + light x 0.75), which reads as pastel. With
    true_colour the light only darkens the part's own colour, so a view drawn in
    module_palette.json's colours matches the Fusion 360 renders beside it.
    """
    tiles = []
    for name, (shape, colour, *style) in groups.items():
        ghost = bool(style) and style[0] == "ghost"
        tiles += [t + (ghost,) for t in faces_of(shape, colour)]
    tiles.sort(key=lambda t: t[0])

    fig, ax = plt.subplots(figsize=figsize)
    for _, rings, shade, colour, ghost in tiles:
        rgb = matplotlib.colors.to_rgb(colour)
        face = (tuple(c * (0.45 + 0.55 * shade) for c in rgb) if true_colour
                else tuple(min(1.0, c * 0.45 + shade * 0.75) for c in rgb))
        verts, codes = [], []
        for ring in rings:
            verts.extend([tuple(v) for v in ring] + [tuple(ring[0])])
            codes.extend([Path.MOVETO] + [Path.LINETO] * (len(ring) - 1)
                         + [Path.CLOSEPOLY])
        if ghost:
            ax.add_patch(PathPatch(Path(verts, codes), facecolor=face + (0.05,),
                                   edgecolor=(0.55, 0.58, 0.62, 0.45),
                                   linewidth=0.22, joinstyle="round"))
        else:
            ax.add_patch(PathPatch(Path(verts, codes), facecolor=face,
                                   edgecolor=(0.15, 0.15, 0.17), linewidth=0.28,
                                   joinstyle="round"))

    allpts = np.vstack([r for t in tiles for r in t[1]])
    # A 2-tuple label position is already in sheet coordinates. Placing balloons
    # in the PROJECTED plane rather than in 3D is what stops leaders crossing:
    # two parts far apart in space can project close together, and an offset
    # computed in 3D then sends their balloons past each other.
    placed = [(text, project(anchor)[:2], tpos if len(tpos) == 2 else project(tpos)[:2])
              for text, anchor, tpos in (labels or [])]
    # THE LIMITS INCLUDE THE BALLOONS, 2026-09-23. They were set from the
    # geometry alone, so balloons outside it were drawn past the axes and the
    # title and subtitle landed on top of their leaders.
    if placed:
        allpts = np.vstack([allpts, np.array([tp for _, _, tp in placed])])
    pad = 0.06 * max(np.ptp(allpts[:, 0]), np.ptp(allpts[:, 1]))
    ax.set_xlim(allpts[:, 0].min() - pad, allpts[:, 0].max() + pad)
    ax.set_ylim(allpts[:, 1].min() - pad, allpts[:, 1].max() + pad)
    ax.set_aspect("equal")
    ax.axis("off")

    for text, (au, av), (tu, tv) in placed:
        ax.annotate(text, xy=(au, av), xytext=(tu, tv),
                    fontsize=9.5, ha="center", va="center", zorder=50,
                    bbox=dict(boxstyle="circle,pad=0.34", fc="white",
                              ec="#22252b", lw=1.1),
                    arrowprops=dict(arrowstyle="-", lw=0.9, color="#22252b",
                                    shrinkA=1, shrinkB=1))
    if title:
        ax.set_title(title, fontsize=13, loc="left", pad=10)
    if subtitle:
        # WRAPPED TO THE DRAWING, 2026-09-26. One long line ran past the drawing
        # and bbox_inches="tight" widened the saved image to hold it, so the
        # sheet came out a third blank on the right and sat off centre on the page.
        fig.canvas.draw()
        width_in = ax.get_window_extent().width / fig.dpi
        subtitle = textwrap.fill(subtitle, max(40, int(width_in * 72 / (8.5 * 0.52))))
        ax.text(0.0, -0.02, subtitle, transform=ax.transAxes, fontsize=8.5,
                color="#4a4f57", va="top")
    fig.savefig(out_png, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return len(tiles)


if __name__ == "__main__":
    stem = sys.argv[1] if len(sys.argv) > 1 else "machine_assembly_render"
    stem = stem.replace(".step", "")
    shape = import_step(str(EXPORTS / f"{stem}.step"))
    out = EXPORTS / f"{stem}_iso.png"
    n = render({stem: (shape, "#8b939c")}, out, title=stem.replace("_", " "))
    print(f"  {n:,} faces -> {out}")
