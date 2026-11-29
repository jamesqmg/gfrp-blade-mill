# Design inputs

**What this file is.** Ten numbers that no calculation produces, because they
are what the calculations start *from*. Screen aperture, fan power, sack mass,
lift height, feed roll size, hammer count and mass, pivot pin diameter and the
target stopping time. They are `SPEC 35` and `SPEC 37` to `45` on the shared
sheet, plus the hammer geometry at `SPEC 56` to `59`.

**Why it exists.** These sat at `PENDING` from the day the spec sheet was first
issued, and **five of the ten distributed briefs listed one of them as a
blocker**. Holding them open looked like caution and was actually a stall: an
input cannot arrive from a calculation. Set on 2026-09-05 as `params.json`
revision 14, owned by the design lead.

**Status.** Every value here is `status: assumed`, `kind: design_input`. Both
halves matter. `assumed` keeps them barred from the paper as *results*, which is
right, because an input is not a result. `design_input` says they are
nonetheless **settled**, and other people's work may be built on them. That is
the distinction the plain `assumed` status could not carry.

**Precedence.** Three of the ten rest on standards already in
`../06-PAPER/references.bib`. The rest are engineering judgement, and the
judgement is written out below rather than asserted, because that reasoning is
the write-up: on the day this becomes Design Considerations in the paper, the
argument is here and only the prose has to change.

---

## 1. Screen aperture, 8 mm  (`SPEC 35`)

The single largest lever in the machine. Screen selection carries roughly 70
percent of the control over finished particle size, and nothing downstream, not
the classifier, the chamber, nor the screen housing, could be laid out without
it.

**Set coarser than the source deliberately.** Cheng et al. [`cheng2021`]
measured the 23.1 kWh/t that our whole power case is built on, and they measured
it at a **6 mm** screen. We run 8 mm. That direction is correct on both counts
that matter:

- It **preserves fibre length**, which is the central design objective. The
  machine grinds to liberate, not to reduce, because the high-aspect-ratio
  fibrous fraction is the valuable product and powder is not. A finer screen
  works against the thing the machine exists to do.
- It **lowers specific energy**. Cheng's figure is therefore an *upper* bound on
  our consumption rather than an estimate of it, so the 4.61 kW grinding demand
  and the 7.5 kW frame selected on it stay conservative.

A finer screen would have invalidated the power case **in the dangerous
direction**, by needing more energy than the motor was sized for. That asymmetry
is the argument, not the number.

## 2. Classifier fan power, 1.1 kW  (`SPEC 37`)

Sits inside the 2.0 kW auxiliary allowance, which covers the fan, the feed auger
and the feed rolls. The fan is the dominant draw of the three, and 1.1 kW is a
standard motor size, so it is specifiable rather than notional. It leaves 0.9 kW
for the auger and rolls, ample at the 90 and 30 rev/min they run at.

Set because **`flat-belt.md` is blocked on it and cannot start without it**: the
flat belt exists to drive this fan, and lecture 1 is the only lecture that
element carries.

## 3. Sack mass, 25 kg  (`SPEC 38`)

**Standards-anchored, not picked.** ISO 11228-1 [`iso11228part1`] is already in
the bibliography and 25 kg is its reference mass for adult male lifting. At the
200 kg/h throughput that is 8 sacks an hour, one every 450 seconds, a realistic
cadence for one operator rather than a rate needing a second person.

**This is also the justification for the wire rope element.** The sack is
liftable at grade and *not* liftable to 3.0 m. That is a lifting-standard
argument rather than an assertion, which matters because the rule book names
decoration as the failure mode the flywheel correction already taught us: an
element that cannot say why it is there does not belong in the machine.

## 4. Lift height, 3.0 m  (`SPEC 39`)

The hopper inlet has to clear everything stacked under it: the grinding chamber
around a 500 mm swing rotor, the auger below the hopper, and the feed rolls
between them. A round number set to that stack rather than measured off a frame
that does not exist yet.

**Revisit once the frame is laid out.** It is an input, so it moves by decision
rather than by calculation, but a frame that needs 3.4 m is a reason to decide
again.

## 5 and 6. Feed rolls, 200 mm diameter and 250 mm face  (`SPEC 40`, `41`)

At the 30 rev/min the spur gear train delivers, a 200 mm roll gives a surface
speed of **0.314 m/s**, a metering rate rather than a conveying one. The
diameter also sets the nip angle, which decides whether the rolls grip pre-cut
GFRP or skate over it.

The 250 mm face is wide enough to spread feed across the auger trough instead of
piling it on the centreline, and comfortably wider than the **147 mm rotor pack**
the model measures, leaving 51 mm of overlap each side. Feeding a 147 mm pack
from a narrower roll would channel wear into the middle discs.

Both unblock `spur-gear.md`.

## 7 to 10. The hammers  (`SPEC 42`, `43`, `44`, and `56` to `59`)

| | Value | Where it comes from |
|---|---|---|
| Count | 18 | 6 pivot pins x 3 inter-disc gaps. Four discs make three gaps |
| Length | 135 mm | **Forced, not chosen.** See below |
| Width | 50 mm | The impact face the feed meets |
| Thickness | 6 mm | Clears the 33 mm gap with 27 mm of side float |
| Pivot edge distance | 15 mm | 7 mm of material outboard of a 16 mm hole |
| Mass, each | 0.309 kg | Follows from the geometry |
| Pivot pin diameter | 16 mm | Machine-level, shared by discs, hammers and bushing |

**The length is not a free choice, and getting it wrong was the one real error
this session caught.** The hammer hangs from a 130 mm pin circle and its tip must
reach the 250 mm swing radius, so with the pivot hole 15 mm in from the end the
bar is `250 - 130 + 15 = 135` mm.

A **120 mm** hammer was proposed first. It reaches a tip radius of 235 mm, a
**470 mm swing circle, 30 mm short** of the 500 mm the spec calls for. That would
have cost 6 percent of tip speed, and tip speed is the controlling variable for
both fineness and power draw, so it is not a rounding matter. It was caught by
making the geometry close in `../05-CAD/scripts/hammer.py`, which now asserts the
swing circle rather than trusting it. The mass moved with it, from 0.28 to
0.309 kg, and 18 of them move the rotor inertia enough to matter.

**Consequence, and it closes a three-week blocker.** 18 hammers of 0.309 kg at a
182.5 mm centroid radius add 0.195 kg.m2 to the 0.380 kg.m2 the disc stack
carries, giving a rotor inertia of **0.575 kg.m2** (`SPEC 47`). That number had
been `null` while `flywheel.md` sat with a groupmate, and `clutch.md` and
`brake.md` both declared a blocker on it.

**One thing this arrangement has to defend.** 18 hammers of 6 mm plate sweep 6 of
every 33 mm gap, so **12 percent of the pack width**. Conventional practice
distributes several hammers per rod. Three per rod per gap fits and would give
54. Keeping 18 is defensible, and arguably *required* by the liberation
objective, since a rotor packed with hammers is a micronizer. But it must be
argued in the paper, because it is the first thing a panel asks when it sees the
rotor. Tracked at `../OPEN-QUESTIONS.md` item 13.

## 11. Target stopping time, 10 s  (`SPEC 45`)

Chosen on an anchor rather than a round number. At 0.575 kg.m2 and 3,520 rev/min,
stopping in 10 s needs `T = I omega / t` = **21.2 N.m** against **20.35 N.m**
running. **The brake is about as strong as the drive**, a proportion that can be
defended in one sentence. Five seconds needs 42.4 N.m, roughly twice the drive,
and buys nothing unless the guard opens sooner.

**It carries a dependency that must travel with it.** 10 s is only defensible
with a **locking** guard interlock per ISO 14119 [`iso14119`], not a plain
position switch. A plain switch releases the guard the moment it is thrown, and
the rotor is still turning at most of 92 m/s tip speed for much of those 10
seconds. `brake.md` must state this, because **the stopping time and the
interlock type are one decision, not two.**

---

## What these ten unblocked

| Element file | Was blocked on | Now |
|---|---|---|
| `flat-belt.md` | `SPEC 37` | Cleared |
| `wire-rope.md` | `SPEC 38`, `39` | Cleared |
| `spur-gear.md` | `SPEC 40`, `41` | Cleared |
| `journal-bearing.md` | `SPEC 42`, `43`, `44` | Cleared, plus `56` to `59` |
| `brake.md` | `SPEC 45` | Cleared, plus `SPEC 61` = 21.2 N.m |
| `clutch.md` | `SPEC 47` | Cleared at 0.575 kg.m2 |

## The rule that governs disagreement

`params.json` is canonical. Where a returning element file disagrees with a value
here, **this spec wins and the returned number becomes a second route to the same
quantity**. That is not a way of dismissing a groupmate's work, it is the
opposite: `../00-COURSE/prior-art-review.md` finds that **none of the four
accepted papers checked any result a second way**, and a disagreement between two
independent routes is precisely the verification section this project is
differentiated on. The returned number is reported beside ours with the
difference explained. Nothing is silently overwritten and nothing is wasted.
