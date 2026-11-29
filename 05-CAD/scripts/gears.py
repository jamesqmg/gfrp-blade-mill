"""Every cut gear in the machine, as separate keyed parts.

Written 2026-09-10. THIS REPLACES THE ADDENDUM BLANKS. Until today the only
gear geometry in this project was a plain cylinder standing at PD + 2m, fused
onto `countershaft.py`'s shaft and labelled honestly as a blank. Five gears
are cut here from real involute profiles by `_gears.py`, every dimension read
from the two closed gear elements.

WHY SEPARATE PARTS RATHER THAN FUSED TO THEIR SHAFTS. A gear is bolted to
nothing: it is a bored, keyed part that slides onto a shaft, and the machine
is maintained by pulling it off. Fusing it to the shaft makes one body out of
two components, which puts a wrong row in the bill of materials, hides the
keyway that `keys-drivetrain.md` just sized, and makes an exploded view
impossible to draw honestly. `countershaft.py` fused its blank because a
blank is not a part; a cut gear is.

THE FIVE GEARS:
    helical pinion   18 T, on the countershaft, drives the auger branch
    helical wheel    88 T, on the auger shaft, 528 mm and the heaviest
                     rotating part in the machine outside the rotor
    spur pinion      18 T, on the auger shaft, drives the feed rolls
    spur gear        54 T, on the driven feed roll shaft
    one-to-one gear  18 T, TWO OFF, one per feed roll shaft, counter-rotating
                     the idler roll

Run:  .venv/bin/python 05-CAD/scripts/gears.py
"""
import math

from build123d import Unit, export_step

from _gears import (blank_volume, gear_mass_kg, gear_solid,
                    tooth_geometry,
                    webbed_volume as calc_blank_volume)
from _spec import EXPORTS, banner, spec

banner("gears")

M_H = spec("helical_gear.transverse_module_mm")
PHI_H = spec("helical_gear.transverse_pressure_angle_deg")
BETA = spec("helical_gear.helix_angle_deg")
FACE_H = spec("helical_gear.face_width_mm")
Z_HP = spec("helical_gear.pinion_teeth")
Z_HW = spec("helical_gear.gear_teeth")

M_S = spec("spur_gear.module_mm")
PHI_S = spec("spur_gear.pressure_angle_deg")
FACE_S = spec("spur_gear.face_width_mm")
Z_SP = spec("spur_gear.reduction_pinion_teeth")
Z_SG = spec("spur_gear.reduction_gear_teeth")
Z_11 = spec("spur_gear.oneone_pair_teeth")

D_COUNTER = spec("countershaft.diameter_mm")
D_AUGER = spec("auger_shaft.diameter_mm")
D_ROLL_SHAFT = spec("feed_roll_shaft.diameter_mm")

GEARS = [
    ("helical_pinion", M_H, Z_HP, PHI_H, FACE_H, D_COUNTER, BETA,
     "countershaft", 1),
    # OPPOSITE HAND, fixed 2026-09-15. Both helicals were cut with the same
    # positive twist, and two external helical gears of the same hand cannot
    # mesh: the teeth cross. Nothing could see it until the pair was placed at
    # its centre distance on 2026-09-15 and the sweep reported 7.00 cm3 of
    # overlap. Pinion right hand, wheel left hand. The thrust MAGNITUDE that
    # countershaft.md and auger-shaft.md carry is unchanged by hand. The hand
    # IS a requirement (OPEN-QUESTIONS 84, closed 2026-09-26): with the motor
    # turning so the feed rolls nip inward, the auger's omega points to -Y, and
    # this pair puts the wheel's thrust along it, toward auger bearing A.
    ("helical_wheel", M_H, Z_HW, PHI_H, FACE_H, D_AUGER, -BETA,
     "auger shaft", 1),
    ("spur_pinion", M_S, Z_SP, PHI_S, FACE_S, D_AUGER, 0.0,
     "auger shaft", 1),
    ("spur_gear", M_S, Z_SG, PHI_S, FACE_S, D_ROLL_SHAFT, 0.0,
     "feed roll shaft, driven", 1),
    ("oneone_gear", M_S, Z_11, PHI_S, FACE_S, D_ROLL_SHAFT, 0.0,
     "feed roll shafts, both", 2),
]

print(f"  {'part':17}{'teeth':>6}{'module':>8}{'helix':>7}{'PD':>8}"
      f"{'face':>7}{'bore':>7}{'built kg':>10}{'calc kg':>10}{'diff':>9}")
total_mass = 0.0
for name, m, z, phi, face, bore, helix, shaft, qty in GEARS:
    g = gear_solid(m, z, phi, face, bore=bore, helix_angle_deg=helix)
    circles = tooth_geometry(m, z, phi)
    blank = blank_volume(m, z, face, bore)

    # A cut gear must sit strictly between its own rim-web-hub BLANK and the
    # addendum cylinder. Below the blank means a boolean ate the body; at or
    # above the addendum cylinder means no teeth were cut and this is still
    # the blank the project used to ship. The lower bound is NOT the root
    # cylinder: a webbed gear is legitimately lighter than that, which is the
    # whole point of webbing it, and using the root cylinder here failed the
    # 528 mm wheel the first time it ran.
    v_blank = calc_blank_volume(m, z, face, bore)
    if not (v_blank < g.volume < blank):
        raise RuntimeError(
            f"{name}: volume {g.volume:,.0f} mm3 is not between its "
            f"rim-web-hub blank {v_blank:,.0f} and the addendum cylinder "
            f"{blank:,.0f}. Either no teeth were cut or a boolean removed "
            f"too much.")
    if len(g.solids()) != 1:
        raise RuntimeError(f"{name} came out as {len(g.solids())} solids")

    # THE VERIFICATION LOOP. The shaft calculations computed this gear's
    # mass in CLOSED FORM from params.json gear_blank, before any geometry
    # existed, and used it as a load. Here the same gear is built and
    # WEIGHED. Two independent routes to one number; if they disagree, one
    # of them is wrong and a shaft was sized on it.
    mass = g.volume * 7.85e-6
    predicted = gear_mass_kg(m, z, face, bore)
    err = abs(predicted - mass) / mass
    if err > 0.05:
        raise RuntimeError(
            f"{name}: closed-form mass {predicted:.2f} kg disagrees with the "
            f"built {mass:.2f} kg by {err*100:.1f} percent. A shaft was sized "
            f"on the closed-form figure, so fix the rule, not this check.")
    total_mass += mass * qty
    out = EXPORTS / f"{name}.step"
    export_step(g, str(out), unit=Unit.MM)
    print(f"  {name:17}{z:>6}{m:>8.1f}{helix:>7.0f}"
          f"{circles['r_pitch']*2:>8.0f}{face:>7.0f}{bore:>7.0f}"
          f"{mass:>10.2f}{predicted:>10.2f}{err*100:>8.2f}%")

print()
print(f"  five gear designs, {sum(q for *_, q in GEARS)} parts, "
      f"{total_mass:.1f} kg of cut gearing")
print("  every profile GENERATED from module, tooth count and pressure angle,")
print("  so a change to either gear element re-cuts the teeth on the next run")
print("  root fillet, profile shift, backlash and tip relief are NOT modelled;")
print("  see _gears.py for why each is left out")
print()
print("  'calc kg' is what the SHAFT CALCULATIONS used as a load, computed in")
print("  closed form from params gear_blank before any geometry existed.")
print("  'built kg' is this gear, weighed. They are two independent routes to")
print("  one number and the run RAISES if they part by more than 5 percent.")
