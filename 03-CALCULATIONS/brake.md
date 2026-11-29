# Band brake, rotor shaft

Element 8, lecture 8. Written 2026-09-09.
Script: `03-CALCULATIONS/scripts/brake.py`. Every number below is printed by it.

**Who derived this.** Ilio, whole element, 2026-09-09. The element was
distributed to Montemayor and never returned. `09-BRIEFS/src/brake.md` is the
record of what was asked, and OQ27 records that the copy he holds carries a
stale blocker.

---

## Result

| | |
|---|---|
| Type | simple band brake, rotor shaft, **slack end on the lever** |
| Braked inertia | **0.63037 kg·m²**, not the rotor's 0.611 |
| Braking torque | **23.24 N·m**, superseding the published 22.5 |
| Drum | **160 mm** diameter, 270° wrap |
| Band | **32 mm** wide x **2 mm** thick steel |
| Lining | powder metal on steel, dry, **not asbestos**. f = 0.4 |
| Tensions | T₁ = 342 N tight, T₂ = 52 N slack |
| Lining pressure | 0.0602 N/mm², 5.0x under Table 24.1 |
| p·v | 1.775 x 10⁶, 1.09x under the recommendation |
| **Actuating force** | **6.5 N**, a light hand pull |
| Heat per stop | 42.8 kJ, drum rises 49 °C |
| Also required | **ISO 14119 locking guard interlock** |

Ten checks, all passing.

---

## 1. The braked inertia is not the rotor inertia

`flywheel.inertia_kg_m2.CAVEAT` asked this file to deal with exactly this, in
terms: 0.611 kg·m² *"excludes the spacer sleeves, the keys and the end nuts,
and excludes the shaft itself. It is therefore a slight underestimate, which is
the conservative direction for a flywheel adequacy argument and the
**unconservative** direction for a braking torque one. `brake.md` should note
that."*

A brake decelerates **everything turning on its shaft**. The 0.611 is the rotor
alone, and it also omits the driven sheave, which is 4.09 kg of cast iron on
this same shaft.

| Contribution | I, kg·m² |
|---|---:|
| Rotor disc stack and 18 hammers, measured off the model | 0.61100 |
| Driven sheave, 4.09 kg cast iron at 125 mm PD | 0.00799 |
| Shaft, 7.63 kg of 45 mm bar | 0.00193 |
| 3 spacer sleeves, 0.58 kg each | 0.00152 |
| Brake drum this file adds, 1.75 kg: rim at its mean radius, web and hub as an annulus from the 40 mm bolt circle | 0.00794 |
| **Braked inertia** | **0.63037** |

That is **1.032x** the rotor alone, so the published torque was 3.2 percent
light. Keys and end nuts are neglected because they sit at small radius inside
the sleeve envelope already counted.

---

## 2. Braking torque, re-derived

$$T = \frac{I\omega}{t} = \frac{0.63037 \times 368.61}{10} = \mathbf{23.24 \text{ N·m}}$$

superseding `brake.braking_torque_Nm` = 22.5 N·m, which used the rotor inertia
alone.

**The SPEC 45 anchor survives, and that is the thing to check rather than the
number.** `target_stopping_time_s` justifies the 10 s stop on the ground that
the brake comes out "about as strong as the drive":

| | Ratio to the 20.35 N·m running torque |
|---|---:|
| At the old 22.5 N·m | 1.11x |
| **At the corrected 23.24 N·m** | **1.14x** |

So the sentence that defends the 10 s stop does not change. A 5 s stop would
need 46.5 N·m, 2.3x the drive, and buys nothing unless the guard opens sooner.

---

## 3. Lining, and why it is not asbestos

### Khurmi Table 24.1, p.887
Lecture 7 slide 8 is the same table and is an image; Khurmi carries it as clean
text. `clutch.md` already uses this table, so the two elements agree by
construction rather than by coincidence.

| Material of friction surfaces | Condition | f | T max, °C | p max, N/mm² |
|:---|:---|---:|---:|---:|
| Cast iron on cast iron or steel | dry | 0.15 to 0.20 | 250 to 300 | 0.25 to 0.4 |
| Pressed asbestos on cast iron or steel | dry | 0.3 | 150 to 250 | 0.2 to 0.3 |
| **Powder metal on cast iron or steel** | **dry** | **0.4** | **550** | **0.3** |
| Powder metal on cast iron or steel | in oil | 0.1 | 550 | 0.8 |

**Powder metal on steel, dry.** Three reasons, and the first is not an
engineering one:

1. **Asbestos is not specified.** Sample Problem 6 lines its band with asbestos
   fabric and Table 24.1 carries the row, but asbestos is prohibited in most
   jurisdictions and this machine exists to process a waste stream.
   Specifying a banned carcinogen in a recycling machine would be indefensible
   in section C11. **Declared as a departure from the lecture's own worked
   example.**
2. It is the highest f among the dry rows, and f reduces band tension,
   actuating force and p·v together.
3. `clutch.md` already specifies this material, so the machine carries one
   friction material and one spare rather than two.

For comparison, lecture 8 slide 8's permissible lining temperatures: leather,
fibre and wood 65 to 70 °C; asbestos and metal slightly lubricated 90 to
105 °C; automobile asbestos block lining 180 to 225 °C. Table 24.1 gives this
row **550 °C**, and section 6 uses that.

---

## 4. Drum and band width, governed by p·v

### Recommended values of p·v, lecture 8 slide 13
Units N·m/m² of projected area per second. The slide is an **image**; archived
at `00-COURSE/rendered-tables/brakes/lec8-slide13-recommended-pv-values.png`.

| S.No. | Type of service | Recommended p·v |
|---|:---|---:|
| 1 | Continuous application of load as in lowering operations, poor dissipation of heat | 0.98 x 10⁶ |
| **2** | **Intermittent application of load with comparatively long periods of rest, poor dissipation of heat** | **1.93 x 10⁶** |
| 3 | Continuous application of load and good dissipation of heat as in an oil bath | 2.9 x 10⁶ |

**Row 2.** This brake is applied to stop the machine and then released, and the
machine runs continuously between stops, so the duty is intermittent with long
rests. The band is in open air on a dusty mill, which is poor dissipation, not
an oil bath.

**The algebra picks the drum** rather than a diameter being assumed and then
checked. Substituting $R_N = T_B/(fr)$, $A = r\theta w$ and $v = \omega r$ into
$p \cdot v$, the radius cancels to first order:

$$p \cdot v = \frac{T_B \omega}{f \theta w r} \qquad \Rightarrow \qquad wr \geq \frac{T_B \omega}{f \theta \, (pv)_{allow}}$$

$$wr \geq \frac{23.24 \times 368.61}{0.4 \times 4.7124 \times 1.93\times10^6} = 2354 \text{ mm}^2$$

So **p·v falls as the drum grows**, which inverts the usual intuition that a
faster rim is worse. Selecting:

- **D = 160 mm**, just above the 133.4 mm driven sheave OD it sits beside, so
  the drum adds no new radial envelope to the drive end.
- **w ≥ 29.4 mm** at that diameter, so **w = 32 mm**, against the lecture's
  100 mm ceiling for drums under 1 m. PASS.

---

## 5. Tensions, band section and actuating force

$$\frac{T_1}{T_2} = e^{f\theta} = e^{0.4 \times 4.7124} = 6.5861$$

$$T_B = (T_1 - T_2)r \quad \Rightarrow \quad T_1 - T_2 = \frac{23.24}{0.080} = 290.5 \text{ N}$$

$$T_2 = 52.0 \text{ N (slack)} \qquad T_1 = 342.5 \text{ N (tight)}$$

**Band section**, slide 48. The empirical thickness is $t = 0.005d = 0.80$ mm;
**2 mm is used**, 2.5x the empirical figure and a handleable section.

$$\sigma = \frac{T_1}{wt} = \frac{342.5}{32 \times 2} = 5.35 \text{ MPa}$$

against the 50 MPa of Sample Problem 6. **PASS, 9.3x.**

**Lining pressure and p·v, the checks that actually bind:**

| | |
|---|---:|
| $R_N = (T_1-T_2)/f$ | 726.1 N |
| Contact arc $r\theta$ | 377.0 mm |
| Contact area | 12,064 mm² |
| $p = R_N/A$ | 0.0602 N/mm², **5.0x** under Table 24.1's 0.3 |
| $v = \omega r$ | 29.49 m/s |
| $p \cdot v$ | 1.775 x 10⁶, **1.09x** under the recommendation |

> **That 1.09x is the tightest margin in this element, and it is tighter than it
> needs to be**, because $v$ is taken at full rotor speed. The rim decelerates
> linearly to rest during the stop, so the mean rim speed over a stop is
> 14.74 m/s and the mean p·v is 8.88 x 10⁵, which is **2.2x** under the limit.
> The initial value is reported as governing because wear is worst at first
> contact, when the band is cold and the rim is fastest.

**Actuating force.** The **slack** end goes on the lever, which is the
self-energising arrangement of slide 46: $P\ell = T_2 b$, not $T_1 b$. With
$b = 50$ mm and $\ell = 400$ mm:

$$P = \frac{T_2 b}{\ell} = \frac{52.0 \times 50}{400} = \mathbf{6.5 \text{ N}}$$

Attaching the tight end instead would need 43 N, **6.6x more**, for the same
braking torque. That factor *is* the self-energising, and it is why
`brake.type.source` chose a band over a block.

6.5 N is a light hand pull, so this brake is operable directly by lever with no
servo. It also means the design is governed by **wear, not force**, which is
exactly what slide 12 says to expect: *"in preliminary design analysis, the
product pv is considered in place of temperature rise."*

---

## 6. Heat

$$H_g = E_K = \tfrac{1}{2}I\omega^2 = \tfrac{1}{2}(0.63037)(368.61)^2 = \mathbf{42.8 \text{ kJ}}$$

There is no $E_P$ term: the rotor is horizontal and nothing is lowered. Cross
checks against `flywheel.stored_energy_kJ` = 41.5 kJ, which is the same
quantity on the rotor alone; the difference is the sheave, shaft, sleeves and
drum from section 1.

$$\Delta t = \frac{H_g}{mc}$$

| Assumption | Δt |
|---|---:|
| All the heat into the 1.75 kg drum | **49 °C** |
| Slide 12's 25 percent shed immediately | 37 °C |

against the lining's 550 °C ceiling. **PASS, 11.2x.**

**The bound is taken on the drum alone and that is deliberate.** Slide 12 says
the remaining heat is absorbed by the brake *drum*, so the band and the shaft
are excluded even though both take some. Excluding them is the conservative
direction.

**One stop is not the duty that would break this.** Repeated stopping is, and
this machine runs continuously: `duty.throughput_kg_per_h` is a 200 kg/h
process, so stops are occasional and the drum is cold at each one. It would
take **11 consecutive stops with no cooling at all** to reach the lining
ceiling.

---

## 7. The interlock, which is part of this decision and not a separate one

`brake.target_stopping_time_s.GUARD_INTERLOCK_DEPENDENCY` requires this file to
state it, and it is the safety argument the whole element exists to support.

A 10 s stop is only defensible with a **locking** guard interlock to ISO 14119,
not a plain position switch. A plain switch lets the guard open the moment it
is released, and for most of those 10 s the rotor is still turning fast: at
half the stopping time it is still at 1760 rev/min, a tip speed of 46 m/s.
**The brake time and the interlock type are one decision, not two.**

The brake is what makes the machine safe to open at all. Unbraked, 43 kJ of
stored energy coasts down on bearing friction and windage alone.

---

## What this publishes and what it changes

**Publishes to `params.json` `brake`:** braked inertia, corrected braking
torque, drum diameter, band width and thickness, wrap angle, lining and its
friction coefficient, both tensions, normal force, lining pressure, rim
velocity, p·v, actuating force, lever geometry, heat per stop, drum temperature
rise and mass, and the interlock requirement.

**Changes one published number.** `brake.braking_torque_Nm` moves 22.5 to
23.24 N·m because the braked inertia is 0.63037 rather than 0.611
(23.10 until 2026-09-26, when the drum's inertia was corrected from the rim
alone to rim, web and hub; study T1 found it, OPEN-QUESTIONS 85). Nothing
downstream breaks: the SPEC 45 anchor holds at 1.14x the running torque, and
the only consumer of the old figure was this file.

**Publishes back to `shafting.md` as a check it is owed:** a 1.75 kg drum of
160 mm diameter now sits in the overhang between the driven sheave and bearing
A. Its mass and station were not in the shaft's load case, and although it is
small beside the 4.09 kg sheave already there, the shaft calculation should
confirm rather than assume that.

**Declared outside the lectures and Khurmi:** one item, the refusal to specify
asbestos, which is a departure from the lecture's own worked example and is
argued in section 3.
