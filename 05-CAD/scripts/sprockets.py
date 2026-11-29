"""Roller chain sprockets, driver and driven.  Generated from params.json.

Driver: 31 T on the LINE SHAFT (lineshaft.diameter_mm). It sat on the motor
shaft at a 38 mm bore until 2026-09-10 and kept that bore after it moved,
so it hung 4 mm loose on a 30 mm shaft until 2026-09-15; the concentricity
check could not see a loose fit.
Driven: 124 T, the CENTRE MEMBER of the countershaft torque limiter, bored to
the Tsubaki TL500-1L's 74 mm centre member bore and thinned to its catalogue
T (countershaft.torque_limiter).
Both No. 25 chain, 1/4 in pitch, drives.roller_chain.

TEETH, 2026-11-29: both sprockets now carry the ANSI tooth form from bd_warehouse.sprocket
(gumyr/bd_warehouse), cut for a DECLARED No. 25 bushing diameter of 0.130 in (3.30 mm) and a
DECLARED tooth width of 0.110 in (2.79 mm), the standard ASME B29.1 values for No. 25. These two
numbers shape the picture only: no calculation reads them, and the pitch, tooth counts, bores and
the hub length below are unchanged, so placement and every clearance check see the same axis and
the same axial extent as before. The text that follows describes the blanks this replaced.

BOTH SPROCKETS WERE PITCH-CIRCLE BLANKS, NOT CUT TEETH. No. 25 tooth form
(roller diameter, tooth gap, addendum) is not published anywhere in
params.json, so an outside-diameter formula would need a catalogue dimension
this project has not cited. The blank stands at the PITCH diameter, which
UNDERSTATES the true outside diameter by roughly one chain roller, so it is
conservative for clearance checking in the wrong direction (a real sprocket
reaches slightly further out than this model does) and is not claimed to be a
finished tooth form.

THIS IS EXACTLY THE PART 05-CAD/PIPELINE.md's download register already flags:
both sprockets are catalogue parts, "not downloaded". This script exists so
the assembly and interference checks have a stand-in envelope before that
download happens, and it should be replaced rather than refined further.

Hub thickness is a placeholder proportion (3 x pitch), not a designed
dimension, same standing as the bore-based hub rules already used for the
sheaves in v-belt.md's CAD (Khurmi ch19), except no such rule exists in
course material for sprockets, so this one is stated as a bare placeholder.

Run:  .venv/bin/python 05-CAD/scripts/sprockets.py
"""
from bd_warehouse.sprocket import Sprocket
from build123d import Align, BuildPart, Compound, Cylinder, Location, Unit, export_step

from _spec import EXPORTS, banner, spec, spec_block

PITCH = spec("drives.roller_chain.pitch_mm")
DRIVER_TEETH = spec("drives.roller_chain.driver_teeth")
DRIVEN_TEETH = spec("drives.roller_chain.driven_teeth")
DRIVER_PD = spec("drives.roller_chain.driver_pd_mm")
DRIVEN_PD = spec("drives.roller_chain.driven_pd_mm")
DRIVER_BORE = spec("lineshaft.diameter_mm")
DRIVEN_BORE = spec_block("countershaft.torque_limiter")["centre_member_bore_mm"]

banner("sprockets")

THICKNESS = 3 * PITCH   # PLACEHOLDER proportion, see docstring.
DRIVEN_THICKNESS = spec_block("countershaft.torque_limiter")["T_mm"]   # catalogue centre member


BUSHING_D = 0.130 * 25.4   # DECLARED, ASME B29.1 No. 25; tooth form only
TOOTH_W = 0.110 * 25.4     # DECLARED, ASME B29.1 No. 25; tooth form only


def toothed(teeth: int, bore: float, thickness: float, hub_d: float):
    """Toothed plate centred in the old blank's axial extent [0, thickness], plus a hub
    filling that extent, so the envelope along the axis is unchanged."""
    plate_t = min(TOOTH_W, thickness)
    plate = Sprocket(num_teeth=int(teeth), chain_pitch=PITCH, roller_diameter=BUSHING_D,
                     thickness=plate_t)
    plate = plate.moved(Location((0, 0, thickness / 2)))
    with BuildPart() as hub:
        Cylinder(radius=hub_d / 2, height=thickness, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return cut_bore(plate + hub.part, bore, thickness)


def cut_bore(part, bore: float, thickness: float):
    """Bore cut with a cylinder longer than the part: bd_warehouse cuts it exactly as thick as the
    plate, and the coplanar faces can leave a skin across the bore that clashes with the shaft
    (machine_assembly caught it, 2026-11-29)."""
    tool = Cylinder(radius=bore / 2, height=3 * thickness).moved(Location((0, 0, thickness / 2)))
    return (part - tool).solids()[0]


# Driver: tooth plate on a hub of the old placeholder length. Hub OD a placeholder too (1.6 x bore,
# kept inside the 31 T root circle). Driven: the torque limiter's centre member IS the plate, at
# its catalogue thickness, so it is cut full width with no hub.
driver = toothed(DRIVER_TEETH, DRIVER_BORE, THICKNESS, min(1.6 * DRIVER_BORE, DRIVER_PD - 2 * BUSHING_D))
driven = cut_bore(Sprocket(num_teeth=int(DRIVEN_TEETH), chain_pitch=PITCH, roller_diameter=BUSHING_D,
                           thickness=DRIVEN_THICKNESS).moved(Location((0, 0, DRIVEN_THICKNESS / 2))),
                  DRIVEN_BORE, DRIVEN_THICKNESS)
driver.label = "sprocket_driver_31T"
driven.label = "sprocket_driven_124T"
# Laid out side by side for the export only, at their real centre distance,
# so the picture is legible. Not a placement claim about the machine.
driven = driven.moved(Location((spec("drives.roller_chain.centre_distance_mm"), 0, 0)))

part = Compound(children=[driver, driven])
out = EXPORTS / "sprockets.step"
export_step(part, str(out), unit=Unit.MM)

print(f"  driver {DRIVER_TEETH:.0f} T, PD {DRIVER_PD:.2f} mm, bore {DRIVER_BORE:.0f} mm")
print(f"  driven {DRIVEN_TEETH:.0f} T, PD {DRIVEN_PD:.2f} mm, bore {DRIVEN_BORE:.0f} mm")
print(f"  thickness driver {THICKNESS:.1f} mm (placeholder, 3 x pitch {PITCH:.2f} mm), "
      f"driven {DRIVEN_THICKNESS:.1f} mm (limiter centre member)")
print(f"  volume {part.volume / 1000:,.1f} cm3, "
      f"mass {part.volume * 7.85e-6:,.2f} kg at steel 7.85 g/cm3")
print(f"  -> {out}")
