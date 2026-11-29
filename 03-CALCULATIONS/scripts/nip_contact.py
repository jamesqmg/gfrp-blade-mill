"""Feed roll nip: does the GFRP crush before the rolls grip it?  OPEN-QUESTIONS 38.

WRITTEN 2026-09-15 BECAUSE THIS CHECK HAD NO SCRIPT. It was done in session on
2026-09-11 and published straight into params.json feedstock as 71.25 N/mm2 and
a 1.45x margin. Re-derived here it gives 50.38 N/mm2 and 2.04x. The published
figure is reproduced EXACTLY by R = 50 mm, half the 100 mm roll RADIUS, so the
earlier working halved the radius. The error was conservative and the verdict
stands; the numbers are corrected.

Hertzian line contact, a cylinder on a flat (the piece face). Declared outside
the course material: no lecture or Khurmi article covers contact stress.
  1/E* = (1 - nu1^2)/E1 + (1 - nu2^2)/E2
  half-width  a  = sqrt(4 W' R / (pi E*))
  peak        p0 = 2 W' / (pi a) = sqrt(W' E* / (pi R))

Run:  .venv/bin/python 03-CALCULATIONS/scripts/nip_contact.py
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import fact, gate, margin as record_margin     # noqa: E402


def spec(dotted):
    node = P
    for part in dotted.split("."):
        node = node[part]
    return node["value"] if isinstance(node, dict) and "value" in node else node


F_N = spec("spur_gear.nip_normal_force_N")
R = spec("feed_rolls.roll_diameter_mm") / 2
FACE = spec("feed_rolls.roll_face_width_mm")
PIECE = spec("feed_rolls.max_feed_piece_mm")
S_CW = spec("feedstock.transverse_compressive_stress_MPa")
E_CW = spec("feedstock.transverse_compressive_modulus_MPa")
E_STEEL, NU = 200_000.0, 0.3          # declared, both materials at nu 0.3

e_star = 1 / ((1 - NU ** 2) / E_STEEL + (1 - NU ** 2) / E_CW)
print(f"  1/E* = (1 - {NU}^2)/{E_STEEL:.0f} + (1 - {NU}^2)/{E_CW:.0f}  ->  E* = {e_star:.0f} N/mm2")
fails = 0
for label, length in (("GOVERNING: one 28 mm piece takes the whole nip", PIECE),
                      ("spread over the full roll face", FACE)):
    w = F_N / length
    a = math.sqrt(4 * w * R / (math.pi * e_star))
    p0 = math.sqrt(w * e_star / (math.pi * R))
    margin = S_CW / p0
    ok = margin >= 1.0
    fails += not ok
    print(f"  {label}")
    print(f"    W' = {F_N:.0f} / {length:.0f} = {w:.2f} N/mm,  a = {a:.3f} mm,  "
          f"p0 = sqrt({w:.2f} x {e_star:.0f} / (pi x {R:.0f})) = {p0:.2f} N/mm2")
    print(f"    {'PASS' if ok else 'FAIL'}  {S_CW:.0f} / {p0:.2f} = {margin:.2f}x")
    # Only the governing piece is a margin; the full face is subsumed by it.
    if length == PIECE:
        record_margin(label, p0, S_CW, False, "N/mm2", "Hertz line contact")
    else:
        fact(label, ok)
p_wrong = math.sqrt((F_N / PIECE) * e_star / (math.pi * R / 2))
print(f"  the published 71.25 N/mm2 is reproduced by R = {R / 2:.0f} mm: {p_wrong:.2f}")
gate("nip_contact", section="F", title="Feed roll nip contact")
