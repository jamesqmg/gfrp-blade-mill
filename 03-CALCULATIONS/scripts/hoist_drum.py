"""Sack hoist drum and sheave rim.  Lecture 4, Khurmi Art. 20.20.

THE ONE CALCULATION SPRINT-PLAN SECTION 4 STILL OWED. `wire_rope.py` closed the
rope and the sheave diameter and published no drum at all, so the sack hoist,
a closed graded element, had nothing a CAD script could build its drum from.

WHAT THIS FILE DOES NOT RE-DERIVE. The rope (6 x 19, 6 mm), the 60d diameter
and every factor of safety are wire_rope.py's, read from params.json. The drum
takes the SAME D as the sheave, for a reason the lecture itself gives: slide 13
defines D in the bending stress Sb = Er dw / D as "diameter of sheave or drum",
so the rope bends round both and the 8.67 starting factor of safety already
proven at D = 360 mm covers the drum only if the drum is no smaller.

SOURCES.
  Lec 4 slide 11 = Khurmi Fig. 20.9   RENDERED AND READ 2026-09-15, it is an
                                       image and pdftotext returns nothing of
                                       it. (a) sheave rim: r 0.53d, r1 1.1d,
                                       a 2.7d, b 2.1d, c 0.4d, h 1.6d, l 0.75d.
                                       (b) grooved drum: p 1.15d, h1 0.25d,
                                       r 0.53d, h 1.1d
  Lec 4 slide 13                       D is "diameter of sheave or drum"
  Khurmi Art. 20.20, p.749             "A hoist operated by a motor or an engine
                                       has a drum with helical grooves ... The
                                       pitch of the grooves must be made
                                       slightly larger than the rope diameter"
  Khurmi Table 20.11, p.747            the FoS row, settled in pass 1
  Khurmi Example 14.16                 torque on a hoisting drum = load x drum
                                       radius; power = load x rope speed

DECLARED OUTSIDE THE COURSE MATERIAL: ONE item. Dead turns left on the drum at
the bottom of the lift, 3. Neither the lecture nor Khurmi gives a number. It is
tested in pass 3 and moves the barrel by one groove pitch per turn.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/hoist_drum.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


G = 9.81
d = spec("hoist.rope_diameter_mm")
D_SHEAVE = spec("hoist.sheave_diameter_mm")
H_LIFT = spec("hoist.lift_height_m")
V = spec("hoist.hoist_speed_m_per_s")
M_SACK = spec("hoist.sack_mass_kg")
M_CARRIER = spec("hoist.carrier_allowance_kg")
W_START = spec("hoist.starting_impact_load_N")
FOS_ACTUAL = spec("hoist.factor_of_safety_actual")

DEAD_TURNS = 3          # DECLARED, see docstring
T_ACCEL = 1.0           # s, wire_rope.py's own declared value

checks = []
# The starting FoS is wire_rope.py's number, already recorded there, and the
# groove count against the turn count is a count against the count it must
# equal. Both are facts; the rest stand against a real minimum.
#
# THE DRUM DIAMETER IS THE THIRD, added 2026-09-18. Pass 2 sets D_DRUM =
# D_SHEAVE and then checks D_DRUM >= D_SHEAVE, which is a solve compared with
# itself: it passes by construction and lands at exactly 1.000. Recorded as a
# margin it was the TIGHTEST number in the project and figure 37 named it as
# such, which would have presented a closure as the part running nearest its
# limit. It is a real statement worth asserting, that the lecture's proven D
# covers the drum, but it has no scale, so it is a fact. SPRINT-PLAN rule 8.
_FACTS = {"wire_rope.py starting FS against the 7 row",
          "one layer only: every turn has a groove",
          "drum not smaller than the proven sheave D"}


def check(label, value, allowable, ok, unit=""):
    ratio = value / allowable if allowable else float("nan")
    checks.append((label, value, allowable, ratio, ok))
    if label in _FACTS:
        fact(label, ok)
    else:
        margin(label, value, allowable, True, unit)
    print(f"    {'PASS' if ok else 'FAIL'}  {label:<48} {value:>9.3f} vs {allowable:>9.3f} {unit}")


print("=" * 78)
print("  SACK HOIST DRUM AND SHEAVE RIM, lecture 4 slide 11 and Khurmi Art. 20.20")
print("=" * 78)

# ── pass 1: the FoS row, settled before anything is built on it ────────────
print("\n1. THE FACTOR OF SAFETY ROW, SETTLED")
print("   Khurmi Table 20.11 lists 'Small electric and air hoists  7' and")
print("   'Miscellaneous hoists  5'. A groupmate's return used 5. This hoist IS a")
print("   small electric hoist, and a named row beats the catch-all row, so 7")
print("   stands and wire_rope.py's rope and sheave stand with it. At 5 the same")
print("   return landed its starting FS at 5.14 against 5, the coin toss")
print("   wire-rope.md already refused at 45d.")
check("wire_rope.py starting FS against the 7 row", FOS_ACTUAL, 7.0, FOS_ACTUAL >= 7.0)

# ── pass 2: drum diameter ────────────────────────────────────────────────────
print("\n2. DRUM DIAMETER. Lec 4 slide 13: D is the diameter of sheave OR drum")
D_DRUM = D_SHEAVE
print(f"   D_drum = D_sheave = 60 d = 60 x {d:.0f} = {D_DRUM:.0f} mm, measured to the rope centre")
check("drum not smaller than the proven sheave D", D_DRUM, D_SHEAVE, D_DRUM >= D_SHEAVE, "mm")

# ── pass 3: the groove, from the rendered Fig. 20.9(b) ─────────────────────
print("\n3. GROOVE, Fig. 20.9(b) on lec 4 slide 11")
p = 1.15 * d
h1 = 0.25 * d
r_g = 0.53 * d
h_shell = 1.1 * d
print(f"   p  = 1.15 d = 1.15 x {d:.0f} = {p:.2f} mm   groove pitch")
print(f"   h1 = 0.25 d = 0.25 x {d:.0f} = {h1:.2f} mm   groove depth below the land")
print(f"   r  = 0.53 d = 0.53 x {d:.0f} = {r_g:.2f} mm   groove radius")
print(f"   h  = 1.10 d = 1.10 x {d:.0f} = {h_shell:.2f} mm   shell below the groove root")
check("pitch exceeds the rope diameter (Art. 20.20)", p, d, p > d, "mm")
check("groove radius exceeds the rope radius", r_g, d / 2, r_g > d / 2, "mm")
# The rope rests on the groove root, so its centre is d/2 above it.
D_root = D_DRUM - d
D_land = D_root + 2 * h1
D_bore = D_root - 2 * h_shell
print(f"   groove root diameter  D - d          = {D_DRUM:.0f} - {d:.0f} = {D_root:.2f} mm")
print(f"   land (barrel) diameter  root + 2 h1  = {D_root:.2f} + 2 x {h1:.2f} = {D_land:.2f} mm")
print(f"   shell inside diameter  root - 2 h    = {D_root:.2f} - 2 x {h_shell:.2f} = {D_bore:.2f} mm")

# ── pass 4: turns and barrel length ────────────────────────────────────────
print("\n4. TURNS AND BARREL LENGTH")
L_mm = H_LIFT * 1000.0
n_lift = L_mm / (math.pi * D_DRUM)
print(f"   n_lift = L / (pi D) = {L_mm:.0f} / (pi x {D_DRUM:.0f}) = {n_lift:.3f} turns")
n_total = n_lift + DEAD_TURNS
n_grooves = math.ceil(n_total)
L_groove = n_grooves * p
print(f"   n_total = n_lift + dead turns = {n_lift:.3f} + {DEAD_TURNS} = {n_total:.3f}, "
      f"cut {n_grooves} grooves")
print(f"   grooved length = {n_grooves} x {p:.2f} = {L_groove:.2f} mm")
print(f"   sensitivity: each dead turn is one pitch, {p:.2f} mm; 2 or 4 dead turns give "
      f"{math.ceil(n_lift + 2) * p:.1f} or {math.ceil(n_lift + 4) * p:.1f} mm")
check("one layer only: every turn has a groove", n_grooves, n_total, n_grooves >= n_total, "turns")

# ── pass 5: speed, torque, power ──────────────────────────────────────────
print("\n5. DRUM SPEED, TORQUE AND POWER, Khurmi Example 14.16's method")
W = (M_SACK + M_CARRIER) * G
ROPE_LEN = 4.0          # m, wire_rope.py's lift plus reeving allowance, same value
w_rope = 0.0383 * d ** 2 * ROPE_LEN   # N, Table 20.7 weight per metre, as wire_rope.py
W_a = (W + w_rope) / G * (V / T_ACCEL)
N_drum = V * 60.0 / (math.pi * D_DRUM / 1000.0)
T_work = (W + w_rope + W_a) * D_DRUM / 2000.0
T_start = W_START * D_DRUM / 2000.0
P_lift = (W + w_rope + W_a) * V
print(f"   W + w = {W:.1f} + {w_rope:.1f} = {W + w_rope:.1f} N; W_a = (W+w)/g x v/t = {W_a:.2f} N")
print(f"   N_drum = v / (pi D) = {V} x 60 / (pi x {D_DRUM / 1000:.3f}) = {N_drum:.2f} rev/min")
print(f"   T_working  = (W + w + W_a) D/2 = {W + w_rope + W_a:.1f} x {D_DRUM / 2000:.3f} = {T_work:.2f} N.m")
print(f"   T_starting = W_st D/2          = {W_START:.1f} x {D_DRUM / 2000:.3f} = {T_start:.2f} N.m")
print(f"   P = (W + w + W_a) v            = {W + w_rope + W_a:.1f} x {V} = {P_lift:.1f} W")

# ── pass 6: the sheave rim, Fig. 20.9(a), so B1 can model it ───────────────
print("\n6. SHEAVE RIM, Fig. 20.9(a) on lec 4 slide 11")
rim = {"groove_radius_r": 0.53, "rim_radius_r1": 1.1, "rim_width_a": 2.7,
       "groove_width_b": 2.1, "lip_c": 0.4, "groove_depth_h": 1.6, "web_l": 0.75}
rim_mm = {k: v * d for k, v in rim.items()}
for k, v in rim.items():
    print(f"   {k:<18} {v:>5.2f} d = {v * d:6.2f} mm")
check("sheave groove wider than the rope", rim_mm["groove_width_b"], d, rim_mm["groove_width_b"] > d, "mm")

failed = [c for c in checks if not c[4]]
print()
print(f"  {len(checks)} checks, {len(failed)} failed")
gate("hoist_drum", section="H", title="Sack hoist drum and sheave rim")

publish = {
    "drum_diameter_mm": round(D_DRUM, 1),
    "drum_groove_pitch_mm": round(p, 2),
    "drum_groove_depth_mm": round(h1, 2),
    "drum_groove_radius_mm": round(r_g, 2),
    "drum_shell_thickness_mm": round(h_shell, 2),
    "drum_groove_root_diameter_mm": round(D_root, 2),
    "drum_land_diameter_mm": round(D_land, 2),
    "drum_turns_for_lift": round(n_lift, 3),
    "drum_dead_turns": DEAD_TURNS,
    "drum_grooves": n_grooves,
    "drum_grooved_length_mm": round(L_groove, 2),
    "drum_speed_rpm": round(N_drum, 2),
    "drum_torque_working_Nm": round(T_work, 2),
    "drum_torque_starting_Nm": round(T_start, 2),
    "hoist_lift_power_W": round(P_lift, 1),
    "sheave_rim_mm": {k: round(v, 2) for k, v in rim_mm.items()},
}
print("\n  PUBLISH to params.json block hoist:")
print(json.dumps(publish, indent=1))
