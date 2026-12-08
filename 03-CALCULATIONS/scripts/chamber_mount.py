"""Chamber mounting brackets.  Sizes the four brackets that carry the chamber.

CLOSES OPEN-QUESTIONS.md item 16.

WHY THIS FILE EXISTS RATHER THAN A BRACKET BEING DRAWN. chamber.py, chute.py
and machine_assembly.py all say the same thing in three different places:
nothing attaches 59.8 kg of chamber, screen and chute to the frame, and the
interference test cannot catch it because a part that touches nothing clashes
with nothing. The standing rule in frame.py is that a guessed member is
geometry pretending to be structure. So the bracket gets sized before it gets
modelled, and this is where.

THE ANSWER IS NOT THE ONE THE LOAD GIVES, and that is the whole content of this
file. Sized for strength, the most heavily loaded bolt needs a core diameter of
about 1.8 mm and the post weld runs at 6 percent of its fatigue allowable. On
strength alone any bracket anyone drew would pass. Two other things decide it.

  1. WHERE IT CAN ATTACH AT ALL. The chute is a shroud whose end walls cover
     the whole lower half of each chamber end plate, from the knuckle up to the
     horizontal joint at Z = 950. Every square millimetre of chamber below the
     rotor axis is already occupied. The mount has to land ABOVE the axis, and
     the only frame members within reach are the two bearing cross rails, whose
     top face is 60 mm BELOW it. That fixes the shape of the bracket before any
     load is applied to it.

  2. STIFFNESS AGAINST THE ROTOR, and this one nearly went unasked. The first
     bracket drawn here was a 12 mm plate web with the cleat cantilevered off
     its top, 115 mm above the rail. It passes every strength check by more
     than thirty times over. Its mount frequency is 57.3 Hz. The rotor turns at
     58.67 Hz. That is 0.98 times running speed, the worst value the number can
     take, and NOTHING in passes 3 or 4 would ever have found it. Pass 5 walks
     out of it in two moves, and the first one is free.

SUPPORTING ABOVE THE CENTRE OF GRAVITY IS DELIBERATE. The chamber assembly's
mass sits mostly below the rotor axis, because the screen and the chute both
hang under it, while the four attachment points sit above it. The chamber
therefore HANGS from the brackets rather than balancing on them, which is
stable the way a pendulum is: any sway raises the centre of gravity. It also
puts the bolts in shear rather than tension, which is the case Khurmi treats.

SOURCES. There is no lecture on brackets, bolted joints or welded joints, so by
the precedence rule in the rule book this is Khurmi throughout.

  Khurmi Art. 11.18 to 11.20   bolted joints under eccentric loading. Art. 11.20
                               is this case, load perpendicular to the axis of
                               the bolts, and its worked Example 11.14 is a wall
                               bracket bolted to a column, which is what this
                               is. 84 N/mm2 for the bolt material is the figure
                               that example is handed.
  Khurmi Table 11.1            M12 core diameter 9.858 mm, stress area 84.0 mm2
  Khurmi Art. 10.23, Case 1    eccentrically loaded welded joint, direct shear
                               plus bending, and the combined stress relations
  Khurmi Table 10.5            fillet weld allowables, 98 N/mm2 steady and
                               35 N/mm2 fatigue, coated electrode

  DECLARED OUTSIDE THE COURSE MATERIAL, the same way shaft_rigidity.py declared
  its deflection limits rather than slipping them in: the 1.25 separation ratio
  between a mount frequency and a running speed, and the shear-deformation term
  in pass 5. Khurmi tables neither and no lecture covers them.

Run:  .venv/bin/python 03-CALCULATIONS/scripts/chamber_mount.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import check, check_true, gate                      # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


# ── geometry that already exists, all of it read from the spec ──────────────
CL = spec("frame.rotor_centreline_height_mm")
SWING_R = spec("rotor.diameter_mm") / 2
TIP = spec("chamber.tip_clearance_mm")
C_WALL = spec("chamber.end_plate_thickness_mm")
SHELL = spec("chamber.wall_thickness_mm")
W_IN = spec("chamber.internal_width_mm")
STATIONS = spec("rotor_shaft.stations_mm")
M_O = float(spec("frame.main_member.outer_mm"))
M_W = float(spec("frame.main_member.wall_mm"))
BRG = spec("bearings.envelopes")
SLOT = spec("chute.outlet_slot_width_mm")
ANG = spec("chute.wall_angle_deg")
CLR = spec("chute.shroud_clearance_mm")
RPM = spec("rotor.speed_rpm")
N_PINS = spec("rotor.pin_count")

R_I = SWING_R + TIP                                   # 280 mm
R_O = R_I + SHELL                                     # 292 mm
Y_C = STATIONS["rotor_centre"]
Y_PLATE_A = Y_C - W_IN / 2 - C_WALL                   # end plate outer face
RAIL_A, RAIL_B = STATIONS["bearing_A"], STATIONS["bearing_B"]

# The frame's top rail, rebuilt from the same stack frame.py uses rather than
# copied, so a change there reaches this file instead of being missed.
PEDESTAL_TOP = CL - BRG["station_A_6409"]["OD_mm"] / 2
TOP_RAIL_Z = PEDESTAL_TOP - M_O / 2
RAIL_TOP_FACE = TOP_RAIL_Z + M_O / 2

# Masses measured off the models, not estimated. Same posture as shaft_rigidity.py.
M_CHAMBER, M_SCREEN, M_CHUTE = 41.2, 4.3, 24.2      # 12 mm shoulders, 2026-12-02
G_ACC = 9.81
E_STEEL = 200_000.0
G_STEEL = 80_000.0

# ── bracket proportions, the numbers this file is here to justify ───────────
N_BRACKETS = 4
X_B = 200.0            # bracket centres, +/- this in X
T_PL = 12.0            # arm and cleat plate thickness
CLEAT_W = 120.0        # arm and cleat width, in X
CLEAT_H = 100.0        # cleat height, in Z
GAP = 5.0              # clearance from the chute's top edge to the arm underside
BOLT_M = 12
BOLT_DC = 9.858        # Khurmi Table 11.1, coarse series
BOLT_AS = 84.0
N_BOLT = 4
BOLT_GAUGE_X = 80.0
BOLT_PITCH_Z = 50.0
SIGMA_T_BOLT = 84.0    # N/mm2, Khurmi Example 11.14
WELD_S = 6.0
TAU_WELD_STEADY = 98.0
TAU_WELD_FATIGUE = 35.0
SEPARATION = 1.25      # outside the course material, declared as such

ARM_Z0 = CL + GAP                       # arm underside, clear of the chute
ARM_Z1 = ARM_Z0 + T_PL
CLEAT_Z0, CLEAT_Z1 = ARM_Z1, ARM_Z1 + CLEAT_H
BOLT_Z = (CLEAT_Z0 + (CLEAT_H - BOLT_PITCH_Z) / 2,
          CLEAT_Z0 + (CLEAT_H + BOLT_PITCH_Z) / 2)
POST_Y0, POST_Y1 = RAIL_A - M_O / 2, RAIL_A + M_O / 2   # post sits ON the rail
POST_Z0, POST_Z1 = RAIL_TOP_FACE, ARM_Z0

print("CHAMBER MOUNTING BRACKETS")
print("=" * 74)
print(f"  params.json revision {P['meta']['revision']}")
print(f"  four brackets, two on each bearing cross rail, at X = +/-{X_B:.0f} mm")
print()

# ═══ PASS 1.  The load, assembled honestly ═════════════════════════════════
print("1. THE LOAD")
print("-" * 74)
dead = M_CHAMBER + M_SCREEN + M_CHUTE
print(f"  dead weight, measured off the models")
print(f"    chamber {M_CHAMBER:.1f} + screen {M_SCREEN:.1f} + chute {M_CHUTE:.1f}"
      f"  =  {dead:.1f} kg")
print()
print("  MATERIAL HOLDUP, and the operating case is NOT the design case.")
print("  Running, the chute is a transport chute and not a bin: 200 kg/h is")
print("  0.056 kg/s in free fall, so the holdup is seconds of throughput and")
print("  weighs almost nothing. The case that matters is the one chute.py")
print("  already names, a PLUGGED chute, where the arching its outlet is sized")
print("  against actually happens and the whole volume fills.")
print()

Y_HALF = W_IN / 2 + C_WALL
Z_KNUCKLE = CL - R_O - CLR
DROP = (R_O - SLOT / 2) * math.tan(math.radians(ANG))
v_collar = (2 * R_O) * (2 * Y_HALF) * (CL - Z_KNUCKLE)
v_taper = (2 * Y_HALF) * DROP * (2 * R_O + SLOT) / 2
v_chamber_lower = 0.5 * math.pi * R_I ** 2 * W_IN
v_hold = (v_collar + v_taper + v_chamber_lower) / 1e9        # m3

print(f"    chute collar void        {v_collar / 1e9:.4f} m3")
print(f"    chute transition void    {v_taper / 1e9:.4f} m3")
print(f"    chamber below the axis   {v_chamber_lower / 1e9:.4f} m3")
print(f"    total, filled solid      {v_hold:.4f} m3")
print()
print("  The bulk density is the number spur-gear.md and helical-gear.md still")
print("  owe from ANSI/CEMA 350, so it is NOT assumed here. It is BOUNDED, the")
print("  same move chute.py made on the outlet, and the bracket is reported at")
print("  three densities rather than at one:")
print()
print(f"    {'rho kg/m3':>10} {'holdup kg':>11} {'total kg':>10} {'per bracket N':>15}")
cases = []
for rho in (200, 400, 1000):
    hold = v_hold * rho
    tot = dead + hold
    cases.append((rho, hold, tot, tot * G_ACC / N_BRACKETS))
    print(f"    {rho:>10} {hold:>11.1f} {tot:>10.1f} {tot * G_ACC / N_BRACKETS:>15.1f}")
RHO_DESIGN = 1000
_, HOLD_D, M_TOTAL, W_BR = [c for c in cases if c[0] == RHO_DESIGN][0]
print()
print(f"  DESIGN CASE: the 1,000 kg/m3 row, a plugged chute packed solid at the")
print(f"  density of WATER. Milled GFRP at preserved aspect ratio is nowhere")
print(f"  near that, so this is a BOUND and not an estimate. It costs nothing to")
print(f"  hold because nothing downstream is close to its limit.")
print(f"  W = {M_TOTAL:.1f} kg x {G_ACC} = {M_TOTAL * G_ACC:,.0f} N, "
      f"{W_BR:,.1f} N per bracket")
print()

# ═══ PASS 2.  Where a bracket can attach at all ════════════════════════════
print("2. THE ATTACHMENT ENVELOPE, which sets the shape before any load does")
print("-" * 74)
print(f"  chamber end plate outer face    Y = {Y_PLATE_A:.1f} mm")
print(f"  chute end wall covers it        Z = {Z_KNUCKLE:.1f} up to {CL:.0f} mm")
print(f"  bearing cross rail              Y = {RAIL_A:.1f} mm, top face Z = "
      f"{RAIL_TOP_FACE:.1f} mm")
print()
reach = Y_PLATE_A - RAIL_A
rise = CL - RAIL_TOP_FACE
print(f"  The exposed chamber starts at Z = {CL:.0f} and the frame stops at "
      f"Z = {RAIL_TOP_FACE:.0f}.")
print(f"  The bracket has to rise {rise:.0f} mm and reach {reach:.1f} mm in Y at once, so")
print(f"  the load line leaves the frame at {math.degrees(math.atan2(rise, reach)):.0f} degrees. "
      f"It is a knee, not a foot,")
print(f"  and the chute decided that rather than anybody choosing it.")
print()
print("  BOLT POSITIONS have to land on a 286 mm radius disc. Edge distance is")
print(f"  checked at 1.5 x the clearance hole, which is Khurmi's margin rule:")
edge_ok = True
edge_min = math.inf
for zx in BOLT_Z:
    for sx in (-1, 1):
        bx = X_B + sx * BOLT_GAUGE_X / 2
        r = math.hypot(bx, zx - CL)
        edge, need = R_O - r, 1.5 * (BOLT_M + 1)
        edge_ok &= edge >= need
        edge_min = min(edge_min, edge)
        print(f"    bolt at X {bx:>6.1f}, Z {zx:>7.1f}  ->  r = {r:6.1f} mm, "
              f"edge {edge:5.1f} mm against {need:.1f}   "
              f"{'PASS' if edge >= need else 'FAIL'}")
print()

# ═══ PASS 3.  The cleat bolts, Khurmi Art. 11.20 ═══════════════════════════
print("3. CLEAT BOLTS TO THE END PLATE   Khurmi Art. 11.20, Example 11.14")
print("-" * 74)
ECC = Y_PLATE_A - RAIL_A
print(f"  The load arrives at the plate face, Y = {Y_PLATE_A:.1f}, and leaves through the")
print(f"  post, which sits centred on the rail at Y = {RAIL_A:.1f}. So e = {ECC:.1f} mm.")
print()
print("  WHICH EDGE IT TILTS ABOUT, because getting it backwards swaps L1 and")
print("  L2. Load down at the face, reaction up inboard of it, so the couple")
print("  presses the TOP of the cleat into the end plate and pulls the BOTTOM")
print(f"  away. The tilting edge is the top edge at Z = {CLEAT_Z1:.0f} mm and the LOWER")
print("  bolts are the loaded pair.")
print()
L1 = CLEAT_Z1 - BOLT_Z[1]
L2 = CLEAT_Z1 - BOLT_Z[0]
Ws = W_BR / N_BOLT
Wt = W_BR * ECC * L2 / (2 * (L1 ** 2 + L2 ** 2))
Wte = 0.5 * (Wt + math.sqrt(Wt ** 2 + 4 * Ws ** 2))
Wse = 0.5 * math.sqrt(Wt ** 2 + 4 * Ws ** 2)
dc_req = math.sqrt(4 * Wte / (math.pi * SIGMA_T_BOLT))
sigma_actual = Wte / BOLT_AS
print(f"    L1 = {L1:.0f} mm, L2 = {L2:.0f} mm, n = {N_BOLT}")
print(f"    direct shear per bolt      Ws  = W/n = {Ws:,.1f} N")
print(f"    tensile from the moment    Wt  = W e L2 / 2(L1^2 + L2^2) = {Wt:,.1f} N")
print(f"    equivalent tensile         Wte = {Wte:,.1f} N")
print(f"    equivalent shear           Wse = {Wse:,.1f} N")
print(f"    core diameter needed at {SIGMA_T_BOLT:.0f} N/mm2  ->  dc = {dc_req:.2f} mm")
print()
print(f"  M{BOLT_M} has dc = {BOLT_DC:.3f} mm and a stress area of {BOLT_AS:.1f} mm2, so it runs")
print(f"  at {sigma_actual:.2f} N/mm2 against {SIGMA_T_BOLT:.0f}, a margin of "
      f"{SIGMA_T_BOLT / sigma_actual:,.0f}x.")
print()
print(f"  THE BOLT IS THEREFORE NOT SIZED BY LOAD. A {dc_req:.1f} mm core diameter is not a")
print("  fastener, it is an arithmetic result, so the size comes from somewhere")
print("  else and the somewhere is stated rather than left implied:")
print("    - Khurmi's own caution that bolts under 12 mm should not be used")
print("      where heavy initial tightening stress can be induced, which is the")
print("      same reason he says sigma_tb is kept low in the first place.")
print(f"    - the edge distances in pass 2, which need a {T_PL:.0f} mm cleat to bear on.")
print("  M12 is the smallest size satisfying both. Recording WHY a fastener is")
print("  the size it is matters more here than the stress it runs at.")
print()
print(f"  Bolt bearing on the {C_WALL:.0f} mm end plate: {Ws:,.1f} / ({BOLT_M} x {C_WALL:.0f}) "
      f"= {Ws / (BOLT_M * C_WALL):.2f} N/mm2. Not a case.")
print()

# ═══ PASS 4.  The post weld, Khurmi Art. 10.23 Case 1 ══════════════════════
print("4. POST WELD TO THE CROSS RAIL   Khurmi Art. 10.23, Case 1")
print("-" * 74)
print("  The post is WELDED to the rail and the cleat is BOLTED to the chamber,")
print("  one joint type each. That is a maintenance decision as much as a")
print("  structural one: the bracket stays with the frame and the chamber lifts")
print("  straight out once four bolts per bracket come off. It is the same")
print("  withdrawal path OPEN-QUESTIONS 17 needs for the screen.")
print()
l_weld = POST_Y1 - POST_Y0
A_throat = 1.414 * WELD_S * l_weld
Z_weld = WELD_S * l_weld ** 2 / 4.242
tau_direct = W_BR / A_throat
sigma_b = W_BR * ECC / Z_weld
tau_max = 0.5 * math.sqrt(sigma_b ** 2 + 4 * tau_direct ** 2)
sigma_max = sigma_b / 2 + tau_max
print(f"  The post is the SAME {M_O:.0f} x {M_O:.0f} x {M_W:.0f} section as the rail it stands on,")
print(f"  so its footprint matches the rail exactly and it welds along both")
print(f"  edges without a spreader plate. Only the two runs lying in the bending")
print(f"  plane are counted, l = {l_weld:.0f} mm each. Ignoring the two transverse runs")
print(f"  is conservative and keeps this on Khurmi's Case 1 as written.")
print()
print(f"    throat area   A = 1.414 s l = 1.414 x {WELD_S:.0f} x {l_weld:.0f} = {A_throat:,.0f} mm2")
print(f"    section mod   Z = s l^2 / 4.242 = {Z_weld:,.0f} mm3")
print(f"    direct shear  tau = P/A = {tau_direct:.3f} N/mm2")
print(f"    bending       sigma_b = P e / Z = {sigma_b:.3f} N/mm2")
print(f"    max shear     tau_max = {tau_max:.3f} N/mm2")
print(f"    max normal    sigma_max = {sigma_max:.3f} N/mm2")
print()
print(f"  Khurmi Table 10.5, coated electrode, fillet welds:")
print(f"    STEADY  allowable {TAU_WELD_STEADY:.0f} N/mm2  ->  margin "
      f"{TAU_WELD_STEADY / tau_max:,.0f}x")
print(f"    FATIGUE allowable {TAU_WELD_FATIGUE:.0f} N/mm2  ->  margin "
      f"{TAU_WELD_FATIGUE / tau_max:,.0f}x")
print("  The FATIGUE row is the one held. A mill housing is not a steady load")
print("  case, and reaching for the steady column because the number is bigger")
print("  is the same move as taking a footstep bearing allowable for a hammer")
print("  pivot, which cost this project a full reconciliation two days ago.")
print()

# ═══ PASS 5.  The check that actually governs ══════════════════════════════
print("5. MOUNT STIFFNESS AGAINST THE ROTOR   the check that governs")
print("-" * 74)
f_rotor = RPM / 60
f_pin = f_rotor * N_PINS
h_cant = (ARM_Z0 + ARM_Z1) / 2 - RAIL_TOP_FACE
print(f"  Two forcing frequencies reach this mount through the frame:")
print(f"    1x rotor, unbalance          {RPM:.0f} rpm / 60      = {f_rotor:6.2f} Hz")
print(f"    pin pass, {N_PINS:.0f} hammer stations  {N_PINS:.0f} x 1x            = {f_pin:6.2f} Hz")
print(f"  A mount frequency must clear each by {SEPARATION:.2f}, either above or below.")
print(f"  That separation ratio is ORDINARY ROTATING MACHINERY PRACTICE and is")
print(f"  declared as an outside rule: Khurmi tables no such margin.")
print()
print(f"  Lumped model: {M_TOTAL:.1f} kg on {N_BRACKETS} brackets in parallel, each a")
print(f"  cantilever of height h = {h_cant:.1f} mm from the rail top face to the arm.")
print()


def mount_hz(I_mm4: float, A_shear: float, h: float) -> float:
    """Natural frequency of the lumped mass on four such cantilevers.

    Includes the SHEAR term, h/(G As), alongside the bending term h^3/(3EI).
    That is not decoration: the adopted post is about one section depth tall,
    and at h/d near 1 the Euler cantilever formula overstates the stiffness
    badly. Leaving it out would flatter the answer in exactly the place the
    answer is being relied on. For the slender plate in (a) the same term is
    worth under 1 percent, which is the honest reason it can usually be left
    out and the reason it cannot be here.
    """
    flex = h ** 3 / (3 * E_STEEL * I_mm4) + h / (G_STEEL * A_shear)
    return math.sqrt((N_BRACKETS / flex) * 1000 / M_TOTAL) / (2 * math.pi)


def band(f: float) -> str:
    lo, hi = f / f_rotor, f / f_pin
    ok_r = lo >= SEPARATION or lo <= 1 / SEPARATION
    ok_p = hi >= SEPARATION or hi <= 1 / SEPARATION
    return (f"{f:7.1f} Hz   1x {lo:6.2f}x {'PASS' if ok_r else 'FAIL'}   "
            f"pin {hi:5.2f}x {'PASS' if ok_p else 'FAIL'}")


WEB_D = 98.5
I_plate = WEB_D * T_PL ** 3 / 12            # weak axis, across the machine
A_plate = (5 / 6) * WEB_D * T_PL
H_FIRST = 115.0                             # cleat cantilevered off the post TOP

# (a) the bracket as first drawn, kept in the record on purpose
f_first = mount_hz(I_plate, A_plate, H_FIRST)
print(f"  (a) AS FIRST DRAWN. 12 mm plate web, cleat hung off its TOP, so the")
print(f"      cantilever ran the full {H_FIRST:.0f} mm from rail to bolt group.")
print(f"      I about the weak axis = {I_plate:,.0f} mm4")
print(f"      {band(f_first)}")
print(f"      Every strength check above passes this by more than thirty times")
print(f"      and it is still unbuildable, because {f_first / f_rotor:.2f} is the worst value")
print(f"      that ratio can take. Nothing in passes 3 or 4 can see it.")
print()

# (b) the free fix: turn the bracket over so the load comes in low
f_low = mount_hz(I_plate, A_plate, h_cant)
t_needed = T_PL * (SEPARATION / (f_first / f_rotor)) ** (2 / 3)
print(f"  (b) FIX ONE, AND IT IS FREE. Put the horizontal arm at the BOTTOM of")
print(f"      the cleat instead of the top. The bolts do not move, the cleat")
print(f"      does not move, but the load now enters the post {h_cant:.0f} mm above the")
print(f"      rail instead of {H_FIRST:.0f}, and f goes as h^-1.5.")
print(f"      {band(f_low)}")
print(f"      Reordering two plates bought {f_low / f_first:.1f}x the frequency at zero cost.")
print(f"      Worth recording that the first fix reached for was a thicker web,")
print(f"      {t_needed:.1f} mm computed, 16 mm in stock, which would have paid metal for")
print(f"      something a fabrication sequence gives away.")
print()

# (c) adopted
I_shs = (M_O ** 4 - (M_O - 2 * M_W) ** 4) / 12
A_shs = 2 * M_O * M_W                       # the two webs carry the shear
f_shs = mount_hz(I_shs, A_shs, h_cant)
flex_b = h_cant ** 3 / (3 * E_STEEL * I_shs)
flex_s = h_cant / (G_STEEL * A_shs)
print(f"  (c) FIX TWO, ADOPTED. A {M_O:.0f} x {M_O:.0f} x {M_W:.0f} post, which is an OFFCUT OF THE")
print(f"      RAIL IT STANDS ON: frame.main_member, already specified, no new")
print(f"      stock and a footprint that matches the rail exactly.")
print(f"      I = {I_shs:,.0f} mm4 about EITHER axis, because it is square and closed.")
print(f"      {band(f_shs)}")
print()
print(f"      bending flexibility h^3/3EI  {flex_b:.3e} mm/N")
print(f"      shear   flexibility h/(G As) {flex_s:.3e} mm/N   "
      f"{flex_s / (flex_b + flex_s) * 100:.0f} percent of the total")
print(f"      The post is {h_cant / M_O:.2f} section depths tall, so SHEAR DOMINATES. On")
print(f"      the Euler term alone this would read {mount_hz(I_shs, 1e12, h_cant):.0f} Hz, "
      f"{mount_hz(I_shs, 1e12, h_cant) / f_shs:.1f} times too")
print(f"      stiff, which is a number worth nothing.")
print()
print(f"  WHY (c) RATHER THAN STOPPING AT (b), because (b) passes and it would")
print(f"  be easy to stop there. (b) sits BETWEEN the two forcing frequencies,")
print(f"  {f_low / f_rotor:.2f}x above one and {f_low / f_pin:.2f}x below the other, and it holds that place")
print(f"  only if the lumped model is right. The model openly excludes rocking")
print(f"  about the rotor axis and the local flexibility of a 6 mm end plate")
print(f"  around a bolt group, and BOTH of those can only push the frequency")
print(f"  DOWN, toward the 1x line it is {f_low / f_rotor:.2f}x clear of. (c) sits ABOVE BOTH")
print(f"  forcing frequencies at {f_shs / f_rotor:.1f}x and {f_shs / f_pin:.1f}x. A margin of "
      f"{f_low / f_rotor:.2f} survives being")
print(f"  somewhat wrong; a margin of {f_shs / f_rotor:.1f} survives being wrong.")
print()
print("  The two exclusions named above are not gaps to be closed here. They")
print("  are exactly what a finite element model is for, they belong to study")
print("  S4 and to the modal study, and this figure is what those now have to")
print("  beat. Until this file existed S4 had no load path to apply at all,")
print("  which is precisely why SIMULATION.md said it could not be run")
print("  honestly.")
print()

# ── verdict ────────────────────────────────────────────────────────────────
print("=" * 74)
# The edge check is recorded at the WORST bolt, since the need is the same
# 1.5 x clearance hole for all of them. The frequencies are recorded against
# SEPARATION times the excitation, so 1.0 on the axis is the separation rule
# itself, not bare resonance.
check("bolt edge distances on the end plate", edge_min, need,
      higher_is_better=True, unit="mm", note="worst bolt, Khurmi 1.5 x clearance hole")
check("cleat bolts, Khurmi 11.20", sigma_actual, SIGMA_T_BOLT,
      higher_is_better=False, unit="MPa")
check("post weld, Khurmi 10.23, against the FATIGUE row", tau_max, TAU_WELD_FATIGUE,
      higher_is_better=False, unit="MPa")
check("mount frequency clear of 1x rotor", f_shs, SEPARATION * f_rotor,
      higher_is_better=True, unit="Hz", note=f"{SEPARATION}x separation, outside course material")
check("mount frequency clear of pin pass", f_shs, SEPARATION * f_pin,
      higher_is_better=True, unit="Hz", note=f"{SEPARATION}x separation, outside course material")
print()
print(f"  GOVERNING CHECK: stiffness. The adopted post clears 1x rotor by "
      f"{f_shs / f_rotor:.1f}x; the")
print(f"  bracket as first drawn cleared it by {f_first / f_rotor:.2f}x, and EVERY strength check")
print(f"  in this file passes both of them. Bolt stress runs at "
      f"{sigma_actual / SIGMA_T_BOLT * 100:.1f} percent of")
print(f"  allowable and the weld at {tau_max / TAU_WELD_FATIGUE * 100:.1f} percent, so strength never had")
print(f"  a vote. That is the finding, and it is the one worth carrying into")
print(f"  the paper: a bracket can be thirty times strong enough and still be")
print(f"  the wrong bracket.")
print()
print("  FOR params.json chamber_mount:")
for k, v in (("bracket_count", N_BRACKETS),
             ("bracket_x_offset_mm", f"{X_B:.0f}"),
             ("post_section", f"{M_O:.0f} x {M_O:.0f} x {M_W:.0f} SHS, = frame.main_member"),
             ("post_height_mm", f"{POST_Z1 - POST_Z0:.0f}"),
             ("plate_thickness_mm", f"{T_PL:.0f}"),
             ("cleat_width_mm", f"{CLEAT_W:.0f}"),
             ("cleat_height_mm", f"{CLEAT_H:.0f}"),
             ("chute_clearance_mm", f"{GAP:.0f}"),
             ("bolt_size", f"M{BOLT_M}"),
             ("bolts_per_bracket", N_BOLT),
             ("bolt_gauge_x_mm", f"{BOLT_GAUGE_X:.0f}"),
             ("bolt_pitch_z_mm", f"{BOLT_PITCH_Z:.0f}"),
             ("weld_leg_mm", f"{WELD_S:.0f}"),
             ("supported_mass_kg", f"{dead:.1f} dead, {M_TOTAL:.1f} plugged"),
             ("mount_frequency_Hz", f"{f_shs:.0f}")):
    print(f"    {k:<24} {v}")

gate("chamber_mount", section="Q", title="Chamber mounting brackets")
