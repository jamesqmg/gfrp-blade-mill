# Price register

Collected 2026-09-27 for the bill of materials and the cost-benefit analysis.
Every price is re-readable at its URL; Shopify stores also publish it at `<url>.json`.
Store catalogues as fetched are in this folder (`*.json`, by `shopify_catalogue.py`); saved pages in `pages/`.

**Exchange rates**, ECB reference rates for 2026-09-25 via frankfurter.dev (`fx.json`): 1 GBP = 82.80 PHP, 1 USD = 62.478 PHP, 1 JPY = 0.39646 PHP. UK prices include 20 percent VAT and exclude shipping and import duty.

## Bought-out parts

| BOM item | Part | Qty | Unit price | PHP each | PHP total | Source | Note |
|---|---|---:|---:|---:|---:|---|---|
| 9 | Motor, 7.5 kW (10 HP) 3-phase 4-pole, Meiho | 1 | PHP 20,055.00 | 20,055 | 20,055 | [KHM Megatools / ToolsSavvy](https://khmtools.com.ph/products/meiho-electric-motor-3-phase-4-pole-100-copper) | variant 10 HP; not the IEC 132M frame modelled, a local catalogue equivalent |
| 6 | Bearing NTN 6409 (rotor A) | 1 | GBP 121.99 | 10,101 | 10,101 | [Simply Bearings](https://www.simplybearings.com/products/6409-ntn) | UK list price incl. VAT |
| 6 | Bearing NTN 6209 (rotor B) | 1 | GBP 26.33 | 2,180 | 2,180 | [Simply Bearings](https://www.simplybearings.com/products/6209-ntn) |  |
| 25 | Bearing NTN 6209 (auger shaft A, B, tail) | 3 | GBP 26.33 | 2,180 | 6,540 | [Simply Bearings](https://www.simplybearings.com/products/6209-ntn) |  |
| 25 | Bearing NTN 6206 (line shaft, countershaft) | 4 | GBP 12.68 | 1,050 | 4,200 | [Simply Bearings](https://www.simplybearings.com/products/6206-ntn) |  |
| 25 | Bearing NTN 6212 (feed roll shafts) | 4 | GBP 45.73 | 3,786 | 15,146 | [Simply Bearings](https://www.simplybearings.com/products/6212-ntn) |  |
| 29 | V-belt B60 (B 1524), Gates Delta Classic, main drive | 3 | GBP 19.75 | 1,635 | 4,906 | [Simply Bearings](https://www.simplybearings.com/products/b-60-delta) | matched set; feed drive belt length to confirm against params |
| 29 | V-belt B-section, feed drive (length to confirm) | 2 | GBP 19.75 | 1,635 | 3,271 | [Simply Bearings](https://www.simplybearings.com/products/b-60-delta) | placeholder at the B60 price until the feed belt designation is read |
| 31 | Roller chain ANSI 25-1, 5 m | 1 | GBP 36.01 | 2,982 | 2,982 | [Simply Bearings](https://www.simplybearings.com/products/25-1-5mtr-mb) | drive needs 1.092 m (43 in) |
| 18 | Torque limiter Tsubaki TL500-1L | 1 | JPY 21,000.00 | 8,326 | 8,326 | [Tsubakimoto catalogue (bib tsubakiTL)](see references.bib tsubakiTL) | list, ex tax |
| 35 | Wire rope clips 1/4 in | 3 | PHP 7.00 | 7 | 21 | [KHM Megatools](https://khmtools.com.ph/products/galvanized-wire-rope-clip) | Khurmi: 3 clips for this rope size, confirm |
| 35 | Thimble 1/4 in | 1 | PHP 7.00 | 7 | 7 | [KHM Megatools](https://khmtools.com.ph/products/galvanized-thimble) |  |
| 35 | Wire rope 6 x 19, 6 mm, 4 m | 1 | quote | | | [quote: Wire Rope Corporation of the Philippines](https://wrcp.com.ph/products/bswr/) | no stable online price; UK page prices by JS option |
| 32-35 | Hoist drive gear reducer 1:30 (Megatools, size 60) | 1 | PHP 3,740.00 | 3,740 | 3,740 | [KHM Megatools](https://khmtools.com.ph/products/megatools-gear-reducer) | candidate for the hoist gearmotor; size to confirm against 108 N.m start torque |
| alt | Benchmark: Kaixun PA400A mini electric hoist | 1 | PHP 10,100.00 | 10,100 | 10,100 | [KHM Megatools](https://khmtools.com.ph/products/kaixun-pa400a-mini-electric-hoist) | bought-in alternative to the designed hoist |
| 27 | Classifier fan proxy: Cyclone DY750 ring blower 0.75 kW | 1 | PHP 13,440.00 | 13,440 | 13,440 | [KHM Megatools](https://khmtools.com.ph/products/cyclone-high-pressure-ring-blower) | PROXY ONLY: a ring blower is high pressure, low flow; the design needs 0.058 m3/s at 3 kPa |
| | **Bought-out subtotal, excluding the fan proxy's uncertainty** | | | | **94,913** | | |

## Fabricated steel, a declared rate

Mild steel plate, ToolsPH price list "Updated 2026" (https://toolsph.com/mild-steel-plate-price/, saved in `pages/`), 4 ft x 8 ft sheets:

| Thickness | Sheet mass, kg (7,850 kg/m3) | Price, PHP | PHP/kg |
|---|---:|---:|---:|
| 3 mm | 70.0 | 3,204 | 45.8 |
| 4 mm | 93.3 | 3,831 | 41.0 |
| 6 mm | 140.0 | 6,015 | 43.0 |
| 8 mm | 186.7 | 8,736 | 46.8 |
| 10 mm | 233.4 | 10,808 | 46.3 |
| 12 mm | 280.0 | 12,085 | 43.2 |

Plate runs PhP 43 to 46 per kg. 75 x 75 x 5 SHS is not on any list found online, so the fabricated items are
costed at mass times a steel rate taken from this table, plus a declared fabrication factor (cutting, welding,
machining) that the paper must state as an assumption. Gears, sheaves and pulleys need a machine shop quote.

## Incumbent machines, Resiklo Machine Shop, Bacoor, Cavite

Benito, 2026-09-27: `06-PAPER/sources/vendor/resiklo-2026-equipment-price-list.pdf`, 4 pages, undated.

| Machine | Motor | Capacity, kg/h | Price, PHP | PHP per kg/h (upper capacity) |
|---|---|---|---:|---:|
| Crusher V1 RPC-300 | 4.0 kW | 50 to 100 | 96,000 | 960 |
| Double-axis shredder VHD-300H | 3.0 kW | 50 to 100 | 200,000 | 2,000 |
| Double-axis shredder VHD-300 | 2.2 kW | 30 to 80 | 140,000 | 1,750 |
| Shredder machine, single shaft | 1.5 kW | 5 to 10 | 55,000 | 5,500 |

None of these separates fibre from powder, and all are sized for thermoplastics, not cured GFRP.

## Added 2026-09-27 (b): the rest, re-read from product JSON (`cited_products_0927b.json`)

| BOM item | Part | Qty | Unit price | Source |
|---|---|---:|---:|---|
| 29 | V-belt B63 Gates Delta Classic, feed drive (pitch length 1,643 mm, B section: B63 CONFIRMED) | 2 | GBP 20.46 | https://www.simplybearings.com/products/b-63-delta |
| 17 | Pulley 125X2SPB + 1610-25 taper bush | 2 | GBP 27.47 + 9.98 | https://www.simplybearings.com/products/125spb2-mb |
| 6 | Oil-filled bronze bush AM1622-16 (hammer pivots) | 18 | GBP 5.70 | https://www.simplybearings.com/products/am-1622-16-pl |
| 20 | Spur gear SS60/18B-20, EN8, module 6 | 2 | GBP 202.75 | https://www.simplybearings.com/products/gr-ss60-18b-20mm |
| 20 | 54T: SS60/50B-30 GBP 965.08 and SS60/55B-30 GBP 1,061.86, interpolated | 1 | GBP 1,042.50 | gr-ss60-50bmm, gr-ss60-55bmm |
| 21 | 36T: SS60/35A-25 GBP 512.14 and SS60/38A-25 GBP 618.95, interpolated | 2 | GBP 547.74 | gr-ss60-35amm, gr-ss60-38amm |
| 19 | helical 88T: extrapolated past SS60/60B-40 GBP 1,276.97 at GBP 31.19/tooth | 1 | GBP 2,150 | bound |
| 35 | Wire rope 6 mm 6x19 FC galvanised | 4 m | GBP 0.90/m | https://www.westwardropeandwire.co.uk/products/galvanised-wire-rope-6x19fc |
| 30 | Flat belt T150-2200-40, 40 x 2,200 mm synthetic, PROXY for leather | 1 | GBP 78.03 | https://bepltd.com/products/h2200x40-2200mm-long-x-40mm-wide-x-1mm-thick-transflat-flat-belt |
| 27 | Centrifugal fan ATO-CF-1100, 1.1 kW, 2800 rpm, >= 21 m3/min, >= 2.3 kPa (replaces the ring blower proxy) | 1 | USD 445.69 | https://www.ato.com/1100w-centrifugal-fan |
| 32 | Hoist gearmotor, bounded by the complete Kaixun PA400A hoist | 1 | PHP 10,100 | khmtools |

Operating inputs: Meralco Sept 2026 PhP 14.7424/kWh (typical household, press release saved in pages/);
NCR-28 minimum wage PhP 755/day from 2026-09-26 (PNA, saved in pages/); coarse grinding USD 99.21/t and
landfill tip USD 60.63/t (Cooperman 2021, EPRI 2020).

**Fabricated and machined parts** are costed by `cost_bom.py`: steel PhP 50/kg x 2.5 (welded) or x 4.0
(machined), declared. Total, payback and sensitivity in `cost_table.md`.

## Still open

- Leather flat belt 40 x 5 x 2,174 mm: no catalogue price anywhere; the synthetic proxy stands.
- Brake band, drum and lining are NOT a BOM row (BOM.md is generated from the assembly); small, uncosted.
- Electrical: motor starter, overload relay, guard interlock switch, wiring. Not in the BOM, not costed.
- A local machine-shop quote for the gears would replace the UK catalogue upper bound (48 % of capital).
