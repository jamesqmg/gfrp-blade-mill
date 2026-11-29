# Rolling contact bearings: rotor shaft stations A and B

Element file for ME151P-3 Machine Design 2. Owner: Ilio.

Governing source: **Lecture 10, Rolling Contact Bearings.** Per `README.md` the
lecture governs both method and symbols where one exists, and one does here, so
Khurmi is not used in this file at all.

Regenerate every number below with:

```bash
.venv/bin/python 03-CALCULATIONS/scripts/bearing_selection.py
```

---

## 1. What is being sized, and against what requirement

Two rolling bearings support the rotor shaft. `shafting.md` fixed the
arrangement and published the loads; this file turns them into part numbers.

| Input | Value | Spec key |
|---|---|---|
| Bearing A radial load, running | 1,607.5 N | `rotor_shaft.bearing_A_radial_load_N.running_N` |
| Bearing B radial load, running | 417.2 N | `rotor_shaft.bearing_B_radial_load_N.running_N` |
| Shaft diameter | 45 mm | `rotor_shaft.diameter_mm` |
| Rotor speed | 3,520 rev/min | `rotor.speed_rpm` |

The V-belt applies a **pure radial** load. There is no thrust on this shaft, so
the axial term drops out of the equivalent load entirely.

**This file inherits a live constraint from `shafting.md` section 2.3:** bearing
B is lightly loaded and must not be the same bearing as A, or it skids. That
constraint, not life, is what decides station B.

---

## 2. The governing equations

Lecture 10. Rating life and its conversion to hours:

$$L = \left(\frac{C}{W}\right)^{k} \times 10^{6} \text{ revolutions}
\qquad L = 60 \, N \, L_H$$

with `k` = 3 for ball bearings and 10/3 for roller bearings.

Dynamic equivalent radial load:

$$W = \left(X V W_R + Y W_A\right) K_s$$

Here `W_A` = 0 (no thrust), `X` = 1 and `V` = 1 (inner race rotating), so this
collapses to `W = W_R K_s`.

Reliability, for anything other than the 90 percent that `L10` assumes:

$$\frac{L}{L_{90}} = \left[\frac{\ln(1/R)}{\ln(1/0.90)}\right]^{1/1.17}$$

---

## 3. Every coefficient, with its source

| Symbol | Value | Source |
|---|---|---|
| `K_s` | 2.5 | **Lec 10 slide 42, Table 5**, heavy shock load. A hammer mill on GFRP is heavy shock by any reading |
| `k` | 3 | Lec 10, ball bearings |
| `X`, `Y` | 1, 0 | **Lec 10 slide 31, Table 4**, deep groove ball bearing, $W_A/C_0 \le e$ row |
| `V` | 1 | Lec 10, inner race rotating |
| `a`, `b` | 6.84, 1.17 | Lec 10, constants in the reliability relation |
| `C`, `C_0` | per bearing | **Lec 10 slides 43-44, Table 6**, basic static and dynamic capacities, single row deep groove ball bearing |
| Design life `L_H` | 15,000 h | **Design choice, outside the lecture.** See 3.2 |
| Minimum load | 0.01`C` | **Outside the lecture and Khurmi.** Manufacturer catalogue practice. See 3.3 |

**Table 5, transcribed in full** (it is short), slide 42:

| Type of service | `K_s` |
|---|---:|
| Uniform and steady load | 1.0 |
| Light shock load | 1.5 |
| Moderate shock load | 2.0 |
| **Heavy shock load** | **2.5** |
| Extreme shock load | 3.0 |

**Table 4, the row used**, slide 31: deep groove ball bearing, $W_A = 0$ so
$W_A/C_0 = 0 \le e$ for every value of `e` in the table, which puts every load
on this shaft in the $X=1, Y=0$ column regardless of which `e` row it would
otherwise fall in. No interpolation: the column choice does not depend on the
magnitude of `e`, only on the fact that there is no thrust.

### 3.1 The double-counting trap, which changes every load by half

`vbelt.overhung_pull_N` = 1,840.9 N **already carries a 1.5 overload factor**,
applied in `v-belt.md` to size the belt count for shock duty. Multiplying that
again by `K_s` = 2.5 would charge the same shock twice:

| | Bearing A | Bearing B |
|---|---|---|
| Running load | 1,608 N | 417 N |
| Running x `K_s`, **used here** | **4,019 N** | **1,043 N** |
| Design load (already 1.5x) | 2,401 N | 586 N |
| Design x `K_s`, double counted | 6,003 N | 1,465 N |

The last row is 49 percent higher than the one used, and the difference is
entirely an accounting error. The running loads are the real steady radial loads
the bearings see, and `K_s` is what converts them to a design equivalent.

### 3.2 Design life is a choice, not a table

Lecture 10 lists "desired life of bearing, hours" as an **input** to selection
and tables no recommendation. Its worked problems use 2,500, 5,000, 8,000,
12,000 and 24,000 h, all given in the problem statement. So this number comes
from outside the lecture and is declared rather than implied:

    15,000 h = 8 h/day x 250 days/yr x 7.5 years

### 3.3 Minimum load, the rule that is not in any course source

A rolling bearing needs a minimum load or its elements skid instead of rolling.
Skidding is an adhesive wear mechanism, not a fatigue one, so an `L10` life
computed for a skidding bearing does not describe anything that will happen.

The working rule is `W_min` about 0.01`C` for ball bearings and 0.02`C` for
cylindrical roller bearings. **Neither the lecture nor Khurmi carries this**,
and it is used here because without it station B cannot be decided at all. It
needs a named manufacturer catalogue citation before it reaches the paper.

---

## 4. The arithmetic

    L = 60 N L_H = 60 x 3,520 x 15,000 / 10^6 = 3,168 million revolutions

### 4.1 Bearing A

    W   = 1,607.5 x 2.5 = 4,019 N
    C   = W L^(1/3) = 4,019 x 3,168^(1/3) = 4,019 x 14.68 = 59.0 kN

**Lec 10 slide 44, Table 6**, the bore-45-mm row group (bearing numbers x09,
single row deep groove, columns 2 and 3, in kN). Transcribed directly, no
interpolation needed since 45 mm is a standard bore that lands exactly on a
table row:

| Bearing No. | Static `C_0` | Dynamic `C` |
|---:|---:|---:|
| 209 | 18.3 | 25.5 |
| 309 | 30 | 41.5 |
| 409 | 44 | 60 |

Against that row group at 45 mm bore:

| Bearing | Series | `C` kN | Meets 59.0 kN? | Life at `W` |
|---|---|---|---|---|
| 6209 | light (200) | 25.5 | no | 1,210 h |
| 6309 | medium (300) | 41.5 | no | 5,214 h |
| **6409** | **heavy (400)** | **60.0** | **yes** | **15,757 h** |

**Select 6409.** It is the only bearing in the 45 mm range that reaches the
target, and it clears it by 5 percent.

### 4.2 Bearing B

    W   = 417.2 x 2.5 = 1,043 N
    C   = 1,043 x 14.68 = 15.3 kN

Every bearing in the range meets that on life. Same **Table 6, slide 44** row
group as 4.1. The binding check is the other end of the scale:

| Bearing | `C` kN | Life at `W` | Min load 0.01`C` | Available | Verdict |
|---|---|---|---|---|---|
| **6209** | **25.5** | **69,195 h** | **255 N** | **417 N** | **OK** |
| 6309 | 41.5 | 298,262 h | 415 N | 417 N | OK, but 1.005 margin |
| 6409 | 60.0 | 901,378 h | 600 N | 417 N | **SKIDS** |

**Select 6209**, the light series.

> **Superseded 2026-09-16 (OPEN-QUESTIONS 15 closed).** The 0.01`C` rule above was
> never cited. The cited rule is **NTN CAT. 2203/E section 8.4: ball bearings need
> 0.023 `C0r`**, on NTN's own static rating (section B-17), and it is more than
> twice as severe:
>
> | Bearing | NTN `C0r` kN | 0.023 `C0r` | Available 417 N |
> |---|---:|---:|---|
> | **6209** | **20.4** | **469 N** | **0.89x** |
> | 6309 | 32.0 | 736 N | 0.57x |
> | 6409 | 45.0 | 1,035 N | 0.40x |
>
> No 45 mm bearing clears it at station B's running load. **6209 is kept** (lowest
> minimum) **with a spring preload on the floating outer ring**, NTN section 8.3.1's
> remedy, declared at `params.json` `bearings.preload_required.rotor_B` and gated by
> `scripts/bearing_selection.py` through `scripts/_min_load.py`. The selection does
> not change; its justification does. The boundary dimensions of every envelope were
> checked against the same catalogue and agree.

This is `shafting.md` section 2.3 with numbers on it. Fitting 6409 at both
stations, which is the natural instinct and what a parts list would default to,
puts bearing B under a 600 N minimum load against 417 N available. 6309 passes
by a margin of 1.005, which is not a margin. 6209 passes by 1.64.

### 4.3 No step in the shaft, and why the earlier reasoning was wrong

An earlier note in `../05-CAD/scripts/rotor_shaft.py` said a step at bearing B
was required, reasoning that a lighter bearing must have a smaller bore. **That
is wrong.** In this designation the last two digits set the bore and the series
digit sets the outside diameter and width. 6409 and 6209 both bore 45 mm.
Dropping a series changes the outside of the bearing, not the inside.

So the shaft runs at one diameter end to end, and the plain shaft already
modelled is correct rather than provisional. What is still open is axial
**location** of each bearing, a shoulder, circlip groove or locknut and washer,
which is a fastening decision and does not change the shaft blank.

---

## 5. Results

| Station | Bearing | Bore | `C` | `C_0` | Life |
|---|---|---|---|---|---|
| A | **6409**, single row deep groove ball, heavy series | 45 mm | 60.0 kN | 44.0 kN | 15,757 h |
| B | **6209**, single row deep groove ball, light series | 45 mm | 25.5 kN | 18.3 kN | 69,195 h |

**Specification: 6409 at station A, 6209 at station B. Deliberately different
series on the same bore.**

The 6409 is 120 mm outside diameter on a 45 mm bore. That is a layout input, not
just a part number: the pillow block, its housing and the frame all have to
carry it, and bearing B's housing is much smaller. The two stations do not look
alike and should not be drawn alike.

---

## 6. The checks

### 6.1 Round trip

`C` to life and back must return the rating. 60.0 kN gives 15,757 h, which
requires 60.0 kN. **Pass.**

### 6.2 Reliability at 90 percent must be the identity

The reliability relation must return exactly 1.000000 at `R` = 0.90, since that
is the definition of `L10`. It returns 1.000000. **Pass.**

### 6.3 Static capacity

Peak load must not brinell the races, so the worst case must stay below `C_0`.
Using the double-counted worst case deliberately, as the genuinely conservative
bound:

| Bearing | Worst case | `C_0` | |
|---|---|---|---|
| 6409 | 6,003 N | 44,000 N | Pass, 7.3x |
| 6209 | 1,465 N | 18,300 N | Pass, 12.5x |

Static capacity is nowhere near binding, which is expected: this is a
high-speed, moderately loaded shaft, so fatigue life and minimum load decide
everything and the static rating is a formality.

### 6.4 Reliability, which is TRACEABILITY G2

`L10` is a 90 percent figure, and a machine with a rotor burst hazard deserves
the question asked rather than the default accepted.

| `R` | `L_R / L_90` | Bearing A life | `C` needed for 15,000 h | In range? |
|---|---|---|---|---|
| 0.90 | 1.000 | 15,757 h | 59.0 kN | yes |
| 0.95 | 0.541 | 8,517 h | 72.5 kN | **no** |
| 0.99 | 0.134 | 2,115 h | 115.3 kN | **no** |

**At 95 percent the requirement already leaves the 45 mm bore range**, and at
99 percent it needs nearly double the heaviest bearing available. This is worth
stating plainly in the paper: buying reliability at this station costs a bigger
shaft, a roller bearing, or a shorter accepted life. It is a design
conversation, not a number to quote.

The honest position taken here is **90 percent at station A with 15,757 h**, and
a note that the rotor guard, not the bearing, is what makes the machine safe if
this bearing fails. Containment is study S3's job.

---

## 7. Published parameters

| Key in `../02-SPEC/params.json` | Value | Status |
|---|---|---|
| `bearings.station_A.designation` | 6409 | computed |
| `bearings.station_A.C_kN` | 60.0 | computed |
| `bearings.station_A.life_h` | 15,757 | computed |
| `bearings.station_B.designation` | 6209 | computed |
| `bearings.station_B.C_kN` | 25.5 | computed |
| `bearings.station_B.life_h` | 69,195 | computed |
| `bearings.service_factor_Ks` | 2.5 | computed |
| `bearings.life_target_h` | 15,000 | assumed, design choice |
| `bearings.reliability` | 0.90 | assumed, design choice |

---

## 8. Nomenclature, in order of first appearance

| Symbol | Meaning | Unit |
|---|---|---|
| `W_R` | Radial load on the bearing | N |
| `W_A` | Axial or thrust load | N |
| `W` | Dynamic equivalent radial load | N |
| `X`, `Y` | Radial and axial load factors | |
| `V` | Rotation factor | |
| `K_s` | Service factor | |
| `C` | Basic dynamic load rating | N |
| `C_0` | Basic static load rating | N |
| `L` | Rating life | million rev |
| `L_H` | Life in hours | h |
| `k` | Life exponent, 3 ball and 10/3 roller | |
| `N` | Shaft speed | rev/min |
| `R` | Reliability | |
| `L_90` | Life at 90 percent reliability | |

---

## 9. What this file hands to other files

| Goes to | What it needs from here |
|---|---|
| `../05-CAD/` | **No step in the shaft**, see 4.3. Two pillow blocks of very different size: 6409 is 120 mm OD, 6209 is 85 mm OD |
| `keys.md` | Nothing directly. The 45 mm shaft diameter it needs comes from `shafting.md` |
| Frame layout | Bearing A's housing is the larger of the two by a wide margin, and it sits nearer the drive end where the belt pull acts |
| Study S1 | Restraint locations, and the fact that bearing B carries a reversed radial load so its housing is bolted down rather than merely seated |
| Bill of materials | Two bearings, real designations, ready for a supplier and price (TRACEABILITY D5, D6) |

### Still owed by this file

- **A named manufacturer catalogue citation for the minimum load rule.** It
  decides station B outright and currently rests on unattributed practice. This
  is the single most load-bearing uncited number in the file.
- **Confirmation that 6409 is a stocked size in the Philippines.** It is a heavy
  series bearing and the BOM needs a real supplier and price. If it is not
  stocked, the alternatives are a roller bearing at A or a larger shaft, and
  both change `shafting.md`.
- **Housing and axial location detail.** Shoulder, circlip or locknut, decided
  with the assembly rather than here.
