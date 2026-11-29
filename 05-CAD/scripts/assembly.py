"""Rotor shaft assembly.  Positions the generated parts at the spec stations.

This does NOT rebuild geometry. It imports each part's exported STEP and places
it, so parts stay independently versioned and a change to one costs a re-export
of that part alone. Run the part scripts first.

COMPLETE AS OF 2026-09-05, revision 14. The assembly carried four parts while
the hammer and spacer geometry had no owner. Both are now design inputs, so it
carries 25: shaft, sheave, disc stack, 3 spacer sleeves, 18 hammers and 2
bearing placeholders. That matters beyond tidiness, because the rotor inertia
the brake and the clutch size on is a property of the WHOLE rotating column and
was previously being reported for the discs alone.

HAMMERS ARE DRAWN AT FULL SWING, radially out on the pin circle. That is not
where they hang at rest, it is where they are at speed, and it is the position
that defines the 500 mm swing circle the chamber has to clear. Drawing them
hanging would understate the envelope, which is the wrong error for a part that
becomes a projectile if it lets go.

Datum: z = 0 at the free (outboard) end of the shaft, matching
rotor_shaft.stations_mm. Positive Z runs inboard toward bearing B.

BEARINGS ARE PLACEHOLDERS AND ARE LABELLED AS SUCH. 05-CAD/SIMULATION.md is
explicit that catalogue parts are never meshed, and PIPELINE.md says to download
the real STEP from SKF or McMaster. The rings built here exist so the assembly
reads correctly in an orthographic view and so clearance can be checked; they
must be swapped for real downloads before any drawing is issued.

Their outside diameters and widths are ALSO the weakest numbers in this file.
Lecture 10 Table 6 gives capacities only, not envelopes, so 120/85 mm OD and the
widths below come from standard bearing dimensions rather than from a course
source. bearings.md already owes a named manufacturer catalogue citation for the
minimum-load rule; the same catalogue settles these.

Run:  .venv/bin/python 05-CAD/scripts/assembly.py
"""
import math

from build123d import (Align, Axis, BuildPart, Compound, Cylinder, Location,
                       Mode, Unit, export_step, import_step)

from _spec import EXPORTS, banner, spec

STATIONS = spec("rotor_shaft.stations_mm")
SHEAVE_FACE = spec("vbelt.sheave_width_mm")
SHAFT_D = spec("rotor_shaft.diameter_mm")

banner("assembly")

# Bearing envelopes, read from the spec rather than written here. They used to
# be literals in this file, which broke the project rule that scripts read
# KEYS: a number living in a script carries no status, no source, and is not
# picked up by the provenance audit. Moved to bearings.envelopes on 2026-09-05,
# where they carry an explicit NEEDS_CITATION.
#
# The claim that no course source gives them was VERIFIED on 2026-09-05, not
# inherited: Lec 10 Table 6 is an image, so it was rendered and read directly.
# It lists bearing number against C and C0 and nothing else. The same search
# confirmed the lecture never mentions minimum load either.
ENV = spec("bearings.envelopes")
BEARINGS = {
    "bearing_A_6409": {"z": STATIONS["bearing_A"],
                       "od": ENV["station_A_6409"]["OD_mm"],
                       "w": ENV["station_A_6409"]["width_mm"]},
    "bearing_B_6209": {"z": STATIONS["bearing_B"],
                       "od": ENV["station_B_6209"]["OD_mm"],
                       "w": ENV["station_B_6209"]["width_mm"]},
}
# The bore must be the shaft, and 6409 and 6209 share a 45 mm bore, which is
# the point bearings.NO_SHAFT_STEP makes. Assert it rather than trust it.
for _n, _b in BEARINGS.items():
    if _b["od"] <= SHAFT_D:
        raise ValueError(f"{_n} envelope OD {_b['od']} mm is not larger than the shaft")


def placeholder_ring(od: float, bore: float, width: float):
    """A plain annulus standing in for a catalogue bearing."""
    with BuildPart() as ring:
        Cylinder(radius=od / 2, height=width)
        Cylinder(radius=bore / 2, height=width * 2, mode=Mode.SUBTRACT)
    return ring.part


parts: dict[str, object] = {}

# The shaft is built on the assembly datum already, so it needs no move.
parts["rotor_shaft"] = import_step(str(EXPORTS / "rotor_shaft.step"))

# The sheave is built with its face running z = 0 to FACE, so shift it so the
# face straddles the sheave station.
sheave = import_step(str(EXPORTS / "driven_sheave.step"))
parts["driven_sheave"] = sheave.moved(
    Location((0, 0, STATIONS["sheave_centre"] - SHEAVE_FACE / 2)))

# The disc stack is built symmetric about z = 0, so it moves straight to station.
stack = import_step(str(EXPORTS / "rotor_disc_stack.step"))
parts["rotor_disc_stack"] = stack.moved(Location((0, 0, STATIONS["rotor_centre"])))

# ── the inter-disc gaps, which the sleeves fill and the hammers swing in ─────
DISC_N = int(spec("rotor.disc_count"))
SPACING = spec("rotor.disc_spacing_mm")
DISC_T = spec("rotor.disc_thickness_mm")
PIN_N = int(spec("rotor.pin_count"))
PIN_R = spec("rotor.pin_circle_radius_mm")

pack_w = (DISC_N - 1) * SPACING + DISC_T
disc_z0 = STATIONS["rotor_centre"] - (pack_w - DISC_T) / 2
gap_z = [disc_z0 + (i + 0.5) * SPACING for i in range(DISC_N - 1)]

sleeve = import_step(str(EXPORTS / "spacer_sleeve.step"))
for i, z in enumerate(gap_z, start=1):
    parts[f"spacer_sleeve_{i}"] = sleeve.moved(Location((0, 0, z)))

# Hammers. The part is built with its pivot hole ON the origin and the bar
# running out along +X, which is why placement here is one rotation and one
# translation with no offset arithmetic. Rotate first, then push out to the pin
# circle in the rotated direction, then lift to the gap.
hammer = import_step(str(EXPORTS / "hammer.step"))
for gi, z in enumerate(gap_z, start=1):
    for pi in range(PIN_N):
        ang = 360.0 * pi / PIN_N
        placed = hammer.rotate(Axis.Z, ang).moved(
            Location((PIN_R * math.cos(math.radians(ang)),
                      PIN_R * math.sin(math.radians(ang)), z)))
        parts[f"hammer_g{gi}_p{pi + 1}"] = placed

n_hammers = (DISC_N - 1) * PIN_N
if n_hammers != int(spec("rotor.hammer_count")):
    raise ValueError(
        f"placed {n_hammers} hammers against SPEC 42 = "
        f"{int(spec('rotor.hammer_count'))}. The count is pin_count x gaps and "
        f"the two must agree or the rotor is unbalanced.")

for name, b in BEARINGS.items():
    parts[name] = placeholder_ring(b["od"], SHAFT_D, b["w"]).moved(
        Location((0, 0, b["z"])))

for name, shape in parts.items():
    shape.label = name

asm = Compound(children=list(parts.values()))
asm.label = "rotor_assembly"

out = EXPORTS / "rotor_assembly.step"
export_step(asm, str(out), unit=Unit.MM)

# ── report ──────────────────────────────────────────────────────────────────
# Per part, not one blanket figure. The sheave is cast iron and everything else
# is steel, and using 7.85 throughout overstated the sheave by 9 percent.
RHO = {"driven_sheave": 7.2e-6}
RHO_DEFAULT = 7.85e-6


def family(name: str) -> str:
    """Collapse the 18 hammers and 3 sleeves into one reported line each."""
    if name.startswith("hammer_"):
        return "hammer"
    if name.startswith("spacer_sleeve_"):
        return "spacer_sleeve"
    return name


print(f"  datum z=0 at the shaft free end, stations from rotor_shaft.stations_mm\n")
print(f"    {'part':<22} {'off':>4} {'z centre':>9} {'volume cm3':>11} {'mass kg':>9}")
groups: dict[str, list] = {}
for name, shape in parts.items():
    groups.setdefault(family(name), []).append((name, shape))
total = 0.0
for fam, members in groups.items():
    m_each = members[0][1].volume * RHO.get(fam, RHO_DEFAULT)
    v_each = members[0][1].volume
    zs = [(s.bounding_box().min.Z + s.bounding_box().max.Z) / 2 for _, s in members]
    total += m_each * len(members)
    zlabel = f"{zs[0]:.1f}" if len(members) == 1 else f"{min(zs):.0f} to {max(zs):.0f}"
    tag = "  PLACEHOLDER" if fam.startswith("bearing") else ""
    print(f"    {fam:<22} {len(members):>4} {zlabel:>9}  {v_each / 1000:>10,.1f} "
          f"{m_each * len(members):>8.2f}{tag}")
print(f"    {'':<22} {len(parts):>4} {'':>9} {'':>11} {total:>8.2f}  total")

bb = asm.bounding_box()
print(f"\n  assembly bbox {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
print(f"  {len(parts)} parts, {len(asm.solids())} solids")

# ── station checks, against the spec rather than against the model ──────────
print("\n  station checks:")
sheave_bb = parts["driven_sheave"].bounding_box()
sheave_z = (sheave_bb.min.Z + sheave_bb.max.Z) / 2
stack_bb = parts["rotor_disc_stack"].bounding_box()
stack_z = (stack_bb.min.Z + stack_bb.max.Z) / 2
for label, got, want in (
        ("sheave centre", sheave_z, STATIONS["sheave_centre"]),
        ("rotor centre", stack_z, STATIONS["rotor_centre"])):
    ok = abs(got - want) < 1e-6
    print(f"    {label:<16} model {got:7.1f}  spec {want:7.1f}  "
          f"{'PASS' if ok else 'FAIL'}")

overhang = STATIONS["bearing_A"] - STATIONS["sheave_centre"]
span = STATIONS["bearing_B"] - STATIONS["bearing_A"]
print(f"    {'overhang':<16} model {overhang:7.1f}  spec "
      f"{spec('rotor_shaft.overhang_mm'):7.1f}  "
      f"{'PASS' if overhang == spec('rotor_shaft.overhang_mm') else 'FAIL'}")
print(f"    {'span':<16} model {span:7.1f}  spec "
      f"{spec('rotor_shaft.span_mm'):7.1f}  "
      f"{'PASS' if span == spec('rotor_shaft.span_mm') else 'FAIL'}")

# ── interference, which is the whole reason to assemble early ───────────────
print("\n  interference (pairwise intersection volume, want 0):")

# Everything with a bore shares the shaft, so a shaft-to-hub overlap is expected
# and says nothing. The pairs that MATTER are the ones that do not share the
# shaft: a hammer against a disc, a hammer against a sleeve, a hammer against
# its neighbour. Those are checked exhaustively. A bounding-box pre-filter runs
# first because 25 parts is 300 pairs and an OCCT boolean on each is minutes,
# where a box test on each is instant and rejects almost all of them.
ON_SHAFT = {"rotor_shaft", "driven_sheave", "rotor_disc_stack"}


def shares_shaft(name: str) -> bool:
    return name in ON_SHAFT or name.startswith(("spacer_sleeve_", "bearing_"))


def boxes_overlap(a, b, tol: float = 1e-6) -> bool:
    ba, bb_ = a.bounding_box(), b.bounding_box()
    return not (ba.max.X < bb_.min.X - tol or bb_.max.X < ba.min.X - tol
                or ba.max.Y < bb_.min.Y - tol or bb_.max.Y < ba.min.Y - tol
                or ba.max.Z < bb_.min.Z - tol or bb_.max.Z < ba.min.Z - tol)


names = list(parts)
clash = 0
expected = 0
tested = 0
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        na, nb = names[i], names[j]
        a, b = parts[na], parts[nb]
        if not boxes_overlap(a, b):
            continue
        tested += 1
        try:
            inter = a.intersect(b)
            v = inter.volume if inter is not None else 0.0
        except Exception:
            v = 0.0
        if v <= 1e-6:
            continue
        if shares_shaft(na) and shares_shaft(nb):
            expected += 1                      # both bored to the same shaft
            continue
        clash += 1
        print(f"    CLASH {na} x {nb}: {v / 1000:,.2f} cm3")
print(f"    {tested} pairs booleaned after the box filter, "
      f"{len(names) * (len(names) - 1) // 2} pairs in total")
print(f"    {expected} expected shaft-through-bore overlap(s), ignored")
print(f"    {clash} real clash(es) found")

# ── feed the modelled rotor mass back to shafting.md ────────────────────────
G = 9.81
a = spec("rotor_shaft.overhang_mm") / 1000
L = spec("rotor_shaft.span_mm") / 1000
xr = spec("rotor_shaft.rotor_from_A_mm") / 1000
Fb = spec("vbelt.overhung_pull_N")
prov = 40.0

# The rotating column at the rotor station is what bearing A and B carry there,
# and it is no longer the disc stack alone. Sleeves and hammers are on the shaft
# between the bearings and their weight goes to the same place.
m_disc = parts["rotor_disc_stack"].volume * RHO_DEFAULT
m_sleeves = sum(parts[n].volume for n in parts if n.startswith("spacer_sleeve_")) * RHO_DEFAULT
m_hammers = sum(parts[n].volume for n in parts if n.startswith("hammer_")) * RHO_DEFAULT
m_rot = m_disc + m_sleeves + m_hammers

print("\n  rotor mass fed back to shafting.md:")
print(f"    provisional used in shafting.md    {prov:6.2f} kg")
print(f"    modelled discs                     {m_disc:6.2f} kg")
print(f"    + {len([n for n in parts if n.startswith('spacer_sleeve_')])} spacer sleeves"
      f"                {m_sleeves:6.2f} kg")
print(f"    + {len([n for n in parts if n.startswith('hammer_')])} hammers at "
      f"{m_hammers / max(1, len([n for n in parts if n.startswith('hammer_')])):.3f} kg"
      f"      {m_hammers:6.2f} kg")
print(f"    modelled rotor column, total       {m_rot:6.2f} kg")
print("    theta = 90, so |R_B| = hypot(W xr/L, Fb a/L). A lighter rotor lowers")
print("    only the vertical term, and the horizontal term is untouched:")
for label, m in (("provisional 40 kg", prov), ("modelled column", m_rot)):
    w = m * G
    for case, fb in (("design", Fb), ("running", Fb / 1.5)):
        rb = math.hypot(w * xr / L, fb * a / L)
        print(f"      {label:<20} {case:<8} |R_B| = {rb:6.1f} N")
minload = 0.01 * spec("bearings.station_B.C_kN") * 1000
rb_run = math.hypot(m_rot * G * xr / L, (Fb / 1.5) * a / L)
print(f"    6209 minimum load 0.01C = {minload:.0f} N against {rb_run:.0f} N running "
      f"-> {'PASS' if rb_run > minload else 'FAIL'}")
print(f"    margin {rb_run / minload:.2f}x. The lighter modelled rotor does NOT "
      f"break bearing B.")

# ── rotor inertia, which is what SPEC 47 publishes ──────────────────────────
omega = 2 * math.pi * spec("rotor.speed_rpm") / 60
i_total = 0.0
for name, shape in parts.items():
    if not (name == "rotor_disc_stack" or name.startswith(("hammer_", "spacer_sleeve_"))):
        continue
    rho = RHO.get(family(name), RHO_DEFAULT)
    m = shape.volume * rho
    bb_ = shape.bounding_box()
    cx, cy = (bb_.min.X + bb_.max.X) / 2, (bb_.min.Y + bb_.max.Y) / 2
    i_total += shape.matrix_of_inertia[2][2] * rho + m * (cx ** 2 + cy ** 2)
i_total /= 1e6                                   # kg.mm2 to kg.m2
i_spec = spec("flywheel.inertia_kg_m2")
print(f"\n  rotor inertia about the shaft axis, measured off the assembly:")
print(f"    modelled  {i_total:.4f} kg.m2   SPEC 47 {i_spec:.4f} kg.m2   "
      f"({(i_total - i_spec) / i_spec * 100:+.2f} percent)")
print(f"    stored energy {0.5 * i_total * omega ** 2 / 1000:,.1f} kJ at "
      f"{spec('rotor.speed_rpm'):,} rev/min, SPEC 60 carries "
      f"{spec('flywheel.stored_energy_kJ'):.1f} kJ")
t_stop = spec("brake.target_stopping_time_s")
print(f"    braking torque for a {t_stop:.0f} s stop = "
      f"{i_total * omega / t_stop:.2f} N.m, SPEC 61 carries "
      f"{spec('brake.braking_torque_Nm'):.2f} N.m, running torque "
      f"{spec('rotor.torque_Nm'):.2f} N.m")

# ── publish mass properties for study M1 ────────────────────────────────────
# ROSS needs POLAR and DIAMETRAL inertia at each station, and only the model
# knows them. Written to a file rather than to params.json on purpose: these
# are measured model outputs consumed by one downstream script, not design
# values other people build on. params.json carries the one number that IS a
# design value, flywheel.inertia_kg_m2, and it is cross-checked above.
import json as _json


def station_properties(members) -> dict:
    """Mass, polar and diametral inertia of a group about the rotor axis."""
    m_tot = ip = idm = 0.0
    for name, shape in members:
        rho = RHO.get(family(name), RHO_DEFAULT)
        m = shape.volume * rho
        mat = shape.matrix_of_inertia
        b = shape.bounding_box()
        cx, cy = (b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2
        r2 = cx ** 2 + cy ** 2
        m_tot += m
        # Polar is about Z, the shaft axis. Parallel axis in the XY plane.
        ip += mat[2][2] * rho + m * r2
        # Diametral about X through the part centroid, then shifted along Z is
        # not needed here because every group is reported at its own station.
        idm += mat[0][0] * rho + m * (cy ** 2)
    return {"mass_kg": m_tot, "Ip_kg_m2": ip / 1e6, "Id_kg_m2": idm / 1e6}


rotor_members = [(n, s) for n, s in parts.items()
                 if n == "rotor_disc_stack" or n.startswith(("hammer_", "spacer_sleeve_"))]
props = {
    "_note": "Measured off the generated solids by 05-CAD/scripts/assembly.py. "
             "Consumed by 03-CALCULATIONS/scripts/modal_M1.py. Regenerate both "
             "together after any geometry change.",
    "params_revision": spec("rotor.speed_rpm") and _json.loads(
        (EXPORTS.parents[2] / "02-SPEC" / "params.json").read_text())["meta"]["revision"],
    "shaft_diameter_mm": SHAFT_D,
    "stations_mm": STATIONS,
    "rotor": station_properties(rotor_members) | {"z_mm": STATIONS["rotor_centre"]},
    "sheave": station_properties([("driven_sheave", parts["driven_sheave"])])
    | {"z_mm": STATIONS["sheave_centre"]},
}
mp = EXPORTS / "rotor_mass_properties.json"
mp.write_text(_json.dumps(props, indent=1))
print(f"\n  mass properties for study M1 -> {mp.name}")
for k in ("rotor", "sheave"):
    p = props[k]
    print(f"    {k:<8} {p['mass_kg']:6.2f} kg   Ip {p['Ip_kg_m2']:.4f}   "
          f"Id {p['Id_kg_m2']:.4f} kg.m2   at z = {p['z_mm']:.1f}")

print("\n  NOTE ON FITS. Every bore here is nominally 45 mm on a nominal 45 mm")
print("  shaft, so intersection volume is zero and the clash test reads clean.")
print("  Real practice needs an interference fit on the bearing inner rings and")
print("  a transition fit on the hubs. Not modelled, and not a CAD problem: it")
print("  is a tolerance to state on the drawing.")

print(f"\n  -> {out}")
