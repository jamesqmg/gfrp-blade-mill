"""Exploded assembly views and bill of materials.  TRACEABILITY C16.

C16 asks for an exploded view that is RENDERED, SEPARATED and LABELLED. All
three words are requirements and the third is the one that makes this a script
rather than a screenshot: a balloon has to point at the part it names, and it
can only do that if the code drawing the leader knows where the projection put
the part. render_iso.py exports project() for exactly this reason.

REWRITTEN 2026-09-23, because the view "looked like nothing". Two faults, both
structural. (1) Only six parts were exploded, the grinding group, so 29 of the
35 bill of materials items were never shown. (2) The frame, 1,203 kg of SHS and
the datum everything moves against, was drawn OPAQUE, so it filled most of the
sheet and buried the parts it carries. Now:

  SHEET 1, the machine by MODULE. The frame is drawn as a GHOST at its datum.
  Each module leaves the frame along the way it actually comes off:

    feed train   UP        lifted off the superstructure as one unit
    hopper       UP        above the feed train it drops into
    motor drive  -Y        the motor, its sheaves and belts, off the drive side
    classifier   +X        the floor-standing classifier, fan and ducting
    hoist        -X        the floor-standing jib, drum, sheave and rope
    grinding     in place, exploded along its own assembly directions:
                   chamber UP off its brackets, screen DOWN out of its window,
                   chute DOWN below it, rotor ALONG +Y on its own axis

  SHEET 2, the FEED DRIVE TRAIN, where the gears are. Every sheave, sprocket,
  gear and bearing slides off its shaft ALONG THE SHAFT AXIS, keeping its
  order, so the sheet reads as the assembly sequence of each shaft.

THE DIRECTION IS DECLARED, THE DISTANCE IS COMPUTED, and the separation is
GATED: after moving, no two items outside one assembled module may share
volume, or the script raises rather than draws. Balloon numbers are the bill of
materials item numbers, an interface that is never reassigned.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python exploded.py
"""
import copy
import json
import pathlib

from build123d import Compound, Location, Unit, export_step, import_step

from _spec import EXPORTS, banner, spec, spec_block
from render_iso import EYE, faces_of, project, render, visible_anchor

banner("exploded")

# ── the bill of materials, which C16 says the balloons number against ──────
# REBUILT 2026-09-16 (SPRINT-PLAN D1) off machine_assembly.py's manifest. Every
# placed part must land in exactly one row below, or this script raises: the
# old list was typed by hand, missed the whole of Phase A and B, and still
# carried a 223 kg frame after the frame reached 1,021 kg. Masses and envelopes
# are the manifest's, measured on the PLACED solids. Item numbers 1 to 17 keep
# their meaning, the interface rule; new rows start at 18.
#
# Columns match the course template's component table (TRACEABILITY D5).
# Supplier and Cost are filled ONLY where a catalogue was actually read
# (the torque limiter); every other row stays pending rather than invented.
manifest = json.loads((EXPORTS / "machine_manifest.json").read_text())
if manifest["revision"] != spec("meta.revision"):
    raise SystemExit(f"machine_manifest.json is revision {manifest['revision']}, params.json is "
                     f"{spec('meta.revision')}: re-run machine_assembly.py first")
M = manifest["parts"]
TL = spec_block("countershaft.torque_limiter")
SHAFT_MAT = str(spec("countershaft.material"))
BEARINGS = sorted(n for n in M if n.startswith("bearing_"))
# item, label, manifest names, qty ("solids" counts solids), material, supplier, cost, drawing
CATALOGUE = [
    (1, "DISCHARGE CHUTE", ["chute"], 1, "3 mm mild steel, folded", None, None, "MD2-008"),
    (2, "BASE FRAME AND SUPERSTRUCTURE", ["frame"], 1, "75 x 75 x 5 SHS, welded", None, None, "MD2-010"),
    (3, "CHAMBER MOUNT BRACKET", ["mount"], "solids", "75 SHS + 12 mm plate", None, None, "MD2-009"),
    (4, "DISCHARGE SCREEN", ["screen"], 1, "4 mm mild steel, perforated", None, None, "MD2-007"),
    (5, "GRINDING CHAMBER", ["chamber"], 1, "6 mm mild steel, welded", None, None, "MD2-006"),
    (6, "ROTOR ASSEMBLY (SHAFT, DISCS, 18 HAMMERS IN "
        f"{spec('rotor.hammer_material')}, ROTOR BEARINGS)", ["rotor_train"], 1,
     f"{spec('rotor_shaft.material')} shaft, steel discs", None, None, "MD2-100"),
    (7, "DRIVER SHEAVE (CLUTCH DRUM)", ["driver_sheave"], 1, "cast iron", None, None, "MD2-011"),
    (8, "ROLLER CHAIN SPROCKETS, DRIVER AND DRIVEN", ["driver_sprocket", "driven_sprocket"], 2,
     "steel", None, None, "MD2-013"),
    (9, "MOTOR ENVELOPE (IEC 132M, BOUGHT OUT)", ["motor"], 1, "n/a, envelope", None, None, "MD2-017"),
    (10, "COUNTERSHAFT", ["countershaft"], 1, SHAFT_MAT, None, None, "MD2-012"),
    (11, "CHAIN GUARD (CONCEPT)", ["guarding"], 1, "steel", None, None, "MD2-018"),
    (12, "FEED AUGER FLIGHTING (CONCEPT ENVELOPE)", ["feed_auger"], 1, "steel", None, None, "MD2-015"),
    (13, "FEED ROLLS, COUNTER-ROTATING", ["feed_roll_driven", "feed_roll_idler"], 2, "steel", None, None,
     "MD2-014"),
    (14, "HOPPER (CONCEPT)", ["hopper"], 1, "steel", None, None, "MD2-016"),
    (15, "AIR CLASSIFIER, 10-STAGE ZIGZAG, STAND AND PRODUCT BIN", ["classifier"], 1, "steel", None, None, "MD2-019"),
    (16, "LINE SHAFT", ["lineshaft"], 1, str(spec("lineshaft.material")), None, None, "MD2-021"),
    (17, "FEED SHEAVES, MOTOR END AND LINE SHAFT", ["feed_sheave", "feed_sheave_ls"], 2, "cast iron",
     None, None, "MD2-022"),
    (18, "TORQUE LIMITER, TSUBAKI TL500-1L", ["torque_limiter"], 1, "bought out, catalogue part",
     "Tsubakimoto Chain Co.", f"JPY {TL['list_price_JPY_ex_tax']:,} list, ex tax", "none, bought out"),
    (19, "HELICAL GEAR PAIR, PINION AND WHEEL", ["helical_pinion", "helical_wheel"], 2,
     str(spec("helical_gear.material")), None, None, "MD2-023, MD2-024"),
    (20, "SPUR REDUCTION GEAR PAIR", ["spur_pinion", "spur_gear"], 2, str(spec("spur_gear.material")),
     None, None, "MD2-025, MD2-026"),
    (21, "1:1 COUNTER-ROTATION GEARS", ["oneone_gear_driven", "oneone_gear_idler"], 2,
     str(spec("spur_gear.material")), None, None, "MD2-027"),
    (22, "AUGER DRIVE SHAFT", ["auger_shaft"], 1, str(spec("auger_shaft.material")), None, None, "MD2-028"),
    (23, "FEED ROLL SHAFTS, DRIVEN AND IDLER", ["feed_roll_shaft_driven", "feed_roll_shaft_idler"], 2,
     str(spec("feed_roll_shaft.material")), None, None, "MD2-029, MD2-030"),
    (24, "AUGER TROUGH AND DISCHARGE SPOUT (CONCEPT)", ["auger_trough"], 1, "steel sheet", None, None,
     "MD2-035"),
    (25, "DEEP GROOVE BALL BEARINGS, FEED TRAIN (ENVELOPES)", BEARINGS, len(BEARINGS),
     "bought out, envelope", None, None, "none, bought out"),
    (26, "FLAT BELT PULLEYS, DRIVER AND FAN", ["flat_pulley_driver", "flat_pulley_fan"], 2, "cast iron",
     None, None, "MD2-031, MD2-032"),
    (27, "CLASSIFIER FAN (ENVELOPE, FLOOR STANDING)", ["fan"], 1, "bought out, envelope", None, None,
     "none, bought out"),
    (28, "CLASSIFIER DUCTING, HOOD AND THREE 55 MM RUNS", ["duct_hood", "duct_pickup", "duct_fines", "duct_clean"], 4,
     "steel tube and sheet", None, None, "none yet"),
    (29, "V-BELTS, MAIN AND FEED DRIVES", ["belt_main_vbelt", "belt_feed_vbelt"], "solids",
     "bought out, representational band", None, None, "none, bought out"),
    (30, "FLAT BELT, CLASSIFIER DRIVE", ["belt_flat"], 1, "bought out, representational band", None, None,
     "none, bought out"),
    (31, "ROLLER CHAIN", ["belt_chain"], 1, "bought out, representational band", None, None,
     "none, bought out"),
    (32, "HOIST JIB (CONCEPT, FLOOR STANDING)", ["hoist_jib"], 1, "steel", None, None, "none yet"),
    (33, "HOIST DRUM, GROOVED", ["hoist_drum"], 1, "steel", None, None, "MD2-033"),
    (34, "HOIST HEAD SHEAVE", ["hoist_sheave"], 1, "cast iron", None, None, "MD2-034"),
    (35, "WIRE ROPE AND HOOK, ROPE ANCHOR: THIMBLE WITH CLIPS, 85 PERCENT (REQUIRED)", ["hoist_rope"], 1,
     str(spec("hoist.rope_designation")), None, None,
     "none, bought out"),
    (36, "DUST COLLECTOR, CYCLONE AND BAG FILTER (ENVELOPE, SPECIFIED NOT DESIGNED)", ["dust_collector"], 1,
     "bought out, envelope", None, None, "none, bought out"),
]
claimed = [n for row in CATALOGUE for n in row[2]]
missing = sorted(set(M) - set(claimed))
unknown = sorted(set(claimed) - set(M))
doubled = sorted({n for n in claimed if claimed.count(n) > 1})
if missing or unknown or doubled:
    raise SystemExit(f"BOM does not match the placed machine: not in any row {missing}; "
                     f"not placed {unknown}; in two rows {doubled}")

bom = ["| Item | Part | Qty | Material | Dimension mm | Mass kg | Supplier | Cost | Drawing |",
       "|---|---|---|---|---|---|---|---|---|"]
grand_total = 0.0
for item, label, names, qty, material, supplier, cost, sheet in CATALOGUE:
    n = sum(M[k]["solids"] for k in names) if qty == "solids" else qty
    m = sum(M[k]["mass_kg"] for k in names)
    grand_total += m
    dim = " x ".join(str(v) for v in M[names[0]]["bbox_mm"]) + (" each" if len(names) > 1 else "")
    each = f"{m:.1f}" if n == 1 else f"{m / n:.2f} each, {m:.1f} total"
    bom.append(f"| {item} | {label} | {n} | {material} | {dim} | {each} | "
               f"{supplier or 'pending'} | {cost or 'pending'} | {sheet} |")
if abs(grand_total - manifest["total_kg"]) > 0.05:
    raise SystemExit(f"BOM total {grand_total:.2f} kg against the assembly's {manifest['total_kg']:.2f} kg")
bom.append(f"| | **Machine, as assembled** | | | | **{grand_total:.1f}** | | | MD2-101 |")

bom_path = EXPORTS.parents[1] / "BOM.md"

# ── the placed machine, by manifest name ───────────────────────────────────
# The render copy carries the frame ENVELOPE (7,368 faces fused, 1,314 here),
# which is what every other view uses for the same reason.
asm_in = import_step(str(EXPORTS / "machine_assembly_render.step"))
PART = {c.label: c for c in asm_in.children}
absent = sorted(set(M) - set(PART))
if absent:
    raise SystemExit(f"not in machine_assembly_render.step: {absent}")
ITEM = {n: row[0] for row in CATALOGUE for n in row[2]}

GAP = 220.0      # clear air between modules
SLIDE = 70.0     # clear air between parts sliding off one shaft


def bb(names, off=None):
    """Bounding box of a set of placed parts, optionally after their offsets."""
    shapes = [PART[n].moved(Location(off[n])) if off else PART[n] for n in names]
    return Compound(children=[copy.copy(s) for s in shapes]).bounding_box()


def moved(n, off):
    return PART[n].moved(Location(off.get(n, (0.0, 0.0, 0.0))))


# ── SHEET 1: modules ───────────────────────────────────────────────────────
FEED_TRAIN = ["lineshaft", "feed_sheave_ls", "flat_pulley_driver", "driver_sprocket",
              "countershaft", "driven_sprocket", "torque_limiter", "helical_pinion",
              "auger_shaft", "helical_wheel", "spur_pinion", "feed_auger", "auger_trough",
              "feed_roll_shaft_driven", "feed_roll_shaft_idler", "feed_roll_driven",
              "feed_roll_idler", "spur_gear", "oneone_gear_driven", "oneone_gear_idler",
              "guarding", "belt_flat", "belt_chain"] + BEARINGS
MODULES = {
    "feed train": FEED_TRAIN,
    "hopper": ["hopper"],
    "motor drive": ["motor", "driver_sheave", "feed_sheave", "belt_main_vbelt", "belt_feed_vbelt"],
    "classifier": ["classifier", "dust_collector", "fan", "flat_pulley_fan", "duct_hood", "duct_pickup",
                   "duct_fines", "duct_clean"],
    "hoist": ["hoist_jib", "hoist_drum", "hoist_sheave", "hoist_rope"],
    "chamber": ["chamber"], "screen": ["screen"], "chute": ["chute"],
    "rotor": ["rotor_train"], "mount": ["mount"],
}
claimed1 = [n for v in MODULES.values() for n in v] + ["frame"]
if sorted(claimed1) != sorted(M):
    raise SystemExit(f"sheet 1 modules do not cover the machine: "
                     f"{sorted(set(M) ^ set(claimed1))}")

f = bb(["frame"])
d = {}
ft = bb(FEED_TRAIN)
d["feed train"] = (0, 0, f.max.Z + GAP - ft.min.Z)
d["hopper"] = (0, 0, ft.max.Z + d["feed train"][2] + GAP - bb(["hopper"]).min.Z)
d["motor drive"] = (0, f.min.Y - GAP - bb(MODULES["motor drive"]).max.Y, 0)
d["hoist"] = (f.min.X - GAP - bb(MODULES["hoist"]).max.X, 0, 0)
# The classifier already stands outside the frame; it moves until its pickup
# duct clears the grinding group's footprint, which is what separates them.
d["classifier"] = (bb(["chute", "screen", "chamber"]).max.X + GAP
                   - bb(["duct_pickup"]).min.X + 100.0, 0, 0)
mt, ch, sc, cu, ro = (bb([n]) for n in ("mount", "chamber", "screen", "chute", "rotor_train"))
d["mount"] = (0, 0, 0)
d["chamber"] = (0, 0, mt.max.Z + GAP - ch.min.Z)
d["screen"] = (0, 0, (mt.min.Z - GAP) - sc.max.Z)
d["chute"] = (0, 0, (sc.min.Z + d["screen"][2] - GAP) - cu.max.Z)
d["rotor"] = (0, max(mt.max.Y, ch.max.Y, sc.max.Y) + GAP - ro.min.Y, 0)

off1 = {"frame": (0.0, 0.0, 0.0)}
for mod, names in MODULES.items():
    for n in names:
        off1[n] = d[mod]

# THE GATE. Parts assembled into one module may touch (a gear on its shaft);
# parts in DIFFERENT modules may not, or the renderer paints one over the other.
MOD_OF = {n: m for m, v in MODULES.items() for n in v}
names1 = [n for n in M if n != "frame"]
boxes1 = {n: moved(n, off1).bounding_box() for n in names1}


def _overlap(a, b):
    return (a.min.X < b.max.X and b.min.X < a.max.X and a.min.Y < b.max.Y
            and b.min.Y < a.max.Y and a.min.Z < b.max.Z and b.min.Z < a.max.Z)


clash = sorted({(MOD_OF[a], MOD_OF[b]) for i, a in enumerate(names1) for b in names1[i + 1:]
                if MOD_OF[a] != MOD_OF[b] and _overlap(boxes1[a], boxes1[b])})
if clash:
    raise SystemExit(f"SHEET 1 NOT SEPARATED, modules still share volume: {clash}")

# ── SHEET 2: the feed drive train, parts off their shafts along Y ──────────
# Each shaft keeps what is mounted on it. A part whose centre is on the -Y side
# of the shaft's middle slides off the -Y end, the rest off the +Y end, the
# innermost first so the stack keeps the assembly order.
SHAFTS = {
    "lineshaft": ["bearing_lineshaft_A", "feed_sheave_ls", "flat_pulley_driver",
                  "driver_sprocket", "bearing_lineshaft_B"],
    "countershaft": ["bearing_countershaft_A", "torque_limiter", "driven_sprocket",
                     "helical_pinion", "bearing_countershaft_B"],
    "auger_shaft": ["bearing_auger_shaft_A", "helical_wheel", "spur_pinion",
                    "bearing_auger_shaft_B"],
    "feed_roll_shaft_driven": ["spur_gear", "bearing_feed_roll_driven_A",
                               "bearing_feed_roll_driven_B", "oneone_gear_driven"],
    "feed_roll_shaft_idler": ["bearing_feed_roll_idler_A", "bearing_feed_roll_idler_B",
                              "oneone_gear_idler"],
}
STAY = ["feed_roll_driven", "feed_roll_idler", "feed_auger", "auger_trough", "bearing_auger_tail"]
# The auger shaft's +Y end runs into the flighting, so everything on it comes
# off the drive end. The feed roll shafts' +Y parts (the 1:1 pair) come off the
# far end but must start beyond the auger, which lies between the two rolls.
FORCE_MINUS = {"auger_shaft"}
STAY_MAX_Y = max(PART[n].bounding_box().max.Y for n in STAY)
PLUS_FROM = {"feed_roll_shaft_driven": STAY_MAX_Y, "feed_roll_shaft_idler": STAY_MAX_Y}
# The helical wheel is 540 mm across and overlaps the countershaft's sprocket in
# plan, so the auger shaft's stack starts where the countershaft's ends.
MINUS_AFTER = {"auger_shaft": "countershaft"}
stack_min = {}
off2 = {n: (0.0, 0.0, 0.0) for n in list(SHAFTS) + STAY}
for shaft, parts in SHAFTS.items():
    s = PART[shaft].bounding_box()
    mid = s.max.Y + 1.0 if shaft in FORCE_MINUS else (s.min.Y + s.max.Y) / 2
    minus = sorted((p for p in parts if PART[p].bounding_box().center().Y < mid),
                   key=lambda p: -PART[p].bounding_box().center().Y)
    plus = sorted((p for p in parts if PART[p].bounding_box().center().Y >= mid),
                  key=lambda p: PART[p].bounding_box().center().Y)
    cur = min(s.min.Y, stack_min.get(MINUS_AFTER.get(shaft), s.min.Y)) - SLIDE
    for p in minus:
        b = PART[p].bounding_box()
        off2[p] = (0.0, cur - b.max.Y, 0.0)
        cur -= (b.max.Y - b.min.Y) + SLIDE
    stack_min[shaft] = cur + SLIDE
    cur = max(s.max.Y, PLUS_FROM.get(shaft, s.max.Y)) + SLIDE
    for p in plus:
        b = PART[p].bounding_box()
        off2[p] = (0.0, cur - b.min.Y, 0.0)
        cur += (b.max.Y - b.min.Y) + SLIDE
names2 = list(off2)
boxes2 = {n: moved(n, off2).bounding_box() for n in names2}
# On this sheet every part is its own item: nothing may touch anything, except
# a shaft and a part that stays on it (a feed roll on its shaft).
ALLOWED = {frozenset(p) for p in (("feed_roll_driven", "feed_roll_shaft_driven"),
                                  ("feed_roll_idler", "feed_roll_shaft_idler"),
                                  ("feed_auger", "auger_trough"), ("feed_auger", "auger_shaft"),
                                  ("auger_trough", "auger_shaft"), ("bearing_auger_tail", "feed_auger"),
                                  ("bearing_auger_tail", "auger_trough"),
                                  ("feed_roll_driven", "auger_trough"), ("feed_roll_idler", "auger_trough"),
                                  ("feed_roll_driven", "feed_auger"), ("feed_roll_idler", "feed_auger"),
                                  # mesh partners: they slide together, and a gear's
                                  # bounding box overlaps its partner's in mesh
                                  ("oneone_gear_driven", "oneone_gear_idler"),
                                  ("auger_shaft", "spur_gear"))}
clash2 = sorted((a, b) for i, a in enumerate(names2) for b in names2[i + 1:]
                if frozenset((a, b)) not in ALLOWED and _overlap(boxes2[a], boxes2[b]))
if clash2:
    raise SystemExit(f"SHEET 2 NOT SEPARATED, these parts still share volume: {clash2}")

# The Fusion capture script moves its occurrences by these same offsets (mm), so
# the shaded exploded views in the paper are these sheets one to one.
(EXPORTS / "exploded_offsets.json").write_text(json.dumps(
    {"sheet1": off1, "sheet2": off2}, indent=1))

# ── drawing both sheets ────────────────────────────────────────────────────
# Colours from module_palette.json, 2026-09-26, the palette the Fusion 360
# renders use, so these ballooned sheets and the shaded views beside them in the
# paper read as one machine. They were a separate pastel palette until then.
_PAL = json.loads((pathlib.Path(__file__).parent / "module_palette.json").read_text())


def colour_of(n):
    r, g, b = _PAL["colour"][_PAL["module"].get(n, "steel")]
    return f"#{r:02x}{g:02x}{b:02x}"


def balloons(items, anchors, extent_shapes):
    """Two columns in the projected plane, each part's balloon on its own side."""
    proj = {i: project(a)[:2] for i, a in anchors.items()}
    su = sorted(u for u, _ in proj.values())
    mid_u = (su[len(su) // 2 - 1] + su[len(su) // 2]) / 2 if len(su) % 2 == 0 else su[len(su) // 2]
    c = Compound(children=[copy.copy(s) for s in extent_shapes]).bounding_box()
    corners = [(x, y, z) for x in (c.min.X, c.max.X) for y in (c.min.Y, c.max.Y)
               for z in (c.min.Z, c.max.Z)]
    pu = [project(p)[0] for p in corners]
    # The columns span where the ANCHORS are, not the whole envelope: spacing
    # them over the envelope put balloons far above and below the drawing, and
    # every leader ran the length of the sheet.
    av = [v for _, v in proj.values()]
    span = max(av) - min(av)
    pv = [max(av) + 0.06 * span, min(av) - 0.06 * span]
    margin = 0.08 * (max(pu) - min(pu))
    out = []
    for side in (-1, 1):
        col = sorted((i for i in proj if (proj[i][0] > mid_u) == (side > 0)),
                     key=lambda i: -proj[i][1])
        tu = (min(pu) - margin) if side < 0 else (max(pu) + margin)
        top, bot = max(pv), min(pv)
        for k, item in enumerate(col):
            tv = top - (k + 0.5) * (top - bot) / len(col)
            out.append((str(item), anchors[item], (tu, tv)))
    return out


def sheet_tiles(shapes):
    """Every face on a sheet as (depth, matplotlib Path, bbox), for occlusion tests."""
    from matplotlib.path import Path as MPath
    out = []
    for s in shapes:
        for depth, rings, _, _ in faces_of(s, "#000000"):
            ring = rings[0]
            out.append((depth, MPath(ring), (ring[:, 0].min(), ring[:, 0].max(),
                                               ring[:, 1].min(), ring[:, 1].max())))
    return out


def covered(q, tiles):
    """Is the point q hidden behind some face nearer the eye?"""
    u, v, dq = project(q)
    for depth, path, (u0, u1, v0, v1) in tiles:
        if depth > dq + 1.0 and u0 <= u <= u1 and v0 <= v <= v1 and path.contains_point((u, v)):
            return True
    return False


def item_anchor(names, off, tiles):
    """The balloon lands on the largest face of the item that the reader can SEE.

    Neither the heaviest part nor the point nearest the eye is enough: on sheet
    2 both rules sent leaders onto the gear in front of the part they named. So
    each front-facing face of each of the item's parts is tried, largest first,
    and the first whose centre no nearer face covers is used.
    """
    cands = []
    for n in names:
        for fc in moved(n, off).faces():
            try:
                c = fc.center()
                nrm = fc.normal_at(c)
                if nrm.X * EYE[0] + nrm.Y * EYE[1] + nrm.Z * EYE[2] > 0:
                    cands.append((fc.area, (c.X, c.Y, c.Z)))
            except Exception:
                continue
    for _, q in sorted(cands, key=lambda a: -a[0]):
        if not covered(q, tiles):
            return q
    big = max(names, key=lambda n: M[n]["mass_kg"])
    return visible_anchor(moved(big, off))


ITEMS_SHEET2 = sorted({ITEM[n] for n in names2})
ITEMS_SHEET1 = sorted({ITEM[n] for n in M} - set(ITEMS_SHEET2)) + [12, 13]
ITEMS_SHEET1 = sorted(set(ITEMS_SHEET1) - {8, 10, 16, 18, 19, 20, 21, 22, 23, 24, 25, 31})

groups1 = {"frame": (PART["frame"], colour_of("frame"), "ghost")}
for n in names1:
    groups1[n] = (moved(n, off1), colour_of(n))
tiles1 = sheet_tiles([moved(n, off1) for n in names1])
anch1 = {i: item_anchor([n for n in names1 if ITEM[n] == i], off1, tiles1)
         for i in ITEMS_SHEET1 if i != 2}
# The frame's largest visible face sits behind the chute, and its corner
# nearest the eye projects into the middle of the ghost. Anchor it on the
# OUTERMOST silhouette corner on the right, which reads as the frame's edge.
_fb = PART["frame"].bounding_box()
anch1[2] = max(((x, y, z) for x in (_fb.min.X, _fb.max.X) for y in (_fb.min.Y, _fb.max.Y)
                for z in (_fb.min.Z, _fb.max.Z)), key=lambda c: project(c)[0])
labels1 = balloons(ITEMS_SHEET1, anch1, [moved(n, off1) for n in names1] + [PART["frame"]])
rev = spec("meta.revision")
n1 = render(groups1, EXPORTS / "machine_exploded.png",
            title="EXPLODED ASSEMBLY   MD2-102   sheet 1 of 2, the machine by module",
            subtitle=(f"Frame drawn as a ghost at its datum; each module leaves it the way it comes off. "
                      f"Feed train detail on sheet 2. Balloons are bill of materials items. "
                      f"params.json revision {rev}, machine {manifest['total_kg']:,.1f} kg as assembled."),
            labels=labels1, figsize=(12.0, 14.0), true_colour=True)

groups2 = {n: (moved(n, off2), colour_of(n)) for n in names2}
tiles2 = sheet_tiles([moved(n, off2) for n in names2])
anch2 = {i: item_anchor([n for n in names2 if ITEM[n] == i], off2, tiles2) for i in ITEMS_SHEET2}
labels2 = balloons(ITEMS_SHEET2, anch2, [moved(n, off2) for n in names2])
n2 = render(groups2, EXPORTS / "machine_exploded_feedtrain.png",
            title="EXPLODED ASSEMBLY   MD2-102   sheet 2 of 2, the feed drive train",
            subtitle=("Every sheave, sprocket, gear and bearing slid off its shaft along the shaft axis, "
                      "in assembly order. Shafts pale, feed rolls and auger in place. "
                      f"params.json revision {rev}."),
            labels=labels2, figsize=(12.0, 11.0), true_colour=True)

exploded = Compound(children=[copy.copy(moved(n, off1)) for n in names1] + [copy.copy(PART["frame"])])
exploded.label = "machine_exploded"
out_step = EXPORTS / "machine_exploded.step"
export_step(exploded, str(out_step), unit=Unit.MM)

bom_path.write_text(
    "# Bill of materials, machine assembly\n\n"
    "Generated by `05-CAD/scripts/exploded.py` from `exports/parts/machine_manifest.json`,\n"
    f"which `machine_assembly.py` writes after every integration check passes. params.json\n"
    f"revision {rev}. Item numbers are the balloon numbers on the exploded views and\n"
    "they are an INTERFACE: once used, never reassigned.\n\n"
    "Masses and envelopes are measured on the placed solids. The screen's mass is the\n"
    "REAL perforated part. A multi-part row gives the envelope of its first part.\n"
    f"Sheet 1 of MD2-102 balloons items {', '.join(map(str, ITEMS_SHEET1))}; sheet 2, the feed\n"
    f"drive train, balloons items {', '.join(map(str, ITEMS_SHEET2))}.\n\n"
    "Rows marked CONCEPT or ENVELOPE are declared free geometry or bought-out envelopes\n"
    "(SPRINT-PLAN rule 9), so their masses are envelopes and read heavy. Supplier and cost\n"
    "are filled only where a catalogue was read.\n\n"
    + "\n".join(bom) + "\n\n"
    f"The machine total equals machine_assembly.py's measured {manifest['total_kg']:.1f} kg,\n"
    "and this script raises if it does not.\n")

print(f"  SHEET 1, modules, GAP {GAP:.0f} mm, every module clear of every other")
for mod, v in d.items():
    print(f"    {mod:<12} moved {tuple(round(x) for x in v)}")
print(f"    {n1:,} faces, balloons {ITEMS_SHEET1}")
print(f"  SHEET 2, feed train, {len(SHAFTS)} shafts, SLIDE {SLIDE:.0f} mm, no part touches another")
print(f"    {n2:,} faces, balloons {ITEMS_SHEET2}")
print(f"  -> {out_step}")
print(f"  -> {EXPORTS / 'machine_exploded.png'}")
print(f"  -> {EXPORTS / 'machine_exploded_feedtrain.png'}")
print(f"  -> {bom_path}")
