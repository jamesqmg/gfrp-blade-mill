"""J1: sack hoist jib, mast and boom, bending and deflection against beam statics, 3D beam frame.

WHY. The floor-standing jib (hoist.py) is a concept part: a 150 x 6 SHS mast,
3.4 m tall, carrying a solid 100 mm square boom with the head sheave at its tip
and the drum and gearmotor behind the mast. Nothing had ever checked it. This
study is its first strength and stiffness check, by hand and by frame model.

WHY A BEAM FRAME AND NOT TETS. A 6 mm wall on a 3.4 m mast is the case
_frame_fea.py was written for (its docstring): tets fine enough for the wall run
to hundreds of thousands of elements on a structure beam theory captures.

THE LOADS, AND WHERE THEY ACT. The design rope load is wire_rope.py's governing
starting case, T = hoist.starting_impact_load_N. The rope runs down from the
head sheave to the hook and level along the top from the sheave to the drum, so
  - on the sheave pin: T toward the drum (+Y) and T down, through the pin;
  - on the drum: T toward the sheave (-Y) at the drum's TOP tangent, the drum
    torque being held by the gearmotor that sits on the boom.
The level run is internal to the jib, but it sits 280 mm above the boom's axis,
so it bends the boom between the sheave and the drum. The cheeks and pedestals
are stub members from the boom's axis to the pin and to the drum top. Weights:
member self weight, the sheave (5.07 kg) at the pin, the drum (36.5 kg) and the
gearmotor envelope as modelled (180 x 180 x 260 mm solid, 66.1 kg) at the drum.

HAND. Statics: the boom as a cantilever from the mast face, the mast as a column
fixed at its base under the resultant moment, stresses P/A + M/Z, and the vertical
deflection at the sheave pin as the boom's cantilever deflection plus the mast's
top rotation times the arm.

Run:  .venv/bin/python 05-CAD/studies/J1_hoist_jib.py
"""
import contextlib
import io
import math
import pathlib
import runpy
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

from _fea import save_summary  # noqa: E402
from _frame_fea import Frame, section_properties  # noqa: E402
from _spec import spec  # noqa: E402

E, RHO, G = 200_000.0, 7.85e-6, 9.81
SIGMA_Y = 250.0                         # structural mild steel, as the frame (S4)
T = spec("hoist.starting_impact_load_N")
# hoist.py is read for its layout only: its STEP exports are switched off so a
# study run does not rewrite the CAD parts (the first run of J1 did)
import build123d  # noqa: E402

_export = build123d.export_step
build123d.export_step = lambda *a, **k: None
try:
    with contextlib.redirect_stdout(io.StringIO()):
        H_ = runpy.run_path(str(HERE.parent / "scripts" / "hoist.py"))
finally:
    build123d.export_step = _export
MAST, WALL, BOOM = H_["MAST"], H_["MAST_WALL"], H_["BOOM"]
Y_M, Z_B, Z_BASE = H_["Y_MAST"], H_["Z_BOOM"], H_["BASE"][2]
Y_TIP, Y_PIN, Z_PIN = H_["y_boom0"], H_["Y_SHEAVE"], H_["Z_SHEAVE"]
Y_DR, Z_DR, R_DR = H_["Y_DRUM"], H_["Z_DRUM"], H_["DRUM_D"] / 2
Y_END = max(Y_M + MAST / 2, Y_DR + 150.0)
Y_ROOT = Y_M - MAST / 2                 # boom root at the mast face
M_SHEAVE, M_DRUM = 5.07, 36.5           # kg, measured off hoist_sheave.step, hoist_drum.step
GM = H_["GEARMOTOR"]
M_GM = GM[0] * GM[1] * GM[2] * RHO      # the gearmotor ENVELOPE as modelled, solid
SEC_M = section_properties(MAST, WALL)
SEC_B = section_properties(BOOM, BOOM / 2)          # solid square: inner size zero
W_BOOM = SEC_B["A"] * RHO * G           # N per mm
W_MAST = SEC_M["A"] * RHO * G
W_TIPS = M_SHEAVE * G
W_DRUMS = (M_DRUM + M_GM) * G


def frame_model(n_seg=12):
    f = Frame(E=E, rho=RHO)
    stations = sorted({Y_TIP, Y_PIN, Y_ROOT, Y_M, Y_DR, Y_END})
    ys = []
    for a, b in zip(stations[:-1], stations[1:]):
        ys += list(np.linspace(a, b, max(2, int((b - a) / 60) + 1))[:-1])
    ys.append(stations[-1])
    for a, b in zip(ys[:-1], ys[1:]):
        f.member((0, a, Z_B), (0, b, Z_B), BOOM, BOOM / 2, tag="boom")
    zs = np.linspace(Z_BASE, Z_B, n_seg + 1)
    for a, b in zip(zs[:-1], zs[1:]):
        f.member((0, Y_M, a), (0, Y_M, b), MAST, WALL, tag="mast")
    # cheeks and pedestals as stiff stubs to the pin and to the drum's top tangent
    f.member((0, Y_PIN, Z_B), (0, Y_PIN, Z_PIN), BOOM, BOOM / 2, tag="stub")
    f.member((0, Y_DR, Z_B), (0, Y_DR, Z_DR + R_DR), BOOM, BOOM / 2, tag="stub")
    loads = {}

    def add(p, F):
        i = f.node(p)
        loads[i] = tuple(np.add(loads.get(i, (0, 0, 0)), F))

    # self weight, lumped to the member ends. The STUBS are weightless: they
    # stand in for two 10 mm cheek plates and the pedestals, and given the
    # boom's section their weight put a fictitious 22 kg on the pin
    for el in f.elements:
        if el["tag"] == "stub":
            continue
        w = el["sec"]["A"] * RHO * G * el["L"] / 2
        for k in ("a", "b"):
            add(f.nodes[el[k]], (0, 0, -w))
    add((0, Y_PIN, Z_PIN), (0, T, -T - W_TIPS))
    add((0, Y_DR, Z_DR + R_DR), (0, -T, 0))
    add((0, Y_DR, Z_B), (0, 0, -W_DRUMS))
    base = f.node((0, Y_M, Z_BASE))
    return f, loads, base


def hand():
    """Beam statics by hand, moments about the section's horizontal axis, N.mm."""
    # boom root, at the mast face: every load outboard of it
    Lc = Y_ROOT - Y_TIP
    r_pin = (Y_PIN - Y_ROOT, Z_PIN - Z_B)
    m_root = (-(r_pin[0]) * (T + W_TIPS)            # the vertical load at the pin
              - r_pin[1] * T                          # the level rope, 280 mm up
              + W_BOOM * Lc ** 2 / 2)                 # the boom's own weight
    sig_root = m_root / (BOOM ** 3 / 6) + T / BOOM ** 2
    # mast base: the hook load's moment about the mast axis is T times the rope
    # line's distance, whatever the internal run does; weights at their arms
    y_rope = Y_PIN - H_["R_S"]
    m_base = (T * (Y_M - y_rope) + W_TIPS * (Y_M - Y_PIN)
              + W_BOOM * ((Y_M - Y_TIP) ** 2 - (Y_END - Y_M) ** 2) / 2
              - W_DRUMS * (Y_DR - Y_M))
    p_base = T + W_TIPS + W_DRUMS + W_BOOM * (Y_END - Y_TIP) + W_MAST * (Z_B - Z_BASE)
    z_m = SEC_M["Iy"] / (MAST / 2)
    sig_base = p_base / SEC_M["A"] + m_base / z_m
    # vertical deflection at the pin: mast top rotation times the arm, plus the
    # boom as a cantilever from the mast face (tip load, end couple, own weight)
    theta = m_base * (Z_B - Z_BASE) / (E * SEC_M["Iy"])     # mast moment ~uniform: all loads vertical
    I_b = SEC_B["Iy"]
    a_pin = Y_ROOT - Y_PIN
    d_boom = ((T + W_TIPS) * a_pin ** 3 / (3 * E * I_b)
              + (T * (Z_PIN - Z_B)) * (-1) * a_pin ** 2 / (2 * E * I_b)
              + W_BOOM * Lc ** 4 / (8 * E * I_b))
    d_pin = theta * (Y_M - Y_PIN) + d_boom
    return {"m_root": m_root, "sig_root": sig_root, "m_base": m_base, "p_base": p_base,
            "sig_base": sig_base, "theta": theta, "d_pin": d_pin, "d_boom": d_boom}


bar = "=" * 78
print(bar)
print("  J1.  SACK HOIST JIB, MAST AND BOOM   3D beam frame (_frame_fea, validated in S0b)")
print(bar)
print(f"  mast {MAST:.0f} x {WALL:.0f} SHS, {Z_B - Z_BASE:.0f} mm; boom {BOOM:.0f} mm solid square, "
      f"Y {Y_TIP:.0f} to {Y_END:.0f}; pin at Y {Y_PIN:.0f}, {Z_PIN - Z_B:.0f} mm above the boom axis")
print(f"  rope load T = {T:.0f} N (starting impact, wire_rope.py governing case)")
print(f"  weights: sheave {M_SHEAVE} kg, drum {M_DRUM} kg, gearmotor envelope {M_GM:.1f} kg, "
      f"members self weight")
h = hand()
print(f"  HAND  boom root M {h['m_root'] / 1000:.1f} N.m, sigma {h['sig_root']:.2f} MPa")
print(f"        mast base M {h['m_base'] / 1000:.1f} N.m, P {h['p_base']:.0f} N, sigma {h['sig_base']:.2f} MPa")
print(f"        pin deflection {h['d_pin']:.3f} mm down (mast rotation {h['theta'] * 1000:.3f} mrad, "
      f"boom {h['d_boom']:.3f} mm)")
res = []
for n in (8, 24):
    f, loads, base = frame_model(n)
    u = f.solve([base], loads)
    st = f.member_stresses()
    pin = f.node((0, Y_PIN, Z_B))
    d_pin = -u[6 * pin + 2]
    # mast base moment from the lowest mast element's end forces
    mast_els = [s for s in st if s["tag"] == "mast"]
    low = min(mast_els, key=lambda s: min(f.nodes[s["a"]][2], f.nodes[s["b"]][2]))
    boom_root = [s for s in st if s["tag"] == "boom"
                 and abs(max(f.nodes[s["a"]][1], f.nodes[s["b"]][1]) - Y_ROOT) < 1.0]
    m_root_fe = boom_root[0]["M_max_Nmm"]
    res.append({"d_pin": d_pin, "m_base": low["M_max_Nmm"], "m_root": m_root_fe,
                "sig_max": max(s["von_mises"] for s in st if s["tag"] != "stub"), "nodes": len(f.nodes)})
    print(f"  FRAME {len(f.nodes):>4} nodes: mast base M {low['M_max_Nmm'] / 1000:.1f} N.m, boom root M "
          f"{m_root_fe / 1000:.1f} N.m, pin deflection {d_pin:.3f} mm, peak member stress "
          f"{res[-1]['sig_max']:.2f} MPa")
fe = res[-1]
r_base = fe["m_base"] / h["m_base"]
r_root = fe["m_root"] / h["m_root"]
r_defl = fe["d_pin"] / h["d_pin"]
print()
print(f"  mast base moment  FE / hand {r_base:.3f};  boom root moment {r_root:.3f};  pin deflection {r_defl:.3f}")
print(f"  peak stress {fe['sig_max']:.2f} MPa: {SIGMA_Y / fe['sig_max']:.0f}x to the {SIGMA_Y:.0f} MPa yield")
# ── the jib as a picture, 2026-09-27 ──────────────────────────────────────
# Side elevation of the finer model: undeformed in grey, deflected shape drawn
# 150x and coloured by member stress, so the mast base reads as the hot end.
import matplotlib                                                  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from _fea import STUDY_OUT                                         # noqa: E402

_xyz = np.asarray(f.nodes)
_uu = u.reshape(-1, 6)[:, :3]
_def = _xyz + _uu * 50.0
_vm = max(s["von_mises"] for s in st if s["tag"] != "stub")
_cm, _nm = plt.get_cmap("turbo"), plt.Normalize(0, _vm)
_fig, _ax = plt.subplots(figsize=(7, 8))
for s in st:
    a_, b_ = s["a"], s["b"]
    _ax.plot(_xyz[[a_, b_], 1], _xyz[[a_, b_], 2], color="0.8", lw=6 if s["tag"] != "stub" else 3,
             solid_capstyle="butt")
    _c = "0.35" if s["tag"] == "stub" else _cm(_nm(s["von_mises"]))
    _ax.plot(_def[[a_, b_], 1], _def[[a_, b_], 2], color=_c, lw=2.5, solid_capstyle="round")
_ax.annotate("", xy=(Y_PIN, Z_PIN - 420), xytext=(Y_PIN, Z_PIN - 40),
             arrowprops=dict(arrowstyle="-|>", color="k", lw=1.5))
_ax.text(Y_PIN + 40, Z_PIN - 480, f"rope load\nT = {T:.0f} N", fontsize=11, ha="left", va="top")
_ax.set_aspect("equal")
_ax.set_xlabel("Y, mm")
_ax.set_ylabel("Z, mm")
_sm = plt.cm.ScalarMappable(norm=_nm, cmap=_cm)
_fig.colorbar(_sm, ax=_ax, shrink=0.6, label="member stress, MPa (deflection drawn 50x)")
_fig.savefig(STUDY_OUT / "J1_hoist_jib.png", dpi=250, bbox_inches="tight")
plt.close(_fig)
print(f"  -> {STUDY_OUT / 'J1_hoist_jib.png'}")

save_summary("J1_hoist_jib", T_N=T, hand_mast_base_Nm=h["m_base"] / 1000, fe_mast_base_Nm=fe["m_base"] / 1000,
             hand_boom_root_Nm=h["m_root"] / 1000, fe_boom_root_Nm=fe["m_root"] / 1000,
             hand_pin_defl_mm=h["d_pin"], fe_pin_defl_mm=fe["d_pin"], hand_sig_base_MPa=h["sig_base"],
             hand_sig_root_MPa=h["sig_root"], fe_sig_max_MPa=fe["sig_max"], fos_yield=SIGMA_Y / fe["sig_max"],
             gearmotor_envelope_kg=M_GM)
checks = [("mast base moment within 3 percent of the hand statics", abs(r_base - 1) < 0.03),
          ("boom root moment within 3 percent of the hand statics", abs(r_root - 1) < 0.03),
          ("pin deflection within 5 percent of the hand sum", abs(r_defl - 1) < 0.05),
          ("frame converged: pin deflection moves under 1 percent", abs(res[0]["d_pin"] / fe["d_pin"] - 1) < 0.01),
          ("peak member stress below a third of yield", fe["sig_max"] < SIGMA_Y / 3)]
for name, ok in checks:
    print(f"    {'PASS' if ok else 'CHECK'}  {name}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
