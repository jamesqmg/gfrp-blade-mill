# Sliding-contact bearing: the hammer pivot bushing

Element 9, lecture 9. Written 2026-09-09.
Script: `03-CALCULATIONS/scripts/sliding_bearing.py`. Every number below is
printed by it.

**Who derived this.** Ilio, 2026-09-09. Its predecessor,
`03-CALCULATIONS/journal-bearing.md`, is a **reconciliation** of a packet
returned by Benito on 2 September, not a design: it proved by reductio that
lecture 9's footstep allowable cannot be met by any hammer that reaches a
250 mm swing radius, and stopped there. **This file closes `OPEN-QUESTIONS` 19**,
open since 2026-09-06.

---

## Result

| | |
|---|---|
| Pivot load, steady centrifugal | **9,026 N** per hammer |
| Bearing area, 16 mm pin x 25 mm boss | 400 mm² |
| **Bearing pressure** | **22.57 N/mm²** |
| Allowable basis | Khurmi Ex. 15.5, lever safety valve, **25 N/mm²** |
| FS | **1.11** |
| Pressure while actually sliding | 0.0089 N/mm², **2,528x lower** |
| Bush | 3 mm phosphor bronze in a 32 mm boss |

Eight checks, all passing.

---

## 1. Lecture 9's design values table, and why it does not govern

Slide 44 is an **image** and returns nothing from `pdftotext`. Rendered and
archived at
`00-COURSE/rendered-tables/sliding-bearings/lec9-slide44-design-values-journal-bearings.png`.
It is the table slides 50, 51 and 57 keep calling "from Table", and it is
**verified against the deck's own worked example**: the centrifugal pump rotor
row reads ZN/p = 28 and c/d = 0.0013, which is exactly what the worked example
pulls.

### Design values for journal bearings, lecture 9 slide 44 (SI)

| Machinery | Bearing | p max, N/mm² | Z, kg/m·s | ZN/p | c/d | l/d |
|:---|:---|---:|---:|---:|---:|---:|
| Railway cars | Axle | 3.5 | 0.1 | 7 | 0.001 | 1.8 to 2 |
| Steam turbines | Main | 0.7 to 2 | 0.002 to 0.016 | 14 | 0.001 | 1 to 2 |
| Generators, motors, centrifugal pumps | Rotor | 0.7 to 1.4 | 0.025 | 28 | 0.0013 | 1 to 2 |
| Transmission shafts | Light, fixed | 0.175 | 0.025 to 0.060 | 7 | 0.001 | 2 to 3 |
| Machine tools | Main | 2.1 | 0.04 | 0.14 | 0.001 | 1 to 4 |
| Punching and shearing | Crank pin | 56 | 0.10 | n/a | 0.001 | 1 to 2 |
| Rolling mills | Main | 21 | 0.05 | 1.4 | 0.0015 | 1 to 1.5 |

**Every row is a continuously rotating shaft on an oil film**, and the whole
procedure built on it, ZN/p, c/d, l/d and the Sommerfeld number of slide 45, is
hydrodynamic theory. A hammer pivot has no continuous rotation, no oil film and
no wedge, so none of it applies. The two rows that *look* relevant by pressure,
punching crank pin at 56 and rolling mills at 21, are relevant by accident and
not by mechanism.

Khurmi ch15 p.562 says the governing thing directly: *"the allowable bearing
pressure depends upon the amount of relative motion between the pin and the
lever."* This is source-precedence compliant and not a dodge: the lecture was
consulted first and does not cover this joint.

Slide 44 also names **Table 21-1 p.432 Black and Adams** for English units.
Not needed; this element is SI and that table is not in the course material.
**Do not hunt for it.**

---

## 2. The load

Hammer cg, a 135 mm plate with the pin 15 mm from one end:

$$r_{cg} = 130 + (135/2 - 15) = 182.5 \text{ mm}$$

which reproduces exactly the 182.5 mm radius `flywheel.inertia_kg_m2` already
uses in its own parallel-axis build-up. That is a free cross-check between two
files written eleven days apart.

$$F = m\omega^2 r_{cg} = 0.364 \times 135{,}876 \times 0.1825 = \mathbf{9{,}026 \text{ N}}$$

**No shock factor is applied**, decided 2026-09-06 with a reason rather than by
omission. The hammer's centre of percussion is 81.4 mm from the pivot and it is
struck at the tip, 250 mm, **beyond** it, so the impact reaction at the pivot is
**-0.47 times** the impact force and partly *unloads* the pivot. Khurmi's lever
allowables are quoted against working load, and the working load here is the
steady centrifugal pull. Applying $K_s = 2.5$ on top would count the same event
twice, in the wrong sign.

Each **pin** carries 3 hammers, one per inter-disc gap, so the pin sees
27,078 N in bending across the stack. That is a pin check, not a bearing check,
and it belongs to the rotor assembly.

---

## 3. The joint, built to Khurmi's own lever proportions

Khurmi ch15 p.562, quoted and applied:

| Khurmi | Applied |
|---|---|
| *"the pins are provided with a boss in order to provide sufficient bearing length"* | boss, not a thicker hammer |
| *"the diameter of the boss is taken twice the diameter of pin"* | 2 x 16 = **32 mm** |
| *"provided with a 3 mm thick phosphor bronze bush"* | wall **3 mm**, eye bore 16 + 2(3) = **22 mm** |

**The thicker-hammer route was proven useless before the boss was chosen**, and
that proof is why this is a design and not a preference. With the eye only as
deep as the plate, $p = K_s\rho L w \omega^2 r_{cg}/d_p$ and **thickness cancels
exactly**. No plate thickness satisfies the allowable. See `journal-bearing.md`.

**Bearing length is the one proportion we exceed, and it is declared.** Khurmi:
*"the length of pin is usually taken from 1 to 1.25 times the diameter"*, so 16
to 20 mm. We use **25 mm, 1.56d**. That is consistent with his own sentence
above: the boss exists precisely to buy bearing length beyond what the lever
gives. It fits the 33 mm inter-disc gap with 8 mm of side float.

---

## 4. Bearing pressure, against the right table

$$p = \frac{F}{d_{pin} L} = \frac{9{,}026}{16 \times 25} = \mathbf{22.57 \text{ N/mm}^2}$$

### Khurmi's lever allowables
He gives no table for this. The range is assembled from the values he uses in
worked examples, and **they order themselves by relative motion exactly as
p.562 says they should**:

| Application | Where | $p_b$, N/mm² | Relative motion |
|:---|:---|---:|:---|
| Rocker arm fulcrum and roller pin | Art. 15.14 | 3.5 to 6 | continuous oscillation under load, every engine cycle |
| Lever with roller and pin | Ex. 15.13 | 7 | moderate |
| Bell crank lever | Ex. 15.9 | 8 | moderate |
| Cranked lever, hand operated | Ex. 15.7 | 10 | occasional |
| Foot lever | Ex. 15.8 | 12 | occasional |
| **Link pins** | Fig. 15.27 ex. | **20** | little relative motion |
| **Lever safety valve** | Ex. 15.5 | **25** | essentially none, lifts only to blow off |

| | FS | |
|---|---:|---|
| Against 25, lever safety valve | **1.11** | PASS |
| Against 20, link pins | 0.89 | **FAIL** |

**That is thin and it is not left there.** 1.11 against his highest figure and a
fail against his second highest is a coin toss, which is exactly the objection
`DECISIONS.md` raised when the bearing length was first set.

---

## 5. The resolution: maximum load and maximum motion never coincide

Khurmi's single number folds two different failure modes into one: **crushing**
of the bush, which cares about load, and **wear**, which cares about load times
sliding. In this joint they are separated by the physics, and no single
allowable can express that.

**When does the hammer actually slide on its pin?** Only while swinging out or
back, and it swings out the instant centrifugal force beats gravity:

$$m\omega^2 r_{cg} > mg \quad \Rightarrow \quad \omega > \sqrt{g/r_{cg}} = 7.33 \text{ rad/s} = 70 \text{ rev/min}$$

At that moment $F = 3.57$ N, so $p = 0.0089$ N/mm².

So **all of the swinging happens below 70 rev/min**, which is 2.0 percent of
running speed, at a bearing pressure **2,528 times lower** than the steady
running pressure. Above that speed the hammer is pinned hard against its own
radius and does not move relative to the pin at all.

**And the other direction holds too.** The one event that does move the hammer
at speed is an impact, and the centre-of-percussion result says an impact at the
tip **unloads** the pivot by 0.47x rather than loading it. Maximum motion again
coincides with reduced load.

**So the governing mode at 22.6 N/mm² is crushing, not wear**, and crushing is
the mode Khurmi's lowest figures are not about. His 3.5 to 6 N/mm² rocker arm
oscillates under load every engine cycle; his 25 N/mm² safety valve lever
essentially never moves. Our joint sits at the safety-valve end of that
ordering and is if anything **more static than it**, because a safety valve does
lift.

**The honest statement, and it is what goes in the paper:** at 22.6 N/mm² the
bushing is inside the only allowable in Khurmi's range whose **motion condition
matches this joint**, by 1.11x, and it is far inside the crushing strength of
phosphor bronze, which is the mode that actually applies. It is **not** inside
the allowables for joints that oscillate under load, and it does not need to be.

---

## 6. What would break this, stated so it can be watched

The argument above rests on the hammer **not sliding under load**. Two things
would falsify that, and both are inspectable rather than calculable:

1. A hammer that does not reach its stop, so it floats and rocks under load.
   That is a build and balance question.
2. Feed surges heavy enough to swing hammers back through large angles at
   speed. The centre-of-percussion result bounds the pivot *load* in that
   event but not the *sliding*.

**If either turns out to be real, the fix is bearing length and it is already
sized:**

$$L = \frac{F}{p_b d} = \frac{9026}{20 \times 16} = 28.2 \text{ mm}$$

which reaches the 20 N/mm² link-pin allowable and still fits the 33 mm gap with
4.8 mm of float. So the change is available without touching the pin, the
hammer or the disc pitch. **It is not taken now** because it would spend 3.2 mm
of the float that keeps the hammer from binding, to buy margin against a mode
this joint does not have.

---

## What this publishes and what it closes

**Publishes to `params.json` `rotor`:** pivot load, cg radius, bearing area and
pressure, the allowable basis with its citation, FS, the swing-out speed, the
pressure while sliding, and the bearing length that would be needed against the
stricter allowable.

**Closes `OPEN-QUESTIONS` 19**, which asked for a defensible allowable for this
joint from a named source. The answer is Khurmi Example 15.5 at 25 N/mm², and
the defence is not the number but the **motion condition** behind it.

**Declared outside the lectures and Khurmi:** nothing. Phosphor bronze is
Khurmi's own prescription for this joint.
