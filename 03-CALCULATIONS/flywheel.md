# Flywheel, integral with the rotor

Element 6, lecture 6. Written 2026-09-09.
Script: `03-CALCULATIONS/scripts/flywheel.py`. Every number below is printed by it.

**Who derived this.** Ilio, whole element, 2026-09-09. The element was
distributed and never returned. `09-BRIEFS/src/flywheel.md` is the record of
what was asked.

---

## Result

| | |
|---|---|
| Coefficient of fluctuation, permitted | **Cs = 0.200**, Khurmi Table 22.1 rows 1 and 6 |
| Energy fluctuation rate | 3.64 kW, being the peak-to-mean excess on the rotor |
| Energy the rotor can release at Cs = 0.200 | **16.60 kJ** |
| **Excursion the rotor supports** | **4.56 seconds** |
| Bounding real cycle | one feed-roll revolution, 2.0 s |
| Inertia required on that cycle | 0.2680 kg·m² |
| Inertia the rotor has, measured | 0.6110 kg·m² |
| **Margin** | **2.28x, PASS** |
| Cs actually held | 0.0877, using 44 percent of the allowance |
| Speed range | 3366 to 3674 rev/min, tip 88.1 to 96.2 m/s |
| Material | steel. Cast iron ruled out by rim speed |
| **Separate flywheel required** | **No** |

Nine checks, all passing.

---

## 0. The 300x contradiction, reproduced before anything was changed

`params.json` has carried two competing statements of the requirement since
2026-08-29, and `flywheel.MODEL_FEEDBACK_2026_09_05` says whichever this file
settles on changes the answer:

| Basis | I required | Rotor's 0.611 gives |
|---|---:|---|
| Per revolution | 0.0037 kg·m² | 103x, passes |
| Five-second excursion | 1.09 kg·m² | 0.35x, **fails** |

Neither figure records the inputs behind it, so both were back-solved from
`I_req = ΔE / (ω² C_s)` before either was touched:

| Power basis | Excess | I over 1 rev | I over 5 s |
|---|---:|---:|---:|
| grinding 4.61, peak/mean 1.79 | 3.64 kW | 0.00228 | 0.670 |
| grinding 4.61, peak/idle 1.91 | 4.20 kW | 0.00263 | 0.772 |
| total 6.61, peak/mean 1.79 | 5.22 kW | 0.00328 | 0.961 |
| **total 6.61, peak/idle 1.91** | **6.02 kW** | **0.00377** | **1.107** |

The last row reproduces both. And the two are the same arithmetic at two
durations:

$$\frac{1.09}{0.0037} = 295 \qquad \text{against} \qquad \frac{5 \text{ s}}{17.05 \text{ ms}} = 293$$

> **This falsifies the hypothesis the sprint plan was built on.**
> `SPRINT-PLAN.md` §2.2 supposed the 1.09 was built on a Cs near 0.04, so that
> adopting Khurmi's cited 0.200 would divide it by five and flip the verdict to
> passing. It told this session to verify that rather than assume it.
> **Both figures already assume Cs = 0.200.** Adopting 0.200 changes nothing and
> leaves the rotor failing at 0.55x. Cs was never the lever. **Duration is.**

---

## 1. Both figures used a power this shaft never sees

Reproducing them exposed a second fault, and it is the same one
`03-CALCULATIONS/chain.md` found on 2026-09-09.

**(a) The rotor carries grinding power only.**

| Path | Power | Reaches the rotor shaft? |
|---|---:|---|
| Grinding, via the V-belt | 4.61 kW | **yes** |
| Classifier fan, via the flat belt | 1.10 kW | no |
| Auger and feed rolls, via the roller chain | 0.90 kW | no |
| `total_demand_kW`, machine-wide | 6.61 kW | not a shaft load at all |

**(b) The ratio was the wrong one, and the spec already said so.**
`power.peak_to_idle_ratio` carries `USE_FOR: "NOT a coefficient of
fluctuation"` and a `_RENAMED` note warning that using 1.91 *"oversizes the
excursion and therefore the flywheel."* `power.peak_to_mean_ratio` = 1.79
carries *"This is what the flywheel is sized against."* The two figures predate
that correction and were never revisited.

**Corrected:**

$$\Delta P = (1.79 - 1) \times 4.61 = \mathbf{3.64 \text{ kW}}$$

against the 6.02 kW both figures used, so they overstate the duty by **1.65x**
before any question of duration.

---

## 2. Coefficient of fluctuation of speed

**Lecture 6 has no Cs table.** It defines Cs on slide 5 and both of its sample
problems are *handed* a Cs. Confirmed by census; there is nothing to render.
Khurmi supplies it, which under the source-precedence rule in the rule book is
exactly the case where Khurmi applies.

### Table 22.1, permissible values for coefficient of fluctuation of speed
Khurmi p.778. Bracketing rows shown; full table in `00-COURSE/TABLE-CENSUS.md`.

| S.No. | Type of machine or class of service | Cs |
|---|:---|---:|
| **1** | **Crushing machines** | **0.200** |
| **6** | **Hammering machines** | **0.200** |
| 10 | Punching, shearing and power presses | 0.10 to 0.15 |
| 12 | Rolling mills and mining machines | 0.025 |

A hammer mill shredding GFRP is **both** a crushing machine and a hammering
machine, and the two rows agree. That is the strongest position available: not
a chosen number, but the same number reached from two independently named rows
of one table. **Cs = 0.200, Table 22.1 rows 1 and 6.**

---

## 3. The requirement stated as a duration

Lecture 6 slide 9:

$$\Delta KE = I \omega^2 C_s$$

$$\Delta E = 0.611 \times 135{,}876 \times 0.200 = \mathbf{16.60 \text{ kJ}}$$

**Cross-check, and it is a real one.** Since $KE = \tfrac{1}{2}I\omega^2$ and
$\Delta KE = I\omega^2 C_s$, the ratio $\Delta KE / KE$ must come out at exactly
$2C_s$ independent of every input:

$$\frac{16.60}{41.5} = 0.400 \qquad 2C_s = 0.400 \qquad \text{PASS}$$

**The headline number, which replaces both figures in the spec:** at 3.64 kW of
excess demand, the rotor as built supports an excursion of **4.56 seconds**
before speed falls outside Cs = 0.200.

Stating the capability as a duration rather than as a pass or a fail is the
whole correction here, because duration was the hidden variable that produced
the contradiction in the first place.

---

## 4. The machine's own cycles, against that 4.56 s

Lecture 6 slide 4 puts this machine in scope by name: a flywheel serves
machines *"where the operation is intermittent like punching machines, shearing
machines, riveting machines, **crushers**, machine tools."* The framework is per
**cycle**, so the question is what this machine's cycle is. It has four
candidates and all four are real.

| Cycle | Period | I required | Margin | |
|---|---:|---:|---:|---|
| One hammer impact, 18 hammers | 0.0009 s | 0.0001 | 4814x | PASS |
| One rotor revolution | 0.0170 s | 0.0023 | 267x | PASS |
| One auger revolution, 90 rev/min | 0.6667 s | 0.0893 | 6.8x | PASS |
| **One feed-roll revolution, 30 rev/min** | **2.0000 s** | **0.2680** | **2.28x** | **PASS** |
| The spec's "even assuming" 5 s | 5.0000 s | 0.6701 | 0.9x | FAIL |

**The bounding real case is the feed rolls at 2.0 s**, and it is the right bound
for a reason that can be stated in one line: *a load variation cannot have a
period longer than the slowest element that creates it.* The feed rolls at
30 rev/min are the slowest thing that meters material into the machine.
Anything slower than that is not a fluctuation, it is a change of operating
condition.

On that case:

$$I_{req} = 0.2680 \text{ kg·m}^2 \qquad \text{against } 0.611 \qquad \textbf{margin 2.28x}$$

$$C_{s,\text{actual}} = \frac{\Delta E}{I\omega^2} = 0.0877$$

so the rotor uses **44 percent** of the allowance Table 22.1 gives it.

---

## 5. The five-second figure is not a flywheel requirement

Its own wording gives it away. `flywheel.construction.source` reads *"or about
1.09 kg·m² **even assuming** the load excursion lasts a full 5 s."* That is an
author bounding a worst case, not stating a duty cycle, and nothing in the
machine has a five-second period.

On the corrected power basis it is also far less severe than recorded:

| | I required | Rotor | |
|---|---:|---:|---|
| As recorded, on 6.02 kW | 1.09 | 0.56x | FAIL |
| Corrected, on 3.64 kW | 0.670 | 0.91x | FAIL |

So even the deliberately extreme bound is missed by **9 percent** rather than
the 65 percent the spec records, and it is missed on a duration nobody claims
the machine has.

**What a genuinely sustained overload is.** Past about 4.6 s the demand stops
being a fluctuation about a mean and becomes a new mean, and that is a **motor**
problem, not a flywheel one. The motor carries 0.89 kW of margin over the
6.61 kW demand and, being an induction machine, further short-term thermal
overload above that. A flywheel cannot help with it at all: supplying 3.64 kW
indefinitely empties a store of **any** size, because a flywheel has no source.

---

## 6. The speed swing, checked against the design objective

Cs is a **permission, not a target**, and this permission is generous. At
Cs = 0.200 the speed swings ±10 percent. That is worth checking against this
machine specifically, because `duty.target_reduction` says the objective is
**liberation, not fineness**, and over-grinding destroys the product. Tip speed
is the controlling variable for both.

| Case | Cs | Speed range | Tip speed | Band |
|---|---:|---|---|---|
| Permitted, Table 22.1 | 0.2000 | 3168 to 3872 | 82.9 to 101.4 m/s | inside |
| Actual, feed-roll case | 0.0877 | 3366 to 3674 | 88.1 to 96.2 m/s | inside |

against the published 76 to 117 m/s hammer mill band in
`rotor.tip_speed_m_per_s`.

Both stay inside the band, so the design point survives the swing **even at the
full permitted Cs**. On the actual 0.0877 the tip speed holds 88.1 to 96.2 m/s
about the 92.15 m/s design point, and since impact energy goes as $v^2$ that is
**+9 percent** on the high side.

This belongs in the paper as a stated limitation rather than a failure: the
machine is a controlled-reduction mill and its control is this tight, no
tighter.

---

## 7. Rim stress, and why the material is steel

Lecture 6 slide 17:

$$S_t = \rho v^2$$

**Cast iron is ruled out**, and this is the arithmetic behind the 2026-08-29
decision rather than a restatement of it. At the 6 MPa working stress of Khurmi
Example 22.5:

$$v_{max} = \sqrt{S/\rho} = \sqrt{6\times10^6 / 7250} = 28.8 \text{ m/s}$$

so at 3520 rev/min the largest cast iron wheel is **156 mm** diameter. A cast
iron rim at the rotor's own 92.15 m/s would see $S_t = 61.6$ MPa, **10.3x the
allowable**. It would burst.

**The disc stack in steel:**

$$v = \frac{\pi \times 0.320 \times 3520}{60} = 58.98 \text{ m/s}$$

$$S_t = 7850 \times 58.98^2 = \mathbf{27.3 \text{ MPa}}$$

against 50 C 4 yield of 370 MPa (Khurmi Table 14.1, via `shafting.md`).
**PASS, 13.6x.** That margin is why the discs need not be a shaft-grade steel
at all.

Note that slide 17's relation is for a free **rim**, which carries all of its
centrifugal load in hoop tension. A solid disc sheds part of it radially, so
27.3 MPa **overstates** the real disc stress. The conservative reading is kept
because it passes by fourteen times anyway.

---

## 8. The disc geometry is released, but it is not sized by this element

`rotor.disc_diameter_mm`, `disc_thickness_mm`, `disc_count`, `disc_spacing_mm`
and `pin_count` all carried `status: assumed` and the note *"flywheel.md owns
the rotor as a flywheel and is OUT WITH A GROUPMATE, so this is geometry to
build on, not a result. The paper must not quote it."* **That block is lifted
here**, and the honest reason matters.

| | |
|---|---:|
| Inertia the flywheel duty requires, bounding case | 0.2680 kg·m² |
| Inertia the rotor has, measured off the model | 0.6110 kg·m² |
| Margin | 2.28x |

**The flywheel duty does not size this geometry and should not claim to.** The
discs are 320 mm because they carry six pins on a 130 mm pin circle and reach
out to support hammers swinging to a 250 mm tip radius. They are 12 mm thick
and 45 mm apart because that is the gap a 6 mm hammer with a 32 mm boss swings
in. Every one of those is a hammer-mounting dimension. **The inertia is a
consequence of them.**

So this element confirms the geometry is *adequate* and hands its sizing basis
back to the hammer mounting rather than claiming it. Writing it up as though
the flywheel duty produced 320 x 12 x 4 would be exactly the assertion
the rule book records the previous machine failing on: a flywheel asserted onto a
load rather than derived from one.

**And the converse is the real result.** Because 0.611 clears the duty 2.3x,
**no separate flywheel is needed**. The machine gets its fluctuation control
free from a rotor it had to have anyway. That is worth a paragraph in the
paper rather than a line, because it is the difference between this machine and
the one the rule book records as having asserted a flywheel onto a load with no
speed excursion at all.

---

## What this publishes and what it retires

**Publishes to `params.json` `flywheel`:** Cs and its source, the energy
fluctuation rate, releasable energy, the supported excursion in seconds, the
bounding cycle, required and available inertia, the margin, the actual Cs, the
speed and tip-speed ranges, the disc rim stress, the material, and the finding
that no separate flywheel is required.

**Retires two figures and the contradiction between them.** The 0.0037 and
1.09 kg·m² in `flywheel.construction.source` and
`flywheel.MODEL_FEEDBACK_2026_09_05` are both superseded: they used
`total_demand_kW` where the rotor sees only grinding power, and
`peak_to_idle_ratio` where the spec's own key says to use `peak_to_mean_ratio`.
They are kept in the file struck through rather than deleted, because the
correction is worth showing.

**Declared outside the lectures and Khurmi:** nothing. The steel allowable used
in section 7 is the shaft's own 50 C 4 from Khurmi Table 14.1, already closed
in `shafting.md`, and it is used only as a reference the disc plate beats by
fourteen times.
