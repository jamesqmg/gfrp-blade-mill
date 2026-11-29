# Roller chain drive, motor to countershaft

Element 5, lecture 5. Written 2026-09-09.
Script: `03-CALCULATIONS/scripts/chain.py`. Every number below is printed by it.

**English units throughout.** Eleven of the twelve lectures in this course are
SI. This one is not: it comes from Faires and from Black and Adams, and its
selection chart and rating tables are entered in horsepower, inches and
rev/min. A pitch read off Fig. 15-6 cannot be converted partway without leaving
the chart's own basis behind. SI conversions appear once, in the result block.

**Who derived this.** Ilio, whole element, 2026-09-09. No returned packet
covers it. The element brief `09-BRIEFS/src/chain.md` was never worked by a
groupmate and is superseded on one point, recorded below.

---

## Result

| | |
|---|---|
| Chain | **No. 25**, 1/4 in pitch (6.35 mm), single strand |
| Sprockets | **31 teeth** driving, **124 teeth** driven |
| Pitch diameters | 2.4711 in (62.77 mm) and 9.8687 in (250.66 mm) |
| Centre distance | 11.0832 in (**281.5 mm**) set, from 11.2013 in less 3 mm sag |
| Chain length | **172 links**, 43.00 in (1092 mm) |
| Chain speed | 1136.7 fpm (5.77 m/s) |
| Output speed | **440.0 rev/min**, exactly on target |
| Lubrication | **Type III**, oil bath or oil slinger |
| Design hp / rated hp | 1.80 / 2.175, margin **1.21x** |
| Also required | **Torque limiter, 7.04 N.m at the motor sprocket** |

Thirteen checks, all passing. The element is closed except for the two items in
[What this publishes and what it asks for](#what-this-publishes-and-what-it-asks-for).

---

## 0. The tables were validated before they were used

Appendix XVI and Fig. 15-6 are images with no text layer. `pdftotext` returns
nothing for them, silently. Every number in this file was read off a rendered
PNG in `00-COURSE/rendered-tables/chain/` by eye, so before trusting that
reading it was put through the lecture's own worked answer.

Sample Problem 1, slides 34 to 37: 10 hp at 1200 rev/min, 24 hr/day moderate
shock, design hp 14. The lecture selects RC 50 and then states "we find
19-tooth sprocket". From **Fig. XVI-4, p.568**, at 1200 rev/min:

| Teeth | Rated hp at 1200 rev/min | |
|---:|---:|---|
| 18 | 13.4 | short of 14 |
| **19** | **14.2** | clears 14 |

19 is the smallest tooth count whose rating clears the design horsepower, which
is exactly why the lecture picks it rather than 17 or 21. The reading
reproduces his answer from the same PNG this file reads. That is the check that
licenses everything below.

---

## 1. What this chain transmits, and a correction to the brief

The chain runs motor to countershaft. Everything downstream of the countershaft
is the screw auger, through helical gears, and the counter-rotating feed rolls,
through spur gears. That entire slow-speed side is
`power.auxiliary_power_kW.breakdown_kW.auger_and_feed_rolls`.

| Path | Power | On this chain? |
|---|---:|---|
| Auger and feed rolls, via the countershaft | 0.90 kW | **yes** |
| Rotor grinding, via the V-belt | 4.61 kW | no |
| Classifier fan, via the flat belt | 1.10 kW | no |
| Motor rating, the sum of all three plus margin | 7.50 kW | not a load |

So the transmitted power is **0.90 kW = 1.21 hp**, and with the two gear stages
downstream at 0.97 each the chain must deliver **0.957 kW = 1.28 hp**.

> **The brief is superseded here.** `09-BRIEFS/src/chain.md` line 40 says "10 hp
> is the horsepower this calculation actually runs on, since the motor frame is
> already standardised to that rating." That conflates the motor's **rating**
> with the chain's **transmitted power**. Lecture 5 slide 24 is explicit: it is
> the *transmitted* horsepower that is multiplied by a service factor. Sizing
> this drive at 10 hp would have selected RC 50 on a 5/8 in pitch, about four
> times the chain mass per metre, for a duty of 1.2 hp. Decided 2026-09-09.

The 0.9 kW is itself a blanket allowance whose `WHO_OWNS_THE_REMAINDER` note is
still open in the spec, so both the 1.21 and 1.28 hp figures are carried through
section 3 to show the selection does not turn on the difference.

---

## 2. Design horsepower

### Table 15-1, service factors for power-transmission chain
Lecture 5 slide 25, attributed to Black and Adams. Roller chain columns only;
the silent chain columns are not used because this is a bush roller drive.

| Type of load | Roller, 10 hr/day | Roller, 24 hr/day |
|:---|---:|---:|
| Uniform load, average conditions | 1.0 | 1.2 |
| **Moderate shock** | 1.2 | **1.4** |
| Heavy shock | 1.4 | 1.7 |

**Row, justified not asserted.** The feed end takes lumps of pre-cut GFRP into
a nip, so the load is not uniform. It is also not heavy shock: this chain sits
on the **feed** side, and the rotor's hammer impacts reach a different shaft by
a different path, the V-belt, so they are not transmitted into it. Moderate
shock is the row.

**Column.** `duty.throughput_kg_per_h` is a continuous 200 kg/h process, so
24 hr/day.

$$\text{Design hp} = \text{transmitted hp} \times K_s$$

| Basis | Arithmetic | Design hp |
|---|---|---:|
| 0.9 kW alone | 1.21 x 1.4 | 1.69 |
| With gear losses | 1.28 x 1.4 | **1.80** |

The 1.80 hp figure is carried forward as the conservative one.

---

## 3. Trial chain, Fig. 15-6

**Fig. 15-6, p.306**, "Trial selection of standard roller chains", courtesy
Link-Belt, named on slide 27 and not reproduced in the lecture. Recovered from
`books/Chain_20Tables_20MD2.pdf` p.1 and archived at
`00-COURSE/rendered-tables/chain/fig15-6-trial-selection-p306.png`.

Log-log, equivalent horsepower against rev/min of the small sprocket, one curve
per chain number, with 1, 2 and 3 strand scales on the left axis. Read at
**1760 rev/min** on the single-strand scale:

| Curve | Limit at 1760 rev/min | |
|---|---:|---|
| **RC 25** | **2.61 hp** | lowest curve clearing 1.80 |
| RC 35 | 5.46 hp | |
| RC 40 | 12.64 hp | |

RC 50 and above have already passed their peaks at this speed and are on their
falling, pin-bushing-galling segments, which is why a larger pitch does not
buy more capacity here.

**Trial chain: RC 25, pitch 1/4 in, single strand.** The 1.69 hp figure selects
the same chain, so the choice does not depend on the gear-loss correction.

### Reading the chain number, slide 26

| Chain No. | 25 | 35 | 41 | 40 | 50 | 60 | 80 | 100 | 120 |
|:---|---|---|---|---|---|---|---|---|---|
| Pitch, in | 1/4 | 3/8 | 1/2 | 1/2 | 5/8 | 3/4 | 1 | 1 1/4 | 1 1/2 |

The left digits are the number of eighths of an inch in the pitch. The
right-hand digit is 0 for usual proportion with a roller, 1 for lightweight and
**5 for a rollerless bushing chain**. No. 25 is therefore rollerless. That is
carried to section 8.

---

## 4. Tooth count: the bore check governs, not the horsepower

This is the finding of the element. The small sprocket sits on the motor shaft
and has to be large enough to bore for it with a keyway, and at a 1/4 in pitch
that requirement bites long before the power does.

**Art. 15-8, maximum sprocket bore**, lecture 5 slide 31:

$$T_{min} = \frac{4d}{p} + 5 \quad \text{for pitches to 1 in.}$$

> **Declared outside the course material.** Motor shaft diameter **38 mm**, from
> IEC 60072-1 frame **132M**, which is the frame a 7.5 kW 4-pole machine sits
> in. `params.json` already carries this as `MOTOR_FRAME_NOT_CITED` and
> `OPEN-QUESTIONS` 15. The bore check cannot be done without a shaft diameter
> and this one **governs the answer**, so it is declared here rather than
> buried. If the motor frame is later cited and the shaft differs, this section
> and only this section has to be re-run.

$$T_{min} = \frac{4(1.4961)}{0.25} + 5 = 28.94 \rightarrow 29 \text{ teeth}$$

Inverting it to get the largest shaft each tooth count will take:

| T | $d_{max} = (T-5)p/4$ | | Margin over the 38 mm shaft |
|---:|---:|---|---:|
| 29 | 1.5000 in | 38.10 mm | 0.10 mm |
| **31** | 1.6250 in | 41.27 mm | **3.27 mm** |

29 teeth satisfies the rule, but 0.10 mm is not a margin, it is a coincidence,
and it would be consumed by any real motor whose shaft runs a millimetre over
nominal. **T1 = 31** is selected: the next odd count, which slide 23 prefers so
that a given tooth does not meet the same link every revolution, and it clears
the shaft by 3.27 mm.

Against the lecture's other tooth-count guidance, slides 22 and 23:

| Rule | Value | |
|---|---|---|
| Not fewer than 17 at moderate speed, 21 at high speed | 31 | PASS |
| Preferably not fewer than 24 | 31 | PASS |
| Odd number preferred | 31 | PASS |

### The ratio lands exactly

Checking this was part of the element's job and it is not automatic.

$$T_2 = T_1 \times 4.0 = 124 \text{ teeth} \qquad N_2 = 1760 \times \tfrac{31}{124} = 440.0 \text{ rev/min}$$

Error against the 440 rev/min target: **0.000 percent**. Because the target
ratio is a whole number, any tooth count works and no sprocket had to be
distorted to hit the speed. Had the ratio been 4.3 this section would have had
to trade speed error against tooth count.

### Rated horsepower, Fig. XVI-1

**Fig. XVI-1, p.565**, horsepower ratings of No. 25 (1/4 in) pitch USAS standard
roller chain, single strand. Rows are small-sprocket tooth count, columns are
small-sprocket rev/min.

**1760 rev/min falls between the 1200 and 1800 columns, and 31 teeth falls
between the 30 and 32 rows, so this is a double interpolation.** Bracketing
block, transcribed from the PNG:

| Teeth | 1200 rev/min | 1800 rev/min |
|---:|---:|---:|
| 28 | 1.38 | 1.99 |
| **30** | **1.49** | **2.14** |
| **32** | **1.60** | **2.30** |

On teeth, at 1200 rev/min:

$$1.49 + \tfrac{31-30}{32-30}(1.60 - 1.49) = 1.545 \text{ hp}$$

On teeth, at 1800 rev/min:

$$2.14 + \tfrac{31-30}{32-30}(2.30 - 2.14) = 2.220 \text{ hp}$$

On speed, at 1760 rev/min:

$$1.545 + \tfrac{1760-1200}{1800-1200}(2.220 - 1.545) = \mathbf{2.175 \text{ hp}}$$

**Rated 2.175 hp against design 1.80 hp. PASS, margin 1.21x.** Fig. XVI-1,
31 teeth interpolated.

---

## 5. Geometry, centre distance and chain length

$$D = p \csc\left(\frac{180}{T}\right) \quad \text{slide 7}$$

| | Arithmetic | in | mm |
|---|---|---:|---:|
| $D_1$ | $0.25\csc(180/31)$ | 2.4711 | 62.77 |
| $D_2$ | $0.25\csc(180/124)$ | 9.8687 | 250.66 |

**Average good centre distance**, Faires, slide 10:

$$C_{ave} = D_2 + \frac{D_1}{2} = 9.8687 + \frac{2.4711}{2} = 11.1042 \text{ in} = 282.0 \text{ mm}$$

**Chain length in links**, slide 9:

$$K = \frac{T_1+T_2}{2} + \frac{2C}{p} + \left[\frac{T_2-T_1}{2\pi}\right]^2\frac{p}{C}$$

$$K = 77.5 + 88.834 + 219.08(0.022514) = 171.27 \rightarrow \mathbf{172 \text{ links}}$$

rounded to an even number as the lecture requires, since no offset or hunting
link is wanted here.

**Centre distance back-solved from the even link count**, slide 9:

$$C = \frac{p}{4}\left\{\left[K - \tfrac{T_1+T_2}{2}\right] + \sqrt{\left[K - \tfrac{T_1+T_2}{2}\right]^2 - 8\left[\tfrac{T_2-T_1}{2\pi}\right]^2}\right\} = 11.2013 \text{ in} = 284.5 \text{ mm}$$

Less 2 to 5 mm for initial sag, taking 3 mm:

$$C = 11.0832 \text{ in} = \mathbf{281.5 \text{ mm}} \quad \text{the mounting dimension}$$

$$L = Kp = 172 \times 0.25 = 43.00 \text{ in} = 1092 \text{ mm}$$

**All three centre-distance rules on slide 10 checked, not just the one used:**

| Rule | Requirement | Actual | |
|---|---|---|---|
| 30p to 50p | 7.5 to 12.5 in | 11.20 in | PASS |
| Khurmi, $(D_1+D_2)/2 + 30$ to $50$ mm | at least 187 mm | 285 mm | PASS |
| Arc of contact on the small sprocket | at least 120 deg | 141.4 deg | PASS |

**Chain speed**, slide 8:

$$v = \frac{T_1 p N_1}{12} = \frac{31 \times 0.25 \times 1760}{12} = 1136.7 \text{ fpm} = 5.77 \text{ m/s}$$

against the 2500 fpm economical limit for bush roller chain, slide 17. PASS.

---

## 6. Lubrication class, where the lecture contradicts itself

Lecture 5 gives two rules for the lubrication class and at this drive's speed
they disagree. Both are reported, because taking either silently would be a
claim the source does not support.

**Rule A, slide 28.** Chain-speed caps: Type I to 100 fpm, Type II to 300 fpm,
Type III to 1000 fpm. At 1137 fpm this drive would need **Type IV**, an oil
stream with a pump and a nozzle.

**Rule B, the Appendix XVI staircase.** The rating tables carry a stepped line
dividing Type I, II, III and IV. On **Fig. XVI-1**, rows 28 to 32, the Type I
band ends at the 100 column, Type II runs from 500 to 3000, and Type III begins
at 3500. At 31 teeth and 1760 rev/min this drive is in the **Type II** band,
drip lubrication.

> **Corrected 2026-09-09.** This section previously said the lecture specifies
> lubrication "one step above the Appendix XVI band," and published Type III on
> that basis. **That rule does not exist.** It rested on reading the cell below
> as Type II, and the cell is Type III. The error was found by checking a
> groupmate's returned chain packet against the same table, which is the
> verification loop working exactly as intended. `OPEN-QUESTIONS` 39.

**Which one he actually uses, settled from his own worked answer.** Sample
Problem 1 runs RC 50 at 19 teeth and 1200 rev/min:

$$v = \frac{19 \times 0.625 \times 1200}{12} = 1187.5 \text{ fpm}$$

Rule A caps Type III at 1000 fpm and would demand Type IV. He writes "type III
lubrication satisfactory". On **Fig. XVI-4** the Type II to Type III staircase
for the 17 to 19 tooth block runs **between the 500 and 900 columns**:

| Teeth | 50 | 100 | 300 | 500 | 900 | 1200 | 1500 | 1800 |
|---:|---|---|---|---|---|---|---|---|
| **19** | 0.81 | 1.51 | 4.06 | 6.42 | 10.9 | **14.2** | 16.9 | 12.7 |
| band | I | II | II | II | III | **III** | III | IV |

So 19 teeth at 1200 rev/min is in the **Type III** band, and his stated class
**is the table band read directly**. He does not step up from it, and rule A
plays no part in it.

**Applied as he applies it, the taught method gives Type II for this drive.**

**What this file publishes, and why it is not Type II.** The lecture's two rules
disagree by two full steps here: the table says Type II, the speed cap says
Type IV, and nothing in the course material reconciles them. **Type III, oil
bath or oil slinger, is taken as the middle, and it is declared as a judgement
rather than derived.** Slide 33 requires an enclosed chain case regardless, so
an oil bath costs a sump and an oil level rather than a pump and a nozzle, which
is what makes the conservative side cheap to take.

---

## 7. The jam, which no chain size fixes

The thing this chain drives is the thing that jams. A slug of GFRP bridging the
feed rolls stalls the auger, and when it does the rotor is **already unloaded**,
because the feed has stopped. The V-belt is taking windage only, so the motor's
whole breakdown torque has one place to go.

> **Declared outside the course material.** Motor breakdown torque 2.5x rated,
> IEC 60034-12 design N. Used only in this check, never in the sizing.

| | |
|---|---:|
| Running torque at the motor sprocket | 5.19 N.m |
| Chain rated capacity, 2.175 hp at 1760 rev/min | 8.80 N.m |
| Motor breakdown, 2.5 x 40.7 N.m | 101.75 N.m |
| **Overload on the chain** | **11.6x** |

A chain rated for that would have to carry about 25 hp at 1760 rev/min, which
off Fig. 15-6 is RC 60 or RC 80. Hanging an RC 80 chain on a 0.9 kW feed drive
to survive an event that a shear pin prevents is not conservatism, it is a
design error carrying a large mass penalty.

**A torque limiter is required, and the chain sets its window:**

| | |
|---|---:|
| Must trip above the running torque | > 5.19 N.m |
| Must trip below the chain's capacity | < 8.80 N.m |
| **Set at 0.8 of capacity** | **7.04 N.m at the motor sprocket** |
| Referred to the countershaft, x4 | 28.2 N.m |
| Headroom over running torque | 1.36x |

This is a new requirement on the machine rather than a chain dimension. It is
published to `params.json` and raised as an open question so that the
countershaft design carries it.

---

## 8. No. 25 is rollerless, and this machine makes abrasive dust

The taught method's answer is RC 25 and every check above passes on it. One
thing the method does not ask is what the chain runs **in**.

By the slide 26 rule, No. 25 and No. 35 are both rollerless bushing chains and
**No. 40 is the smallest true roller chain**. Without a roller the bushing
slides on the sprocket tooth instead of rolling on it, and this machine's entire
output is milled glass fibre, which is abrasive and airborne.

The cost of stepping to No. 40 is stated rather than guessed at. From
**Fig. XVI-3, p.567**, at the same 1760 rev/min, interpolated between the 1200
and 1800 columns at 21 teeth:

| | RC 25, selected | RC 40, the alternative |
|---|---:|---:|
| Pitch | 1/4 in | 1/2 in |
| $T_{min}$ from the bore check | 28.94 | 16.97 |
| Teeth used | 31 | 21 |
| Rated hp at 1760 rev/min | 2.175 | 11.46 |
| Margin on 1.80 hp design | 1.21x | 6.4x |
| Chain speed | 1137 fpm | 1540 fpm |
| Small sprocket PD | 63 mm | 85 mm |
| Large sprocket PD | 251 mm | 340 mm |

**RC 25 is what this file publishes**, because it is what the taught method
gives and every check clears. The No. 40 step-up is a design decision, not a
calculation result, so it was recorded with its numbers already worked and
raised as an open question rather than taken here. It would cost a 6.4x
oversized chain and a 340 mm driven sprocket, and would buy a rolling contact
in an abrasive duty.

### 8.1 The decision, taken 2026-09-16: RC 25 stays, and the exposure is a
### stated limitation

`OPEN-QUESTIONS` 32 is closed on three reasons, and the third is the one that
reframes it.

**The procedure is the graded work.** Chain is one of the twelve elements the
course marks, and what it marks is the selection method: the service factor,
the bore check that sets $T_{min}$, the rating table and the interpolation. RC
25 is what that method returns and every check above clears on it. Replacing
the method's answer with a durability preference trades away the thing being
assessed, in the one element where the assessment is the procedure itself.

**The step-up is oversized in the wrong direction.** A 6.4x capacity margin is
not conservatism, it is a chain selected against nothing. It also runs faster,
1540 fpm against 1137, which is the wrong way for an abrasive duty, and the
340 mm driven sprocket moves a feed layout that is already moving for the real
motor (`OPEN-QUESTIONS` 74).

**It is a guarding problem before it is a chain problem.** This is the part the
original question did not ask. The chain does not run in the dust: it runs
inside the enclosure `05-CAD/scripts/guarding.py` builds, on the CLEAN side of
the screen, and the mill's product leaves through the chute and the classifier
duct, not past the chain. What actually protects a rollerless bushing here is
the enclosure, the lubrication class this file already publishes, and an
inspection interval. A roller chain running in the same dust with no enclosure
would be worse than a bushing chain running in a sealed one. Buying a heavier
chain to solve an exposure that guarding solves is paying in the wrong place.

**So it is stated, not designed out.** The paper carries this as a limitation
with the upgrade path named and priced in the table above, which is the same
treatment the 6 mm chamber wall gets at 1.14x (`OPEN-QUESTIONS` 72). If the
enclosure cannot be kept sealed in service, the table above is the retrofit and
it needs no recalculation.

---

## What this publishes and what it asks for

**Publishes to `params.json` `drives.roller_chain`:** chain number, pitch,
strands, both tooth counts, both pitch diameters, centre distance, link count,
chain length, chain speed, transmitted power, service factor, design and rated
horsepower, capacity margin, lubrication class, torque limiter setting, and the
440.0 rev/min output.

**Asks for two decisions, neither of which blocks anything already built:**

1. **The torque limiter**, section 7. A new component on the countershaft, set
   at 7.04 N.m at the motor sprocket. Nobody owns the countershaft yet.
2. ~~**RC 25 or RC 40**, section 8~~ **ANSWERED 2026-09-16 in section 8.1.**
   RC 25 stays: the taught method's answer is the graded work, a 6.4x margin is
   not conservatism, and the abrasion exposure is a guarding problem that the
   enclosure already solves. Carried as a stated limitation with the retrofit
   table priced.

**Declared outside the lectures and Khurmi**, three items and no more: the
38 mm motor shaft (IEC 60072-1 frame 132M), the 0.94 gear-train efficiency, and
the 2.5x motor breakdown torque (IEC 60034-12 design N). The first governs the
answer and is the one to cite properly when `OPEN-QUESTIONS` 15 closes.
