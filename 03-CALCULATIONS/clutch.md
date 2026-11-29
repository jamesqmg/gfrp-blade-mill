# Clutch, rotor engagement

**Element 7, centrifugal clutch. Lecture 7.**
Returned by: Johann Sebastian R. Benito, 2 September 2026.
Rederived by: design lead, 8 September 2026.
Script: `03-CALCULATIONS/scripts/clutch.py`, five passes, all PASS.
Spec: `params.json` `clutch`, revision 19.

**Status: CLOSED.** Fifth element closed, after v-belt, shafting, rolling
bearings and keys.

---

## Why this was rederived rather than folded in

The returned file sizes a **multiple disc plate clutch on the rotor shaft**.
This machine's clutch is **centrifugal, in the motor sheave**, decided on
29 August and recorded in `DECISIONS.md`.

**That is our fault, and the evidence is in the commit.** `12e1c8f` fixed the
clutch type and did it by adding **12 lines to `09-BRIEFS/src/clutch.md` and
deleting none.** The warning box at the top said centrifugal. The 140 lines
beneath it, the scope bullets, the section heading *Single plate or multiple
disc*, the uniform-wear derivation, the sequence and the deliverable checklist,
all still said plate. He followed the body, the headings and the checklist,
which is what a brief is for.

That commit's own message reads: *"stated as GIVENS in the briefs so returning
work is correct on arrival rather than needing to be rewritten afterwards."* It
is the exact failure it was written to prevent.

**The second half is the same defect.** The brief told him $I$ was pending
`flywheel.md` and `journal-bearing.md`. True on 29 August, false by 2 September:
the flywheel is integral with the rotor so there is no second inertia to add,
and `flywheel.inertia_kg_m2` had been a computed number since revision 3. He
stopped honestly at a missing input and **the input was not missing.**

Both briefs are rewritten as part of this change, `clutch.md` and `brake.md`,
because `brake.md` carried the identical stale blocker and had not returned yet.

---

## What transferred, with his name on it

Three things survive the change of clutch type completely.

**1. The starting case is the sizing case.** $T_f = I\omega/t_s$ is pure
dynamics and does not care what kind of clutch it is. Here it is **inverted**: a
plate clutch's capacity is chosen, so he solved for the torque a wanted slip
time demands; a centrifugal clutch's capacity is fixed by its geometry, so the
slip time is the output. Same relation, read the other way round.

**2. Heat per engagement, $Q = \tfrac{1}{2}I\omega^2$**, derived from first
principles in his section 04. Used unchanged, and it produces the verification
result below.

**3. The friction material and the reason for it.** Powder metal on cast iron or
steel, dry. Chosen for its **550 deg C ceiling rather than for its coefficient**,
because the heat per start is fixed by $I$ and $\omega$ and no clutch geometry
reduces it. That argument is stronger here than it was in his own file, and his
figures check exactly against Khurmi Table 24.1.

**What does not transfer**, said plainly so nobody looks for it: uniform wear,
$pr = C$, $W = 2\pi C(r_1-r_2)$, $R = (r_1+r_2)/2$ and $n = n_1+n_2-1$. A
centrifugal clutch has no axial thrust, no annular friction face and no disc
stack.

**One thing in his file is simply right and is kept as a check.** His cross
check reproduces SPEC 11's 20.35 N.m from the motor rating at rotor speed,
exactly, which confirms the running torque reflects 3,520 rev/min and not the
superseded 3,600.

---

## Pass 1: which shaft, and it is not a detail

| | |
|---|---|
| Motor, 1,760 rev/min | $\omega = 184.31$ rad/s |
| Rotor, 3,520 rev/min | $\omega = 368.61$ rad/s (his figure, and it is right) |
| Belt ratio | 2.0, step **up**, so the clutch shaft is the slow one |

On the motor sheave the torque **doubles** and $\omega^2$ falls by four. Shoe
mass goes as $T/\omega^2$, so the same clutch is **eight times heavier** on the
motor shaft than on the rotor shaft.

| Location | Design torque | Shoe mass |
|---|---|---|
| On the rotor shaft, 3,520 | 30.5 N.m | **35 g** |
| On the motor sheave, 1,760 | 61.1 N.m | **283 g** |

A 35 g shoe carrying a spring, a bonded lining and a radial guide is not a
component. **This is a fourth independent reason for the 29 August decision and
it was not one of the three given at the time.**

---

## Pass 2: the inertia, referred to the clutch shaft

The spider is on the motor shaft and the drum **is** the sheave, so everything
from the sheave onward is the load.

| | kg.m2 |
|---|---|
| Rotor, `flywheel.inertia_kg_m2`, at 3,520 | 0.611 |
| Driven sheave, 4.09 kg as a disc, at 3,520 | 0.008 |
| Referred by ratio squared, x4 | |
| **$I_{eq}$ at 1,760 rev/min** | **2.476** |

Not included, and owed by `pulleys.md`: the driver sheave's own inertia, which
is the drum and sits directly on the clutch shaft with no referral. Bounded at
0.094 kg.m2 for a 12 kg cast iron sheave, **3.8 percent**, which cannot change a
verdict.

---

## Pass 3: design torque and material

$$T = 40.7 \times 1.5 = 61.05 \ \text{N.m}$$

The 1.5 is the **same overload factor `v-belt.md` already declared and holds**.
The clutch is in **series** with that belt: sizing it on rated torque while the
belt beside it carries 1.5 times rated would put the weakest link in the
drivetrain at the one component whose whole purpose is to survive every start
the machine ever makes.

Friction material: **powder metal on cast iron or steel, dry.** $f = 0.4$,
maximum operating temperature 550 deg C, maximum pressure 0.3 N/mm2. **Lecture 7
slide 8**, "Properties of materials commonly used for lining of friction
surfaces," which is the same table as Khurmi Table 24.1. The two rows that
bracket the choice:

| Material | Condition | `f` | Max temp C | Max pressure N/mm2 |
|---|---|---:|---:|---:|
| Pressed asbestos on cast iron or steel | dry | 0.3 | 150-250 | 0.2-0.3 |
| **Powder metal on cast iron or steel** | **dry** | **0.4** | **550** | **0.3** |

Asbestos is not specified, see the rule book "Settled". Powder metal is chosen
for the 550 deg C ceiling over the 150-250 deg C of every dry alternative on
the slide, which is the whole argument in this section.

---

## Pass 4: the shoes, the lecture's own three steps (Lec 7 slides 43-47, "Design of a Centrifugal Clutch")

**Drum radius first, because everything scales off it.** The driver sheave is
closed at 250 mm pitch diameter with 11.0 mm grooves, so its groove roots sit at
$R = 114$ mm. Taking $R = 100$ mm leaves **14 mm of rim** between the groove root
and the friction surface.

**That 14 mm is a constraint this element publishes to `pulleys.md`, not a
number it waits on.** `pulleys.md` designs the sheave body and already carries
the callout that the driver sheave houses this clutch. The functional
requirement belongs to the clutch; the body accommodates it.

### The footprint falls out before the mass does

The lecture does not point this out. Substituting $F_C - F_s = lbp$ into
$T = nf(F_C-F_s)R$ with $l = R\theta$, **the shoe mass cancels**:

$$b = \frac{T}{n f R^2 \theta p}$$

$$l = R\theta = 104.7 \ \text{mm}, \qquad b = 36.4 \ \text{mm}$$

which fits the 63 mm sheave with 13.3 mm each side.

### Step 1, mass of shoes

**Slide 44**:

$$F_C = m\omega^2 r, \qquad F_s = m\omega_1^{\,2} r, \qquad \omega_1 = \tfrac{3}{4}\omega$$
$$F_C - F_s = \tfrac{7}{16}m\omega^2 r, \qquad T = nf(F_C-F_s)R$$

Radial clearance neglected per the lecture's own note, **slide 45**: "about
1.5 mm... small as compared to r, therefore it is neglected for design
purposes."

**Solved, not assumed.** The shoe must weigh what the torque asks of it **at the
radius its own geometry puts its centre of gravity**, so $m$ and $r$ close on
each other and the script bisects. $r$ is the true centroid of an annular
sector, $\tfrac{2}{3}\tfrac{\sin a}{a}\tfrac{R^3-R_i^3}{R^2-R_i^2}$, not the
mid-depth, which would read 95.0 mm and be **4.6 percent optimistic**. **Lecture
7 slide 48, Sample Problem 4** hands `r` = 125 mm as a given input rather than
deriving it, so it never closes this loop, and its given value happens to be
close enough to the centroid that the shortcut passes unnoticed there.

| | |
|---|---|
| Shoe outer radius, the drum bore | 100.0 mm |
| Shoe inner radius | 90.1 mm |
| Radial depth | 9.9 mm |
| Centre of gravity | 90.8 mm |
| Mass per shoe | **283 g**, 4 shoes = 1,131 g |
| $F_C$ | 872.1 N |
| $F_s = \tfrac{9}{16}F_C$ | 490.6 N |
| $F_C - F_s = \tfrac{7}{16}F_C$ | 381.6 N |
| $T = nf(F_C-F_s)R$ | **61.05 N.m** against 61.05 required |

### Step 2, size of shoes

Contact area 3,816 mm2, $p = 0.100$ N/mm2, which is the figure **Lec 7 slide 46**
says to use *"in order to ensure reasonable life"* ($p = 0.1$ N/mm2, parenthetical
in the original). The material allows 0.3 (slide 8's table row above), so there
is **3.0x of headroom**. Same slide gives $\theta = \pi/3$ (60 deg) as the
standard assumed shoe angle, used in the footprint relation above it.

**That headroom is the answer to the one awkward result here.** A 9.9 mm deep
shoe is thin once a lining is bonded to it. It is thin because $\omega^2 r$ is
3,086 N per kilogram at this radius, so very little mass buys the force. A
deeper, heavier shoe raises torque and pressure together with a factor of three
in hand, so **shoe depth is a manufacturing choice inside a verified envelope**,
which is a better thing to hand a shop than a single number.

### Step 3, spring

**Slide 47**: $F_s = \tfrac{9}{16}m\omega^2 r$. 490.6 N per shoe, four springs,
set so the shoes float at $0.75 \times 1{,}760 = 1{,}320$ rev/min. Below that
**the motor runs unloaded**, which is the entire reason this clutch is in the
machine.

Radial clearance 1.5 mm, 1.7 percent of $r$, neglected exactly as the lecture
says to.

---

## Pass 5: the start, on the returned file's own relations

$$t_s = \frac{I_{eq}\,\omega}{T} = \frac{2.476 \times 184.31}{61.05} = 7.47 \ \text{s}$$

A **lower bound**, and honestly so: the shoes begin to grip at $0.75\omega$ and
reach full force only at $\omega$, so the real engagement is longer and softer.
Using full capacity gives the shortest slip and therefore the **highest heat
flux**, which is the conservative end.

During slip the clutch passes **1.50 times the motor's rated torque for 7.5 s**.
A TEFC induction motor at full speed has two to two and a half times rated
torque available, so this is a short thermal overload rather than a stall. Worth
stating, because being already at full speed when asked for it is exactly what
the centrifugal clutch buys.

### The verification result

$$Q = \tfrac{1}{2}I_{eq}\omega^2 = 42.1 \ \text{kJ per engagement}$$

| Route | kJ |
|---|---|
| Rotor alone, no sheave, from his slip-heat derivation | **41.5** |
| `flywheel.stored_energy_kJ`, from the flywheel argument at revision 3 | **41.5** |

**Two routes, neither aware of the other, same number.** It is not a
coincidence, it is the physical point: a clutch engaging a stationary rotor from
a driving side already at speed dissipates precisely the kinetic energy the
rotor ends up holding, so half the work the motor does during slip becomes heat.
He derived it from first principles in a file about a different clutch; the spec
had it as stored energy from an argument about whether a flywheel was needed at
all.

This is the kind of agreement `00-COURSE/prior-art-review.md` says no previous
submission attempted, and it arrived from a returned file we could not otherwise
use.

### Heat, bounded rather than modelled

Total friction area 15,262 mm2, 2.76 J/mm2 per engagement. If **all** of it went
into the shoes and none into the drum or the air, their bulk temperature rise
would be **74 K against a 550 deg C ceiling, 7.4x**.

**What that bound does not cover**, and the returned file said so before we did:
the table's 550 is a steady figure rather than a per-engagement energy limit, and
a bulk rise is not a flash temperature at the rubbing face. What it does
establish is that there is no case to answer on stored heat, because the drum is
many times the mass of the shoes and takes most of it. Repeated starting is the
duty that would change this, and this machine runs continuously.

---

## Verification

| Check | Result |
|---|---|
| Shoe footprint fits the 63 mm sheave width | PASS, 36.4 mm |
| Torque capacity meets the design torque | PASS, 61.05 against 61.05 |
| Pressure at or under the lecture's life figure | PASS, 0.100 |
| Pressure under the material maximum | PASS, 3.0x |
| Drum fits inside the closed sheave | PASS, 14 mm of rim |
| Shoe heat bound clears the facing ceiling | PASS, 7.4x |

---

## Still owed, by other elements

- **`pulleys.md`** must give the driver sheave a rim that leaves a 100 mm bore
  under the groove roots, and must publish the sheave's own mass and inertia.
  That inertia adds directly on the clutch shaft; it is bounded at 3.8 percent
  above and cannot change a verdict, but the number should be real.
- The spring itself is specified here by its **load**, 490.6 N per shoe, which is
  what lecture 7 step 3 asks for. Wire diameter, coil count and free length are a
  spring design and no lecture in this course covers them.

---

## For whoever writes the paper section

The two things worth carrying, in order:

1. **The clutch is on the motor sheave, and the shoe mass argument is why.** It
   is a fourth reason nobody had at the time and it is concrete: 35 g against
   283 g is the difference between a part and a wish.
2. **The 41.5 kJ agreement.** Two independent routes reaching the same number is
   the verification story this project is built on, and this instance is unusual
   because one of the two routes came from a groupmate working on the wrong
   clutch.
