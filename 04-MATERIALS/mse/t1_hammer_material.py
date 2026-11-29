"""T1 and T2. The hammer's material, chosen against its real enemy: glass.

The hammer was specified in Fe E 400 for STRENGTH (S.6: 1.59x at the filleted
boss under the fold-back bound). Strength is not what ends a hammer's life in
this mill. The feed is about half E-glass by volume, and glass is harder than
every plain steel in Khurmi, so the hammer face is abraded by a harder
particle every time it strikes. Its life is a wear problem.

FUNCTION  strike GFRP at 92 m/s, carry the centrifugal pull at the boss
OBJECTIVE maximise face hardness relative to the abrasive (wear life)
CONSTRAINTS  core tensile >= 540 N/mm2, Fe E 400's, so S.6's boss check is not
             weakened; a tough core under any hard case (impact at the tip)

SOURCED (course): hardness and tensile, Khurmi Table 28.3 (gear materials,
  surface and case hardened steels included); Fe E 400, Khurmi Table 2.5.
DECLARED, NEEDS_CITATION:
  E-glass hardness 5.5 to 6.5 GPa (about 560 to 660 HV). Converted from BHN
  with HV ~ 1.05 BHN in the range used, also declared.
  Wear model: Archard, volume worn per unit sliding ~ k F / H, so at equal k
  life scales with face hardness H. This is RELATIVE only: absolute tonnes per
  hammer set need a measured k, which is why T2 reports life against Fe E 400
  and not in tonnes.
Fe E 400 has no BHN in Table 2.5; 157 is its 540 N/mm2 tensile over 3.45, the
usual steel conversion, declared.
"""
import numpy as np

import _quant as q
import matplotlib.pyplot as plt

H_GLASS = (5.5e3 / 9.807, 6.5e3 / 9.807)                  # HV, from GPa
# name, face BHN, core BHN, tensile N/mm2, Khurmi row
CANDS = [("Fe E 400 (now)", 157, 157, 540, "Table 2.5"),
         ("0.55% C, H and T", 223, 223, 700, "28.3"),
         ("40 Cr 1 Mo 60, H and T", 248, 248, 900, "28.3"),
         ("30 Ni 4 Cr 1, H and T", 444, 444, 1540, "28.3"),
         ("0.55% C Cr, surface hardened", 500, 250, 866, "28.3"),
         ("0.55% C, surface hardened", 520, 200, 708, "28.3"),
         ("3% Ni, case hardened", 600, 200, 708, "28.3"),
         ("5% Ni, case hardened", 600, 250, 866, "28.3"),
         ("0.12-0.22% C, case hardened", 650, 150, 504, "28.3")]
HV = lambda b: 1.05 * b  # noqa: E731
h_mid = np.mean(H_GLASS)
base = HV(157)
rows = []
for name, face, core, uts, src in CANDS:
    ok = uts >= 540
    life = HV(face) / base
    rows.append((name, face, core, uts, ok, life, HV(face) / h_mid))
    print(f"  {name:<32} face {face:>3} BHN  H/H_glass {HV(face) / h_mid:4.2f}  life x{life:4.1f}  "
          f"core UTS {uts:>4}  {'meets' if ok else 'FAILS'} 540")
best = max((r for r in rows if r[4]), key=lambda r: (r[5], r[3]))
print(f"  selected: {best[0]}, life x{best[5]:.1f} against Fe E 400, core {best[3]} N/mm2")

q.use()
_ord = np.argsort([-r[5] for r in rows])
NUM = {rows[k][0]: n + 1 for n, k in enumerate(_ord)}
OFFS = {"3% Ni, case hardened": (-10, 8, "right"), "5% Ni, case hardened": (10, 9, "left"),
        "0.55% C, surface hardened": (-10, 4, "right"), "0.55% C Cr, surface hardened": (10, -12, "left"),
        "0.55% C, H and T": (10, -10, "left"), "40 Cr 1 Mo 60, H and T": (12, 4, "left"),
        "30 Ni 4 Cr 1, H and T": (-14, 12, "right"), "0.12-0.22% C, case hardened": (10, 2, "left")}
fig, axes = plt.subplots(2, 1, figsize=(q.WIDTH, 8.4), gridspec_kw=dict(hspace=0.62, height_ratios=[1.15, 1]))
ax = axes[0]
ax.axhspan(H_GLASS[0] / h_mid, H_GLASS[1] / h_mid, color=q.OCHRE_PALE, lw=0, label="E-glass, declared band")
ax.axhline(1, color=q.OCHRE, lw=0.8, ls="--")
ax.axvline(540, color=q.LIMIT, lw=1.0, label="core strength section S item 11 needs")
for name, face, core, uts, ok, life, ratio in rows:
    col = q.OCHRE if name == best[0] else (q.V["700"] if ok else "white")
    ax.scatter(uts, ratio, s=30 + 0.9 * core, color=col, edgecolor=q.INK, lw=0.7, zorder=3)
    ax.annotate(str(NUM[name]), (uts, ratio), xytext=(0, 0), textcoords="offset points", fontsize=7.5,
                color="white" if col != "white" else q.INK, ha="center", va="center", zorder=4, fontweight="bold")
ax.scatter([], [], s=60, color=q.OCHRE, edgecolor=q.INK, label="selected")
ax.scatter([], [], s=60, color=q.V["700"], edgecolor=q.INK, label="meets the core constraint")
ax.scatter([], [], s=60, color="white", edgecolor=q.INK, label="fails it")
ax.set_xlim(420, 1900)
ax.set_ylim(0.15, 1.25)
ax.set_xlabel("core tensile strength, N/mm$^2$ (Khurmi Table 28.3)")
ax.set_ylabel("face hardness / E-glass hardness")
ax.set_title("(a)  numbers key to (b); marker area proportional to core hardness", loc="left", fontweight="normal", fontsize=10)
q.legend_below(ax, ncol=2, dy=-0.15)
ax = axes[1]
order = np.argsort([r[5] for r in rows])
for n, k in enumerate(order):
    r = rows[k]
    col = q.OCHRE if r[0] == best[0] else (q.V["600"] if r[4] else q.V["300"])
    ax.barh(n, r[5], color=col, height=0.62, edgecolor=q.INK if not r[4] else "none", lw=0.6)
    ax.text(r[5] + 0.05, n, f"{r[5]:.1f}", va="center", fontsize=8.5)
ax.set_yticks(range(len(rows)), [f"{rows[k][0]}  ({NUM[rows[k][0]]})" for k in order], fontsize=8.5)
ax.tick_params(axis="y", which="minor", left=False, right=False)
ax.axvline(1, color=q.INK, lw=0.7)
ax.set_xlim(0, 4.7)
ax.set_xlabel("hammer-set life relative to Fe E 400, Archard at equal wear coefficient")
ax.set_title("(b)", loc="left", fontweight="normal")
q.save(fig, "T1_hammer_material", selected=best[0], life_ratio=best[5], core_uts=best[3],
       glass_hv_lo=H_GLASS[0], glass_hv_hi=H_GLASS[1], fe400_ratio=HV(157) / h_mid)
