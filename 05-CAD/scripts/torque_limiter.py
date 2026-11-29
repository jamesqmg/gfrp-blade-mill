"""Torque limiter on the countershaft, as a CATALOGUE ENVELOPE.  SPRINT-PLAN B4.

Tsubaki TL500-1L, selected 2026-09-15 (OPEN-QUESTIONS 47, params.json
countershaft.torque_limiter, bib tsubakiTL). A purchased part, so an envelope:
every dimension below is read from the catalogue table through params.json,
none is designed here.

The 124T driven sprocket is the CENTRE MEMBER, clamped between two friction
facings on the limiter's bushing, which is how the limiter lets the sprocket
slip on the shaft above the 28.2 N.m setting. sprockets.py bores that sprocket
to the 74 mm centre member bore and thins it to the catalogue T.

Built along local z, the shaft axis, with z = 0 on the centre member's mid
plane and the hub running toward +z, which machine_assembly.py turns toward the
helical pinion. The internal split between flange, facings, pressure plate,
disc spring and adjusting nut is NOT resolved: two D discs either side of the
sprocket and a DH hub L long are the envelope the catalogue gives.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python torque_limiter.py
"""
from build123d import Solid, Unit, export_step

from _spec import EXPORTS, banner, spec, spec_block

banner("torque_limiter")
TL = spec_block("countershaft.torque_limiter")
D, DH, L = TL["D_mm"], TL["DH_mm"], TL["L_mm"]
T_MEMBER, T_FACING = TL["T_mm"], TL["t_mm"]
BUSHING_OD = TL["centre_member_bore_mm"]
BORE = spec("countershaft.diameter_mm")
FLANGE = 6.0    # FREE: plate thickness each side, not tabulated

lo, hi = TL["bore_range_mm"]
if not lo <= BORE <= hi:
    raise ValueError(f"countershaft {BORE} mm is outside the TL500-1L bore range {lo} to {hi} mm")
if not TL["slip_torque_range_Nm"][0] <= TL["setting_Nm"] <= TL["slip_torque_range_Nm"][1]:
    raise ValueError("the 28.2 N.m setting is outside the TL500-1L slip torque range")

half = T_MEMBER / 2
side = T_FACING + FLANGE
z_back = -(half + side)


def cyl(r: float, z0: float, z1: float) -> Solid:
    return Solid.make_cylinder(r, z1 - z0).translate((0, 0, z0))


body = cyl(D / 2, z_back, -half).fuse(
    cyl(D / 2, half, half + side),
    cyl(BUSHING_OD / 2, -half, half),
    cyl(DH / 2, z_back, z_back + L)).clean()
part = body.cut(cyl(BORE / 2, z_back - 1, z_back + L + 1))

out = EXPORTS / "torque_limiter.step"
export_step(part, str(out), unit=Unit.MM)
bb = part.bounding_box()
print(f"  Tsubaki TL500-1L envelope, setting {TL['setting_Nm']} N.m in {TL['slip_torque_range_Nm']} N.m")
print(f"  D {D}, DH {DH}, L {L}, centre member bore {BUSHING_OD}, shaft bore {BORE:.0f} mm")
print(f"  z from {bb.min.Z:.1f} to {bb.max.Z:.1f}, centre member mid plane at z = 0")
print(f"  mass {part.volume * 7.85e-6:.2f} kg as solid steel against the catalogue {TL['mass_kg']} kg")
print(f"  -> {out}")
