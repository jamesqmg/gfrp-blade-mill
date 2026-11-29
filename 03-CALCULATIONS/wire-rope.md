# Wire rope sack hoist

Element 4, lecture 4. Written 2026-09-09.
Script: `03-CALCULATIONS/scripts/wire_rope.py`. Every number below is printed by it.

**Who derived this.** Ilio, whole element, 2026-09-09. The element was
distributed and never returned.

**No rendering was needed.** The deck says "from the Table" on slides 18, 20, 22
and 26 without reproducing any of them, the same pattern as chain slide 27. They
are Khurmi ch20 and extract as clean text, and the lecture's design procedure is
Khurmi's procedure nearly verbatim, so the two are cited together.

---

## Result

| | |
|---|---|
| Rope | **6 x 19**, **6 mm** diameter |
| Selected by | **availability**, not strength |
| Wire diameter / area | 0.378 mm / 13.68 mm² |
| Breaking load | 15,660 N |
| **Sheave** | **360 mm**, 60d |
| Bending load | 1,207 N, **80 percent of the working load** |
| Governing case | **starting**, not normal working |
| FS required / actual | 7 / **8.67** |
| Fastener | regular thimble with clips, 85 percent, **required** |

Ten checks, all passing.

---

## Why the hoist exists

`hoist.sack_mass_kg.WHY_THE_HOIST_IS_NOT_DECORATIVE`: the sack is liftable at
grade and is **not** liftable to 3.0 m, and 25 kg is ISO 11228-1's reference
mass for adult male lifting, so the number is standards-anchored rather than
picked. The rule book names decoration as the failure mode the flywheel
correction already taught us, so that sentence has to survive this file.

---

## 1. Rope type, step 1

### Khurmi Table 20.5, standard designation and applications, p.745

| Designation | Application |
|:---|:---|
| 6 x 7 | standard coarse laid rope: haulage in mines, tramways, power transmission |
| **6 x 19** | **standard hoisting rope**: mines, quarries, cranes, dredges, elevators, tramways |
| 6 x 37 | extra flexible hoisting rope: steel mill ladles, cranes, high speed elevators |
| 8 x 19 | also an extra flexible hoisting rope |

**6 x 19**, and the table names our application in its own words. The
extra-flexible 6 x 37 is for high speed elevators and mill ladles, which a sack
hoist making 8 lifts an hour is not.

**Load.** $W = (25 + 5) \times 9.81 = 294.3$ N. The **5 kg carrier allowance is
declared, not sourced**: a hook and sling. Section 5 tests it.

---

## 2. Design load and rope diameter, steps 2 and 3

### Khurmi Table 20.11, factor of safety for wire ropes, p.747

| Application | FoS | Application | FoS |
|:---|---:|:---|---:|
| Track cables | 4.2 | Derricks | 6 |
| Guys | 3.5 | Haulage ropes | 6 |
| Mine hoists, up to 150 m | 8 | **Small electric and air hoists** | **7** |
| Miscellaneous hoists | 5 | Overhead and gantry cranes | 6 |

Step 2, the lecture's own wording, *"assuming a factor of safety 2 to 2.5 times
the factor of safety given in the Table"*:

$$FoS_{design} = 2.25 \times 7 = 15.75 \qquad W_{design} = 15.75 \times 294.3 = 4{,}635 \text{ N}$$

Step 3, equate the rope's tensile strength to that. Khurmi **Table 20.7**, steel
wire suspension ropes for lifts, elevators and hoists, 6 x 19 on 1250 to
1400 MPa wire: strength = $435d^2$ N.

$$435d^2 = 4{,}635 \quad \Rightarrow \quad d = 3.26 \text{ mm}$$

> **And that is smaller than any rope the table lists.** Table 20.7's nominal
> diameters for 6 x 19 begin at 6 mm: 6, 8, 10, 12, 14, 16, 18, 20, 22, 25.
> So the rope is selected by **availability**, not strength:
> **d = 6 mm**, 1.84x the diameter the strength calculation asks for.

**Why Table 20.7 and not 20.9.** The lecture's own Sample Problem 1 uses the
general-engineering figure for a mine hoist. Table 20.7 names *"lifts, elevators
and hoists"* exactly, and its coefficient is **lower**, 435 d² against 590 d²,
so choosing the application-matched table is also the conservative choice. Worth
saying which way that falls, because matching the application does not always.

---

## 3. Rope properties, step 4

### Khurmi Table 20.10, p.747

| Type of rope | 6 x 8 | 6 x 19 | 6 x 37 | 8 x 19 |
|:---|:---|:---|:---|:---|
| Wire diameter $d_w$ | 0.106 d | **0.063 d** | 0.045 d | 0.050 d |
| Area of rope A | 0.38 d² | **0.38 d²** | 0.38 d² | 0.35 d² |

| | |
|---|---:|
| $d_w = 0.063 \times 6$ | 0.378 mm |
| $A = 0.38 d^2$ | 13.68 mm² |
| Rope weight, 0.0383 d² per m x 4 m | 5.5 N |
| Breaking load, 435 d² | 15,660 N |

---

## 4. The stresses, and bending is the whole problem

### Khurmi Table 20.12, sheave diameters, p.748

| Type | Minimum | Preferred | Uses |
|:---|:---|:---|:---|
| 6 x 7 | 42 d | 72 d | Mines, haulage tramways |
| **6 x 19** | **30 d** | **45 d** | **Hoisting rope** |
| **6 x 19** | **60 d** | **100 d** | Cargo cranes, mine hoists |
| 6 x 19 | 20 d | 30 d | Derricks, dredges, elevators, tramways |
| 6 x 37 | 18 d | 27 d | Cranes, high speed elevators |

**a) Direct.** $W + w = 299.8$ N, $S_d = 21.9$ N/mm².

**b) Bending**, $S_b = E_r d_w / D$ and $W_b = S_b A$, with
$E_r = 84$ kN/mm² for steel ropes. This is where the element is decided, so all
three sheave options are carried:

| Sheave | D | $S_b$ | $W_b$ | $W_b$ as share of working load |
|---|---:|---:|---:|---:|
| 30 d | 180 mm | 176.4 | 2,413 N | 89 percent |
| 45 d | 270 mm | 117.6 | 1,609 N | 84 percent |
| **60 d** | **360 mm** | **88.2** | **1,207 N** | **80 percent** |

**c) Acceleration.** $a = v/t = 0.25/1.0 = 0.25$ m/s² (declared).
$W_a = ((W+w)/g)a = 7.6$ N.

**d) Starting impact**, taut rope so slack $h = 0$, slide 16:
$W_{st} = 2(W+w) = 599.6$ N.

---

## 5. Effective loads and the actual factor of safety, steps 6 and 7

**Sheave adopted: 60d = 360 mm.** Table 20.12's own row for a hoisting rope is
30d minimum, 45d preferred. At 45d the starting case gives FS **7.09** against
the 7 the table requires, which passes by 1 percent and is a coin toss.
Khurmi's own sentence under the table settles it: *"if the space allows, then
the large diameters should be employed which give better and more economical
service."* Space allows, and 60d is a diameter the same table already lists for
6 x 19.

| Condition | Effective load | Actual FS | |
|:---|---:|---:|---|
| Normal working, $S_d + S_b$ | 1,506 N | 10.40 | PASS |
| **Starting, $S_{st} + S_b$** | **1,806 N** | **8.67** | **PASS** |
| Accelerating, $S_d + S_b + S_a$ | 1,514 N | 10.34 | PASS |

against the Table 20.11 requirement of 7.

**The governing case is starting, not normal working**, because the starting
impact doubles the direct load while the bending term stays where it is. That
ordering is worth reporting: a hoist this lightly loaded is limited by the two
things that have nothing to do with the mass being lifted.

**And the declared inputs do not matter**, which is the point of declaring them
and then testing them:

- The 5 kg carrier allowance moves the working load by **3.4 percent**.
- Doubling the hoist speed to 0.5 m/s moves it by **0.51 percent**, because
  $W_a$ is 7.6 N against a 1,207 N bending load.

Neither can change a verdict. **The sheave diameter can, and does.**

---

## 6. The rope end

### Khurmi Table 20.13, efficiencies of rope fasteners, p.749

| Type of fastening | Efficiency |
|:---|---:|
| Wire rope socket with zinc | 100 percent |
| Thimble with four or five wire tucks | 90 percent |
| Special offset thimble with clips | 90 percent |
| **Regular thimble with clips** | **85 percent** |
| Three bolt wire clamps | 75 percent |

> **The fastener is load bearing here, which was not expected.** On an 8.67
> margin it looked like a free choice, and it is not:
>
> | Fastening | Efficiency | FS on the governing starting case | |
> |---|---:|---:|---|
> | Regular thimble with clips | 85% | **7.37** | PASS |
> | Three bolt wire clamps | 75% | 6.50 | **FAIL** |

So three bolt wire clamps are **excluded**, and the cheapest fastening that
works is the regular thimble with clips. That is specified rather than the zinc
socket because it is inspectable and re-makeable on site, and this is a machine
whose hoist rope is a wear item. But it is now a **requirement rather than a
preference, and the drawing has to say so**: the 75 percent option is the one a
workshop reaches for by default.

Khurmi's warning under the same table is carried too: **splices are avoided**,
because a splice costs 25 to 30 percent of ultimate strength, which is more than
the fastener choice above.

---

## What this publishes

**To `params.json` `hoist`:** rope designation and diameter, what selected it,
wire diameter, area, breaking load, sheave diameter and its basis, bending load
and its share, starting impact load, the governing case, required and actual
factor of safety, the required fastener and the excluded one, and the hoist
speed.

**Declared outside the lectures and Khurmi:** two items, both design inputs
rather than sources, and both tested in section 5 and shown unable to change a
verdict. A 5 kg carrier allowance on top of the sack, and a hoisting speed of
0.25 m/s reached in 1 s.
