"""Cost the bill of materials and the cost-benefit case for the paper.

Reads 05-CAD/BOM.md for masses (never retyped by hand) and prices each row one
of three ways, and says which on the row:

  CAT   a catalogue price read on a live product page, cited in REGISTER.md
  FAB   welded plate, sheet or tube: mass x steel rate x FAB factor
  MACH  turned, bored or cut parts: mass x steel rate x MACH factor

The steel rate and the two factors are DECLARED ASSUMPTIONS and the paper
states them as such; the sensitivity block at the end shows what they move.

Run: python3 05-CAD/pricing/cost_bom.py   (writes cost_table.md beside it)
"""
import pathlib
import re

HERE = pathlib.Path(__file__).parent
BOM = HERE.parent / "BOM.md"

GBP, USD, JPY = 82.80, 62.478, 0.39646   # PHP, ECB 2026-09-25, fx.json
STEEL = 50.0      # PHP/kg: plate 43-46 (ToolsPH 2026), thin B.I. tube ~54
FAB, MACH = 2.5, 4.0

# spur gears, SS60 EN8 module 6, Simply Bearings, GBP incl. VAT
g18 = 202.75
g54 = 965.08 + (54 - 50) / (55 - 50) * (1061.86 - 965.08)    # 50B..55B
g36 = 512.14 + (36 - 35) / (38 - 35) * (618.95 - 512.14)     # 35A..38A
g88 = 1276.97 + (88 - 60) * (1276.97 - 965.08) / 10          # beyond 60B, extrapolated

# item -> (basis, PHP, note). Missing items fall back to FAB on their mass.
CAT = {
    6: ("MACH+CAT", None, "rotor machined; bearings 6409 + 6209 and 18 bronze bushes AM1622-16 catalogue"),
    9: ("CAT", 20055, "Meiho 7.5 kW 4-pole, KHM Megatools"),
    17: ("CAT", 2 * (27.47 + 9.98) * GBP, "2 x 125X2SPB with 1610 bush"),
    18: ("CAT", 21000 * JPY, "Tsubaki TL500-1L list"),
    19: ("CAT", (g18 + g88) * GBP, f"spur-equivalent SS60/18 + 88T extrapolated at GBP {g88:,.0f}"),
    20: ("CAT", (g18 + g54) * GBP, f"SS60/18 + 54T interpolated at GBP {g54:,.2f}"),
    21: ("CAT", 2 * g36 * GBP, f"2 x 36T interpolated at GBP {g36:,.2f}"),
    25: ("CAT", 3 * 26.33 * GBP + 4 * 12.68 * GBP + 4 * 45.73 * GBP, "NTN 3 x 6209, 4 x 6206, 4 x 6212"),
    27: ("CAT", 445.69 * USD, "ATO-CF-1100, 1.1 kW, 2800 rpm, >= 21 m3/min at 2.3 kPa; carries its own motor"),
    29: ("CAT", (3 * 19.75 + 2 * 20.46) * GBP, "Gates Delta 3 x B60, 2 x B63"),
    30: ("CAT", 78.03 * GBP, "PROXY: 40 mm x 2,200 mm synthetic flat belt, BEP"),
    31: ("CAT", 36.01 * GBP, "ANSI 25-1, 5 m"),
    35: ("CAT", 4 * 0.90 * GBP + 3 * 7 + 7, "6 mm 6x19 FC 4 m, Westward; 3 clips, thimble"),
}
EXTRA_ROTOR = 121.99 * GBP + 26.33 * GBP + 18 * 5.70 * GBP
MACHINED = {6, 7, 8, 10, 13, 16, 22, 23, 26, 33, 34}
HOIST_GEARMOTOR = 10100     # bound: a complete Kaixun PA400A hoist costs this


def rows():
    for line in BOM.read_text().splitlines():
        m = re.match(r"\| (\d+) \| (.+?) \| (\d+) \| (.+?) \| (.+?) \| (.+?) \|", line)
        if m:
            item, part, mass = int(m[1]), m[2], m[6]
            tot = re.search(r"([\d.]+) total", mass)
            yield item, part, float(tot[1] if tot else mass)


def cost(item, mass, steel=STEEL, fab=FAB, mach=MACH):
    if item == 6:
        return mass * steel * mach + EXTRA_ROTOR, "MACH+CAT"
    if item in CAT:
        return CAT[item][1], "CAT"
    if item in MACHINED:
        return mass * steel * mach, "MACH"
    extra = HOIST_GEARMOTOR if item == 32 else 0
    return mass * steel * fab + extra, "FAB"


def totals(**kw):
    return sum(cost(i, m, **kw)[0] for i, _, m in rows())


# ── benefit side ──────────────────────────────────────────────────────────
T_PER_YR = 0.200 * 2000                       # t/yr
FEE = 99.21 * USD                             # PHP/t, coarse grinding, EPRI via Cooperman
TIP = 60.63 * USD                             # PHP/t, US landfill tip fee, same source
KWH = 7.5 * 2000                              # rated, a bound on the 6.61 kW demand
TARIFF = 14.7424                              # PHP/kWh, Meralco Sept 2026 typical household
LABOUR = 250 * 755                            # 2,000 h = 250 days, NCR-28
MAINT = 0.05                                  # of capital a year, declared


def case(capital, fee=FEE):
    revenue = T_PER_YR * fee
    opex = KWH * TARIFF + LABOUR + MAINT * capital
    net = revenue - opex
    return revenue, opex, net, capital / net if net > 0 else float("inf")


if __name__ == "__main__":
    out = ["| Item | Component | Basis | Cost, PHP | Note |", "|---:|---|---|---:|---|"]
    for i, part, m in rows():
        c, basis = cost(i, m)
        note = CAT.get(i, (None, None, ""))[2] if i in CAT else (
            f"{m:.1f} kg x {STEEL:.0f} x {MACH if basis == 'MACH' else FAB}"
            + (" + hoist gearmotor bound 10,100" if i == 32 else ""))
        out.append(f"| {i} | {part[:60]} | {basis} | {c:,.0f} | {note} |")
    cap = totals()
    out.append(f"| | **Total** | | **{cap:,.0f}** | |")
    rev, opex, net, pb = case(cap)
    out += ["", f"capital {cap:,.0f}", f"revenue {rev:,.0f}/yr at PHP {FEE:,.0f}/t",
            f"opex {opex:,.0f}/yr (energy {KWH*TARIFF:,.0f}, labour {LABOUR:,.0f}, maint {MAINT*cap:,.0f})",
            f"net {net:,.0f}/yr, payback {pb:.2f} yr = {pb*12:.1f} months",
            f"capital per kg/h {cap/200:,.0f}"]
    out.append("\nSensitivity, payback in months:")
    for label, kw in [("base", {}), ("steel 43", {"steel": 43}), ("steel 60", {"steel": 60}),
                      ("fab 2 mach 3", {"fab": 2, "mach": 3}), ("fab 4 mach 6", {"fab": 4, "mach": 6})]:
        c = totals(**kw)
        out.append(f"  {label:<14} capital {c:>10,.0f}  payback {case(c)[3]*12:5.1f}")
    for f in (0.5, 0.25):
        out.append(f"  fee x{f:<11} capital {cap:>10,.0f}  payback {case(cap, FEE*f)[3]*12:5.1f}")
    be = (KWH * TARIFF + LABOUR + MAINT * cap) / T_PER_YR
    out.append(f"  break-even fee (infinite payback) PHP {be:,.0f}/t = USD {be/USD:,.1f}/t")
    out.append(f"  gears share {sum(cost(i,m)[0] for i,_,m in rows() if i in (19,20,21))/cap:.0%}")
    (HERE / "cost_table.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))
