# Pulleys, the two V-sheave bodies

Element 2, lecture 2 and Khurmi ch19. Written 2026-09-09.
Script: `03-CALCULATIONS/scripts/pulleys.py`. Every number below is printed by it.

**Who derived this.** Ilio, whole element, 2026-09-09. Never distributed.

`v-belt.md` closed the **drive** on 2026-08-27: section B, 3 belts, 250 and
125 mm pitch diameters, 34 degree grooves, 63 mm face, 485 mm centres. Nothing
about the sheave **bodies** was designed. That is this file: rim, web, arms,
hub, mass and inertia.

---

## Result

| | Driver, 250 mm | Driven, 125 mm |
|---|---|---|
| Construction | **cup, solid web one end, no arms** | **solid disc**, Khurmi under-200 rule |
| Rim thickness | **14 mm**, set by the clutch | grooved band only |
| Web thickness | 12 mm | full 63 mm face |
| Hub OD x length | 76 x 60 mm | 90 x 63 mm |
| Mass | **10.95 kg** | 4.47 kg (4.09 measured) |
| **Inertia** | **0.10671 kg·m²** | 0.00983 kg·m² |
| Material | cast iron, checked at rim speed | same |

Nine checks, all passing.

---

## 1. Rim thickness, and which rule governs

**Khurmi ch19 p.719:** $t = D/300 + 2$ mm to $D/200 + 3$ mm for a single belt.

| | D | t by Khurmi |
|---|---:|---|
| Driver | 250 mm | 2.83 to 4.25 mm |
| Driven | 125 mm | 2.42 to 3.63 mm |

**The driver sheave ignores that range, and the reason is the clutch.** Groove
roots sit at R = 114 mm and the clutch drum bore is R = 100 mm, so the rim is
**14 mm**, which is 3.3x the top of Khurmi's range.

That is not over-design. Khurmi's rule is for a flat pulley rim carrying belt
tension alone; this rim is also the friction drum of a centrifugal clutch, and
`clutch.sheave_rim_thickness_required_mm` calls it *"a requirement ON
pulleys.md, not a value FROM it."* Accepted as a given and recorded as a
**declared departure** rather than a silent one.

**The driven sheave has no room for a rim rule at all.** Groove roots sit at
R = 51.5 mm on a 45 mm shaft, so the whole body from bore to groove root is
29 mm of radius. Section 2 shows Khurmi's own hub rule consumes most of it.

---

## 2. Hubs, where Khurmi's formula fights his own cap

Khurmi ch19 p.721: $d_1 = 1.5d + 25$ mm, **but not more than $2d$**.

> **Those two rules cross at d = 50 mm, and both our shafts are under it.**
> $1.5d + 25 \leq 2d$ requires $d \geq 50$ mm. So for every shaft in this
> machine the **cap governs and the formula overshoots.** Worth stating,
> because taking the formula on its own gives a hub Khurmi's own sentence
> forbids.

| | d | Formula | Cap 2d | Adopted | Governs |
|---|---:|---:|---:|---:|---|
| Driver | 38 | 82.0 | 76 | **76 mm** | cap |
| Driven | 45 | 92.5 | 90 | **90 mm** | cap |

Hub length $L = (\pi/2)d$, bounded to $[2B/3, B]$ = [42, 63] mm:
driver 59.7 → **60 mm**; driven 70.7 → **63 mm** (capped at the face width).

**And on the driven sheave that cap nearly eats the sheave.** Hub OD 90 mm
against a groove root diameter of 103 mm leaves **6.5 mm of radius** between
them. The driven sheave is essentially a hub with grooves cut in its outside,
and that is a consequence of `v-belt.md`: 125 mm is the **section-B minimum**
pitch diameter, so this is the smallest sheave the belt allows on the largest
shaft the rotor needs.

---

## 3. Arms, computed and then declared unbuildable

Khurmi's rule: 4 arms for D 200 to 600 mm, 6 for 600 to 1500, and *"pulleys
less than 200 mm diameter are made with solid disc instead of arms."*

- **Driven, D = 125 mm** → under 200, so a solid disc **by the rule itself**.
- **Driver, D = 250 mm** → the rule says 4 arms.

**The arms are sized anyway**, because a departure has to be shown to be a
departure and not an omission. Khurmi Example 19.1's method, with only **half
the arms transmitting at any time**:

$$M = \frac{2T}{n} = \frac{2(40.7)}{4} = 20.35 \text{ N·m}$$

$$Z = \frac{\pi}{32}b_1a_1^2 \text{ with } a_1 = 2b_1 \quad \Rightarrow \quad Z = \frac{\pi}{8}b_1^3$$

At $\sigma_b = 15$ MPa (Example 19.1, cast iron): $b_1 = 15.1$ mm,
$a_1 = 30.2$ mm.

**And that is why they cannot be built.** Four elliptical arms 15 x 30 mm have
to run from the 76 mm hub out to the rim, through exactly the annulus the
clutch shoes swing in: `clutch.shoe_width_mm` is 36.4 mm and the shoes sweep
the full bore out to R = 100 mm. **Arms and shoes cannot occupy the same
space.**

**So the driver sheave is a cup:** a 12 mm web closing one end, an open bore
for the clutch, no arms. Declared as a departure from Khurmi, forced by a
component closed on 2026-08-29. The web is checked in torsional shear rather
than by the arm rule, since it is continuous:

$$\tau = \frac{T}{2\pi r^2 t} = 0.374 \text{ MPa}$$

against the same 15 MPa, so **40x inside it**. A continuous web is not a
marginal substitute for four arms, it is a far stiffer one.

---

## 4. Cast iron at these rim speeds

`flywheel.md` ruled cast iron **out** for the rotor on exactly this relation, so
the same check is owed here rather than assumed to pass. Lecture 6 slide 17:
$S_t = \rho v^2$.

| | OD | Speed | v | $S_t$ | vs 6 MPa |
|---|---:|---:|---:|---:|---|
| Driver | 258.4 mm | 1760 rev/min | 23.81 m/s | 4.08 MPa | **1.47x** |
| Driven | 133.4 mm | 3520 rev/min | 24.59 m/s | 4.35 MPa | **1.38x** |

against the 6 MPa cast iron working stress of Khurmi Example 22.5.

**Both pass, and both are closer than they look.** That is the same arithmetic
that killed cast iron for the rotor, where the tip runs 92.15 m/s and $S_t$
would be 61 MPa. Cast iron is a perfectly good sheave material at 24 m/s and an
impossible rotor material at 92 m/s, and stating both together is what makes
the flywheel's material argument read as a calculation rather than a
preference.

---

## 5. Mass and inertia, which is what `clutch.md` is waiting for

**Driver sheave, built as a cup:**

| Part | Mass | I |
|---|---:|---:|
| Clutch drum rim, R 100 to 114 mm, 63 wide | 4.270 kg | 0.04910 |
| Grooved band, R 114 to 129.2 mm, 55% metal | 2.897 kg | 0.04301 |
| Web, R 38 to 100 mm, 12 thick | 2.323 kg | 0.01329 |
| Hub, R 19 to 38 mm, 60 long | 1.464 kg | 0.00132 |
| **Total** | **10.95 kg** | **0.10671 kg·m²** |

> **And it exceeds the bound `clutch.md` put on it, in the direction a disc
> approximation always gets wrong.**
>
> | | |
> |---|---:|
> | `clutch.md`'s bound, "12 kg cast iron sheave as a **disc**" | 0.094 kg·m² |
> | This file, the real cup geometry | **0.1067 kg·m²**, **14 percent over** |
> | And the cup is **lighter**, 10.95 kg against the 12 assumed | |
>
> **A disc puts mass at the centre; a cup puts it at the rim.** Halving the
> mass and moving it outward *raises* inertia, so "bound it as a disc" is not
> conservative for any rim-heavy part.

**Does it change the clutch's verdict?** No, and here is the arithmetic rather
than an assurance:

| | I, kg·m² |
|---|---:|
| `clutch.referred_inertia_kg_m2`, everything from the sheave onward | 2.476 |
| Plus the driver sheave, directly on the clutch shaft | 0.107 |
| Total on the clutch shaft | **2.583** |

The sheave is **4.1 percent** of it, against the 3.7 percent `clutch.md`
assumed. Slip time and heat per engagement both scale linearly with inertia, so
both move by that same 4.1 percent and no check flips.

**Driven sheave**, a near-solid disc by the under-200 rule:

| Part | Mass | I |
|---|---:|---:|
| Grooved band, R 51.5 to 66.7 mm, 55% metal | 1.408 kg | 0.00500 |
| Web, R 45 to 51.5 mm, full 63 width | 0.894 kg | 0.00209 |
| Hub, R 22.5 to 45 mm, 63 long | 2.164 kg | 0.00274 |
| **Total** | **4.466 kg** | **0.00983 kg·m²** |

against **4.09 kg measured** off the generated STEP: **+9 percent**. The two
agree to within the groove-fill estimate, which is the only soft number in the
build-up, so the proportions and the model confirm each other rather than one
being asserted.

Its inertia **as a disc**, which `clutch.py` and `brake.py` both use, is
0.00799 kg·m², **23 percent low** against the real 0.00983. Same lesson,
smaller number: on the brake's braked inertia that is a 0.3 percent effect,
which changes nothing.

---

## What this publishes and what it closes

**Publishes to `params.json` `vbelt`:** construction of both sheaves, rim and
web thicknesses, both hub diameters and lengths, both masses, both inertias,
material, and the fact that neither sheave has arms.

**Closes the bound `clutch.md` left open**, at 0.10671 rather than 0.094, and
shows the clutch verdict survives it.

**Carries one lesson worth reusing:** a disc approximation understates the
inertia of any rim-heavy part. It is used in two other closed files and is
checked in both here.

**Declared outside the lectures and Khurmi:** nothing. Two **departures** from
Khurmi are declared in place, both forced by parts already closed: the driver
sheave gets no arms, and both hubs take Khurmi's 2d cap rather than his formula.
