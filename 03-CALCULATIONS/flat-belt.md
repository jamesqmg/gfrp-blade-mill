# Flat belt drive, motor to classifier fan

Element 14, lecture 1. Written 2026-09-09.
Script: `03-CALCULATIONS/scripts/flat_belt.py`. Every number below is printed by it.

**SI throughout**, which is lecture 1's own basis. The chain element is the only
English-unit file in this project.

**Who derived this.** Ilio, whole element, 2026-09-09. No returned packet covers
it. The element brief `09-BRIEFS/src/flat-belt.md` was never worked by a
groupmate, and its method is followed rather than superseded.

---

## Result

| | |
|---|---|
| **SPEC 36, cut size** | **60 micron**, computed, not chosen |
| Classifying air velocity | 0.1266 m/s, geometric mean of the band |
| Classifier throat | **763 mm** diameter, 0.4570 m2, **loading-governed** |
| Air flow | 0.0579 m3/s |
| Fan duty, derived | 0.332 kW against the **1.1 kW** allocated, 3.3x margin |
| Pulleys | motor **224 mm**, fan **140 mm** |
| Belt speed | **20.64 m/s**, inside lecture 1's efficient band |
| Belt | **40 mm wide x 5 mm thick** leather, 2174 mm long |
| Centre distance | 800 mm |
| Tensions | F1 102.50 N, F2 41.22 N, F_C 85.22 N |
| Achieved fan speed | **2760 rev/min** against a 2900 target, 4.8 percent low |
| Bearing load handed on | 143.5 N, onto the **motor** shaft |

Fourteen checks, all passing. **This is element 14 of 14 and it closes the
calculation set.**

---

## 0. This element was never blocked on SPEC 36, and that cost four days

`SPRINT-PLAN.md` carried one line as the last blocker in the project:

> Flat belt | **SPEC 36, air classifier cut size** | A genuine design decision,
> open for weeks. Blocks the classifier, the flat belt, and part of the machine's
> story, and is now the **only** thing blocking any calculation element.

**The brief names a different row.** `09-BRIEFS/src/flat-belt.md`, its own
KNOWN BLOCKER box, says:

> The split between coarse and fine product is set by the screen aperture,
> **SPEC 35**, which is still PENDING on the shared sheet.

| Row | What it is | Set |
|---|---|---|
| SPEC 35 | Screen aperture, 8 mm | **2026-09-05** |
| SPEC 37 | Classifier fan power, 1.1 kW | **2026-09-05** |
| SPEC 36 | Cut size | **an OUTPUT of this file** |

Both real prerequisites landed on 5 September. SPEC 36 is not an input to this
calculation at all: it is what part A produces. The element has been writable
since 5 September and the project spent four days believing it was blocked,
because the blocker was recorded against the wrong row and nobody re-read the
brief to check.

**The lesson is cheap and worth taking.** A blocker is a claim like any other,
and it decays. This one was never verified against the document that raised it.

---

## 1. The classifying band, and why the denser particle rises

The classifier separates by how each fraction behaves in rising air. This is
fluid mechanics, not lecture 1, and it is **declared as an outside source**.
Every coefficient below comes from the brief's own section 05 table.

| Quantity | Value | Source |
|---|---:|---|
| Air density $\rho_a$ | 1.2 kg/m3 | Standard atmospheric air |
| Air viscosity $\mu_a$ | 1.8e-5 Pa.s | Standard air, about 20 degC |
| Resin density $\rho_p$ | 1200 kg/m3 | Thermoset polyester matrix |
| E-glass density $\rho_f$ | 2550 kg/m3 | Standard E-glass property |
| Fibre fragment | 15 micron dia x 500 micron | Smallest piece worth keeping |
| Powder grain | 75 micron | Largest grain worth rejecting |
| Dynamic shape factor $\chi$ | 3.0 | Hinds, *Aerosol Technology* |

Stokes settling, with the Reynolds number checked after each one:

$$v_t = \frac{g\,d^{2}(\rho_p-\rho_a)}{18\,\mu_a} \qquad Re = \frac{\rho_a v_t d}{\mu_a}$$

**The fibre fragment** is a slender cylinder, so it is first reduced to the
sphere of equal volume and then corrected upward for shape, because an
elongated particle drags more per unit weight than a sphere of the same volume:

$$d_{ve}=\left(\frac{6V}{\pi}\right)^{1/3}=55.26\ \mu\text{m} \qquad v_{t}=\frac{0.2357}{\chi}=\mathbf{0.0786\ \text{m/s}},\ Re=0.289$$

**The resin grain**, compact, applied directly:

$$v_{t}=\mathbf{0.2042\ \text{m/s}},\qquad Re=1.021$$

> **This inversion is the entire mechanism.** Glass is **2.1x denser** than the
> resin and the fibre still settles **2.6x slower**, because its shape drags
> harder than its weight falls. That is what lets one air stream carry fibre
> over while powder drops out, and it is the sentence worth putting in the paper.

$$0.0786 < v_{air} < 0.2042 \ \text{m/s}$$

The classifying velocity is taken as the **geometric mean**, which is the choice
that gives equal *ratio* margin on both sides rather than equal arithmetic
distance:

$$v_{air}=\sqrt{0.0786\times0.2042}=\mathbf{0.1266\ \text{m/s}} \qquad \text{1.61x clear of each}$$

---

## 2. SPEC 36 is a result, not a decision

This is the finding of the element. SPEC 36 sat open for weeks as a design
decision waiting on a design lead. **It is not one.** The cut is fixed the moment
the two bracketing particles are named, because it is simply the compact grain
whose terminal velocity equals the classifying velocity:

$$d_{50}=\sqrt{\frac{18\,\mu_a\,v_{air}}{g(\rho_p-\rho_a)}}=\sqrt{\frac{18(1.8\times10^{-5})(0.1266)}{9.81(1198.8)}}=59.1\ \mu\text{m}$$

$$Re = 0.499 \quad \text{so Stokes is valid AT the cut, and the derivation is self consistent}$$

**Published as SPEC 36 = 60 micron.** Both bracketing particles also return
$Re < 1.1$, so no drag correlation outside Stokes is needed anywhere in the
chain, which is checked rather than assumed.

60 micron is also a real **product** boundary and not only a hydrodynamic one.
Below it the material is resin dust competing with commercial mineral filler;
above it the fraction still carries fibre with usable aspect ratio, which is the
liberation objective the whole machine is built around. It is verifiable by
sieve, which a number read off a chart would not be.

---

## 3. The throat is loading-governed, and that is the check most versions miss

Feed is 200 kg/h. Taking a **25 percent** fines fraction, stated rather than
buried, 50 kg/h reports to the fine cut.

**Criterion A, velocity.** Any throat passes the classifying velocity, so on its
own this sizes nothing. On the brief's 200 mm trial throat, $Q$ = 0.00398 m3/s.

**Criterion B, loading.** An elutriator only separates while the suspension stays
dilute. Once particles interfere the cut degrades regardless of how well the
velocity was chosen. Holding 0.20 kg solids per kg of air:

| | |
|---|---:|
| Air mass flow | 0.0694 kg/s |
| Volume flow | 0.0579 m3/s |
| Area | 0.4570 m2 |
| **Diameter** | **763 mm** |

**Loading governs by a factor of 15 on area.** The 200 mm trial throat would run
at **2.9 kg/kg**, fifteen times too dense to classify at all. A calculation that
sized this throat on velocity alone would have produced a classifier that cannot
separate, and every number in it would have looked reasonable.

> **Recommendation, recorded rather than taken.** A 763 mm column is large beside
> a 500 mm rotor. A zig-zag or multi-pass classifier reaches the same cut in a
> smaller footprint by staging the separation instead of doing it in one pass.
> That is a device choice, not a calculation result, so it goes to
> `OPEN-QUESTIONS` rather than being decided here.

---

## 4. Fan duty, and why the belt is not sized on it

$$P_{air}=Q\,\Delta p = 0.0579\times3000 = 173.6\ \text{W} \qquad P_{fan}=\frac{P_{air}}{\eta_{fan}\eta_{mech}}=\frac{173.6}{0.55\times0.95}=\mathbf{332\ \text{W}}$$

**Derived 0.332 kW against SPEC 37's published 1.1 kW, a 3.3x allocation.**

The belt is sized on **SPEC 37, not on the derived figure**, and the reason is
which of the two carries load. The derived number rests on a 3 kPa pressure
allowance, two efficiencies, a fines fraction and a loading limit, none of which
is measured. SPEC 37 is the power budget's own allocation and is what the 7.5 kW
motor was sized carrying. Sizing the belt below it would make the belt the
weakest link in a budget that already balances. The derived figure is reported
as **margin**, not substituted, and the spare 0.77 kW stays in the auxiliary
allowance rather than being reclaimed.

$$P_{design}=1.1\ \text{kW}\times1.15=\mathbf{1265\ \text{W}}$$

---

## 5. The pulley pair, chosen for belt speed

**Lecture 1 slide 11** gives 20 to 22.5 m/s as the efficient band. Rather than
pick a pulley and check the speed afterwards, every standard pair was searched
for those that land **inside** the band, and the pair closest to the SPEC 27
target was taken.

$$v=\frac{\pi D_1 N_1}{60} \qquad \frac{N_2}{N_1}=\frac{D_1}{D_2} \quad \text{slide 27}$$

| | |
|---|---:|
| Motor pulley $D_1$, the **larger** on a step up | 224 mm |
| Fan pulley $D_2$, the **smaller** | 140 mm |
| Belt speed | **20.64 m/s**, in band |
| Ratio | 1.600 |
| Fan speed, no slip | 2816 rev/min |
| Fan speed, 2 percent slip, slides 29 to 31 | **2760 rev/min** |

$$\frac{N_2}{N_1}=\frac{D_1}{D_2}\left(1-\frac{s}{100}\right)$$

**Achieved 2760 against the 2900 target, 4.8 percent low.** Reported as achieved
rather than forced to fit, the same way the V-belt reported 3520 against a 3600
target once real sheaves were substituted.

---

## 6. Wrap, tensions and the belt section

$$\alpha=\sin^{-1}\!\left(\frac{D_1-D_2}{2C}\right)=3.008^\circ \qquad \theta_{small}=180-2\alpha=\mathbf{173.98^\circ}$$

**Lecture 1 slide 35 is explicit that the smaller pulley governs**, because it
has less wrap and therefore less grip. Here the smaller pulley is the **fan**
pulley, since a step up forces the faster shaft onto the smaller diameter.
Using the motor pulley's 186 degrees instead would overstate the grip.

$$\frac{F_1}{F_2}=e^{f\theta_1}=e^{0.30\times3.0365}=2.4867 \qquad F_1-F_2=\frac{P}{v}=\frac{1265}{20.64}=61.28\ \text{N}$$

$$F_2=41.22\ \text{N} \qquad F_1=\mathbf{102.50\ \text{N}}$$

$f$ = 0.30, lecture 1 slide 12 and the value used across his own sample problems.
Barth's relation returns about 0.51 at this speed; the lower, lecture-consistent
figure is used and the difference is noted rather than taken as free margin.

**Belt speed exceeds 10 m/s so centrifugal tension is carried**, slides 41 to 44.
With $F_C=\rho b t v^2$ the width solves directly:

$$b=\frac{F_1}{t(\sigma-\rho v^{2})}$$

**Standard sections, lecture 1 slide 13.** Every thickness class was solved, not
just the one taken:

| $t$, mm | $b$ required, mm | Table width range | Nearest standard | |
|---:|---:|---|---:|---|
| **5** | **15.5** | 35 to 63 | **40** | **SELECTED** |
| 6.5 | 11.9 | 50 to 140 | 50 | |
| 8 | 9.7 | 90 to 224 | 90 | |
| 10 | 7.7 | 125 to 400 | 125 | |
| 12 | 6.5 | 250 to 600 | 250 | |

$\rho v^2$ = 0.426 MPa, which is **24 percent of the 1.75 MPa allowable eaten by
centrifugal tension before any power is transmitted**. That is what the efficient
speed band costs, and it is the reason the band is a guideline rather than a rule.

> **The belt is section-governed, not stress-governed.** Stress asks for 15.5 mm
> and the narrowest standard width at 5 mm thickness is 35 mm. The selected 40 mm
> belt is **2.6x wider than strength requires**. On a drive this light that is the
> expected outcome, and it is worth stating rather than presenting the rounded
> width as though it were a design result.

---

## 7. Closing geometry, and the load this element hands on

| | Arithmetic | |
|---|---|---:|
| Belt mass per metre | $\rho b t$ | 0.2000 kg/m |
| Centrifugal tension | $m v^2$ | 85.22 N |
| Max tight side | $F_1+F_C$ | 187.72 N |
| Actual max stress | $F_{T1}/bt$ | **0.939 MPa** against 1.75 allowable, **1.86x** |
| Belt length | $\frac{\pi}{2}(D_1+D_2)+2C+\frac{(D_1-D_2)^2}{4C}$, slide 24 | 2174 mm |
| Torque at the fan | $(F_1-F_2)D_2/2$ | 4.29 N.m |
| Torque at the motor | $(F_1-F_2)D_1/2$ | 6.86 N.m |
| **Bearing load** | $(F_1+F_2)\cos\alpha$ | **143.5 N** |

The bearing load is what this element owes outward. At 143.5 N it is small beside
the V-belt's pull, but it acts on the **same motor shaft**, and the motor mount
carries both. That is the one number another file has to take.

---

## What this publishes and what it asks for

**Publishes to `params.json`:** `classifier.cut_size_um` (SPEC 36, closed),
`classifying_velocity_m_s`, `throat_diameter_mm`, `throat_area_m2`,
`air_flow_m3_s`, `fan_power_derived_kW`, and the full `drives.flat_belt` block:
design power, both pulleys, belt speed, wrap, both tensions, centrifugal
tension, width, thickness, length, centre distance, bearing load and the
achieved 2760 rev/min.

**Asks for two things, neither blocking:**

1. **The classifier device type.** A 763 mm single-pass column works and is what
   this file sizes. A zig-zag classifier would do it smaller. `OPEN-QUESTIONS` 44.
2. **The fines fraction.** 25 percent is stated, not measured, and it scales the
   throat area linearly. A sieve analysis of real mill discharge would close it.

**Declared outside the lectures and Khurmi:** the air properties, the two
material densities, both representative particle geometries, the dynamic shape
factor, the static pressure allowance, the two fan efficiencies and the solids
loading limit. All of part A, none of part B. Every one is in the brief's own
coefficient table rather than introduced here.
