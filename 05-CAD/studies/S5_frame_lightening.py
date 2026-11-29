"""S5: how much of the frame's 1,203 kg the stiffness rule actually needs.

The frame is stiffness-governed (S4: worst member 21 MPa, 12x under yield; first mode 1.31x the
1x running line against the 1.3x guard band). S5 re-runs S4 UNCHANGED (same loads, same masses,
same supports, same solver) on copies of frame_members.json in which whole member families take
a lighter or heavier square hollow section, and reports frame mass, first mode and worst stress
for each. Geometry and topology are not touched, so every clearance check of the CAD stands.

S4's own outputs are not overwritten: its source is executed in memory with the member data
swapped, its figure save and summary write disabled, and its results captured here.

Run:  cd 05-CAD/studies && ../../.venv/bin/python S5_frame_lightening.py
Writes: ../exports/studies/S5_frame_lightening.json
"""
import contextlib
import copy
import io
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
sys.path.insert(0, str(HERE))
from _spec import EXPORTS  # noqa: E402

RHO = 7.85e-6  # kg/mm^3, steel
S4_SRC = (HERE / "S4_frame.py").read_text()
BASE = json.loads((EXPORTS / "frame_members.json").read_text())

# Candidate sections are standard square hollow sections (outer x wall, mm).
CASES = {
    "baseline (as built)": {},
    "super braces 50x4": {"super_brace": (50, 4)},
    "super braces 50x4, stringers 60x4": {"super_brace": (50, 4), "super_stringer": (60, 4)},
    "super braces 50x4, stringers and columns 60x4": {
        "super_brace": (50, 4), "super_stringer": (60, 4), "super_column": (60, 4)},
    "super braces 40x3, stringers and columns 60x4": {
        "super_brace": (40, 3), "super_stringer": (60, 4), "super_column": (60, 4)},
    "super braces 75x4 (thinner wall)": {"super_brace": (75, 4)},
    "super braces 60x5": {"super_brace": (60, 5)},
    "stringers 75x4, columns 75x4": {"super_stringer": (75, 4), "super_column": (75, 4)},
    "all 75x5 members 75x4": {t: (75, 4) for t in ("super_brace", "super_stringer", "super_column",
                                                     "super_leg", "super_arm", "main", "motor_mount",
                                                     "bearing_leg", "bearing_rail")},
    "as above, hopper brackets all 75x5": {
        "super_brace": (40, 3), "super_stringer": (60, 4), "super_column": (60, 4),
        "hopper_bracket": (75, 5)},
}


def shs_area(outer, wall):
    inner = outer - 2 * wall
    return outer ** 2 - inner ** 2


def frame_mass(members):
    return sum(shs_area(m["outer_mm"], m["wall_mm"]) * math.dist(m["p0"], m["p1"]) * RHO
               for m in members)


def run_s4(data):
    src = S4_SRC.replace('data = json.loads((EXPORTS / "frame_members.json").read_text())',
                         "data = __S5_DATA__")
    src = src.replace("_fig.savefig(", "(lambda *a, **k: None)(")
    src = src.replace("save_summary(STEM,", "__S5_CAPTURE__(")
    captured = {}
    ns = {"__name__": "__s5__", "__file__": str(HERE / "S4_frame.py"),
          "__S5_DATA__": data, "__S5_CAPTURE__": lambda **kw: captured.update(kw)}
    assert "__S5_DATA__" in src and "__S5_CAPTURE__" in src, "S4 source changed; update S5"
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            exec(compile(src, "S4_frame.py", "exec"), ns)
        except SystemExit:  # S4 exits with its PASS/FAIL code; the verdict is recomputed here
            pass
    if not captured:
        raise RuntimeError("S4 ended before its summary; check the case by hand")
    return captured


results = []
for name, override in CASES.items():
    data = copy.deepcopy(BASE)
    for m in data["members"]:
        if m["tag"] in override:
            m["outer_mm"], m["wall_mm"] = override[m["tag"]]
    try:
        out = run_s4(data)
    except RuntimeError as err:  # e.g. a smaller outer size breaks S4's face-to-face weld detection
        print(f"  {name:<48s} NOT SOLVED: {str(err)[:70]}")
        results.append({"case": name, "override": {k: list(v) for k, v in override.items()},
                        "error": str(err)})
        continue
    row = {"case": name, "override": {k: list(v) for k, v in override.items()},
           "frame_kg": frame_mass(data["members"]), "mode1_Hz": float(out["mode1_Hz"]),
           "ratio_1x": float(out["ratio_1x"]), "worst_MPa": float(out["worst_MPa"])}
    row["pass"] = row["ratio_1x"] >= 1.3
    results.append(row)
    print(f"  {name:<48s} {row['frame_kg']:7.1f} kg  mode1 {row['mode1_Hz']:6.2f} Hz "
          f"{row['ratio_1x']:.2f}x  worst {row['worst_MPa']:5.1f} MPa  {'PASS' if row['pass'] else 'FAIL'}")

out = EXPORTS.parent / "studies" / "S5_frame_lightening.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"rule": "first mode >= 1.3 x the 1x running line", "cases": results},
                          indent=1))
print(f"-> {out}")
