"""Kinematic motion loop of the drivetrain.  SPRINT-PLAN D4, OPEN-QUESTIONS 42.

WHAT IT IS. Every rotating part of the placed machine turned about its own shaft
axis at the speed params.json publishes for it, rendered isometrically frame by
frame and written as a looping GIF. It meshes nothing and solves nothing
(SIMULATION.md: the motion study sits beside the FEA, not inside its scope). It
regenerates whenever a ratio or a placement moves, because every speed is read
from `drives.*` and every part and axis from machine_assembly_render.step.

WHAT IS TO SCALE AND WHAT IS NOT. Relative speeds are exact. Absolute time is
slowed: the loop covers one quarter turn of the countershaft, so the rotor turns
two full revolutions and the feed rolls about 6 degrees. Real speeds span 3,520 to
30 rev/min, a ratio of 117, and no single loop can show both ends moving
visibly; showing the ratio honestly is the point. Rotation SENSE follows the
drive type: belts and chain keep it, each external gear mesh reverses it.
Belts, chain, motor and fan bodies are drawn static: a band looks the same at
every instant.

THE MACHINE IS SHOWN, SECTIONED, not the bare drivetrain. Until 2026-09-17 the
frame, chamber, classifier and hoist were left out so the gears could be seen,
which made the result read as a black box: shafts turning in mid air. The
enclosing shells are now cut against a half space at X = 0 and the rest is drawn
whole, so the gears are visible INSIDE the machine they drive. A charge is drawn
travelling the feed path; its route is to scale and its transit is not, and the
figure says so, because real transit is minutes against this loop's 0.034 s.

HOW IT IS FAST ENOUGH. render_iso.py re-reads every face from OCCT per call.
Here each face is sampled ONCE into numpy rings, and each frame only rotates
arrays, so a frame costs a sort and a draw.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python motion_loop.py
"""
import io
import json
import math
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from build123d import Align, Axis, Box, Pos, import_step
from matplotlib.collections import PathCollection
from matplotlib.path import Path
from PIL import Image

import _feed_layout as FL
from _spec import EXPORTS, banner, spec
from render_iso import EYE, LIGHT, _M, _wire_points

OUT = EXPORTS.parent / "motion"
N_FRAMES = 48
# --zoom crops the view to the chamber instead of the whole machine, and
# --frames N renders fewer frames. Both exist because checking a cutaway means
# looking at the chamber, and rendering 48 whole-machine frames to see one
# detail costs four minutes. A zoomed run writes its own file names so it can
# never overwrite the machine loop.
ZOOM = "--zoom" in sys.argv
if "--frames" in sys.argv:
    N_FRAMES = int(sys.argv[sys.argv.index("--frames") + 1])
SUFFIX = "_zoom" if ZOOM else ""
# --dpi raises the render resolution and --mp4 writes H.264 beside the GIF, both
# for the presentation. A GIF is limited to a 256 colour palette however sharp
# the frames are, and a projector shows that banding on the shaded faces, so the
# deck should carry the MP4 and the paper the GIF's first frame. Default dpi is
# the paper's; the deck is rendered at 160 or better.
DPI = int(sys.argv[sys.argv.index("--dpi") + 1]) if "--dpi" in sys.argv else 90
MP4 = "--mp4" in sys.argv
LOOP_S = 4.0

# ── OPEN-QUESTIONS 75, James 2026-09-22: all four recorded complaints ──────
#
# --clock slow   ONE FULL TURN OF THE FEED ROLLS instead of a quarter turn of
#   the countershaft. This is the answer to "the gear trains Dr. Honra asked to
#   see turn only 6 degrees". It cannot be fixed by rendering more frames: the
#   drivetrain spans 3,520 to 30 rev/min, a ratio of 117, so a loop that shows
#   the feed rolls turning once has the rotor turning 117 times. NOTHING can
#   draw both ends of that ratio sharply at the same time, and pretending
#   otherwise would be the one thing this figure must not do.
#
#   So the fast branch is drawn as a BLUR rather than at some arbitrary angle:
#   parts turning more than BLUR_REV of a revolution per frame are stamped at
#   BLUR_SUB angles spread over a whole revolution at low alpha, which is what
#   a fast shaft looks like and what a camera would record. The two clocks are
#   a PAIR, not a replacement: the fast loop shows the rotor and the slow loop
#   shows the gear train, and each says which it is.
#
# --framing machine  keeps the old crop, which fitted the 3.8 m hoist mast and
#   left the mill about a quarter of the canvas. The default is now `mill`:
#   the crop is taken from the mechanism, the shells and the sack, and the mast
#   is allowed to run off the top. The hoist is still drawn and the sack still
#   tips into the hopper, so the first step of the story survives; what is lost
#   is the empty top third of the frame.
#
# --no-floor  turns off the ground plane. The machine stood on nothing once the
#   frame stopped being drawn, so it read as floating. A floor at the lowest
#   point of the geometry, with the feet shadowed onto it, puts it back on the
#   ground for the cost of one quad.
CLOCK = "slow" if "--clock" in sys.argv and \
    sys.argv[sys.argv.index("--clock") + 1] == "slow" else "fast"
FRAMING = sys.argv[sys.argv.index("--framing") + 1] if "--framing" in sys.argv \
    else "mill"
if FRAMING not in ("mill", "machine", "gears"):
    raise SystemExit(f"--framing takes mill, machine or gears, not {FRAMING!r}")
# --framing gears  CROPS TO THE GEAR TRAIN ITSELF, and it exists because the
#   printable strip proved the whole-machine crop cannot do this job. Four
#   panels of the whole mill across 7 in gives each one 1.75 in, at which size
#   a reader cannot see a gear turn at all, so a strip of them says nothing
#   that a single still does not. The gear train is what Dr. Honra asked to
#   see; this is the crop that shows it.
GEAR_TRAIN = ["helical_pinion", "helical_wheel", "spur_pinion", "spur_gear",
              "oneone_gear_driven", "oneone_gear_idler"]
FLOOR = "--no-floor" not in sys.argv
# WHETHER A PART IS RESOLVABLE IS A PROPERTY OF THE CLOCK, NOT OF HOW MANY
# FRAMES ARE PRINTED. Testing revolutions per FRAME looked right and was wrong:
# a 4 panel strip made every shaft exceed the threshold, so the auger came out
# smeared in the one figure whose whole job is showing the auger turn. The test
# is therefore revolutions per LOOP against a fixed reference frame rate, so
# --frames and --strip cannot change which parts are drawn sharp.
#
# At 0.08 rev per reference frame the threshold is 3.84 rev per loop. On the
# slow clock that leaves the auger (3.0 rev) and both feed rolls (1.0) sharp,
# which is the point of that clock, and smears the countershaft (14.7), the
# line shaft (58.7), the fan (96.7) and the rotor (117.3). On the fast clock
# nothing exceeds it and everything is drawn sharp, as it always was.
REF_FRAMES = 48
BLUR_REV = 0.08           # revolutions per REFERENCE frame
BLUR_REV_LOOP = BLUR_REV * REF_FRAMES
BLUR_SUB = 8              # stamps per revolution for a smeared part
BLUR_ALPHA = 0.16
# A slow-clock run writes its own files so it can never overwrite the fast one.
SUFFIX += ("_slow" if CLOCK == "slow" else "") + \
    ("_gears" if FRAMING == "gears" else "")

# --strip N  THE PRINTABLE FORM, register slot 42. A GIF is no use in a paper,
#   so N frames evenly spaced round the loop are composed into one strip, each
#   panel captioned with how far the characteristic shaft has turned. It is a
#   SEPARATE RUN rather than a by-product of the GIF run, and deliberately: the
#   GIF's frames each carry the title and the speed footnote, which repeated
#   four times across a strip is noise, so a strip run draws the panels bare
#   and the strip carries them once. The geometry pipeline is identical and
#   deterministic, so the strip and the GIF agree by construction. It also
#   renders N frames instead of 48, so it costs seconds.
STRIP = int(sys.argv[sys.argv.index("--strip") + 1]) if "--strip" in sys.argv else 0
# --grid  with --strip N: lay the N panels out in TWO ROWS across the full 6.5 in
#   text width instead of one row. James 2026-09-25: the 1x4 strip printed each
#   gear at 1.7 in, too small to see a tooth move; 2x2 gives each panel 3.2 in.
GRID = "--grid" in sys.argv
if STRIP:
    N_FRAMES = STRIP

banner("motion_loop")

DR = {k: spec(f"drives.{k}.output_rpm") for k in ("v_belt", "flat_belt", "roller_chain", "helical_gear", "spur_gear")}
# the flat belt's output_rpm is the 2,900 TARGET flat_belt.py searches against; the fan
# actually turns at the achieved 2,760 (224/140 mm, 2 % slip, paper C.14)
DR["flat_belt"] = spec("drives.flat_belt.achieved_fan_rpm")
MOTOR = spec("drives.v_belt.input_rpm")
# group: (parts, signed rev/min, the part whose axis it turns about)
GROUPS = {
    "motor sheaves": (["driver_sheave", "feed_sheave"], MOTOR, "driver_sheave"),
    "rotor": (["rotor_train"], DR["v_belt"], None),
    "line shaft": (["lineshaft", "feed_sheave_ls", "flat_pulley_driver", "driver_sprocket"], MOTOR, "lineshaft"),
    "countershaft": (["countershaft", "driven_sprocket", "torque_limiter", "helical_pinion"],
                     DR["roller_chain"], "countershaft"),
    "auger": (["auger_shaft", "helical_wheel", "spur_pinion", "feed_auger"], -DR["helical_gear"], "auger_shaft"),
    "driven feed roll": (["feed_roll_shaft_driven", "spur_gear", "feed_roll_driven", "oneone_gear_driven"],
                         DR["spur_gear"], "feed_roll_shaft_driven"),
    "idler feed roll": (["feed_roll_shaft_idler", "feed_roll_idler", "oneone_gear_idler"],
                        -DR["spur_gear"], "feed_roll_shaft_idler"),
    "fan pulley": (["flat_pulley_fan"], DR["flat_belt"], "flat_pulley_fan"),
}
STATIC = ["motor", "belt_main_vbelt", "belt_feed_vbelt", "belt_flat", "belt_chain", "fan"]
# THE MACHINE AROUND THE DRIVETRAIN, added 2026-09-17. Until today this loop drew
# the drivetrain alone, on the argument that the frame, chamber, classifier and
# hoist had to come out so the gears could be seen. That is true of a SOLID
# machine and it is what made the result read as a black box: shafts turning in
# mid air, with nothing to say where in the machine they are.
#
# A CUTAWAY solves it, and it has to be a REAL BOOLEAN. The first attempt culled
# sampled faces by centroid, which is not a section at all: a face is dropped or
# kept whole, and the chamber's wall is ONE wrapped face, so it vanished entirely
# instead of being halved. No cut edge, no wall thickness, and the rotor and the
# auger flight left hanging in space looking like broken geometry. Intersecting
# the SOLID against a half space gives real cut edges and capped faces, and it
# costs nothing measurable here (all five shells together, well under a second)
# because the shells are simple. The 219 member FRAME is never cut, which is what
# would have been expensive: open tube is already see-through, and its
# triangulation is what S4 spent seventeen iterations on, so it is worth showing.
SHELL = ["chamber", "chute", "hopper", "auger_trough", "screen"]
# The near-side guard is REMOVED rather than cut. It exists to enclose the chain
# and gear side, which is +X, so a half-space intersection empties it anyway, and
# hiding those gears is the exact problem this view is fixing.
# The near-side guard is REMOVED rather than cut. It exists to enclose the chain
# and gear side, which is +X, so a half-space intersection empties it anyway, and
# hiding those gears is the exact problem this view is fixing.
#
# THE HOIST IS DRAWN AGAIN, 2026-09-18, James's call. It was dropped on 09-17
# because its 3.8 m mast set the vertical extent and squeezed the chamber, and
# that reasoning held only while the 219-member FRAME was in the picture too. The
# frame is gone now, and the hoist is where the process STARTS: a sack goes up on
# the rope and tips into the hopper, so leaving it out cut the first step off the
# story this figure tells.
HIDDEN = ["guarding"]
# The classifier is a separate vessel standing off to the +X side, not an
# enclosure over anything, so it stays whole. Cutting it would just delete it.
STRUCTURE = ["classifier", "duct_hood", "duct_pickup", "duct_fines",
             # The hoist, drawn whole: it stands on the floor, not on the mill
             # frame (hoist.py), so removing the frame does not leave it hanging.
             "hoist_jib", "hoist_drum", "hoist_sheave", "hoist_rope"]
NOT_DRAWN = ["frame", "mount"]
# THE FRAME IS NOT DRAWN AT ALL, 2026-09-18, James's call, and this replaces a
# sight tunnel cut through it. The tunnel worked, but it answered the wrong
# question: a cutaway that opens one corridor still reads as a thicket, and what
# this figure is for is the MATERIAL and the gears that move it. 219 members in
# front of that is clutter whatever shape is cut out of them. The frame has its
# own figures, the general arrangement and S4's mode shape, where it is the
# subject rather than the obstruction.
# WHICH HALF IS KEPT IS SET BY THE CAMERA, and it was wrong until 2026-09-18.
# render_iso.EYE is (-0.577, -0.577, +0.577), so the reader stands at NEGATIVE
# X and the half at X <= 0 is the one NEAREST the eye. Keeping that half put the
# intact outer wall between the reader and the interior and pointed the cut face
# away, which is why the chamber never opened however the framing was changed.
# The kept half is the FAR one, X >= CUT_X, and it is asserted against EYE below
# so a camera change cannot silently invert it again.
CUT_X = 0.0             # shells keep the FAR half from the eye, X >= CUT_X
# ROTATING PARTS THAT THE SECTION HAS TO CUT, AND WHY THEY CANNOT BE PRE-CUT.
# Both of these span the cut plane (rotor_train X -250..250, feed_auger
# X -100..100) so drawn whole their near halves sit exactly where the chamber
# wall was and block the view straight back in. Near means X <= 0 here, the side
# the eye is on, and the kept half is X >= 0 like every other cut part. They cannot simply join SHELL,
# because SHELL is cut ONCE and these turn: the cut plane's normal is X and
# every shaft in this machine turns about Y, so a rotation does not map the kept
# half onto itself. A rotor cut once at X = 0 would carry its flat cut face
# around with it. They are therefore rotated FIRST and cut SECOND, every frame.
CUT_MOVING = ("rotor_train", "feed_auger")

# MATERIAL THROUGH THE MACHINE, added 2026-09-17, and its time base is NOT the
# shafts'. The drivetrain spans 3,520 to 30 rev/min and the feed rolls meter at
# about 5 mm/s, so real transit from hopper to discharge is MINUTES while this
# loop covers 0.034 s. Nothing moves material visibly on the mechanism's clock.
# So the route is drawn to scale and the transit is not, and the figure says so
# in as many words rather than implying a rate it does not have. Every waypoint
# is read off the placed geometry, and all of them lie on X = 0, which is the
# cut plane, so the charge stays visible inside the cutaway.
def feed_path():
    """Every waypoint read off the placed geometry, from the hook to the chute."""
    y_roll, y_throat = FL.Y_ROLL, sum(FL.Y_THROAT) / 2
    z_auger = FL.AUGER[1]
    z_roll = FL.STATIONS["feed_roll_driven"][1]
    cl = spec("frame.rotor_centreline_height_mm")
    # The material starts at the sack's mouth, not at the hopper rim, so the
    # stream is continuous from the hoist down.
    z_sack = spec("hoist.lift_height_m") * 1000 - 260.0
    return np.array([
        (0.0, y_roll, z_sack),              # spilling out of the tipped sack
        (0.0, y_roll, z_roll + 480.0),      # falling through the hopper
        (0.0, y_roll, z_roll + 100.0),      # into the hopper throat
        (0.0, y_roll, z_roll),              # the feed roll nip, which meters it
        (0.0, y_roll, z_auger),             # dropped into the auger trough
        (0.0, y_throat, z_auger),           # carried along the auger to the throat
        (0.0, y_throat, FL.CROWN),          # down through the chamber crown
        (0.0, y_throat, cl),                # into the rotor's swing circle
        (0.0, y_throat, cl - 290.0),        # through the screen, below the rotor
        (0.0, y_throat, cl - 560.0),        # away down the discharge chute
    ])


N_CHARGE = 12
I_ROTOR = 7             # waypoint at which feed becomes product, sack mouth is 0


# THE SACK IS ONE PIECE ON ITS OWN CLOCK, not another lump in the stream. Spacing
# the stream evenly over a path that included the lift put EIGHT sacks on the rope
# at once, a column of hessian across the machine. A hoist lifts one sack.
#
# AND IT COMES DOWN, IT DOES NOT GO UP, which is what the modelled pose actually
# shows. hoist.py places the jib SLEWED OVER THE HOPPER with the hook fully
# raised, and says in as many words that the sack is hooked on at floor level
# with the boom swung clear of the machine. The lifting and the slew therefore
# happen outside this view. A sack rising on the drop line would climb straight
# up through the mill's own footprint, because that line is the hopper centre.
# So the sack arrives at the hook, is lowered onto the hopper mouth and tips,
# which is the step this figure is meant to show.
def sack_on_hook():
    """Centre of the sack hanging at the hook, on the rope's drop line (hoist.py
    X_DROP 0, Y_DROP Y_ROLL, hook at the full lift)."""
    return np.array([0.0, FL.Y_ROLL,
                     spec("hoist.lift_height_m") * 1000 - SACK_MM[1] / 2])
# WHAT THE MATERIAL LOOKS LIKE, and it is the design objective drawn rather than
# decorated. A dot that shrinks says only "smaller", and smaller is NOT what this
# machine is for: the objective is LIBERATION, a high aspect ratio fibrous
# fraction, with powder as the loss. So a charge goes in as a BLADE OFFCUT, a
# plate section with real proportions, and leaves the rotor as a BUNDLE OF
# FIBRES with a little dust beside them. A reader can then see the mill do its
# job, which a size change cannot show. Sizes are in millimetres of machine
# space, so they scale with the rest of the drawing.
# DRAWN OVERSIZE, AND THE FIGURE SAYS SO. At true size a 36 mm sliver is about
# two pixels long at the width this figure is placed, and the whole point is
# that the reader can SEE what the mill turns a blade section into. The route
# stays to scale; only the pieces on it are magnified, the same declared licence
# as the slowed time. The factor is one number so it can be quoted.
MAT_SCALE = 2.2
OFFCUT_MM = (44.0 * MAT_SCALE, 18.0 * MAT_SCALE)   # design fragment, 6 x 50 x 50 GFRP, edge on
FIBRE_MM = (36.0 * MAT_SCALE, 2.6 * MAT_SCALE)     # one liberated sliver, before length varies
FIBRES_PER_LUMP = 6
FINES_R_MM = 2.4 * MAT_SCALE
FINES_PER_LUMP = 3
# A 25 kg sack (hoist.sack_mass_kg) at TRUE size. Magnifying it would make the
# hoist look like it lifts a car, and it is large enough to read unaided.
SACK_MM = (400.0, 300.0)
SACK_TILT = -0.42               # radians, tipped so it is pouring, not just hanging
C_SACK = (0.70, 0.62, 0.47)     # hessian
C_OFFCUT = (0.34, 0.28, 0.20)   # dark cured laminate
# Olive rather than the straw first tried: straw sat within a shade of the
# rotor's own colour, and a fibre lying over a hammer disappeared into it.
C_FIBRE = (0.47, 0.50, 0.33)
C_FINES = (0.62, 0.63, 0.60)    # resin powder, the fraction worth NOT making


def _jitter(seed, lo, hi):
    """Repeatable pseudo-random value, so a lump looks irregular but does not
    twitch between frames."""
    x = math.sin(seed * 12.9898) * 43758.5453
    return lo + (x - math.floor(x)) * (hi - lo)
# OPEN-QUESTIONS 75: "fibre, hammers and gears sit close in tone at a distance;
# the classifier is a large pale mass behind the mechanism". Both are one
# problem: everything was within a narrow band of the same light grey, so the
# picture had no foreground. The moving parts are now DEEPER and the static
# mass is pushed further back, which is a value separation rather than a new
# palette: nothing here changes hue, and the element colours that carry meaning
# elsewhere (rotor warm, auger green, countershaft tan) keep their identity.
#
# THE PALETTE IS THE FUSION ONE, 2026-09-26, James: every part takes its colour
# from module_palette.json, the file the Fusion 360 capture script, exploded.py
# and this loop share, so the motion study reads as the same machine as the
# renders beside it. The groups below still set speed and axis; colour is per
# part now, and the RECEDE fades still push the static mass back.
_PAL = json.loads((pathlib.Path(__file__).parent / "module_palette.json").read_text())


def part_colour(p):
    r, g, b = _PAL["colour"][_PAL["module"].get(p, "steel")]
    return (r / 255, g / 255, b / 255)


def tone(rgb, shade):
    """The light darkens the part's own colour; it no longer lifts it to pastel."""
    return np.minimum(1, np.asarray(rgb) * (0.45 + 0.55 * shade))
# How far each group is pushed toward the background, 0 none and 1 invisible.
# The classifier and the hoist are STRUCTURE and take the most: they are
# context, not subject, and at this size they were competing with the gears.
# The hoist is in STRUCTURE and the sack hangs from it, so pushing it too far
# back cuts the sack loose: it floated with nothing above it at 0.46.
RECEDE = {"structure": 0.34, "shell": 0.22, "static": 0.10}
# Cropped to the gear train the shells are no longer a distant backdrop, they
# are right behind the teeth and fill most of the panel, so they have to go
# further back still or the gears read as pale shapes on pale shapes.
RECEDE_GEARS = {"structure": 0.62, "shell": 0.46, "static": 0.30}
EDGE_DARK = (0.13, 0.13, 0.15)
EDGE_PALE = (0.62, 0.64, 0.67)

asm = import_step(str(EXPORTS / "machine_assembly_render.step"))
by_label = {c.label: c for c in asm.children}
missing = [n for g in GROUPS.values() for n in g[0] if n not in by_label] + [
    n for n in STATIC + SHELL + STRUCTURE if n not in by_label]
if missing:
    raise SystemExit(f"not in machine_assembly_render.step: {missing}")


def sample(shape):
    """Each face once: list of (rings as Nx3 arrays, unit normal)."""
    faces = []
    for f in shape.faces():
        outer = _wire_points(f.outer_wire())
        if len(outer) < 3:
            continue
        rings = [np.asarray(outer)] + [np.asarray(_wire_points(w)) for w in f.inner_wires()
                                       if len(_wire_points(w)) >= 3]
        try:
            c = f.center()
            n = f.normal_at(c)
            nrm = np.array([n.X, n.Y, n.Z])
            nrm = nrm / (np.linalg.norm(nrm) or 1.0)
        except Exception:
            nrm = np.array([0.0, 0.0, 1.0])
        faces.append((rings, nrm))
    return faces


def axis_of(name):
    """(x, z) of a Y-parallel shaft axis. The rotor axis is published; others are
    the centre of a round shaft's bounding box, which lies on its axis."""
    if name is None:
        return 0.0, spec("frame.rotor_centreline_height_mm")
    bb = by_label[name].bounding_box()
    return (bb.min.X + bb.max.X) / 2, (bb.min.Z + bb.max.Z) / 2


def rot_y(theta, cx, cz):
    c, s = math.cos(theta), math.sin(theta)
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return R, np.array([cx, 0.0, cz])


_L = 8000.0
if EYE[0] >= 0:
    raise SystemExit(
        f"the eye now looks from +X (EYE = {tuple(round(float(v), 3) for v in EYE)}), so the kept "
        f"half at X >= {CUT_X:.0f} is the NEAR one and the cut faces away from the reader. "
        f"Flip the half space and the CUT_MOVING cut with it.")
HALF = Pos(CUT_X, 0.0, 0.0) * Box(_L, _L, _L, align=(Align.MIN, Align.CENTER, Align.CENTER))


def section(shape, name):
    """Intersect a shell with the half space X <= CUT_X, so what is left has real
    cut edges and capped faces rather than missing surfaces."""
    try:
        kept = shape & HALF
    except Exception as exc:
        raise SystemExit(f"sectioning {name} failed: {type(exc).__name__}: {exc}")
    if kept is None or not kept.faces():
        raise SystemExit(
            f"sectioning {name} left nothing, so it lies entirely past X = {CUT_X:.0f}. "
            f"It belongs in HIDDEN or STRUCTURE, not SHELL")
    return kept


PATH = feed_path()
SACK_AT = sack_on_hook()
_seg = np.linalg.norm(np.diff(PATH, axis=0), axis=1)
_cum = np.concatenate([[0.0], np.cumsum(_seg)])


def oblong(cx, cy, ang, length, width):
    """A rectangle of screen-space length and width, centred and rotated."""
    c, s_ = math.cos(ang), math.sin(ang)
    hx, hy = length / 2, width / 2
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    verts = [(cx + px * c - py * s_, cy + px * s_ + py * c) for px, py in corners]
    return Path(verts + [verts[0]],
                [Path.MOVETO] + [Path.LINETO] * 3 + [Path.CLOSEPOLY])


def _place(pts, cx, cy, ang):
    """Rotate a list of local (x, y) points by ang and put them at (cx, cy)."""
    c, s_ = math.cos(ang), math.sin(ang)
    verts = [(cx + px * c - py * s_, cy + px * s_ + py * c) for px, py in pts]
    return Path(verts + [verts[0]],
                [Path.MOVETO] + [Path.LINETO] * (len(verts) - 1) + [Path.CLOSEPOLY])


def sack_path(cx, cy, ang, w, h):
    """A SACK, drawn as a sack. James 2026-09-22.

    It was an `oblong`, which is to say a tan rectangle, and a rectangle is not
    a describable object: a reader has to be told it is a sack before they can
    see one. The outline below is the thing itself, gathered and tied at the
    neck where the hook takes it, bulging where the load sits, rounded at the
    base, with the mouth open at the low side because it is tipped and pouring.
    Same footprint, same true size, same tilt; only the silhouette changes.

    Local axes: +y runs to the neck, x across the body.
    """
    a, b = w / 2.0, h / 2.0
    # right side, base to neck, then mirrored back down the left
    body = [(0.10 * a, -1.00 * b), (0.58 * a, -0.94 * b), (0.88 * a, -0.72 * b),
            (1.00 * a, -0.30 * b), (0.98 * a, 0.12 * b), (0.86 * a, 0.44 * b),
            (0.55 * a, 0.60 * b)]
    # THE NECK IS COUNTER-ROTATED so it stays VERTICAL whatever the body does.
    # A sack hangs from its gathered neck and the load swings the BODY out; the
    # neck cannot lean away from the hook it is hanging on, which is what the
    # first version drew. So the body takes the tilt and the neck takes it back.
    neck = [(0.33 * a, 0.66 * b),                             # shoulder
            (0.27 * a, 0.80 * b),                             # the tie
            (0.50 * a, 0.97 * b), (0.30 * a, 1.00 * b)]       # tuft above it
    pivot = (0.0, 0.55 * b)
    c, s_ = math.cos(-ang), math.sin(-ang)
    neck = [(pivot[0] + (x - pivot[0]) * c - (y - pivot[1]) * s_,
             pivot[1] + (x - pivot[0]) * s_ + (y - pivot[1]) * c)
            for x, y in neck]
    right = body + neck
    left = [(-x, y) for x, y in reversed(right)]
    # A SACK SWINGS ABOUT THE HOOK, NOT ABOUT ITS OWN MIDDLE. Rotated about the
    # centre, the neck swept sideways and ended up hanging beside the hook
    # instead of under it. Pinning the neck apex where it would sit unrotated
    # lets the body swing out while the hang point stays put, which is both
    # what a hoisted sack does and what puts the tie under the block.
    c, s_ = math.cos(ang), math.sin(ang)
    apex = (0.0, 1.00 * b)
    dx = (apex[0] * c - apex[1] * s_) - apex[0]
    dy = (apex[0] * s_ + apex[1] * c) - apex[1]
    return _place(right + left, cx - dx, cy - dy, ang)


def offcut_path(cx, cy, ang, length, width, seed):
    """ONE PIECE OF CUT BLADE, drawn as a piece of cut blade. James 2026-09-22.

    Twelve identical rectangles strung along the feed path did not read as
    twelve objects, they read as a DASHED LINE, which is what a row of equal
    rectangles always reads as. A blade offcut is a section of cured laminate
    skin: it has the skin's curvature along its length, it tapers because the
    blade does, and both ends are fracture faces rather than saw cuts. Each
    piece is generated from its own seed, so no two are the same shape and the
    stream reads as material rather than as a dash pattern.
    """
    hl, hw = length / 2.0, width / 2.0
    # curvature of the skin, and a taper: the piece is thicker at one end
    bow = _jitter(seed, -0.45, 0.45)
    taper = _jitter(seed + 3, 0.30, 0.80)
    top, bot = [], []
    n = 5
    for i in range(n + 1):
        f = i / n                        # 0 at one end, 1 at the other
        x = -hl + 2 * hl * f
        t = hw * (1.0 - (1.0 - taper) * f)
        arc = bow * hw * math.sin(math.pi * f)
        # Roughness on both faces. A smooth taper reads as a lozenge; cured
        # laminate breaks with a ragged edge and that is what says "fractured
        # composite" rather than "pebble".
        top.append((x + _jitter(seed + 50 + i, -0.05, 0.05) * hl,
                    arc + t * _jitter(seed + 60 + i, 0.72, 1.12)))
        bot.append((x + _jitter(seed + 70 + i, -0.05, 0.05) * hl,
                    arc - t * _jitter(seed + 80 + i, 0.72, 1.12)))
    # fracture faces: a notch at each end instead of a clean edge
    e0 = _jitter(seed + 11, 0.25, 0.75)
    e1 = _jitter(seed + 17, 0.25, 0.75)
    head = [(hl + hw * 0.55 * _jitter(seed + 23, 0.2, 1.0),
             bot[-1][1] + (top[-1][1] - bot[-1][1]) * e1)]
    tail = [(-hl - hw * 0.55 * _jitter(seed + 29, 0.2, 1.0),
             bot[0][1] + (top[0][1] - bot[0][1]) * e0)]
    return _place(top + head + list(reversed(bot)) + tail, cx, cy, ang)


def on_path(u):
    """Point at fraction u along the path, and what the material IS there: a
    sack on the hook, loose feed, or the fibre and fines the rotor makes."""
    d = float(np.clip(u, 0.0, 1.0)) * _cum[-1]
    i = int(np.clip(np.searchsorted(_cum, d) - 1, 0, len(_seg) - 1))
    t = (d - _cum[i]) / (_seg[i] or 1.0)
    stage = "feed" if i < I_ROTOR else "milled"
    return PATH[i] + t * (PATH[i + 1] - PATH[i]), stage


groups = []
cut_moving = []
for gname, (parts, rpm, axis_part) in GROUPS.items():
    for p in parts:
        if p in CUT_MOVING:
            cx, cz = axis_of(axis_part)
            cut_moving.append((p, by_label[p], rpm, Axis((cx, 0.0, cz), (0.0, 1.0, 0.0)),
                               part_colour(p)))
        else:
            groups.append((gname, list(sample(by_label[p])), rpm, axis_of(axis_part),
                           part_colour(p)))
n_moving = sum(len(g[1]) for g in groups)
# Everything that does not turn, as its own zero-speed group so it can carry its
# own colour: the cut shells, the frame and structure, then the belts and bodies
# that were already here.
for gname, names, do_cut in (("shell", SHELL, True), ("structure", STRUCTURE, False),
                             ("static", STATIC, False)):
    for p in names:
        faces = list(sample(section(by_label[p], p))) if do_cut else list(sample(by_label[p]))
        groups.append((gname, faces, 0.0, (0.0, 0.0), part_colour(p)))
    if do_cut:
        print(f"  {len(names)} shells sectioned at X = {CUT_X:.0f}; "
              f"{', '.join(HIDDEN + NOT_DRAWN)} not drawn")
print(f"  {n_moving:,} moving faces, {sum(len(g[1]) for g in groups) - n_moving:,} static, "
      f"{N_FRAMES} frames")
print(f"  {len(cut_moving)} rotating parts re-cut EVERY frame: "
      f"{', '.join(p for p, *_ in cut_moving)}")

# THE CLOCK. Fast is a quarter turn of the countershaft, which is what this
# figure has always drawn and which shows the rotor. Slow is one full turn of
# the FEED ROLLS, which is the slowest thing in the machine and the one Dr.
# Honra asked to see turning.
t_loop_min = (1.0 / DR["spur_gear"]) if CLOCK == "slow" else (0.25 / DR["roller_chain"])
# The re-cut parts join the extent at their frame-0 section, so the crop holds them.
_group_pts = {}
for gname, fs, *_ in groups:
    _group_pts.setdefault(gname, []).extend(r for rings, _ in fs for r in rings)
all_pts = np.vstack([r for pts in _group_pts.values() for r in pts] +
                    [r for p, shape, *_ in cut_moving for rings, _ in sample(section(shape, p))
                     for r in rings])
# THE CROP. `mill` takes its extent from the mechanism, the cut shells and the
# sack, and lets the 3.8 m mast run off the top; `machine` is the old behaviour
# and fits everything. STRUCTURE is what holds the hoist and the classifier, so
# excluding it is exactly what stops the mast setting the vertical extent.
crop_pts = all_pts
if FRAMING == "gears":
    crop_pts = np.vstack([r for gp in GEAR_TRAIN
                          for rings, _ in sample(by_label[gp]) for r in rings])
    print(f"  cropped to the gear train: {', '.join(GEAR_TRAIN)}")
elif FRAMING == "mill":
    keep = [r for gname, pts in _group_pts.items() if gname != "structure" for r in pts]
    keep += [r for p, shape, *_ in cut_moving for rings, _ in sample(section(shape, p))
             for r in rings]
    keep.append(SACK_AT.reshape(1, 3))
    crop_pts = np.vstack(keep)
    # HEADROOM ABOVE THE SACK. Cropped tight to it, the sack sat on the top
    # edge with nothing above, which reads worse than the tall frame it
    # replaced: a sack has to hang FROM something. A margin lets the rope run
    # up and out of frame, which says there is a hoist without drawing 3.8 m
    # of mast to say it.
    _top = float(crop_pts[:, 2].max())
    _span = float(crop_pts[:, 2].max() - crop_pts[:, 2].min())
    crop_pts = np.vstack([crop_pts,
                          np.array([[float(SACK_AT[0]), float(SACK_AT[1]),
                                     _top + 0.16 * _span]])])
if ZOOM:
    _cb = by_label["chamber"].bounding_box()
    all_pts = np.array([(x, y, z) for x in (_cb.min.X, _cb.max.X)
                        for y in (_cb.min.Y, _cb.max.Y) for z in (_cb.min.Z, _cb.max.Z)])
    crop_pts = all_pts
proj_all = (crop_pts @ _M.T)[:, [0, 2]]
lo, hi = proj_all.min(axis=0), proj_all.max(axis=0)
pad = 0.05 * (hi - lo).max()

# ── THE FLOOR, OPEN-QUESTIONS 75 ──────────────────────────────────────────
# The machine stood on nothing once the frame stopped being drawn, so it read
# as floating. The floor sits at the LOWEST point of the drawn geometry, which
# is where the hoist base plate and the fan stand feet already are, so it is
# not a chosen height: it is the plane the machine was always standing on.
FLOOR_TILES = []
if FLOOR:
    z_floor = float(all_pts[:, 2].min())
    x0, x1 = float(all_pts[:, 0].min()), float(all_pts[:, 0].max())
    y0, y1 = float(all_pts[:, 1].min()), float(all_pts[:, 1].max())
    # THE MARGINS ARE ASYMMETRIC AND THAT IS THE WHOLE TRICK. render_iso.EYE is
    # (-0.577, -0.577, +0.577), so the reader stands at negative X and negative
    # Y. Extending the floor generously TOWARD the eye and barely away from it
    # puts the far edge just behind the machine, where it reads as a horizon.
    # Extended equally in both, the far edge projects high up the canvas and
    # the result reads as a grey backdrop with the machine swimming in it.
    dx, dy = x1 - x0, y1 - y0
    quad = np.array([(x0 - 0.70 * dx, y0 - 0.70 * dy, z_floor),
                     (x1 + 0.45 * dx, y0 - 0.70 * dy, z_floor),
                     (x1 + 0.45 * dx, y1 + 0.10 * dy, z_floor),
                     (x0 - 0.70 * dx, y1 + 0.10 * dy, z_floor)])
    _q = (quad @ _M.T)[:, [0, 2]]
    FLOOR_TILES.append((-1e9, Path(list(_q) + [_q[0]],
                                   [Path.MOVETO] + [Path.LINETO] * 3 + [Path.CLOSEPOLY]),
                        (0.902, 0.910, 0.920, 1.0), (0.80, 0.81, 0.83)))
    print(f"  floor drawn at Z = {z_floor:.0f} mm, "
          f"{(x1 - x0) / 1000:.2f} x {(y1 - y0) / 1000:.2f} m plus margin")

OUT.mkdir(parents=True, exist_ok=True)
frames, rgb_frames = [], []
for k in range(N_FRAMES):
    t = t_loop_min * k / N_FRAMES
    tiles = list(FLOOR_TILES)
    for gname, faces, rpm, (cx, cz), colour in groups:
        rgb = np.array(matplotlib.colors.to_rgb(colour))
        fade = (RECEDE_GEARS if FRAMING == "gears" else RECEDE).get(gname, 0.0)
        # A part turning more than BLUR_REV of a revolution between frames
        # cannot be drawn sharp without lying about where it is, so it is
        # stamped at BLUR_SUB angles around a whole revolution instead.
        n_sub = BLUR_SUB if abs(rpm) * t_loop_min > BLUR_REV_LOOP else 1
        alpha = BLUR_ALPHA if n_sub > 1 else 1.0
        edge = (*(EDGE_PALE if fade >= 0.2 or n_sub > 1 else EDGE_DARK), alpha)
        for sidx in range(n_sub):
            theta = 2 * math.pi * rpm * t + (2 * math.pi * sidx / n_sub if n_sub > 1 else 0.0)
            R, ctr = rot_y(theta, cx, cz)
            for rings, nrm in faces:
                moved = [(r - ctr) @ R.T + ctr for r in rings]
                q = [m @ _M.T for m in moved]
                depth = float(np.mean(-q[0][:, 1]))
                shade = 0.35 + 0.65 * abs(float((R @ nrm) @ LIGHT))
                verts, codes = [], []
                for ring in q:
                    uv = ring[:, [0, 2]]
                    verts += list(uv) + [uv[0]]
                    codes += [Path.MOVETO] + [Path.LINETO] * (len(uv) - 1) + [Path.CLOSEPOLY]
                face = tone(rgb, shade)
                face = face + (1.0 - face) * fade        # push it toward the background
                tiles.append((depth, Path(verts, codes), (*face, alpha), edge))
    # Rotated first, cut second, so the cut face stays on X = 0 as the part turns.
    for p, shape, rpm, axis, colour in cut_moving:
        # A part that is BOTH cut every frame and spinning too fast to resolve
        # is held at one angle and drawn translucent. Stamping it around a
        # revolution would mean a boolean per stamp per frame, and the reader
        # gains nothing over a smear that says "this is not resolvable".
        blurred = abs(rpm) * t_loop_min > BLUR_REV_LOOP
        turned = shape.rotate(axis, 0.0 if blurred else
                              math.degrees(2 * math.pi * rpm * t))
        alpha = 0.34 if blurred else 1.0
        edge = (*(EDGE_PALE if blurred else EDGE_DARK), alpha)
        rgb = np.array(matplotlib.colors.to_rgb(colour))
        for rings, nrm in sample(section(turned, p)):
            q = [r @ _M.T for r in rings]
            depth = float(np.mean(-q[0][:, 1]))
            shade = 0.35 + 0.65 * abs(float(nrm @ LIGHT))
            verts, codes = [], []
            for ring in q:
                uv = ring[:, [0, 2]]
                verts += list(uv) + [uv[0]]
                codes += [Path.MOVETO] + [Path.LINETO] * (len(uv) - 1) + [Path.CLOSEPOLY]
            tiles.append((depth, Path(verts, codes), (*tone(rgb, shade), alpha), edge))
    # The sack hangs on the hook and TIPS there. It does not travel: the hook
    # block is modelled at the full lift and does not move, so a sack drawn
    # descending away from it reads as a sack floating in mid air, which the
    # first attempt did. Tipped on the hook, with the offcut streaming out of it
    # into the hopper, is both true to the modelled pose and the step this
    # figure exists to show.
    # THE MATERIAL IS NOT DRAWN ON THE GEAR CROP. At this zoom the charge is
    # drawn several times oversize and lands on top of the teeth as unexplained
    # dark blocks, which is worse than absent: this crop is about the mechanism
    # and the mill-framed loop is where the material story is told.
    if FRAMING != "gears":
        _q = SACK_AT @ _M.T
        tiles.append((float(-_q[1]) + 1e3,
                      sack_path(float(_q[0]), float(_q[2]), SACK_TILT, *SACK_MM),
                      (*matplotlib.colors.to_rgb(C_SACK), 1.0), EDGE_DARK))

    # The material. Blade offcut in, liberated fibre and fines out.
    for j in range(0 if FRAMING == "gears" else N_CHARGE):
        u = (j / N_CHARGE + k / N_FRAMES) % 1.0
        pt, stage = on_path(u)
        ahead, _ = on_path(min(u + 0.004, 1.0))
        q, q_ahead = pt @ _M.T, ahead @ _M.T
        cx, cy, depth = float(q[0]), float(q[2]), float(-q[1]) + 1e3
        # Travel direction ON SCREEN, so a piece lies along its own path rather
        # than at an angle the projection would contradict.
        ang = math.atan2(float(q_ahead[2]) - cy, float(q_ahead[0]) - cx)
        if stage == "feed":
            # EVERY PIECE AT THE SAME ANGLE IS A DASH PATTERN whatever shape
            # it is: it was the alignment as much as the rectangle. Cut blade
            # tumbling down a chute does not stay square to its own path, so
            # each piece takes its own attitude and its own size.
            sd = j * 13 + 5
            tiles.append((depth,
                          offcut_path(cx, cy, ang + _jitter(sd + 31, -0.85, 0.85),
                                      OFFCUT_MM[0] * _jitter(sd + 37, 0.80, 1.30),
                                      OFFCUT_MM[1] * _jitter(sd + 41, 0.52, 0.92),
                                      seed=sd),
                          (*matplotlib.colors.to_rgb(C_OFFCUT), 1.0), EDGE_DARK))
            continue
        # A shredded bundle: slivers of differing length, staggered ALONG the
        # path and only loosely aligned to it, which is what liberated fibre
        # looks like. A tight fan read as an arrowhead pointing down the chute.
        for i in range(FIBRES_PER_LUMP):
            seed = j * 31 + i
            along = _jitter(seed, -16.0, 16.0) * MAT_SCALE
            across = _jitter(seed + 7, -11.0, 11.0) * MAT_SCALE
            tilt = _jitter(seed + 13, -0.45, 0.45)
            length = FIBRE_MM[0] * _jitter(seed + 19, 0.7, 1.15)
            tiles.append((depth, oblong(cx + along * math.cos(ang) - across * math.sin(ang),
                                        cy + along * math.sin(ang) + across * math.cos(ang),
                                        ang + tilt, length, FIBRE_MM[1]),
                          (*matplotlib.colors.to_rgb(C_FIBRE), 1.0), EDGE_DARK))
        for i in range(FINES_PER_LUMP):
            seed = j * 17 + i
            tiles.append((depth, Path.circle((cx + _jitter(seed, -22.0, 22.0) * MAT_SCALE,
                                              cy + _jitter(seed + 5, -18.0, 18.0) * MAT_SCALE),
                                             FINES_R_MM),
                          (*matplotlib.colors.to_rgb(C_FINES), 1.0), EDGE_DARK))
    tiles.sort(key=lambda x: x[0])
    fig, ax = plt.subplots(figsize=(9, 7.5))
    ax.add_collection(PathCollection([t[1] for t in tiles],
                                     facecolors=[t[2] for t in tiles],
                                     edgecolors=[t[3] for t in tiles], linewidths=0.2))
    ax.set_xlim(lo[0] - pad, hi[0] + pad)
    ax.set_ylim(lo[1] - pad, hi[1] + pad)
    ax.set_aspect("equal")
    ax.axis("off")
    if not STRIP:
        ax.set_title("Cutaway motion, sack to fibre, relative speeds to scale, "
                     "time slowed", fontsize=11, loc="left")
    # ONLY THE SPEEDS STAY IN THE FIGURE. They are data labels, which the rules
    # keep. What is cut away, what is not drawn, the oversize factor and the
    # slowed transit are all EXPLANATION, and explanation belongs in the paper's
    # caption, once. The long two-line footnote that used to sit here also set
    # the canvas width, so cutting it makes the machine itself bigger on the page.
    # CAPTION_NOTE below is printed at the end of a run so the caption can be
    # written from the run rather than remembered.
    if not STRIP:
        ax.text(0.0, -0.01, "rev/min: rotor {:.0f}, motor and line shaft {:.0f}, "
                "fan {:.0f}, countershaft {:.0f}, auger {:.0f}, feed rolls {:.0f} "
                "(counter-rotating)".format(
                    DR["v_belt"], MOTOR, DR["flat_belt"], DR["roller_chain"],
                    DR["helical_gear"], DR["spur_gear"]),
                transform=ax.transAxes, fontsize=8, color="#4a4f57", va="top")
    buf = io.BytesIO()
    fig.savefig(buf, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    rgb_frames.append(Image.open(buf).convert("RGB"))
    frames.append(rgb_frames[-1].convert("P", palette=Image.ADAPTIVE))
    if k == 0:
        rgb_frames[0].save(OUT / f"drivetrain_frame0{SUFFIX}.png")

if STRIP:
    # The characteristic shaft is the SLOWEST thing the clock resolves, because
    # that is what the reader is being asked to watch: the feed rolls on the
    # slow clock, the rotor on the fast one.
    c_name, c_rpm = (("feed rolls", DR["spur_gear"]) if CLOCK == "slow"
                     else ("rotor", DR["v_belt"]))
    w, h = rgb_frames[0].size
    rows = 2 if GRID else 1
    cols = -(-STRIP // rows)
    width = 6.5 if GRID else 7.0
    panel_w = width / cols
    fig, axes = plt.subplots(rows, cols, figsize=(width, rows * (panel_w * h / w + 0.30)))
    axes = axes.ravel() if GRID else axes
    for i, ax in enumerate(axes):
        ax.imshow(rgb_frames[i])
        ax.axis("off")
        deg = 360.0 * c_rpm * t_loop_min * i / N_FRAMES
        ax.set_title(f"({chr(97 + i)})  {c_name} {deg:.0f}" + r"$\degree$",
                     fontsize=9 if GRID else 7.5, color="#16202b")
    fig.subplots_adjust(left=0.004, right=0.996, top=0.95 if GRID else 0.93, bottom=0.004,
                        wspace=0.02, hspace=0.10)
    strip = OUT / f"drivetrain_{'grid' if GRID else 'strip'}{SUFFIX}.png"
    fig.savefig(strip, dpi=300, facecolor="white")
    plt.close(fig)
    print(f"  -> {strip}  ({STRIP} panels, one loop of the {CLOCK} clock)")
    print(f"     {c_name} turn {360.0 * c_rpm * t_loop_min:.0f} deg over the strip")
    raise SystemExit(0)

gif = OUT / f"drivetrain_loop{SUFFIX}.gif"
frames[0].save(gif, save_all=True, append_images=frames[1:], duration=int(1000 * LOOP_S / N_FRAMES), loop=0)
print(f"  one loop = {t_loop_min * 60:.4f} s of machine time; rotor turns "
      f"{DR['v_belt'] * t_loop_min:.2f} rev, feed rolls {DR['spur_gear'] * t_loop_min * 360:.1f} deg")
print(f"  -> {gif}  ({DPI} dpi, {rgb_frames[0].size[0]} x {rgb_frames[0].size[1]})")
if MP4:
    # Written from the SAME frames as the GIF, so the two cannot disagree.
    # yuv420p and even dimensions are what PowerPoint and Keynote will play.
    import shutil
    import subprocess
    import tempfile
    if not shutil.which("ffmpeg"):
        raise SystemExit("--mp4 needs ffmpeg on PATH")
    mp4 = OUT / f"drivetrain_loop{SUFFIX}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        for i, im in enumerate(rgb_frames):
            im.save(f"{tmp}/f{i:03d}.png")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{N_FRAMES / LOOP_S:.4f}",
               "-i", f"{tmp}/f%03d.png", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
               "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", str(mp4)]
        subprocess.run(cmd, check=True)
    print(f"  -> {mp4}  (H.264, {N_FRAMES / LOOP_S:.0f} fps, loop it in the slide)")
CAPTION_NOTE = (
    f"CAPTION MUST CARRY (it is no longer in the figure):\n"
    f"    near half of the chamber, hopper, chute, screen, rotor and auger cut away at X = {CUT_X:.0f};\n"
    f"    frame, chamber brackets and the near-side guard not drawn;\n"
    f"    a 25 kg sack hangs tipped on the hook and streams blade offcut into the hopper\n"
    f"    (hooking on and slewing over happen off this view), then\n"
    f"    liberated fibre and fines out, loose material drawn {MAT_SCALE:.1f}x oversize "
    f"(the sack is true size);\n"
    f"    charge route is to scale, its transit is NOT (minutes of real time against "
    f"{t_loop_min * 60:.3f} s of loop);\n"
    f"    relative speeds are exact, absolute time is slowed.")
print(CAPTION_NOTE)
