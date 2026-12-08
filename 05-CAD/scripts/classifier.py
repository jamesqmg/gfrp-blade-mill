"""Zigzag air classifier and its dust collector.  Generated from params.json.

REPLACES THE 763 mm ELUTRIATOR, 2026-12-08 (DECISIONS 2026-12-02, K2 and K3). The
fibre bundles are the heavy product and fall out of the bottom into a bin; resin
powder and loose filaments are lifted out of the top to a cyclone and a bag filter,
and the fan draws the cleaned air.

SPEC KEYS (classifier.zigzag, classifier.air_flow_m3_s, classifier.duct_bore_mm):
channel width and depth, stage count, stage height and angle, the feed stage. The
cyclone body is the Stairmand high-efficiency diameter for the air flow at an
18 m/s inlet, and the bag filter carries 2.5 m2 of cloth at 1.2 m/min, both as
containment.py S3 computes them; they are recomputed here the same way.

FREE CONCEPT GEOMETRY, not spec keys: wall thickness, the stand, the product bin,
the outlet stubs, the cyclone's proportions (Stairmand: body 1.5 D, cone 2.5 D,
outlet 0.5 D) and the filter housing. The collector is SPECIFIED, not designed
(containment.py S3), so it is an envelope.

Built in its final orientation: zigzag in the XZ plane, feed inlet facing -X.
Writes classifier.step, dust_collector.step and classifier_ports.json (duct
connection points in each part's own coordinates) for machine_assembly.py.

Run:  cd 05-CAD/scripts && ../../.venv/bin/python classifier.py
"""
import json
import math

from build123d import (Box, BuildLine, BuildPart, BuildSketch, Location, Plane, Polyline,
                       Solid, Unit, export_step, extrude, make_face)

from _spec import EXPORTS, banner, spec

banner("classifier")

B = spec("classifier.zigzag.channel_width_mm")          # in the zigzag plane (X)
D = spec("classifier.zigzag.channel_depth_mm")          # across it (Y)
N = int(spec("classifier.zigzag.n_stages"))
H_STAGE = spec("classifier.zigzag.stage_height_mm")
ANGLE = spec("classifier.zigzag.stage_angle_deg")       # between consecutive legs
FEED_STAGE = spec("classifier.zigzag.feed_stage_from_bottom")
Q = spec("classifier.air_flow_m3_s")
DUCT_R = spec("classifier.duct_bore_mm") / 2
assert abs(N * H_STAGE - spec("classifier.zigzag.channel_height_mm")) < 1e-6

# FREE CONCEPT VALUES
WALL = 3.0
STAND = 450.0            # floor to the channel's lower end: room for the product bin
END = 60.0               # straight run at each end of the channel
STUB = 120.0             # duct stubs
LEG = 40.0

TILT = (180.0 - ANGLE) / 2          # each leg's lean from vertical, 30 deg at 120 deg
DX = H_STAGE * math.tan(math.radians(TILT))

# centreline in (x, z): a straight end, N legs leaning alternately, a straight end
CL = [(0.0, STAND - END), (0.0, STAND)]
for i in range(N):
    CL.append((DX if i % 2 == 0 else 0.0, STAND + (i + 1) * H_STAGE))
CL.append((CL[-1][0], CL[-1][1] + END))


def offset(points, w):
    """Mitred offset of a polyline in (x, z) by w to its left."""
    out = []
    for k, p in enumerate(points):
        normals = []
        for a, b in ((points[k - 1], p) if k else (p, points[1]),
                     (p, points[k + 1]) if k < len(points) - 1 else (points[k - 1], p)):
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            normals.append((-dz / L, dx / L))
        mx, mz = normals[0][0] + normals[1][0], normals[0][1] + normals[1][1]
        m = math.hypot(mx, mz)
        mx, mz = mx / m, mz / m
        s = w / (mx * normals[1][0] + mz * normals[1][1])
        out.append((p[0] + mx * s, p[1] + mz * s))
    return out


def channel_solid(half_width, depth, stretch):
    pts = [list(p) for p in CL]
    pts[0][1] -= stretch
    pts[-1][1] += stretch
    left, right = offset(pts, half_width), offset(pts, -half_width)
    outline = left + right[::-1]
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            with BuildLine():
                Polyline(*outline, close=True)
            make_face()
        extrude(amount=depth / 2, both=True)
    return bp.part


def cyl(r, length, origin, direction):
    return Solid.make_cylinder(r, length, Plane(origin=origin, z_dir=direction))


def box(x0, x1, y0, y1, z0, z1):
    return Box(x1 - x0, y1 - y0, z1 - z0).moved(
        Location(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))


# ── the zigzag channel, hollow, open at both ends ─────────────────────────────
outer = channel_solid(B / 2 + WALL, D + 2 * WALL, 0.0)
inner = channel_solid(B / 2, D, 1.0)

# feed inlet: a duct stub entering the -X wall at the feed stage
z_feed = STAND + FEED_STAGE * H_STAGE
k = int(FEED_STAGE)
(xa, za), (xb, zb) = CL[k + 1], CL[k + 2]
x_feed = xa + (xb - xa) * (z_feed - za) / (zb - za)
x_wall = x_feed - B / 2 / math.cos(math.radians(TILT))
x_port = x_wall - STUB
feed_o = cyl(DUCT_R + 2, STUB + B / 2, (x_port, 0, z_feed), (1, 0, 0))
feed_i = cyl(DUCT_R, STUB + B, (x_port - 1, 0, z_feed), (1, 0, 0))

# air outlet: a cap and a vertical duct stub at the top
x_top, z_top = CL[-1]
cap = box(x_top - B / 2 - WALL, x_top + B / 2 + WALL, -D / 2 - WALL, D / 2 + WALL, z_top, z_top + WALL)
top_o = cyl(DUCT_R + 2, STUB, (x_top, 0, z_top), (0, 0, 1))
top_i = cyl(DUCT_R, STUB + 2 * WALL, (x_top, 0, z_top - WALL), (0, 0, 1))

# stand: four legs and two collars that grip the channel; the bin under the outlet
xs = (min(p[0] for p in CL) - B / 2 - 60, max(p[0] for p in CL) + B / 2 + 60)
ys = (-D / 2 - 60, D / 2 + 60)
z_collars = (STAND + 0.5 * H_STAGE, STAND + 4.5 * H_STAGE)
stand = [box(x - LEG / 2, x + LEG / 2, y - LEG / 2, y + LEG / 2, 0, z_collars[1] + 10)
         for x in xs for y in ys]
for zc in z_collars:
    stand.append(box(xs[0] - LEG / 2, xs[1] + LEG / 2, ys[0] - LEG / 2, ys[1] + LEG / 2, zc, zc + 10))
BIN = (B + 260, D + 160, STAND - END - 60)
bin_o = box(-BIN[0] / 2, BIN[0] / 2, -BIN[1] / 2, BIN[1] / 2, 0, BIN[2])
bin_i = box(-BIN[0] / 2 + WALL, BIN[0] / 2 - WALL, -BIN[1] / 2 + WALL, BIN[1] / 2 - WALL, WALL, BIN[2] + 1)

body = outer.fuse(feed_o, cap, top_o, *stand).cut(inner, feed_i, top_i)
part = body.fuse(bin_o.cut(bin_i)).clean()

# ── the dust collector: cyclone and bag filter, an envelope ───────────────────
V_IN, AFC = 18.0, 1.2                        # as containment.py S3
D_CYC = math.sqrt(Q / V_IN / 0.1) * 1000     # mm, Stairmand inlet 0.5 D x 0.2 D
A_CLOTH = Q * 60 / AFC                       # m2
Z_CONE = 450.0                               # dust drum under the cone
z_body = Z_CONE + 2.5 * D_CYC
z_cyc_top = z_body + 1.5 * D_CYC
z_in = z_cyc_top - 0.25 * D_CYC
FW = 700.0
fx0 = D_CYC / 2 + 200
f_z0, f_z1 = 900.0, 900.0 + 1300.0
z_link = f_z1 + 150                          # the cleaned air rises and enters the filter top
y_in = D_CYC / 2 - DUCT_R - 2


def collector_body(g):
    """Sheet-metal envelope grown by g: g = WALL gives the outside, g = 0 the gas space."""
    r_v = D_CYC / 4 + g
    pieces = [
        Solid.make_cone(D_CYC / 8 + g, D_CYC / 2 + g, 2.5 * D_CYC, Plane(origin=(0, 0, Z_CONE))),
        cyl(D_CYC / 2 + g, 1.5 * D_CYC + (0 if g else -WALL), (0, 0, z_body), (0, 0, 1)),
        cyl(D_CYC / 3 + g, Z_CONE - 150 + 1, (0, 0, 150 + (WALL - g)), (0, 0, 1)),        # dust drum
        cyl(DUCT_R + 2 * g / WALL, STUB + D_CYC / 2, (-D_CYC / 2 - STUB - (0 if g else 1), y_in, z_in),
            (1, 0, 0)),
        cyl(r_v, z_link - z_cyc_top + D_CYC / 4, (0, 0, z_cyc_top - (0 if g else WALL)), (0, 0, 1)),
        cyl(r_v, fx0 + FW / 2, (0, 0, z_link), (1, 0, 0)),
        cyl(r_v, z_link - f_z1 + D_CYC / 4, (fx0 + FW / 2, 0, f_z1 - (0 if g else WALL)), (0, 0, 1)),
        box(fx0 - g + WALL, fx0 + FW + g - WALL, -FW / 2 - g + WALL, FW / 2 + g - WALL,
            f_z0 - g + WALL, f_z1 + g - WALL),
        Solid.make_cone(80 + g, FW * 0.62 + g, f_z0 - 450 + WALL, Plane(origin=(fx0 + FW / 2, 0, 450))),
        cyl(DUCT_R + 2 * g / WALL, STUB + WALL, (fx0 + FW / 2, -FW / 2 - STUB - (0 if g else 1), f_z1 - 200),
            (0, 1, 0)),
    ]
    return pieces[0].fuse(*pieces[1:])


legs = [box(x - LEG / 2, x + LEG / 2, y - LEG / 2, y + LEG / 2, 0, f_z0)
        for x in (fx0 + 20, fx0 + FW - 20) for y in (-FW / 2 + 20, FW / 2 - 20)]
legs.append(box(-D_CYC / 2, D_CYC / 2, -D_CYC / 2, D_CYC / 2, 0, 150))   # drum base
collector = collector_body(WALL).fuse(*legs).cut(collector_body(0.0)).clean()

out = EXPORTS / "classifier.step"
export_step(part, str(out), unit=Unit.MM)
export_step(collector, str(EXPORTS / "dust_collector.step"), unit=Unit.MM)
ports = {"classifier": {"feed_inlet": [x_port, 0.0, z_feed], "air_outlet": [x_top, 0.0, z_top + STUB]},
         "dust_collector": {"inlet": [-D_CYC / 2 - STUB, y_in, z_in],
                            "clean_outlet": [fx0 + FW / 2, -FW / 2 - STUB, f_z1 - 200]}}
(EXPORTS / "classifier_ports.json").write_text(json.dumps(ports, indent=1))

bb, cb = part.bounding_box(), collector.bounding_box()
print(f"  zigzag: {N} stages of {H_STAGE:.0f} mm at {ANGLE:.0f} deg, channel {B:.0f} x {D:.0f} mm, "
      f"legs lean {TILT:.0f} deg ({DX:.1f} mm each way)")
print(f"  feed inlet at stage {FEED_STAGE} from the bottom, z = {z_feed:.0f} mm; air out at z = {z_top + STUB:.0f}")
print(f"  classifier bbox {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm, "
      f"mass {part.volume * 7.85e-6:,.1f} kg at steel")
print(f"  cyclone body {D_CYC:.0f} mm (Stairmand, {V_IN:.0f} m/s inlet); filter cloth {A_CLOTH:.1f} m2 "
      f"in a {FW:.0f} mm housing; collector bbox {cb.size.X:.0f} x {cb.size.Y:.0f} x {cb.size.Z:.0f} mm")
print(f"  -> {out}, dust_collector.step, classifier_ports.json")
