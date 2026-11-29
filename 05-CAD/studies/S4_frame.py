"""S4: welded base frame, static stress and modes, as a 3D beam frame.

`SIMULATION.md` load case: machine dead weight plus rotor unbalance force,
checked against a hand calculation of the worst-loaded member. It also asks
S4 to report the MOUNT MODES, because `chamber-mounting.md` computed 590 Hz
from a lumped model that excludes rocking about the rotor axis and the local
flexibility of the 6 mm end plate around each bolt group, and both exclusions
push the real figure DOWN.

WHY BEAMS AND NOT A SOLID MESH. The frame is 28 square hollow sections with
5 mm walls on a 1.3 m footprint. A tetrahedral mesh either fails to resolve
the wall or runs to millions of elements; the first attempt at this study used
an 11 mm minimum element on a 5 mm wall, which resolves nothing, and had not
finished after several minutes. A welded space frame is what 3D beam elements
are for, and they give MEMBER END FORCES directly, which is what "the
worst-loaded member" means. Solver in `_frame_fea.py`, validated in
`S0b_frame_validation.py` against three closed-form cases to four decimals.

THIS RUNS ON THE UNBRACED FRAME ON PURPOSE. `frame.py` says in as many words
that diagonal bracing is deliberately absent and that "S4 decides whether this
frame needs it and where. A guessed diagonal is geometry pretending to be
structure." So S4 runs first and the bracing goes where this study says.

THE UNBALANCE GRADE IS DECLARED OUTSIDE THE COURSE MATERIAL. Neither the
lecture set nor Khurmi gives a residual unbalance grade, so ISO 21940-11 G 6.3 (formerly ISO 1940-1)
is used and the force is reported in full so a reader can rescale it.

Run:  .venv/bin/python 05-CAD/studies/S4_frame.py
"""
import json
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from build123d import import_step

from _frame_fea import (Frame, add_lap_welds, check_connected,
                        section_properties, split_at_joints)
from _spec import EXPORTS, spec, spec_block

E, NU, RHO = 200_000.0, 0.3, 7.85e-6
SIGMA_Y = 250.0
ISO_GRADE = 6.3
SEG_MAX = 150.0          # subdivide members to this, for mode resolution
# The frame AS BUILT now carries S4's own bracing, so this study reads it
# rather than adding any. --unbraced strips the braces back out to reproduce
# the finding that put them there, which is what the write-up compares against.
UNBRACED = "--unbraced" in sys.argv
# --charge <kg/m3> re-runs with a different hopper charge density. The write-up
# quotes a sensitivity across empty, the 481 kg/m3 working density and the
# 1,000 kg/m3 plugged-chute bound, and until 2026-09-17 those three numbers were
# only reproducible by editing this file, so they silently went stale when the
# frame changed. The DESIGN case is the 1,000 kg/m3 bound and stays the default.
CHARGE_DENSITY = 1000.0
if "--charge" in sys.argv:
    CHARGE_DENSITY = float(sys.argv[sys.argv.index("--charge") + 1])
# Every variant writes under its OWN stem, so a sensitivity run cannot overwrite
# the design case's summary and quietly feed the paper drift check a frame that
# is not the one the paper reports.
STEM = ("S4_frame"
        + ("_unbraced" if UNBRACED else "")
        + ("" if CHARGE_DENSITY == 1000.0 else f"_charge{CHARGE_DENSITY:.0f}"))

STATIONS = spec("rotor_shaft.stations_mm")
N_ROTOR = spec("rotor.speed_rpm")
CHAMBER_KG = spec("chamber_mount.supported_mass_kg")
BRACKET_X = spec("chamber_mount.bracket_x_offset_mm")
MOUNT_F_HAND = spec("chamber_mount.mount_frequency_Hz")
MAIN_O = float(spec("frame.main_member.outer_mm"))
MAIN_W = float(spec("frame.main_member.wall_mm"))

data = json.loads((EXPORTS / "frame_members.json").read_text())
raw = data["members"]
if UNBRACED:
    raw = [m for m in raw if m["tag"] != "brace"]

bar = "=" * 78
print(bar)
print(f"  S4.  WELDED BASE FRAME, STATIC STRESS AND MODES"
      f"{'  (BRACES STRIPPED, for comparison)' if UNBRACED else '  (AS BUILT)'}")
print("  3D beam frame. Solver validated in S0b before this study is believed.")
print(bar)
print()

# ── masses off the built parts, not estimated ─────────────────────────────
def kg(name, qty=1):
    return import_step(str(EXPORTS / f"{name}.step")).volume * RHO * qty


# THE FEED TRAIN, added 2026-09-15 (OPEN-QUESTIONS 63). The superstructure
# carries four shafts' worth of gears, pulleys and rolls that this study never
# loaded, because until today they had nothing under them. Each shaft's parts
# are shared equally between the bearings frame.py wrote into
# frame_members.json, so a support that moves takes its load with it.
# The flight envelope is SOLID (feed_auger.py says so) and overstates a real
# flight several times over: CONSERVATIVE for the modes, stated not hidden.
def sprocket_kg(which):
    sol = sorted(import_step(str(EXPORTS / "sprockets.step")).solids(),
                 key=lambda s_: s_.bounding_box().size.X)
    return sol[0 if which == "driver" else 1].volume * RHO


def brg_kg(env):
    return kg(f"bearing_{env}")


SHAFT_MASS = {
    "lineshaft": kg("lineshaft") + kg("feed_sheave") + kg("flat_pulley_driver")
    + sprocket_kg("driver") + 2 * brg_kg("lineshaft_6206"),
    "countershaft": kg("countershaft") + kg("helical_pinion") + sprocket_kg("driven")
    + 2 * brg_kg("countershaft_6206"),
    "auger_shaft": kg("auger_shaft") + kg("helical_wheel") + kg("spur_pinion")
    + 2 * brg_kg("auger_shaft_6209") + kg("feed_auger") / 2,
    "auger_tail": kg("feed_auger") / 2 + brg_kg("auger_tail_6209"),
    "feed_roll_driven": kg("feed_roll_shaft_driven") + kg("feed_roll") + kg("spur_gear")
    + kg("oneone_gear") + 2 * brg_kg("feed_roll_6212"),
    "feed_roll_idler": kg("feed_roll_shaft_idler") + kg("feed_roll") + kg("oneone_gear")
    + 2 * brg_kg("feed_roll_6212"),
}
TROUGH_KG = kg("auger_trough")     # carried by the chamber crown, so onto the brackets
SUPPORTS = data.get("supports", [])
# THE HOPPER AND A FULL CHARGE, added 2026-09-15 with its brackets (OQ66). The
# charge is the hopper's inner volume at 1,000 kg/m3, the bound chamber-mounting.md
# already carries for a plugged chute, NOT the 481 kg/m3 working density: more
# mass up high can only lower a mode, so the bound is the conservative side.
import _feed_layout as _FL
_hw, _hd = spec("feed_rolls.roll_face_width_mm") / 1000, spec("feed_rolls.roll_diameter_mm") / 1000
_a_bot, _a_top = _hw * _hd, _hw * _hd * _FL.HOPPER_TOP_SCALE ** 2
HOPPER_CHARGE_KG = CHARGE_DENSITY * (_FL.HOPPER_HEIGHT / 1000) / 3 * (_a_bot + _a_top + math.sqrt(_a_bot * _a_top))
HOPPER_KG = kg("hopper") + HOPPER_CHARGE_KG
HOPPER_SUPPORTS = data.get("hopper_supports", [])
if len(HOPPER_SUPPORTS) < 2:
    raise RuntimeError("frame_members.json carries no hopper brackets; re-run frame.py")

rotor_train = (kg("rotor_shaft") + kg("rotor_disc_stack") + kg("driven_sheave")
               + kg("spacer_sleeve", 3)
               + kg("hammer") * spec("rotor.hammer_count"))
# THE ONE MASS IN THIS STUDY THAT IS NOT WEIGHED OFF A SOLID, and it is the
# only one that should not be. Every other kg() above imports a part THIS
# PROJECT DESIGNED and takes its real volume. The motor is a catalogue part, so
# what is on disk for it is a brick where a real motor is a frame, a stator, a
# rotor and a great deal of air: weighed as steel it comes to 233 kg. It used to
# come to 43.6 kg, which read plausible and was an ACCIDENT of the old block
# being 264 x 158 x 132. The catalogue says 78 kg and that is what the frame
# carries. SPRINT-PLAN's rule that catalogue parts enter a study as a load and
# never as geometry we claim to have designed is exactly this case.
motor_kg = float(spec_block("power.motor.catalogue_reference")
                 ["performance_50Hz_4pole"]["approx_mass_kg"])

omega = 2 * math.pi * N_ROTOR / 60.0
e_per = ISO_GRADE / omega
F_unbal = rotor_train * e_per * omega ** 2 / 1000.0

print("1. THE LOAD CASE, IN WORDS")
print("-" * 78)
print("  Holding:  the six leg feet, fully restrained at the ground plane.")
print("  Pushing:")
print(f"    the frame's own weight, every member, into its own nodes")
print(f"    the rotor train, {rotor_train:>6.1f} kg, onto the two bearing pedestals")
print(f"    the chamber assembly, {CHAMBER_KG:>5.1f} kg, onto four bracket points")
print(f"    the motor, {motor_kg:>6.1f} kg, onto the motor bedplate")
print(f"    the feed train, {sum(SHAFT_MASS.values()):>6.1f} kg, onto "
      f"{len(SUPPORTS)} superstructure bearing seats")
for k_, v_ in SHAFT_MASS.items():
    print(f"      {k_:<18} {v_:>6.1f} kg")
print(f"    the auger trough, {TROUGH_KG:>5.1f} kg, with the chamber onto its brackets")
print(f"    the hopper and a full charge, {HOPPER_KG:>5.1f} kg ({HOPPER_CHARGE_KG:.1f} kg at 1,000 kg/m3), "
      f"onto {len(HOPPER_SUPPORTS)} bracket arms")
print(f"    belt and chain tensions as equal and opposite pairs between shaft seats:")
print(f"      main V-belt {spec('vbelt.overhung_pull_N'):.0f} N, feed V-belt {spec('lineshaft.sheave_pull_N'):.0f} N, "
      f"chain {spec('countershaft.chain_pull_N'):.0f} N,")
print(f"      flat belt {spec('drives.flat_belt.tension_tight_N') + spec('drives.flat_belt.tension_slack_N'):.0f} N "
      f"onto the line shaft only, the fan standing on the floor")
print("  NOT loaded, and said so: the chain guard, the torque limiter's mass, and")
print("  the gear mesh forces. Fan, classifier and hoist stand on the floor.")
print(f"    rotor unbalance, {F_unbal:>6.1f} N, HORIZONTAL, at the pedestals")
print()
print("  WHY HORIZONTAL IS THE WORST CASE. The unbalance force rotates, so it")
print("  sweeps every direction once per revolution and the question is which")
print("  phase the frame is softest in. A portal frame is far softer in SWAY")
print("  than in bending about its rails, so the horizontal phase governs.")
print("  That is a choice, and it is stated rather than left implicit.")
print()
print(f"  ISO 21940-11 G {ISO_GRADE}, DECLARED OUTSIDE THE COURSE MATERIAL")
print(f"    omega                                {omega:>10.1f} rad/s")
print(f"    permissible eccentricity e = G/omega {e_per*1000:>10.1f} um")
print(f"    F = m e omega^2                      {F_unbal:>10.1f} N")
print(f"    the rotor train's own weight         "
      f"{rotor_train*9.81:>10.1f} N")
print()

# ── build the beam model ──────────────────────────────────────────────────
fr = Frame(E, NU, RHO)
braces = [m for m in raw if m["tag"] == "brace"]
welds = add_lap_welds(raw)
pieces = split_at_joints(raw + welds, seg_max=SEG_MAX)
for m in pieces:
    fr.member(tuple(m["p0"]), tuple(m["p1"]),
              m["outer_mm"], m["wall_mm"], m["tag"])
check_connected(fr)

pts = np.array(fr.nodes)
z_foot = pts[:, 2].min()
feet = [i for i, p in enumerate(fr.nodes) if abs(p[2] - z_foot) < 1.0]


def nearest(target):
    d = np.linalg.norm(pts - np.array(target), axis=1)
    return int(np.argmin(d))


# THE ROTOR PEDESTAL TOP, NAMED RATHER THAN FOUND AS "THE HIGHEST NODE". It
# was z_top = the frame's highest node until 2026-09-15, which was the rotor
# pedestal only while nothing stood higher. The superstructure does, so every
# rotor and chamber load would have landed on a feed train post.
_CL = spec("frame.rotor_centreline_height_mm")
_ENV = spec("bearings.envelopes")
_pn = data["rotor_pedestal_node_z"]
z_ped_at = {STATIONS["bearing_A"]: _pn["bearing_A"], STATIONS["bearing_B"]: _pn["bearing_B"]}
z_rail_top = _CL - _ENV["station_A_6409"]["OD_mm"] / 2
loads, extra = {}, {}


def push(node, F, mass=0.0):
    loads[node] = tuple(a + b for a, b in zip(loads.get(node, (0, 0, 0)), F))
    if mass:
        extra[node] = extra.get(node, 0.0) + mass


# self weight, half of each element into each end
for e in fr.elements:
    w = RHO * e["sec"]["A"] * e["L"] * 9.81 / 2
    for nd in (e["a"], e["b"]):
        push(nd, (0, 0, -w))

for y in (STATIONS["bearing_A"], STATIONS["bearing_B"]):
    z_ped = z_ped_at[y]
    nd = nearest((0.0, y, z_ped))
    if np.linalg.norm(pts[nd] - np.array((0.0, y, z_ped))) > 1.0:
        raise RuntimeError(f"no rotor pedestal node at Y {y}, Z {z_ped}")
    push(nd, (F_unbal / 2, 0.0, -rotor_train * 9.81 / 2), rotor_train / 2)
    for x in (-BRACKET_X, BRACKET_X):
        b = nearest((x, y, z_rail_top))
        w_b = (CHAMBER_KG + TROUGH_KG) / 4
        push(b, (0.0, 0.0, -w_b * 9.81), w_b)

_count = {}
for sp in SUPPORTS:
    _count[sp["shaft"]] = _count.get(sp["shaft"], 0) + 1
for sp in SUPPORTS:
    target = tuple(sp["node"])
    nd = nearest(target)
    miss = float(np.linalg.norm(pts[nd] - np.array(target)))
    if miss > 1.0:
        raise RuntimeError(f"{sp['shaft']} support at {target} has no frame node "
                           f"within 1 mm (nearest {miss:.1f} mm)")
    m_ = SHAFT_MASS[sp["shaft"]] / _count[sp["shaft"]]
    push(nd, (0.0, 0.0, -m_ * 9.81), m_)

for hp in HOPPER_SUPPORTS:
    nd = nearest(tuple(hp))
    if float(np.linalg.norm(pts[nd] - np.array(hp))) > 1.0:
        raise RuntimeError(f"hopper bracket at {hp} has no frame node within 1 mm")
    push(nd, (0.0, 0.0, -HOPPER_KG * 9.81 / len(HOPPER_SUPPORTS)), HOPPER_KG / len(HOPPER_SUPPORTS))

motor_nodes = sorted({e["a"] for e in fr.elements if e["tag"] == "motor_mount"}
                     | {e["b"] for e in fr.elements
                        if e["tag"] == "motor_mount"})
for nd in motor_nodes:
    push(nd, (0.0, 0.0, -motor_kg * 9.81 / len(motor_nodes)),
         motor_kg / len(motor_nodes))

# BELT AND CHAIN TENSIONS, added 2026-09-18, closing OPEN-QUESTIONS 67. Each
# drive pulls its two shafts toward each other along the line between their
# axes, so it enters as an EQUAL AND OPPOSITE pair and the frame carries it
# internally. The flat belt is the exception: the fan stands on the floor, so
# only its line shaft half reaches the frame. The rotor half of the main V-belt
# goes onto the pedestals as the overhung-pull reactions rotor_shaft_reactions.py
# publishes; everywhere else a shaft's share is split equally over its bearing
# seats. These are FORCES ONLY: the modes below come from mass and stiffness,
# so no tension can move a frequency, only the static stresses.
_ST = dict(_FL.STATIONS, rotor=(0.0, _CL))
_seats = {}
for sp in SUPPORTS:
    _seats.setdefault(sp["shaft"], []).append(nearest(tuple(sp["node"])))
_seats["motor"] = motor_nodes


def _toward(a, b):
    """Unit vector in the XZ plane from shaft a's axis to shaft b's."""
    dx, dz = _ST[b][0] - _ST[a][0], _ST[b][1] - _ST[a][1]
    n = math.hypot(dx, dz)
    return dx / n, dz / n


def _pull(shaft, F, toward):
    ux, uz = _toward(shaft, toward)
    for nd in _seats[shaft]:
        push(nd, (F * ux / len(_seats[shaft]), 0.0, F * uz / len(_seats[shaft])))


F_VBELT = spec("vbelt.overhung_pull_N")
F_FEED_VBELT = spec("lineshaft.sheave_pull_N")
F_CHAIN = spec("countershaft.chain_pull_N")
F_FLAT = spec("drives.flat_belt.tension_tight_N") + spec("drives.flat_belt.tension_slack_N")
_a = abs(STATIONS["sheave_centre"] - STATIONS["bearing_A"])
_L = abs(STATIONS["bearing_B"] - STATIONS["bearing_A"])
_ux, _uz = _toward("rotor", "motor")
for y, share in ((STATIONS["bearing_A"], (_a + _L) / _L), (STATIONS["bearing_B"], -_a / _L)):
    nd = nearest((0.0, y, z_ped_at[y]))
    push(nd, (F_VBELT * share * _ux, 0.0, F_VBELT * share * _uz))
_pull("motor", F_VBELT, "rotor")
_pull("motor", F_FEED_VBELT, "lineshaft")
_pull("lineshaft", F_FEED_VBELT, "motor")
_pull("lineshaft", F_CHAIN, "countershaft")
_pull("countershaft", F_CHAIN, "lineshaft")
_pull("lineshaft", F_FLAT, "fan")

print("2. THE MODEL")
print("-" * 78)
print(f"  {len(braces)} diagonal braces in the model"
      + (" (stripped for this run)" if UNBRACED else
         f", {spec('frame.brace_member.outer_mm'):.0f} x "
         f"{spec('frame.brace_member.outer_mm'):.0f} x "
         f"{spec('frame.brace_member.wall_mm'):.0f} SHS"))
print(f"  {len(welds)} lap welds added where a member sits face to face on")
print(f"  another rather than meeting it centreline to centreline")
print(f"  {len(raw)} members, split at every joint and subdivided to")
print(f"  <= {SEG_MAX:.0f} mm  ->  {len(fr.elements)} elements, "
      f"{len(fr.nodes)} nodes, ALL CONNECTED")
print(f"  restrained: {len(feet)} feet at z = {z_foot:.0f} mm")
print(f"  loaded:     {len(loads)} nodes")
print()

fr.solve(fixed_nodes=feet, loads=loads)
st = fr.member_stresses()
worst = max(st, key=lambda s: s["von_mises"])
umax = float(np.max(np.abs(fr.u.reshape(-1, 6)[:, :3])))

# ── hand calculation of the worst-loaded member ───────────────────────────
sec = section_properties(MAIN_O, MAIN_W)
Z_main = sec["Iy"] / (MAIN_O / 2)
span = max(abs(p[0]) for p in fr.nodes) * 2
W_rail = rotor_train * 9.81 / 2
M_hand = W_rail * span / 4
sigma_hand = M_hand / Z_main

print("3. HAND CALCULATION OF THE WORST-LOADED MEMBER")
print("-" * 78)
print("  A bearing cross rail takes half the rotor train at mid-span and is")
print("  the only member with a concentrated load between its supports.")
print(f"    {MAIN_O:.0f} x {MAIN_O:.0f} x {MAIN_W:.0f} SHS, "
      f"Z = {Z_main:,.0f} mm3, span {span:.0f} mm")
print(f"    M = W L / 4 = {W_rail:.0f} x {span:.0f} / 4 = "
      f"{M_hand/1000:.2f} N.m")
print(f"    sigma = M / Z = {sigma_hand:.2f} MPa")
print()
print("  Simply supported is the CONSERVATIVE idealisation. The rail is")
print("  welded at both ends, so its real condition lies between simply")
print("  supported and fixed, and fixed would give W L / 8. The beam model")
print("  has the real condition, so it should read LOWER. If it reads higher,")
print("  the hand model has missed a load rather than the model being wrong.")
print()

print("4. RESULT")
print("-" * 78)
print(f"  {'tag':16}{'L mm':>8}{'axial N':>11}{'M N.m':>11}"
      f"{'sigma MPa':>11}{'vs yield':>10}")
by_tag = {}
for s in st:
    cur = by_tag.get(s["tag"])
    if cur is None or s["von_mises"] > cur["von_mises"]:
        by_tag[s["tag"]] = s
for tag, s in sorted(by_tag.items(), key=lambda kv: -kv[1]["von_mises"]):
    print(f"  {tag:16}{s['L']:>8.0f}{s['axial_N']:>11.0f}"
          f"{s['M_max_Nmm']/1000:>11.2f}{s['von_mises']:>11.2f}"
          f"{SIGMA_Y/s['von_mises']:>9.0f}x")
print()
print(f"  worst member overall: {worst['tag']}, "
      f"{worst['von_mises']:.2f} MPa, {SIGMA_Y/worst['von_mises']:.0f}x below yield")
print(f"  against the hand figure {sigma_hand:.2f} MPa  ->  "
      f"{worst['von_mises']/sigma_hand:.2f}x")
print(f"  worst nodal deflection {umax:.4f} mm")
print()

# ── modes ─────────────────────────────────────────────────────────────────
print("5. MODES, WHICH IS THE HALF THAT MATTERS")
print("-" * 78)
freqs, shapes = fr.modes(fixed_nodes=feet, n_modes=6, extra_mass=extra,
                         return_shapes=True)
f_1x = N_ROTOR / 60.0
print(f"  rotor 1x line                                {f_1x:>8.2f} Hz")
print(f"  chamber-mounting.md lumped mount estimate    {MOUNT_F_HAND:>8.0f} Hz")
print()
for i, v in enumerate(freqs, 1):
    flag = "   <- INSIDE THE 1.3x GUARD BAND" if v < 1.3 * f_1x else ""
    print(f"    mode {i}   {v:>8.2f} Hz   {v/f_1x:>6.2f}x the 1x line{flag}")
print()
# MODE SHAPES, because guessing where to add steel is what failed last time.
# For each mode: where it moves most, in which direction, and which member
# family carries the most motion.
node_tags = {}
for e in fr.elements:
    for nd in (e["a"], e["b"]):
        node_tags.setdefault(nd, set()).add(e["tag"])
print("  WHAT EACH MODE IS (largest translation, direction, member family):")
for i, sh in enumerate(shapes, 1):
    tr = sh[:, :3]
    amp = np.linalg.norm(tr, axis=1)
    j = int(np.argmax(amp))
    d = "XYZ"[int(np.argmax(np.abs(tr[j])))]
    fam = {}
    for nd, tags in node_tags.items():
        for t in tags:
            fam.setdefault(t, []).append(amp[nd])
    ranked = sorted(fam, key=lambda t: -np.mean(fam[t]))[:3]
    x_, y_, z_ = fr.nodes[j]
    # direction share across the whole frame, not at one node
    share = np.sum(tr ** 2, axis=0)
    share = share / share.sum()
    print(f"    mode {i}: peak at ({x_:.0f}, {y_:.0f}, {z_:.0f}) along {d}; "
          f"frame motion X {share[0]:.0%} Y {share[1]:.0%} Z {share[2]:.0%}; "
          f"moving most: {', '.join(ranked)}")
print()

# WHERE THE MODE STARTS, added 2026-09-16, and it is the check that stops steel
# going in the wrong place. The family ranking above names whatever moves MOST,
# which is always the top of the tallest thing, and twice now (frame.py
# iterations 5, 6 and 8) bracing aimed at that name moved the frequency by
# fractions of a hertz because the motion was not being GENERATED there. A
# cantilever whipping on a rigid base and a rigid mast rocking on a soft base
# have the same peak node and need opposite fixes. The discriminator is how
# much of the peak amplitude has already accumulated LOW DOWN: a band near the
# ground reading a few percent means the top is whipping, and reading a third
# or more means the whole machine is swaying and the base is the problem.
# SPRINT-PLAN records this probe as the method; until today it was done by hand
# in a scratch file and thrown away, so it is in the study now.
_bands = [(120, 400), (400, 700), (700, 950), (950, 1250), (1250, 1550),
          (1550, 1900)]
_nz = np.asarray(fr.nodes)
print("  WHERE MODE 1 COMES FROM, share of its own peak by height band:")
_tr1 = shapes[0][:, :3]
_amp1 = np.linalg.norm(_tr1, axis=1)
_peak1 = _amp1.max()
for _lo, _hi in _bands:
    _sel = (_nz[:, 2] >= _lo) & (_nz[:, 2] < _hi)
    if not _sel.any():
        continue
    print(f"    Z {_lo:>5.0f} to {_hi:<5.0f} {_sel.sum():>4} nodes   "
          f"mean {_amp1[_sel].mean() / _peak1:>5.2f}   max {_amp1[_sel].max() / _peak1:>5.2f}")
_low = (_nz[:, 2] >= 120) & (_nz[:, 2] < 700)
_low_share = _amp1[_low].max() / _peak1 if _low.any() else 0.0
print(f"    base bands reach {_low_share:.0%} of the peak: "
      f"{'GLOBAL SWAY, brace the base' if _low_share > 0.25 else 'LOCAL, brace the top'}")
print()

# ── the first mode as a picture, 2026-09-16 ───────────────────────────────
# Undeformed members in grey, mode 1 drawn over them scaled so the largest
# translation is 60 mm and coloured by that translation. A picture of the
# shape the numbers above describe, written to 05-CAD/exports/studies/.
import matplotlib                                                  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from _fea import STUDY_OUT, iso_elev_azim                          # noqa: E402

STUDY_OUT.mkdir(parents=True, exist_ok=True)
_xyz = np.asarray(fr.nodes)
_tr = shapes[0][:, :3]
_amp = np.linalg.norm(_tr, axis=1)
_def = _xyz + _tr * (60.0 / _amp.max())
_fig = plt.figure(figsize=(8, 8))
_ax = _fig.add_subplot(projection="3d")
_cm = plt.get_cmap("turbo")
for e in fr.elements:
    a_, b_ = e["a"], e["b"]
    _ax.plot(*zip(_xyz[a_], _xyz[b_]), color="0.8", lw=0.6)
    _ax.plot(*zip(_def[a_], _def[b_]), color=_cm((_amp[a_] + _amp[b_]) / 2 / _amp.max()), lw=1.2)
_lo, _hi = _xyz.min(axis=0), _xyz.max(axis=0)
_ax.set_box_aspect(_hi - _lo)
# The frame is already built in machine axes, so this only has to agree with the
# other three studies' camera, which it now does by construction rather than by
# two hand-set angles that happened to be close.
_ax.view_init(*iso_elev_azim())
_ax.set_axis_off()
_ax.set_title(f"S4 frame, mode 1 at {freqs[0]:.2f} Hz ({freqs[0] / f_1x:.2f}x the 1x line)\n"
              f"grey undeformed, colour relative translation, largest drawn as 60 mm", fontsize=10)
_png = STEM + "_mode1.png"
_fig.savefig(STUDY_OUT / _png, dpi=200, bbox_inches="tight")
plt.close(_fig)
print(f"  -> {STUDY_OUT / _png}")
print()

# ── verdict ───────────────────────────────────────────────────────────────
print(bar)
print("  VERDICT")
print("-" * 78)
fos = SIGMA_Y / worst["von_mises"]
ratio = freqs[0] / f_1x
print(f"  STRENGTH is not the question. The worst member runs at "
      f"{worst['von_mises']:.1f} MPa,")
print(f"  {fos:.0f}x below yield. Adding steel for strength would be adding it for")
print(f"  nothing, and the hand calculation agrees at "
      f"{worst['von_mises']/sigma_hand:.2f}x.")
print()
if ratio < 1.3:
    print(f"  STIFFNESS IS THE QUESTION, AND THIS FRAME FAILS IT.")
    print(f"  First mode {freqs[0]:.1f} Hz against a 1x running line of {f_1x:.1f} Hz")
    print(f"  is {ratio:.2f}x, inside the 1.3x guard band M1 already holds the rotor")
    print(f"  to. An unbraced portal frame is soft in SWAY, and sway is exactly")
    print(f"  what a rotating unbalance force excites once per revolution.")
    print()
    print(f"  SO THE FRAME NEEDS BRACING, and for the same reason")
    print(f"  chamber-mounting.md found on the bracket: STIFFNESS GOVERNS, NOT")
    print(f"  STRENGTH, and it is not close. Bracing goes in the SWAY planes,")
    print(f"  not wherever a diagonal looks tidy.")
else:
    print(f"  STIFFNESS: first mode {freqs[0]:.1f} Hz, {ratio:.2f}x the 1x line,")
    print(f"  clear of the 1.3x guard band.")
print()
print(f"  {len(fr.elements)} elements. Beam solver validated to 4 decimals in S0b.")

# ── GATE, added 2026-09-15 so run_all.py can fail on this study ────────────
print()
print(f"  {'PASS' if fos >= 1.0 else 'FAIL'}  worst member below yield   {fos:.0f}x")
print(f"  {'PASS' if ratio >= 1.3 else 'FAIL'}  first mode clears the 1.3x guard band   {ratio:.2f}x")
from _fea import save_summary                                      # noqa: E402
save_summary(STEM, mode1_Hz=freqs[0], ratio_1x=ratio, f_1x_Hz=f_1x, worst_MPa=worst["von_mises"],
             worst_tag=worst["tag"], fos_yield=fos, deflection_mm=umax,
             # The model's SIZE is reported too, because section R quotes it and
             # it moved from 193 members to 219 without the drift check noticing.
             members=len(raw), elements=len(fr.elements), nodes=len(fr.nodes),
             # ALL six modes and the hand figure, for the figures rather than for
             # this study: the interference diagram needs every mode, not just
             # the first, and the hand-against-FE parity plot needs both numbers
             # from every study in one place instead of parsed from a transcript.
             modes_Hz=[float(f) for f in freqs[:6]],
             hand_MPa=float(sigma_hand),
             passed=bool(fos >= 1.0 and ratio >= 1.3))
sys.exit(0 if fos >= 1.0 and ratio >= 1.3 else 1)
