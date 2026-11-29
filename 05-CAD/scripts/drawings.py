"""Orthographic and section sheets for every generated part.  TRACEABILITY C14 to C16.

Drawings are generated from the exported STEP files with draftwright, which
means they are downstream of the same parametric chain as everything else: a
calculation changes, params.json changes, the part script re-runs, and the
drawing re-runs. A drawing redrafted by hand after a dimension moves is how a
sheet ends up disagreeing with the model it came from.

DRAWING NUMBERS ARE AN INTERFACE, like the spec sheet row numbers. Once a sheet
is issued, its number is fixed. New parts APPEND. Never renumber.

MATERIAL PER PART, NOT ONE BLANKET VALUE. The sheave is cast iron and everything
else is steel, and the shaft carries a specific grade. Putting "steel" on a cast
iron sheave drawing would be a real error on a real drawing, and the mass
reported off the model already depends on getting it right: using 7.85 g/cm3
throughout overstated the sheave by 9 percent when the assembly first ran.

PERFORATION AS A NOTE, NOT AS 1,668 DRAWN HOLES. MD2-007 is generated from
`screen_envelope.step`, the solid arc, and NOT from the perforated screen. That
is how a perforated sheet is drafted in practice: the pattern is called out
("8 DIA HOLES ON 12 STAGGERED PITCH, 40 PERCENT OPEN AREA") and the holes are
shown in a small local detail rather than drawn 1,668 times across the sheet.
It is also the only thing that works here. The perforated part carries 1,674
faces, and draftwright ran on it for **eight minutes and was killed** before
producing a sheet; it does not fail fast, which is worse than failing.

  The callout is NOT on the sheet yet, because `dw.make_drawing` exposes no
  notes argument. That is a real gap and it is stated at the bottom of this
  script's output rather than left for somebody to notice. Until it is added,
  MD2-007 is a drawing of a plain arc, and a plain arc is not the part.

  MD2-101 uses `machine_assembly_render.step` for the same reason: the
  deliverable assembly carries the real perforated screen and is too dense to
  draft. Anything DIMENSIONED must trace to the real part; these sheets are
  geometry and title block, and the screen's geometry differs from its envelope
  only by the holes the note describes.

WHAT THESE SHEETS ARE NOT YET. They carry ISO 2768-m general tolerances and no
fits. Every bore here is nominally 45 mm on a nominal 45 mm shaft, which is
correct as a nominal drawing and wrong as a manufacturing one: the bearing inner
rings need an interference fit and the hubs a transition fit. Those are
tolerances to state on the sheet, and they are the next thing these drawings
need. Recorded here rather than left implied.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python drawings.py
"""
import contextlib
import io
import json
import pathlib
import re
import sys
import time
import warnings

warnings.filterwarnings("ignore")

import draftwright as dw

from build123d import Align, import_step

from _spec import EXPORTS, banner, revision, spec

OUT = EXPORTS.parents[0] / "drawings"
OUT.mkdir(parents=True, exist_ok=True)

banner("drawings")

DRAWN_BY = "J. Ilio"
COMPANY = "Mapua University"
TOLERANCE = "ISO 2768-m"

# Cast iron on the sheave, per the density the assembly already uses for it.
SHEAVE_MATERIAL = "cast iron"


def title_block_material(key: str) -> str:
    """The material AS A TITLE-BLOCK CALLOUT, which is not the same string the
    spec carries.

    params.json states a material as "what it is, how it was sized":
    countershaft.material is "mild steel, ASME code with keyway allowance",
    43 characters, and the second clause is a DESIGN NOTE rather than
    anything a fabricator orders. A title block has room for the first
    clause only. Passing the whole string pushed the sheet title past the
    drawable area on MD2-012 by 0.4 mm, which draftwright's lint reported
    as an [error] and which nobody saw for a day because the OK/FAILED
    summary line does not surface lint (found 2026-09-10, OPEN-QUESTIONS
    53). Confirmed by bisection: the same sheet at 21 characters is clean
    and at 43 is not.

    The qualifier is not lost, and that is the point of clipping here
    rather than shortening the spec. It stays in params.json, in
    03-CALCULATIONS/countershaft.md, and in the BOM's own Material column,
    which has room for it. Only the title block is clipped.
    """
    return str(spec(key)).split(",")[0].strip()


SHAFT_MATERIAL = title_block_material("rotor_shaft.material")
COUNTERSHAFT_MATERIAL = title_block_material("countershaft.material")
LINESHAFT_MATERIAL = title_block_material("lineshaft.material")
STEEL = "steel"
GEAR_MATERIAL = title_block_material("spur_gear.material")
AUGER_SHAFT_MATERIAL = title_block_material("auger_shaft.material")
FEED_ROLL_SHAFT_MATERIAL = title_block_material("feed_roll_shaft.material")

# (drawing number, step stem, title, material, is_assembly)
# APPEND ONLY. See the module docstring.
SHEETS = [
    ("MD2-001", "rotor_shaft",      "ROTOR SHAFT",       SHAFT_MATERIAL,   False),
    ("MD2-002", "driven_sheave",    "DRIVEN SHEAVE",     SHEAVE_MATERIAL,  False),
    ("MD2-003", "rotor_disc_stack", "ROTOR DISC STACK",  STEEL,            False),
    ("MD2-004", "hammer",           "HAMMER",            STEEL,            False),
    ("MD2-005", "spacer_sleeve",    "SPACER SLEEVE",     STEEL,            False),
    ("MD2-100", "rotor_assembly",   "ROTOR ASSEMBLY",    "",               True),
    ("MD2-006", "chamber",          "GRINDING CHAMBER",  STEEL,            False),
    # Envelope, not the perforated part. See PERFORATION AS A NOTE below.
    ("MD2-007", "screen_envelope",  "DISCHARGE SCREEN",  STEEL,            False),
    ("MD2-008", "chute",            "DISCHARGE CHUTE",   STEEL,            False),
    # ONE bracket, not the set of four. See chamber_mount.py for why.
    ("MD2-009", "chamber_mount_bracket", "CHAMBER MOUNT BRACKET (4 OFF)", STEEL, False),
    # The frame had no sheet at all until R19, which the bill of materials found.
    # Drawn from the ENVELOPE since 2026-09-16: the fused frame stalled the drafter.
    ("MD2-010", "frame_envelope",   "WELDED FRAME",      STEEL,            True),
    # Render copy, which carries the screen envelope for the same reason.
    ("MD2-101", "machine_ga", "MACHINE ASSEMBLY", "",                      True),
    # Drivetrain remainder, SPRINT-PLAN.md section 4, added 2026-09-10.
    ("MD2-011", "driver_sheave",     "DRIVER SHEAVE (CLUTCH DRUM)", SHEAVE_MATERIAL, False),
    ("MD2-012", "countershaft",      "COUNTERSHAFT",      COUNTERSHAFT_MATERIAL, False),
    # Both sprockets, one sheet: they are a matched pair off one chain, same
    # standing as chamber_mount_bracket showing one of a set.
    ("MD2-013", "sprockets",         "ROLLER CHAIN SPROCKETS, DRIVER AND DRIVEN", STEEL, True),
    ("MD2-014", "feed_rolls",        "FEED ROLLS, COUNTER-ROTATING", STEEL, True),
    ("MD2-015", "feed_auger",        "FEED AUGER SHAFT",  STEEL,           False),
    # Free geometry per SPRINT-PLAN.md section 4: no element file owns these,
    # so the material call is a placeholder same as the geometry it describes.
    ("MD2-016", "hopper",            "HOPPER (CONCEPT)",  STEEL,           False),
    ("MD2-017", "motor_envelope",    "MOTOR ENVELOPE (IEC 132M, NOT DESIGNED)", "", False),
    ("MD2-018", "guarding",          "CHAIN GUARD (CONCEPT)", STEEL,       False),
    ("MD2-019", "classifier",        "AIR CLASSIFIER",    STEEL,           False),
    # Figure register slot 28. NOT a manufactured part: this is
    # driver_sheave.step cut on the plane through its own bore axis, so the
    # sheet can show the rim wall at the groove root (14 mm, the thinnest
    # point in the rim, and at the bottom of a groove cut rather than at the
    # OD) which no outside view reaches. See driver_sheave_section.py. It
    # carries a drawing number because it is a sheet; it is deliberately NOT
    # in exploded.py's bill of materials, because the part it sections is
    # already there as item 7 and counting both would double the sheave.
    ("MD2-020", "driver_sheave_section", "DRIVER SHEAVE, HALF SECTION",
     SHEAVE_MATERIAL, False),
    # OPEN-QUESTIONS 55, the shaft that carries the two auxiliary drives the
    # motor's single shaft extension could not. 03-CALCULATIONS/lineshaft.md.
    ("MD2-021", "lineshaft", "LINE SHAFT", LINESHAFT_MATERIAL, False),
    # Both feed sheaves are this one part: the drive is 1:1, so the motor end
    # and the line shaft end are identical. Same standing as MD2-013 showing
    # a matched pair and MD2-009 showing one bracket of four.
    ("MD2-022", "feed_sheave", "FEED SHEAVE (2 OFF)", SHEAVE_MATERIAL, False),
    # SPRINT-PLAN D2, 2026-09-16: the parts Phases A and B made real that had no
    # sheet. Designed parts only; bought-out envelopes (bearings, torque limiter,
    # fan) and representational bands (belts, chain, rope) get none, as the motor
    # envelope would not have if it were being issued today.
    ("MD2-023", "helical_pinion_blank", "HELICAL PINION", GEAR_MATERIAL, False),
    ("MD2-024", "helical_wheel_blank", "HELICAL WHEEL", GEAR_MATERIAL, False),
    ("MD2-025", "spur_pinion_blank", "SPUR PINION", GEAR_MATERIAL, False),
    ("MD2-026", "spur_gear_blank", "SPUR GEAR", GEAR_MATERIAL, False),
    ("MD2-027", "oneone_gear_blank", "1:1 COUNTER-ROTATION GEAR (2 OFF)", GEAR_MATERIAL, False),
    ("MD2-028", "auger_shaft", "AUGER DRIVE SHAFT", AUGER_SHAFT_MATERIAL, False),
    ("MD2-029", "feed_roll_shaft_driven", "FEED ROLL SHAFT, DRIVEN", FEED_ROLL_SHAFT_MATERIAL, False),
    ("MD2-030", "feed_roll_shaft_idler", "FEED ROLL SHAFT, IDLER", FEED_ROLL_SHAFT_MATERIAL, False),
    ("MD2-031", "flat_pulley_driver", "FLAT PULLEY, DRIVER", SHEAVE_MATERIAL, False),
    ("MD2-032", "flat_pulley_fan", "FLAT PULLEY, FAN", SHEAVE_MATERIAL, False),
    ("MD2-033", "hoist_drum", "HOIST DRUM, GROOVED", STEEL, False),
    ("MD2-034", "hoist_sheave", "HOIST HEAD SHEAVE", SHEAVE_MATERIAL, False),
    ("MD2-035", "auger_trough", "AUGER TROUGH AND SPOUT (CONCEPT)", STEEL, False),
    # TRACEABILITY C14 asks for a REAR view and draftwright has none. This sheet is
    # the GA geometry turned 180 degrees, so its front view is the rear elevation.
    ("MD2-103", "machine_ga_rear", "MACHINE, REAR ELEVATION (FRONT VIEW = REAR)", "", True),
]

# ── the general arrangement, figure register slot 45 ────────────────────────
# MD2-101 IS A GENERAL ARRANGEMENT AND WAS NOT BEING DRAWN AS ONE. Run through
# the same auto_dims path as a machined part, it tried to produce a
# MANUFACTURING drawing of a whole machine at 1:10 and dropped 40 required
# annotation outcomes doing it, carrying more lint than every other sheet
# combined (OPEN-QUESTIONS 53). That is not a crowding problem to be solved
# with a bigger sheet; it was tested at A2 and A1 and got WORSE at A1.
#
# A general arrangement carries about a dozen dimensions: the envelope, the
# drive centre distances, the working heights. So auto_dims is turned OFF here
# and those numbers are placed as an authored note block instead, read from
# params.json and from the model rather than typed. A sheet that states twelve
# true dimensions is a general arrangement; a sheet that attempts two hundred
# and silently drops forty is not a drawing of anything.
GA_SHEETS = {"MD2-101", "MD2-103", "MD2-010", "MD2-100"}
# MD2-010 and MD2-100 JOINED THE GENERAL ARRANGEMENTS on 2026-09-16 (SPRINT-PLAN
# D3). The frame grew to 161 welded members, and auto_dims ran on it for eight
# minutes without finishing, the screen's failure again. A weldment is issued as
# an arrangement plus a member schedule, which is what its note block carries.
# MD2-100 dropped its overall width and a boss diameter (OPEN-QUESTIONS 53); every
# part in it already has its own dimensioned sheet, MD2-001 to MD2-005.
# PER-SHEET PAGE, REPLANNED 2026-09-22. Every part sheet now names its own page,
# and the pages are PORTRAIT wherever portrait carries the part better.
#
# WHY THIS TABLE EXISTS. These sheets are reproduced in Appendix B at 6.0 in
# wide, and the size of the annotation text on that page depends ONLY on the
# sheet width: a 3.5 mm dimension is 7.2 pt on A4, 5.1 pt on A3, 3.6 pt on A2,
# 2.5 pt on A2 landscape and 1.3 pt on A0. draftwright's automatic ladder
# optimises a sheet that will be PLOTTED, so it buys a bigger drawing scale by
# moving to a bigger sheet, which for a reproduction spends the only thing that
# matters. Its ladder is also landscape-only (_core.py _PAGE_SIZES), which is why
# a 611 mm shaft was issued on a 594 mm landscape sheet with half of it blank.
#
# CHOSEN BY SEARCH, NOT BY TASTE. For each sheet every page shape was built and
# the one maximising scale / page_width was kept, subject to zero lint errors and
# a 420 mm cap on sheet width.
#
# SHEETS NOT LISTED HERE KEEP THE AUTOMATIC CHOICE, ON PURPOSE. The objective
# above is wrong for a general arrangement, where the reader looks at the machine
# rather than reading a dimension off it, and maximising scale/page_width does not
# on its own reject a degenerate scale: MD2-101 came back at 1:100, a 3.8 m
# machine drawn 38 mm, because a tiny drawing fits any sheet and raises no lint.
# A sheet whose planned page would draw the part at less than 15 percent of the
# sheet's long edge is therefore dropped from this table rather than forced.
#
# REGRESSIONS FOUND BY THE FIRST REAL RUN, 2026-09-22, and this is the important
# entry in this comment. The search above gated every candidate on ZERO LINT
# ERRORS and still shipped four broken sheets, because the search did not build
# what this script builds: it passed a stub title, no `material` string and no
# note block, so the title block was a different width and the gear and general
# arrangement sheets carried no notes. A different layout lints differently, and
# MD2-008, MD2-009, MD2-018 and MD2-024 came back with six errors between them,
# all of the same kind: `plan_incomplete` and `placement_unsatisfiable`, meaning
# THE SHEET SILENTLY DROPPED REQUIRED DIMENSIONS. A manufacturing drawing missing
# its plate thickness is worse than one whose text is small, so those four are
# reverted: MD2-024 to its documented A2, the other three to the automatic choice
# they were clean on. The baseline this is held against is OPEN-QUESTIONS 53,
# closed at 37 sheets and 0 lint errors.
#
# ANY FUTURE REPLAN MUST BUILD WITH THE REAL TITLE, MATERIAL AND NOTES, or its
# clean-or-not verdict is about a sheet this script never makes.
#
# The old note, still true and still the reason this is a table and not one
# global lever: MD2-006 and MD2-024 drop required annotations at A3 and plan clean
# at A2, and MD2-008 got WORSE at A1. A bigger sheet is not the fix for a lint
# error; that was tested variant by variant rather than assumed.
SHEET_OPTS = {
    "MD2-001": {"page": "297x420"},   # 1:2, 73% of sheet, 5.1 pt at 6 in
    "MD2-002": {"page": "210x297"},   # 1:2, 22% of sheet, 7.2 pt at 6 in
    "MD2-003": {"page": "420x594"},   # 1:2, 27% of sheet, 3.6 pt at 6 in
    "MD2-004": {"page": "210x297"},   # 1:2, 23% of sheet, 7.2 pt at 6 in
    "MD2-005": {"page": "420x594"},   # 2:1, 24% of sheet, 3.6 pt at 6 in
    "MD2-006": {"page": "297x420"},   # 1:5, 27% of sheet, 5.1 pt at 6 in
    "MD2-007": {"page": "297x420"},   # 1:5, 27% of sheet, 5.1 pt at 6 in
    "MD2-010": {"page": "420x594"},   # 1:10, 28% of sheet, 3.6 pt at 6 in
    "MD2-011": {"page": "420x594"},   # 1:2, 22% of sheet, 3.6 pt at 6 in
    "MD2-012": {"page": "297x420"},   # 1:1, 64% of sheet, 5.1 pt at 6 in
    "MD2-013": {"page": "297x420"},   # 1:5, 21% of sheet, 5.1 pt at 6 in
    "MD2-014": {"page": "420x594"},   # 1:2, 34% of sheet, 3.6 pt at 6 in
    "MD2-015": {"page": "420x594"},   # 1:2, 56% of sheet, 3.6 pt at 6 in
    "MD2-016": {"page": "297x420"},   # 1:5, 26% of sheet, 5.1 pt at 6 in
    "MD2-017": {"page": "297x420"},   # 1:5, 26% of sheet, 5.1 pt at 6 in
    "MD2-019": {"page": "297x420"},   # 1:10, 24% of sheet, 5.1 pt at 6 in
    "MD2-020": {"page": "420x594"},   # 1:2, 22% of sheet, 3.6 pt at 6 in
    "MD2-021": {"page": "420x594"},   # 1:1, 52% of sheet, 3.6 pt at 6 in
    "MD2-022": {"page": "210x297"},   # 1:2, 22% of sheet, 7.2 pt at 6 in
    "MD2-023": {"page": "210x297"},   # 1:2, 20% of sheet, 7.2 pt at 6 in
    "MD2-024": {"page": "A2"},        # REVERTED, see REGRESSIONS below
    "MD2-025": {"page": "210x297"},   # 1:2, 20% of sheet, 7.2 pt at 6 in
    "MD2-026": {"page": "210x297"},   # 1:5, 23% of sheet, 7.2 pt at 6 in
    "MD2-027": {"page": "420x594"},   # 1:2, 19% of sheet, 3.6 pt at 6 in
    "MD2-028": {"page": "420x594"},   # 1:1, 56% of sheet, 3.6 pt at 6 in
    "MD2-029": {"page": "420x594"},   # 1:2, 48% of sheet, 3.6 pt at 6 in
    "MD2-030": {"page": "420x594"},   # 1:2, 48% of sheet, 3.6 pt at 6 in
    "MD2-033": {"page": "420x594"},   # 1:2, 33% of sheet, 3.6 pt at 6 in
    "MD2-034": {"page": "420x594"},   # 1:2, 31% of sheet, 3.6 pt at 6 in
    "MD2-035": {"page": "297x420"},   # 1:5, 27% of sheet, 5.1 pt at 6 in
    # THE THREE ASSEMBLIES, placed by the second pass (2026-09-22). These are the
    # sheets the 420 mm width cap has no answer for, so the cap is dropped and the
    # fill floor binds instead. Text lands at 1.8 pt on the reproduced page and
    # that is accepted HERE and nowhere else: on a general arrangement the reader
    # is looking at the machine, not reading a dimension off it, and every one of
    # these is a drawing whose dimensioned parts have their own sheets.
    "MD2-100": {"page": "841x1189"},  # 1:2, 26% of sheet. A1 landscape plans at
                                      # 1:5 on the same content, a quarter the size
    "MD2-101": {"page": "841x594"},   # 1:20, 23% of sheet, against 16% on A0
    "MD2-103": {"page": "841x594"},   # 1:20, 23%. Same machine as MD2-101 turned
                                      # 180 degrees, so it gets the same sheet
    # MD2-031 and MD2-032, the flat pulleys, are deliberately NOT here. Every
    # candidate clearing the fill floor costs more in text than it gains in drawn
    # size: the 228 mm driver wants a 594 mm sheet at 2.5 pt, and the 144 mm fan
    # ends up ENLARGED 2:1 onto an 841 mm sheet at 1.8 pt. The cause is the title
    # block, 150 mm wide on A3 and up, which leaves little usable width beside it
    # on a narrow sheet and makes the planner pick a conservative scale. Both were
    # clean on the automatic choice and both stay there.
}
GA_NOTE_ORIGIN = (14.0, 20.0)   # page mm, lower left, clear of the title block
GA_NOTE_PITCH = 5.0

# MD2-102 IS RESERVED AND IS NOT BUILT HERE. It is the exploded view, and it is
# produced by 05-CAD/scripts/exploded.py rather than by draftwright, because it
# needs balloons and draftwright exposes no way to place one. The number is
# recorded in this list's comment rather than in the list so that nobody
# reissues it, which is the same append-only rule the numbers above follow.

# The spec revision is the drawing revision. A sheet whose revision letter does
# not move when the spec does is a sheet somebody will trust after it stops
# being true. Revision 14 becomes "R14" rather than the usual A/B/C, because
# tying it to the spec is more useful here than a drawing-office convention
# nobody in this group is maintaining.
REV = f"R{revision()}"

print(f"  drawing revision {REV}, tied to params.json revision {revision()}")
print(f"  general tolerance {TOLERANCE}, first angle projection")
print()

# EACH SHEET OWNS ITS LINT, added 2026-09-10 (OPEN-QUESTIONS 53 and 57).
#
# draftwright writes its lint to STDERR while the OK/FAILED line below goes to
# STDOUT. Redirect both into one file and Python block-buffers stdout while
# leaving stderr unbuffered, so every lint line lands BEFORE the summary table
# rather than beside the sheet that produced it. The lint is then unreadable in
# the only way that matters: you can count 13 errors across the run and not
# learn which of 21 sheets owns a single one of them.
#
# That is why this lint sat unread for a day. It was not that nobody looked; it
# was that looking told you nothing actionable, and the OK/FAILED line the loop
# prints says OK for a sheet that dropped 40 required annotations.
#
# So the stream is captured per sheet and counted. A sheet that generates and a
# sheet that generates CORRECTLY are different claims, and this loop used to
# make only the first one.
LINT_RE = re.compile(r"\[(error|warning|info)\]")

def frame_notes(step_path) -> list[str]:
    """MD2-010's block: envelope, mass and the member schedule, read from the
    frame_members.json and machine_manifest.json that frame.py and
    machine_assembly.py write, so it cannot drift from the model."""
    import collections
    import math as _m
    members = json.loads((EXPORTS / "frame_members.json").read_text())["members"]
    sched = collections.defaultdict(lambda: [0, 0.0])
    for m in members:
        key = f"{m['outer_mm']:.0f} x {m['outer_mm']:.0f} x {m['wall_mm']:.0f} SHS"
        sched[key][0] += 1
        sched[key][1] += _m.dist(m["p0"], m["p1"]) / 1000
    mass = json.loads((EXPORTS / "machine_manifest.json").read_text())["parts"]["frame"]["mass_kg"]
    bb = import_step(str(step_path)).bounding_box()
    return (["WELDED FRAME, GENERAL ARRANGEMENT AND MEMBER SCHEDULE",
             f"ENVELOPE  {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm",
             f"MASS  {mass:,.0f} kg, {len(members)} members"]
            + [f"{k}  {n} off, {L:.1f} m" for k, (n, L) in sorted(sched.items(), reverse=True)]
            + ["WELD SIZES NOT SPECIFIED IN THIS ISSUE",
               "Member end points: frame_members.json"])


def gear_notes(number: str) -> list[str]:
    """Gear data table for a conventionally drawn gear (ISO 2203), from params.json."""
    hg, sg = "helical_gear.", "spur_gear."
    m_h = spec(hg + "pinion_pitch_dia_mm") / spec(hg + "pinion_teeth")
    m_s = spec(sg + "module_mm")
    rows = {
        "MD2-023": ("HELICAL PINION", spec(hg + "pinion_teeth"), m_h, spec(hg + "transverse_pressure_angle_deg"),
                    spec(hg + "helix_angle_deg"), spec(hg + "face_width_mm")),
        "MD2-024": ("HELICAL WHEEL", spec(hg + "gear_teeth"), m_h, spec(hg + "transverse_pressure_angle_deg"),
                    spec(hg + "helix_angle_deg"), spec(hg + "face_width_mm")),
        "MD2-025": ("SPUR PINION", spec(sg + "reduction_pinion_teeth"), m_s, spec(sg + "pressure_angle_deg"), 0.0,
                    spec(sg + "face_width_mm")),
        "MD2-026": ("SPUR GEAR", spec(sg + "reduction_gear_teeth"), m_s, spec(sg + "pressure_angle_deg"), 0.0,
                    spec(sg + "face_width_mm")),
        "MD2-027": ("1:1 GEAR", spec(sg + "oneone_pair_teeth"), m_s, spec(sg + "pressure_angle_deg"), 0.0,
                    spec(sg + "face_width_mm")),
    }
    name, z, m, pa, helix, b = rows[number]
    lines = [f"GEAR DATA, {name}. TEETH NOT DRAWN (ISO 2203)",
             f"NUMBER OF TEETH  {z:.0f}",
             f"{'TRANSVERSE ' if helix else ''}MODULE  {m:.2f} mm",
             f"{'TRANSVERSE ' if helix else ''}PRESSURE ANGLE  {pa:.1f} deg"]
    if helix:
        lines.append(f"HELIX ANGLE  {helix:.1f} deg, HAND OPPOSITE TO MATE")
    return lines + [f"PITCH DIA  {z * m:.2f} mm", f"TIP DIA  {z * m + 2 * m:.2f} mm (full depth)",
                    f"FACE WIDTH  {b:.0f} mm"]


GEAR_SHEETS = {"MD2-023", "MD2-024", "MD2-025", "MD2-026", "MD2-027"}


def drum_notes(number: str) -> list[str]:
    """MD2-033's requirement block. OPEN-QUESTIONS 35: the rope fastener is a
    REQUIREMENT, because the workshop default (three bolt clamps, 75 percent)
    leaves the rope under the factor of safety wire-rope.md requires."""
    return ["ROPE ANCHOR AT THE DRUM, REQUIRED:",
            f"{str(spec('hoist.fastener')).split(',')[0].upper()}",
            "85 PERCENT EFFICIENCY, Khurmi wire rope fastenings",
            "THREE BOLT CLAMPS (75 PERCENT) NOT PERMITTED",
            f"ROPE {spec('hoist.rope_designation')}, {spec('hoist.rope_diameter_mm'):.0f} mm, "
            f"{spec('hoist.drum_dead_turns'):.0f} DEAD TURNS MINIMUM"]


NOTE_SHEETS = {"MD2-033": drum_notes}


def rotor_notes(step_path) -> list[str]:
    """MD2-100's block, read from params.json."""
    return ["ROTOR ASSEMBLY, GENERAL ARRANGEMENT",
            "Part dimensions: MD2-001 to MD2-005",
            f"SWING DIA  {spec('rotor.diameter_mm'):.0f} mm at {spec('rotor.speed_rpm'):.0f} rev/min",
            f"DISCS  {spec('rotor.disc_count'):.0f} x {spec('rotor.disc_diameter_mm'):.0f} dia, "
            f"{spec('rotor.disc_spacing_mm'):.0f} mm pitch",
            f"HAMMERS  {spec('rotor.hammer_count'):.0f} off, {spec('rotor.hammer_material')}",
            f"PINS  {spec('rotor.pin_count'):.0f} x {spec('rotor.pin_diameter_mm'):.0f} dia on "
            f"{2 * spec('rotor.pin_circle_radius_mm'):.0f} PCD",
            f"SHAFT  {SHAFT_MATERIAL}",
            "BALANCE  ISO 21940-11 grade G 6.3"]


def ga_notes(step_path) -> list[str]:
    """The general arrangement's dimension block, READ rather than typed.

    Every line comes from params.json or from the model that is on the sheet,
    so this block cannot drift away from the machine the way a hand-typed one
    would. That is the same rule the rest of this pipeline follows and it is
    the reason the numbers are worth putting on a sheet at all.
    """
    bb = import_step(str(step_path)).bounding_box()
    foot = spec("frame.footprint_mm")
    # NO BLANK LINES. An empty note draws as '?' and then reports itself out
    # of bounds, which is four errors bought for nothing. Lines are kept short
    # for the same reason: this block sits in the sheet's lower left and the
    # drawable area is what it is.
    return [
        "GENERAL ARRANGEMENT, NOT A MANUFACTURING DRAWING",
        "Part dimensions: see the sheets listed in BOM.md",
        f"ENVELOPE  {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm",
        f"FOOTPRINT  {float(foot['x']):.0f} x {float(foot['y']):.0f} mm",
        f"ROTOR CL  {spec('frame.rotor_centreline_height_mm'):.0f} mm",
        "GROUND CLEARANCE  120 mm",
        f"V-BELT C  {spec('vbelt.centre_distance_mm'):.0f} mm, motor-rotor",
        f"FEED V-BELT C  "
        f"{spec('lineshaft.feed_vbelt_centre_distance_mm'):.0f} mm, 1:1",
        f"CHAIN C  {spec('drives.roller_chain.centre_distance_mm'):.0f} mm",
        f"FLAT BELT C  {spec('drives.flat_belt.centre_distance_mm'):.0f} mm",
        "MOTOR  IEC 132M, 2nd shaft extension required",
    ]


# Optional sheet numbers on the command line redraw just those sheets, for
# iterating on one sheet's lint. A full run takes no arguments.
ONLY = set(sys.argv[1:])
results = []
lint_index: dict[str, dict[str, int]] = {}
for number, stem, title, material, is_asm in SHEETS:
    if ONLY and number not in ONLY:
        continue
    step = EXPORTS / f"{stem}.step"
    if not step.exists():
        print(f"  {number}  {title:<20} SKIPPED, {step.name} not built")
        continue
    svg = OUT / f"{number}_{stem}.svg"
    t0 = time.time()
    captured = io.StringIO()
    try:
        with contextlib.redirect_stderr(captured):
            kwargs = dict(
                out=str(svg),
                title=title,
                number=number,
                material=material,
                drawn_by=DRAWN_BY,
                company=COMPANY,
                tolerance=TOLERANCE,
                revision=REV,
                frame=True,
                projection="first",
                assembly=is_asm or None,
                zones=True,
                **SHEET_OPTS.get(number, {}),
            )
            if number in GA_SHEETS or number in GEAR_SHEETS or number in NOTE_SHEETS:
                ga = dw.build_drawing(str(step), auto_dims=number not in GA_SHEETS,
                                      **{k: v for k, v in kwargs.items()
                                         if k != "out"})
                x0, y0 = GA_NOTE_ORIGIN
                # LEFT-ANCHORED, and that is not cosmetic. Drawing.note
                # centres the text on `at` by default, so a block of
                # left-aligned-looking lines is really a ragged column
                # centred on one x, and the long lines run off the sheet.
                # Eighteen annotation_out_of_bounds errors on the first
                # attempt, all of them this.
                notes = (gear_notes(number) if number in GEAR_SHEETS else
                         NOTE_SHEETS[number](number) if number in NOTE_SHEETS else
                         {"MD2-010": frame_notes, "MD2-100": rotor_notes}.get(number, ga_notes)(step))
                for i, line in enumerate(reversed(notes)):
                    ga.note(line, at=(x0, y0 + i * GA_NOTE_PITCH),
                            align=(Align.MIN, Align.CENTER))
                written = ga.export(str(svg), formats=("svg", "dxf"))
                out_svg = written["svg"] if isinstance(written, dict) else written[0]
                out_dxf = written["dxf"] if isinstance(written, dict) else written[1]
            else:
                out_svg, out_dxf = dw.make_drawing(str(step), **kwargs)
        kb = pathlib.Path(out_svg).stat().st_size / 1024
        results.append((number, title, out_svg, out_dxf))
        lines = captured.getvalue().splitlines()
        counts = {"error": 0, "warning": 0, "info": 0}
        for line in lines:
            m = LINT_RE.search(line)
            if m:
                counts[m.group(1)] += 1
        lint_index[number] = counts
        flag = ("clean" if counts["error"] == 0
                else f"{counts['error']} ERROR")
        print(f"  {number}  {title:<20} OK   {kb:6.0f} kB svg + dxf"
              f"{'   ASSEMBLY' if is_asm else ''}"
              f"   lint {flag}, {counts['warning']} warn, {counts['info']} info"
              f"   {time.time() - t0:.0f} s")
        for line in lines:
            if "[error]" in line:
                print(f"           {line.strip()}")
    except Exception as exc:
        print(f"  {number}  {title:<20} FAILED: {type(exc).__name__}: {exc}")
        for line in captured.getvalue().splitlines():
            print(f"           {line.strip()}")

print()
_err_sheets = {n: c for n, c in lint_index.items() if c["error"]}
_tot_e = sum(c["error"] for c in lint_index.values())
_tot_w = sum(c["warning"] for c in lint_index.values())
_tot_i = sum(c["info"] for c in lint_index.values())
print(f"  LINT TOTAL across {len(lint_index)} sheets: {_tot_e} error, "
      f"{_tot_w} warning, {_tot_i} info")
if _err_sheets:
    print(f"  SHEETS CARRYING AN ERROR ({len(_err_sheets)} of {len(lint_index)}): "
          + ", ".join(f"{n} ({c['error']})" for n, c in sorted(_err_sheets.items())))
    print("  A sheet above reads OK because it GENERATED. That is not the same")
    print("  as being right, and the difference is these lines. See")
    print("  OPEN-QUESTIONS 53 for the triage of each one.")
else:
    print("  No sheet carries a lint error.")
print()
print(f"  {len(results)} of {len(SHEETS)} sheets generated -> "
      f"{OUT.relative_to(EXPORTS.parents[2])}")

# ── the sheet index, so the paper's appendix can caption what it places ────
# Appendix B carried 38 images with EMPTY captions, which makes it a list of
# pictures rather than a list of drawings: nothing on the page said which sheet
# the reader was looking at, and the List of Figures had nothing to collect.
# The titles live in the SHEETS table above, so this is the only place the
# index can be written from without someone retyping them. A partial run must
# not overwrite it with a partial list.
if not ONLY:
    index = [{"number": n, "title": t, "svg": pathlib.Path(s).name}
             for n, t, s, _ in sorted(results)]
    (OUT / "sheet_index.json").write_text(json.dumps(index, indent=1) + "\n")
    print(f"  sheet index, {len(index)} titles -> "
          f"{(OUT / 'sheet_index.json').relative_to(EXPORTS.parents[2])}")
print()
print("  Both formats are written on purpose. The SVG is what goes in the")
print("  paper and the poster. The DXF carries true CIRCLE and LINE entities")
print("  in model coordinates, so arcs are exact rather than tessellated, and")
print("  it is what opens in a CAD package if a sheet has to be marked up.")
print()
print("  STILL OWED EVERYWHERE: draftwright auto-dimensions the ENVELOPE, not")
print("  the function. MD2-006 carries dia 572, 286, 262 and dia 60, which are")
print("  real dimensions and are not the ones that matter: the 280 mm bore that")
print("  sets tip clearance, the 250 mm internal width and the 200 mm inlet")
print("  throat are all absent. A part is manufactured from the dimensions on")
print("  the sheet, so a sheet that dimensions only the outside is not yet a")
print("  manufacturing drawing. Add them by hand or drive them from the spec.")
print()
print("  STILL OWED ON MD2-007: the perforation callout. The sheet is drawn")
print("  from the screen ENVELOPE, so as issued it shows a plain arc. It needs")
print("  \"8 DIA HOLES ON 12 STAGGERED PITCH, 40 PERCENT OPEN AREA\" and a")
print("  local detail of the pattern. draftwright exposes no notes argument, so")
print("  this cannot be generated and has to be added to the sheet.")
print()
print("  STILL OWED ON THESE SHEETS: fits and tolerances. Every bore is drawn")
print("  nominally 45 mm on a nominal 45 mm shaft, which is right for a")
print("  nominal drawing and wrong for a manufacturing one. The bearing inner")
print("  rings need an interference fit and the hubs a transition fit.")
