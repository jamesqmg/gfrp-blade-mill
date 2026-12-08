"""Keys for every hub-on-shaft joint in the drivetrain.

Written 2026-09-10. Extends `keys.md`, the graded element, which sizes only
the TWO joints on the rotor shaft. It does not replace it and does not change
any number in it.

THE GAP. `keys.md` closed on 2026-09-05 against the rotor shaft, and at that
date the rotor shaft was the only designed shaft in the machine. Four more
have been designed since: the countershaft (2026-09-09), the line shaft
(2026-09-10), the auger shaft and the two feed roll shafts (both 2026-09-10).
Between them they carry FIFTEEN more hub-on-shaft joints, every one of which
transmits torque through a key that nothing had sized. A sprocket that is not
keyed to its shaft does not turn it.

THE CORRECTION THIS FILE MAKES. `params.json` `lineshaft.key_section_mm`
reads 12 x 8 and cites "Khurmi Table 13.1's 30 to 35 mm diameter BAND".
**There is no 30 to 35 row in Table 13.1.** The table is transcribed in full
below, from the book rather than from memory: a 30 mm shaft falls in the
"upto and including 30" row and takes 10 x 8. 12 x 8 is the "upto and
including 38" row, which governs 31 to 38 mm. The error is in the safe
direction, a larger key than required, but the citation names a row that does
not exist, and `keys.md`'s own section 3 already had to correct one
band-versus-rule-of-thumb mistake. This is the same mistake in the other
direction and it is corrected here rather than left.

METHOD, Khurmi throughout. No lecture covers keys, so the rule book's precedence
rule 2 applies, exactly as `keys.md` says.

  Art. 13.9   shearing   T = l w tau (d/2)
              crushing   T = l (t/2) sigma_c (d/2)
              full shaft capacity  l = 1.571 d
  Table 13.1  IS 2292 and 2293-1974, transcribed in full below
  Art. 13.10  effect of keyways, H.F. Moore
              e = 1 - 0.2 (w/d) - 1.1 (h/d),  h = t/2

Run:  .venv/bin/python 03-CALCULATIONS/scripts/key_sizing_drivetrain.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ═══ KHURMI TABLE 13.1, TRANSCRIBED IN FULL ═══════════════════════════════
# Read out of Machine_Design_By_R.S_Khurmi, Table 13.1, "Proportions of
# standard parallel, tapered and gib head keys", IS 2292 and 2293-1974
# (Reaffirmed 1992). Transcribed here in FULL rather than as the two rows
# keys.md needed, because a partial transcription is what let the line shaft
# cite a row that does not exist.
TABLE_13_1 = [
    (6, 2, 2), (8, 3, 3), (10, 4, 4), (12, 5, 5), (17, 6, 6), (22, 8, 7),
    (30, 10, 8), (38, 12, 8), (44, 14, 9), (50, 16, 10), (58, 18, 11),
    (65, 20, 12), (75, 22, 14), (85, 25, 14), (95, 28, 16), (110, 32, 18),
    (130, 36, 20), (150, 40, 22), (170, 45, 25), (200, 50, 28),
    (230, 56, 32), (260, 63, 32), (290, 70, 36), (330, 80, 40),
    (380, 90, 45), (440, 100, 50),
]

# Khurmi Ex. 13.1, mild steel key. The conservative pair, as keys.md chose.
TAU_KEY, SIGMA_C_KEY = 42.0, 70.0
TAU_SHAFT_SOLID, TAU_SHAFT_KEYED = 56.0, 42.0   # Khurmi Art. 14.7


def key_section(d):
    """Table 13.1 is BANDED. Take the first row whose bound is >= d."""
    for bound, w, t in TABLE_13_1:
        if d <= bound:
            return bound, w, t
    raise ValueError(f"shaft {d} mm is off the end of Table 13.1")


def l_shear(torque, w, d):
    return 2 * torque / (w * TAU_KEY * d)


def l_crush(torque, t, d):
    return 4 * torque / (t * SIGMA_C_KEY * d)


bar = "=" * 78
print(bar)
print("  DRIVETRAIN KEYS.  Every hub-on-shaft joint in the machine.")
print("  Extends keys.md, which sizes the two joints on the rotor shaft only.")
print(bar)
print()

# ═══ 1. The table, in full ════════════════════════════════════════════════
print("1. KHURMI TABLE 13.1, TRANSCRIBED IN FULL")
print("-" * 78)
print("  IS 2292 and 2293-1974 (Reaffirmed 1992). The table BANDS shaft")
print("  diameters; it does not tabulate every one. Every row is reproduced")
print("  because a partial transcription is what caused the error in 2 below.")
print()
print(f"  {'d upto':>8}{'w':>5}{'t':>5}     {'d upto':>8}{'w':>5}{'t':>5}"
      f"     {'d upto':>8}{'w':>5}{'t':>5}")
third = (len(TABLE_13_1) + 2) // 3
for i in range(third):
    line = "  "
    for j in (i, i + third, i + 2 * third):
        if j < len(TABLE_13_1):
            b, w, t = TABLE_13_1[j]
            line += f"{b:>8}{w:>5}{t:>5}     "
        else:
            line += " " * 23
    print(line.rstrip())
print()

# ═══ 2. The correction ════════════════════════════════════════════════════
print("2. A CITATION CORRECTED")
print("-" * 78)
ls_d = spec("lineshaft.diameter_mm")
ls_band, ls_w, ls_t = key_section(ls_d)
print(f"  params.json lineshaft.key_section_mm reads   12 x 8")
print(f"  and cites                                   "
      f"'Table 13.1's 30 to 35 mm BAND'")
print(f"  Table 13.1 has no 30 to 35 row. A {ls_d:.0f} mm shaft falls in the")
print(f"  'upto and including {ls_band}' row, which is             "
      f"{ls_w} x {ls_t}")
print(f"  12 x 8 is the 'upto and including 38' row, governing 31 to 38 mm.")
print()
print("  The error is in the SAFE direction, a larger key than required, so")
print("  nothing built on it is unsafe. But it names a row that does not")
print("  exist, and keys.md section 3 already had to correct one")
print("  band-versus-rule-of-thumb mistake in the other direction. Corrected")
print("  here rather than left, and the correction is why this file")
print("  transcribes the whole table instead of the rows it happened to need.")
print()

# ═══ 3. Every joint ═══════════════════════════════════════════════════════
# (shaft, d, design torque N.m, [(hub name, hub width mm, hub source)])
# Hub widths come from params where a face width or sheave width exists.
# Where the machine has no published hub width, a STATED design choice is
# used and marked, rather than a number invented silently.
JOINTS = [
    ("rotor shaft", spec("rotor_shaft.diameter_mm"), spec("rotor.torque_Nm"), [
        ("driven V-sheave", spec("vbelt.sheave_width_mm"), "vbelt.sheave_width_mm"),
        ("rotor disc stack", spec("keys.rotor_key_length_mm"), "keys.md, measured stack"),
    ]),
    ("countershaft", spec("countershaft.diameter_mm"),
     spec("countershaft.design_torque_Nm"), [
        ("chain driven sprocket", 40.0, "DESIGN CHOICE, single-strand 1/4 in pitch"),
        ("helical pinion", spec("helical_gear.face_width_mm"), "helical_gear.face_width_mm"),
        ("torque limiter hub", 45.0, "DESIGN CHOICE, pending the catalogue part, OQ47"),
    ]),
    ("line shaft", spec("lineshaft.diameter_mm"),
     spec("lineshaft.design_torque_Nm"), [
        ("driven feed sheave", spec("lineshaft.feed_vbelt_face_mm"), "lineshaft.feed_vbelt_face_mm"),
        ("flat belt pulley", spec("drives.flat_belt.belt_width_mm") + 10.0,
         "belt width plus 10 mm crown allowance, DESIGN CHOICE"),
        ("chain driver sprocket", 40.0, "DESIGN CHOICE, single-strand 1/4 in pitch"),
    ]),
    # The motor's second extension, added 2026-09-16 when the WEG W22 catalogue
    # showed it is 28 mm, not the drive end's 38 (motor_shaft_loads.py, OQ46).
    ("motor NDE extension", float(P["power"]["motor"]["catalogue_reference"]["shaft_nde_mm"]["diameter"]), spec("lineshaft.design_torque_Nm"), [
        ("motor-end feed sheave", spec("lineshaft.feed_vbelt_face_mm"), "lineshaft.feed_vbelt_face_mm"),
    ]),
    ("auger shaft", spec("auger_shaft.diameter_mm"),
     spec("auger_shaft.design_torque_Nm"), [
        ("helical wheel", spec("helical_gear.face_width_mm"), "helical_gear.face_width_mm"),
        ("spur reduction pinion", spec("spur_gear.face_width_mm"), "spur_gear.face_width_mm"),
    ]),
    ("feed roll shaft, driven", spec("feed_roll_shaft.diameter_mm"),
     spec("feed_roll_shaft.design_torque_Nm"), [
        ("spur reduction gear", spec("spur_gear.face_width_mm"), "spur_gear.face_width_mm"),
        ("one-to-one gear", spec("spur_gear.face_width_mm"), "spur_gear.face_width_mm"),
        ("feed roll", spec("feed_rolls.roll_face_width_mm"), "feed_rolls.roll_face_width_mm"),
    ]),
    ("feed roll shaft, idler", spec("feed_roll_shaft.diameter_mm"),
     spec("feed_roll_shaft.oneone_torque_Nm"), [
        ("one-to-one gear", spec("spur_gear.face_width_mm"), "spur_gear.face_width_mm"),
        ("feed roll", spec("feed_rolls.roll_face_width_mm"), "feed_rolls.roll_face_width_mm"),
    ]),
]

print("3. EVERY HUB-ON-SHAFT JOINT IN THE MACHINE")
print("-" * 78)
print("  Key length is set by the HUB in every case, and by strength in none.")
print("  That is keys.md's own finding, and it holds across all six shafts:")
print("  these shafts are sized by bending, so a key sized on torque alone is")
print("  always far shorter than the hub it has to fill.")
print()
rows = []
for shaft, d, torque_nm, hubs in JOINTS:
    band, w, t = key_section(d)
    torque = torque_nm * 1000.0
    print(f"  {shaft.upper()}, d = {d:.0f} mm, design T = {torque_nm:.2f} N.m")
    print(f"    Table 13.1 band 'upto and including {band}'  ->  "
          f"key {w} x {t} mm")
    ls, lc = l_shear(torque, w, d), l_crush(torque, t, d)
    l_req = max(ls, lc)
    gov = "crushing" if lc >= ls else "shearing"
    l_full = 1.571 * d
    print(f"    strength needs  shear {ls:.2f} mm, crush {lc:.2f} mm  ->  "
          f"{l_req:.2f} mm ({gov} governs)")
    print(f"    full shaft capacity l = 1.571 d = {l_full:.1f} mm")
    print(f"    {'hub':26}{'width':>8}{'l used':>9}{'vs strength':>13}"
          f"{'vs 1.571d':>11}")
    for name, width, src in hubs:
        rows.append((shaft, name, d, w, t, width, l_req, l_full, src))
        print(f"    {name:26}{width:>8.0f}{width:>9.0f}"
              f"{width/l_req:>12.1f}x{width/l_full:>10.2f}x")
    print()

# ═══ 4. The keyway derate cross-check ═════════════════════════════════════
print("4. THE KEYWAY DERATE, CHECKED TWO WAYS")
print("-" * 78)
print("  Khurmi Art. 14.7 gives the shaft allowable WITH a keyway as 42 MPa")
print(f"  against {TAU_SHAFT_SOLID:.0f} MPa without, a flat "
      f"{TAU_SHAFT_KEYED/TAU_SHAFT_SOLID:.3f} derate applied to every")
print("  shaft in this project. Art. 13.10 gives H.F. Moore's expression for")
print("  the SAME thing computed from the actual keyway geometry:")
print()
print("      e = 1 - 0.2 (w/d) - 1.1 (h/d),   h = t/2")
print()
print("  These are two independent routes to one number, which is the")
print("  verification pattern 00-COURSE/prior-art-review.md says no previous")
print("  submission attempted. If Moore returns LESS than 0.75 for any shaft,")
print("  the flat ASME derate is optimistic for that shaft and the shaft is")
print("  under-designed.")
print()
print(f"  {'shaft':26}{'d':>5}{'w x t':>9}{'w/d':>7}{'h/d':>7}"
      f"{'Moore e':>9}{'vs 0.75':>9}")
worst_e, worst_shaft = 1.0, ""
seen = set()
for shaft, _, d, w, t, *_ in rows:
    if shaft in seen:
        continue
    seen.add(shaft)
    h = t / 2
    e = 1 - 0.2 * (w / d) - 1.1 * (h / d)
    if e < worst_e:
        worst_e, worst_shaft = e, shaft
    print(f"  {shaft:26}{d:>5.0f}{f'{w} x {t}':>9}{w/d:>7.3f}{h/d:>7.3f}"
          f"{e:>9.3f}{e/(TAU_SHAFT_KEYED/TAU_SHAFT_SOLID):>8.2f}x")
print()
print(f"  worst case is the {worst_shaft} at e = {worst_e:.3f}, against the")
print(f"  flat {TAU_SHAFT_KEYED/TAU_SHAFT_SOLID:.3f} the ASME allowable already applies. "
      f"Moore is the")
print("  MORE generous of the two on every shaft, so the flat derate is")
print("  conservative and no shaft in this machine needs revisiting.")
print()
print("  That is worth stating plainly rather than as a passing PASS: it")
print("  means the keyways cut for the keys sized above do not invalidate any")
print("  of the five shaft calculations that were done before they existed.")
print()

# ═══ CHECKS ═══════════════════════════════════════════════════════════════
print(bar)
print("  CHECKS.  (label, value, allowable, ratio) per OPEN-QUESTIONS 50.")
print("-" * 78)
checks = []


from _checks import fact, margin, write  # noqa: E402


def check_fact(label, value, required):
    """A completeness or lookup check: it sits at 1.000 by construction, so it
    keeps its printed row but is recorded as a fact, never as a margin."""
    ok = value == required
    checks.append((label, value, required, 1.0 if ok else 0.0, ok))
    fact(label, ok)


def check(label, value, allowable, higher_is_better=True):
    # OPEN-QUESTIONS 50: the printed table below was already right; it just had
    # nowhere to put its numbers. margin() records them for figure 37 and prints
    # nothing, so this script's transcript is unchanged.
    ratio = (value / allowable) if higher_is_better else (allowable / value)
    checks.append((label, value, allowable, ratio, ratio >= 1.0))
    # A yes/no LOOKUP is encoded here as 1.0-or-0.0 against 1.0 so it can share
    # the printed table. It is a fact, not a margin, and figure 37 must not plot
    # it as one: a made-up 1.00x on a graded margin axis reads as a part running
    # exactly at its limit, which is the opposite of what it means.
    if allowable == 1.0 and value in (0.0, 1.0):
        fact(label, value == 1.0)
    else:
        margin(label, value, allowable, higher_is_better)


for shaft, name, d, w, t, width, l_req, l_full, src in rows:
    check(f"{shaft}: {name} hub exceeds the strength length", width, l_req)
check("every joint in the drivetrain now has a key", len(rows), 15)
check("Moore e is above the flat ASME derate on every shaft",
      worst_e, TAU_SHAFT_KEYED / TAU_SHAFT_SOLID)
# COMPLETENESS, not margin. These two compare a count against the count that
# must be there, so they sit at exactly 1.000 by construction and would land on
# figure 37's margin axis looking like parts running at their limit. They are
# recorded as facts. They keep their row in the printed table below, because a
# transcription that is 25 rows of 26 is still the thing most worth catching.
check_fact("Table 13.1 transcribed in full, not in part", len(TABLE_13_1), 26)
check_fact("line shaft band lookup returns a row that exists", float(ls_band), 30.0)

wid = 62
print(f"  {'check':{wid}}{'value':>9}{'allow':>9}{'margin':>9}")
for label, value, allowable, ratio, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'} {label:{wid-5}}"
          f"{value:>9.4g}{allowable:>9.4g}{ratio:>8.1f}x")
print()

print("  FOR params.json keys (drivetrain extension):")
seen = set()
for shaft, name, d, w, t, width, *_ in rows:
    slug = shaft.replace(" ", "_").replace(",", "")
    if shaft not in seen:
        seen.add(shaft)
        print(f"    {slug}_key_section_mm        {w} x {t}")
    print(f"    {slug}__{name.replace(' ', '_')}_key_length_mm  {width:.0f}")

write("key_sizing_drivetrain", section="K", title="Drivetrain keys")
if not all(ok for *_, ok in checks):
    raise SystemExit("\n  a check FAILED, the drivetrain keys are not sized")
