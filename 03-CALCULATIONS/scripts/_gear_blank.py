"""Gear blank mass in closed form. Owned by the CALCULATION side.

A shaft calculation needs a gear's MASS as a load, and it needs it before any
geometry exists. This module computes it from `params.json` `gear_blank`,
which is the same rule `05-CAD/scripts/_gears.py` builds the real gear to, so
the two agree by construction rather than by a fudge factor.

The dependency runs in the direction the rule book requires: the calculation owns
the rule and the CAD imports it, not the other way round.

WHY IT EXISTS. `auger_shaft.py` first estimated the 528 mm wheel as a solid
disc multiplied by a stated-but-GUESSED 0.55 web factor. Cutting the gear on
2026-09-10 falsified the guess in both directions at once: a solid cut gear is
127.6 kg, a properly webbed one is 63.0 kg, and 70.9 kg was neither. The guess
is replaced by the construction rule it was standing in for.

Khurmi Art. 28.20, design of the gear blank, plus common workshop practice for
the web and hub proportions. Every coefficient is in `params.json` with its
own source line.
"""
import json
import math
import pathlib

_P = json.loads(
    (pathlib.Path(__file__).resolve().parents[2] / "02-SPEC" / "params.json")
    .read_text())


def _g(key):
    return _P["gear_blank"][key]["value"]


def is_webbed(module, teeth, bore):
    """A gear is webbed only when there is radius enough to put a web in."""
    r_root = module * teeth / 2.0 - 1.25 * module
    rim_id = r_root - _g("rim_below_root_x_module") * module
    return (rim_id - _g("hub_of_bore") * bore / 2.0) >= _g("web_min_span_mm")


def blank_volume(module, teeth, face_width, bore):
    """Rim, web and hub. Teeth excluded; add them with tooth_volume()."""
    r_root = module * teeth / 2.0 - 1.25 * module
    if not (bore > 0 and is_webbed(module, teeth, bore)):
        return math.pi * (r_root ** 2 - (bore / 2) ** 2) * face_width
    rim_id = r_root - _g("rim_below_root_x_module") * module
    hub_r = _g("hub_of_bore") * bore / 2.0
    web_t = _g("web_of_face") * face_width
    return (math.pi * (r_root ** 2 - rim_id ** 2) * face_width
            + math.pi * (hub_r ** 2 - (bore / 2) ** 2) * face_width
            + math.pi * (rim_id ** 2 - hub_r ** 2) * web_t)


def tooth_volume(module, teeth, face_width):
    """The teeth themselves, as a fraction of the root-to-addendum annulus.

    The fraction is MEASURED off the cut geometry, not assumed: 0.517 on the
    88-tooth wheel and 0.509 on the 54-tooth gear, published as 0.51.
    """
    r_root = module * teeth / 2.0 - 1.25 * module
    r_add = module * teeth / 2.0 + module
    return (math.pi * (r_add ** 2 - r_root ** 2) * face_width
            * _g("teeth_fill_factor"))


def gear_mass_kg(module, teeth, face_width, bore, rho=7.85e-6):
    return (blank_volume(module, teeth, face_width, bore)
            + tooth_volume(module, teeth, face_width)) * rho
