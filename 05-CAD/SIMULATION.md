# Simulation scope

Rewritten 2026-08-26 for the mill. The rotating-beam version was deleted with the
old machine and is in git history.

**Simulation is optional in the template and we are doing it anyway**, because a
finite element result checked against a hand calculation is one of the three
things missing from every previous submission. See `../00-COURSE/prior-art-review.md`.

The value is not the coloured picture. It is the **comparison**. A study that
agrees with the hand calculation confirms the method; a study that disagrees, and
whose disagreement is explained, is worth more than either.

---

## The one rule

**Only parts we design get meshed.** A catalogue part enters a study as a load or
a restraint, never as a mesh. Meshing a bought bearing wastes hours and proves
nothing, because we did not choose its geometry and cannot change it.

This rule survived both machine pivots. It is in the rule book and it stays.

---

## The kinematic motion study is NOT one of these studies

Added 2026-09-09, `OPEN-QUESTIONS` 42, and it is recorded here so the rule below
is not misread as forbidding it.

**The "drop one if you add one" rule governs FEA.** A study in the table below
is meshed, solved and capable of eating a week. A scripted kinematic animation
is none of those things: it meshes nothing, solves nothing, and is a render loop
over geometry that already exists, driven by ratios already in `params.json`,
through `scripts/render_iso.py` which already works.

So the motion study sits **beside** S1 to S4 and M1, not instead of one, and the
fixed scope below is unchanged. It also regenerates when a number moves, which a
Fusion motion study would not, so it is the version that obeys the project's own
parametric rule rather than the one that looks most impressive in a demo.

**2026-09-26: the cap below is LIFTED** (DECISIONS, James). The rules above
still hold for every new study; the queue is in SPRINT-PLAN.md.

## Fixed scope: four static studies and one modal

Adding a transient or fatigue study because it looks impressive is how a week
disappears. If a fifth study is genuinely wanted, drop one of these rather than
adding to the list.

| # | Study | Part | Load case | Checked against |
|---|---|---|---|---|
| S1 | Rotor shaft, static stress | Shaft as designed | Belt pull at the overhung sheave, rotor weight, torque. Bearing reactions as restraints | `03-CALCULATIONS/shafting.md`, and the moment diagram in `01-PROPOSAL/figures/fig_moment.py`. **DONE 2026-09-15.** `studies/S1_rotor_shaft.py`. Reference section 12.62 MPa against 12.24 MPa by hand, **1.03x**, 4.2 percent between meshes |
| S2 | Hammer, static stress | One hammer, one pivot | Centrifugal load at 3,520 rev/min, plus an impact case **bounded by the pivot, defined 2026-09-11 (section below)** | Hand calculation of centrifugal tension at the pivot, and `sigma = M/Z` at the fold-back bound. **DONE 2026-09-15.** `studies/S2_hammer.py`. Centrifugal 14.05 against 14.08 MPa (**0.998x**); with the tip force 152.6 against 157.9 MPa (**0.967x**). **Re-run 2026-09-16 with the decided R1.5 boss fillet and Fe E 400 (OQ69)**: 151.7 against 157.9 MPa (0.961x); the corner peak now CONVERGES, 174.9 MPa, 0.8 percent between meshes, 0.70x the hand Kt x nominal of 251.5 MPa (Khurmi Table 6.4 used as a conservative proxy); 1.59x by hand, 2.29x by FE, against 400 MPa |
| S3 | Chamber wall, static stress | Housing plate and its stiffeners | Containment case: a hammer released at operating speed, **as a shear-plug energy balance, defined 2026-09-11 (section below)** | 823.6 J of hammer against 991.9 J of plug shear capacity, **1.20x**. **DONE 2026-09-15 as an elastic capacity study**, `studies/S3_chamber_wall.py`: first yield at 18.1 kN over the hammer footprint stores **6.1 J, 0.74 percent** of the hammer's energy, so containment is plastic and the 1.20x plug margin stands as the verdict. **2026-09-16: counting the released hammer's spin, 45.7 J off `hammer.step`, the margin is 1.14x; kept and stated as a limitation (OQ72)** |
| S4 | Frame, static stress and modes | Welded base frame | Machine dead weight plus rotor unbalance force (ISO 21940-11 G 6.3, formerly ISO 1940-1, declared outside the course material), applied horizontally | Hand calculation of the worst-loaded member. **DONE 2026-09-10.** `studies/S4_frame.py`. **PASS at 1.60x** |
| M1 | Rotor assembly, modal | Shaft plus rotor discs plus hammers | Bearing-supported, with the **stiffness swept** rather than assumed | **DONE 2026-09-05.** `../03-CALCULATIONS/scripts/modal_M1.py`, ross 2.3.0. First bending 129.1 Hz on rigid supports against the 135.3 Hz Dunkerley hand estimate, agreeing to **4.5 percent**. Worst-case margin over the whole stiffness sweep is **1.46x** |

**S4 was blocked on 2026-09-06 and is UNBLOCKED on 2026-09-08.** The chamber, screen and chute added 59.8 kg to what the frame and rotor train already carried, and for a day the model could not say **where** that mass entered the frame, because nothing attached the chamber to it. A load applied at a guessed point verifies a guess, so S4 could not be run honestly. That was `OPEN-QUESTIONS` item 16, and it is now **closed**: `03-CALCULATIONS/chamber-mounting.md` sizes four brackets and `05-CAD/scripts/chamber_mount.py` builds them.

**What S4 now has that it did not have before.** Machine dead weight is **283.8 kg** measured off `machine_assembly.step`, not estimated. It enters the frame at **sixteen named points**: four M12 bolts on each of four brackets, each bracket welded to a bearing cross rail at Y = 171.5 or 571.5 and X = +/-200 mm. The bracket reaction under the design case is **419.4 N each**, and the design case itself is a plugged chute at a bounded 1,000 kg/m3, not the running condition. All of it is in `params.json` `chamber_mount`.

**And S4 now has something to beat.** The mounting calculation reports a mount natural frequency of **590 Hz**, from a lumped model that explicitly excludes rocking about the rotor axis and the local flexibility of the 6 mm end plate around each bolt group. Both exclusions push the real figure **down**. Resolving them is what a finite element model is for, so S4 should report the mount modes as well as the member stresses. **The 1x rotor line is 58.67 Hz and the pin-pass line is 352.0 Hz**; the hand figure clears them by 10.06x and 1.68x, and the first bracket drawn cleared 1x by 0.98x, so this is not a formality.

### Why M1 is not optional

The rotor turns at 3,520 rev/min, which is 58.7 Hz. A first bending mode
anywhere near 58.7 Hz means the machine runs on a resonance, and no amount of
strength calculation will save it. State the margin as a ratio and say what
target you are holding to.

A Dunkerley hand estimate on the 45 mm shaft returns 135.3 Hz, a 2.31x margin,
which is comfortable. It is also a LOWER BOUND on a uniform shaft that ignores
bearing stiffness, the step at bearing B and the hammer masses. M1 confirms it
properly. `ross-rotordynamics` is installed in `.venv` for exactly this.

**Done on 2026-09-05, and two things about it are worth carrying into the paper.**

*The stiffness is swept, not guessed.* A rotordynamic model needs bearing
stiffness, and we have no citable value: it is not in lecture 10, which tables
capacities only, and not in Khurmi. So the study sweeps `1e7` to `1e10` N/m,
which brackets anything a 45 mm bore deep groove ball bearing in a housing could
plausibly be, and reports the envelope. First bending runs 85.5 Hz at the soft
end to 129.1 Hz at the stiff end, and the margin on 58.7 Hz never falls below
**1.46x** against the 1.3x rule. **The verdict therefore does not depend on the
one input we cannot cite**, which is the only honest way to report a study that
has one.

*The hand estimate was described backwards.* Dunkerley returns 135.3 Hz and
ROSS on rigid supports returns 129.1, a 4.5 percent difference. `shaft_sizing.py`
calls Dunkerley a lower bound; on rigid supports it is an **upper** one, because
the ROSS model carries the overhung sheave and the real inertia distribution and
both lower the mode. Two methods agreeing inside 5 percent is the verification
`../00-COURSE/prior-art-review.md` says no previous submission attempted, and the
small disagreement is worth more than the agreement because it has a reason.

### Why S3 exists

A 500 mm rotor at 3,520 rev/min has a tip speed of 92.15 m/s. A hammer that releases at
that speed is a projectile. **Containment, not guarding**, is the requirement, and
S3 is what turns that sentence in the poster's safety block into a number.

---

## What every study writes down

A study that produces a picture and no numbers has not been done.

1. **The part, and which file in `03-CALCULATIONS/` it belongs to.**
2. **The load case in words**, before any software terms. What is pushing, what is
   holding, and why that represents the worst case.
3. **Material and its source.** From `../04-MATERIALS/`, not from the software's
   default library, and not silently.
4. **Mesh, and the convergence check.** Element type, size, and the result at two
   mesh densities. An unconverged result is not a result.
5. **Peak stress and where it is.** Location matters as much as magnitude, because
   a peak at a restraint is usually an artefact.
6. **The hand-calculated value it is being compared against**, with the percentage
   difference.
7. **The explanation of the difference.** Stress concentration the hand method
   ignores, a restraint that is stiffer than reality, a load applied as a point
   rather than distributed. Name it.

---

## Reading a result honestly

Three failure modes to avoid, all of which appear in submissions that look
polished:

- **Singularities reported as findings.** A sharp re-entrant corner produces a
  stress that rises without limit as the mesh refines. That is a meshing artefact,
  not a design problem. If the peak grows every time you refine, say so.
- **Restraints that are stiffer than reality.** A fully fixed face is infinitely
  rigid and no real joint is. It inflates local stress and can hide the real one
  elsewhere.
- **A factor of safety quoted without saying against what.** Yield or ultimate,
  and at which location. The software will happily report one against whichever
  it was configured with.

---

## Order of work

Do not simulate before the spec is frozen. A study run against a dimension that
later changes is a study run twice.

```
params.json frozen  ->  parts modelled  ->  S1, S2  ->  S3, S4  ->  M1  ->  write-up
```

S1's arrangement problem is CLOSED as of 2026-09-04, so it is no longer a blocker.
Open question 6 resolved to a side-mounted motor with a horizontal belt pull, and
the reactions S1 restrains against are published in `../02-SPEC/params.json` block
`rotor_shaft`: R_A 2,401 N and R_B 586 N at design load. Bearing B is loaded in
reversed sense, so restrain it accordingly rather than assuming it pushes up.

What S1 must NOT do is check itself against the ASME sizing alone. Khurmi's keyed
allowables are exactly 2:1, so the equivalent-twisting and equivalent-bending
routes are one route written twice. `shafting.md` owes a fatigue check, and that
is the number S1 should be compared against.


---

## S4, done 2026-09-10, and what it changed

**Verdict: PASS.** First mode **93.62 Hz** against a 58.67 Hz running line,
**1.60x**, clear of the 1.3x guard band M1 already holds the rotor to.

### Beams, not a solid mesh, and why

The frame is 40 square hollow sections with 5 mm walls on a 1.3 m footprint.
A tetrahedral mesh of that either fails to resolve the wall or runs to
millions of elements. The first attempt used an 11 mm minimum element on a
5 mm wall, which is the bad half of that trade, and had not finished after
several minutes. A welded space frame is what 3D beam elements are for, and
they give **member end forces** directly, which is what "the worst-loaded
member" in the row above actually means.

The solver is validated in `studies/S0b_frame_validation.py` against three
closed-form cases (cantilever deflection, simply supported deflection and
moment, cantilever first mode) and agrees to four decimal places.

**A validation caught a real error, and it is worth recording how.** The first
version of that check was written in the project's mm/N/kg mixture, the same
mixture the solver assembles in, and both were low by a factor of
sqrt(1000) = 31.6. They agreed to four decimals while both were wrong, and the
frame's first mode read 1.5 Hz. A validation written in the same units as the
thing it validates can only catch arithmetic slips, never a shared convention.
The check is now computed in strict SI so there is nothing left to share.

### Strength was never the question

| Member | Peak stress | Against yield |
|---|---|---|
| Worst overall (a bearing cross rail) | **1.26 MPa** | **198x** |

Hand check: a bearing cross rail as a simply supported beam with half the
rotor train at mid-span gives 3.36 MPa. The beam model reads **lower**, which
is the direction the hand model predicted: the rail is welded at both ends, so
its real condition lies between simply supported and fixed.

### Stiffness was, and three changes fixed it, two of them wrong first

Unbraced, the first five modes were **47.7, 48.6, 54.0, 62.5 and 65.1 Hz**.
Three sit BELOW the 58.67 Hz running line, so the machine would have passed
through them on every run-up.

| # | Change | Result | What it taught |
|---|---|---|---|
| 1 | Ten diagonals in the sway panels of both structures | 47.7 to 56.4 Hz | Bracing only the MAIN frame moved the lowest mode by **0.02 Hz**. The mode was in the motor bedplate, and the mode SHAPES said so rather than a guess |
| 2 | Legs directly under the two bearing pedestals | 62.6 Hz bounce removed | That bounce was the rotor's OWN support, at 1.07x |
| 3 | Feet under the motor bedplate posts | 57.4 to **93.6 Hz** | Upsizing those posts from brace to main section first moved the mode by under 1 Hz, proving the posts were never the soft part. The bedplate was standing on two 1200 mm cross members held only at their ends |

**And then four braces came back out.** Re-running S4 on each subset:

| Configuration | Mode 1 | Brace steel |
|---|---|---|
| All ten braces | 93.60 Hz | 54.7 kg |
| **Main frame only, six** | **93.60 Hz** | **39.1 kg** |
| Bedplate only, four | 55.75 Hz | 15.6 kg |
| None | 55.75 Hz | 0 kg |

The four motor bedplate diagonals change the first mode by **nothing**,
because change 3 had made them redundant: once the motor's load goes straight
into the ground, its panels have nothing left to rack. They were 15.6 kg of
steel doing no work, and one of the four ran straight through the line shaft,
which the interference sweep caught. Removed.

Frame mass **222.9 to 288.6 kg**, 29 percent more steel for **1.96x** the
first natural frequency.

### The mount frequency, which is what this study was really asked for

`chamber-mounting.md` reported **590 Hz** from a lumped model, and the note
above it warned that its two exclusions "both push the real figure DOWN".

They do, and by an order of magnitude. Before the bearing pedestal legs were
added, the rotor's own support bounced vertically at **62.6 Hz**, 1.07x the
running line. That is the mount frequency, and a lumped model that excluded
the cross rail it stands on was never going to find it. It is now designed
out rather than discovered in commissioning.


---

## S2's impact case, and why it is the PIVOT that sets it

Written 2026-09-11. The table above said "plus an impact load case" for two
weeks and never said what the case WAS, which meant S2 could not be run by
anyone but the person who wrote the row. Three candidate definitions were
worked and two of them are wrong in instructive ways.

**Not an energy balance over a stopping distance.** One hammer carries 823.6 J
about the rotor axis. Divided by any plausible crushing distance that is tens
of kilonewtons at the tip of a 50 x 6 mm bar, which would obliterate it. The
arithmetic is right and the model is wrong: a hammer does not deliver its whole
kinetic energy into one piece, and nothing in the project bounds the fraction
that it does.

**Not the feed's own strength either, though that number is now cited.**
`OPEN-QUESTIONS` 38 closed on a GFRP transverse compressive stress of
**103 N/mm2**, and over the hammer's 50 x 6 mm striking face that caps the blow
at **30.9 kN**. It is a real upper bound and it is not the governing one.

**THE HAMMER IS FREE-SWINGING, AND THAT IS THE BOUND.** A hammer on a pin can
only transmit what its own centrifugal force restores it against. The published
`rotor.pivot_load_N` is 9,026 N at a CG sitting **52.5 mm** out from the pin, so
the largest restoring moment about the pin is **473.9 N.m**, and the tip is
**120 mm** out from the pin:

    P_fold = 9,026 N x 52.5 mm / 120 mm = 3,949 N

**Above that the hammer folds back instead of resisting, which is what a swing
hammer is FOR.** So S2's impact case is a 3,949 N tangential force at the tip,
with the eye bore restrained, and it needs no assumption at all: every number in
it is already published.

**The hand check S2 is measured against**, bending in the plane of rotation,
`Z = 6 x 50^2 / 6 = 2,500 mm3`, `M = 3,949 x 120 = 474 N.m`:

| At `sigma_y` | Hammer yields at | Against the 3,949 N fold-back bound |
|---|---:|---:|
| 250 N/mm2, plain mild steel | 5,208 N | **1.32x** |
| 400 N/mm2, heat treated | 8,333 N | **2.11x** |

**DECIDED 2026-09-16 (OPEN-QUESTIONS 69): Fe E 400, Khurmi Table 2.5, with a 1.5 mm boss fillet.** The plain row below is kept as the reason. **1.32x is the number worth arguing about in the paper.** A hammer specified in
plain mild steel clears its own pivot bound by less than a third, and the
hammers are the one part of this machine designed to be consumed and replaced.
S2 exists to say whether the eye and the boss, which no formula here touches,
are tighter than the section is.

---

## S3's containment case, as a shear plug rather than a stopping distance

Written 2026-09-11, and it is deliberately NOT an equivalent-static-force
model, because that needs a stopping distance nothing in the project owns.

A hammer that loses its pin leaves at its CG velocity, which is
`omega x 182.5 mm` = **67.27 m/s** at 3,520 rev/min, carrying

    KE = 0.5 x 0.364 kg x 67.27^2 = 823.6 J

It strikes a 6 mm chamber wall end-on, so the plate has to shear a plug the
size of the hammer's own end, 50 x 6 mm, a 112 mm perimeter, through 6 mm:

    E_plug = perimeter x t x tau_u x t,   tau_u = 0.6 sigma_u

| At `sigma_u` | `tau_u` | Plug capacity | Against 823.6 J |
|---|---:|---:|---:|
| 410 N/mm2, mild steel | 246 N/mm2 | 991.9 J | **1.20x** |
| 470 N/mm2, upper mild band | 282 N/mm2 | 1,137.0 J | **1.38x** |

**1.20x is a thin containment margin and it is the whole reason S3 is worth
meshing.** The plug model gives the plate credit for pure shear over a clean
perimeter and none for membrane stretching, bending, or the stiffeners; a
finite element answer resolves those and can move the number either way. It
also ignores that the hammer arrives spinning and will not strike flat.

**Both exclusions in `chamber-mounting.md` apply here too**: this is the second
place in the project where a lumped hand model is knowingly optimistic and the
study exists to say by how much.

## S4 re-run, 2026-09-15, on the frame that carries the feed train

`OPEN-QUESTIONS` 63 predicted a failure and got one. The study now loads the
feed train (382 kg, off the built STEPs, shared across the bearing seats
`frame.py` writes into `frame_members.json`) and the trough with the chamber,
and it finds the rotor pedestal by name rather than as "the highest node",
which the superstructure had quietly made wrong. It also prints each mode's
shape: peak node, direction share and the member families moving most.

| Iteration | First mode | What the shape said | What changed |
|---:|---:|---|---|
| 1 | 12.55 Hz | roll arm tips, vertical | arms were brace-section cantilevers up to 742 mm |
| 2 | 23.49 | auger and countershaft arm tips | full-width roll beam at Y 77, inner towers, main-section arms |
| 3 | 41.57 | auger bearing A in X and Y | columns under every arm root, two-ended auger beams, tail to Y 571.5 |
| 4 | 42.54 | auger A along Y | auger leg to ground at X 150, countershaft knees |
| 5 | 43.51 | shafts' own axis, Y | LOW plan grid on the inner tower lines |
| 6 | 48.52 | whole superstructure racking, 93% X / 98% Y | sway diagonals in tower panels, end-plane centre columns |
| 7 | 49.68 | auger leg and countershaft arms along Y | leg Y brace, countershaft tie and plan diagonal |
| 8 | 55.31 | shared across the upper level | legs to ground under every tower column |
| 9 | 64.10 | base top rail moving 0.3 to 0.5 of peak | base Y and X diagonals in the new leg bays |
| 10 | 74.96 | still racking through brace-section diagonals | main-section diagonals where clear, remaining tower bays |
| 11 | 75.85 | auger bearing B beam along Y | two plan diagonals to the inner towers |
| 12 | **76.86** | | one plan diagonal from auger bearing A to the corner |

**Result, as built: 76.86 Hz, 1.31x the 58.67 Hz running line, clear of the
1.3x guard band. Strength is still not the question: 3.8 MPa worst member,
66x below yield.** With the base frame's own six diagonals stripped
(`--unbraced`) it falls to 69.3 Hz, 1.18x, so those diagonals still earn
their place. Frame mass 889 kg. The margin is thin; `OPEN-QUESTIONS` 67 lists
what it rests on.

## S4 again, 2026-09-15, with the hopper on brackets (OPEN-QUESTIONS 66)

The hopper and a full charge, 67.3 kg at the 1,000 kg/m3 bound chamber-mounting.md
already carries, now stand on four bracket arms from the inner towers, and S4 loads
them. **The new exit gate caught the first attempt at 27.47 Hz, 0.47x.**

| Iteration | Mode 1 | What the probe said | Change |
|---:|---:|---|---|
| 1 | 27.47 Hz | bracket tips, Y then X | one brace-section post per side, mid-span on a stringer |
| 2 | 53.78 | post tops in X | two main-section posts per side on existing joints, tie and Y diagonal |
| 3 | 62.24 | Y 407 post base twisting | inboard knees in XZ onto HIGH level members |
| 4 | 67.26 | post tops | column under the Y 407 post, strut from the bearing B column |
| 5 | 70.88 | post tops | arms lowered to the roll bearing housings: posts 160 mm shorter |
| 6, 7 | 70.8 to 71.0 | family ranking named the brackets | a strut and a plan diagonal, **no effect, both removed** |
| 8 | 73.44 | node probe: inner legs racking in Y from the ground | counter-diagonal in the inner base Y bays |
| 9 | **76.69** | node probe: whole machine swaying in X | counter-diagonal in every base X plane bay, main section |

**Result: 76.69 Hz, 1.31x. 3.1 MPa worst member. Frame 1,021 kg.**

Two things are worth keeping. First, iterations 6 and 7 were aimed at what the
member-family ranking named and did nothing; only the node-by-node probe found that
the sway started at the ground. Second, from iteration 8 on, candidates were tried on
the beam skeleton alone before any rebuild, a 15 s trial against a 10 minute frame
build: five bracket-side variants moved the mode under 1 Hz and were never built.
The margin moves with the charge's density, and the heavier charge is the worse
case. **Corrected 2026-09-16:** the figures first written here (76.05 Hz at the
481 kg/m3 working value, 78.97 Hz with no hopper) came off the skeleton harness at
an earlier iteration and contradicted the conclusion they were cited for. The full
S4 on the final frame, with only the charge density changed, reads 80.66 Hz empty,
78.87 Hz at 481 kg/m3, 78.23 Hz at 641 kg/m3 (the CEMA upper end) and 76.69 Hz at
1,000 kg/m3, monotonic, so the 1,000 kg/m3 bound is the conservative side and is kept.


## S5, 2026-11-29: can the frame be lighter? (studies/S5_frame_lightening.py)

S4 re-run unchanged (loads, masses, supports, solver) with whole member families on other standard
SHS sections; topology and CAD untouched. Baseline reproduces S4 exactly (76.75 Hz, 1.31x, 21.3 MPa).
Centreline mass 1,349.7 kg (overlaps at joints counted twice; the solid model's 1,203 kg stands).

| Case | Frame kg | Mode 1 | x 1x line | Verdict |
|---|---:|---:|---:|---|
| as built | 1,349.7 | 76.75 Hz | 1.31 | pass |
| super braces 75x4 (thinner wall) | 1,284.0 | 75.64 Hz | 1.29 | fail |
| stringers and columns 75x4 | 1,293.1 | 74.50 Hz | 1.27 | fail |
| super braces 60x5 | 1,268.6 | 73.68 Hz | 1.26 | fail |
| super braces 50x4 | 1,113.3 | 68.85 Hz | 1.17 | fail |
| super braces 40x3, stringers and columns 60x4 | 880.6 | 54.12 Hz | 0.92 | fail |

Stress never moves (21.3 MPa, the base cross rail). The frame is stiffness-bound at its sections:
no lighter section on any family keeps the first mode above 1.3x. Its mass is the price of the
layout (feed train on a superstructure up to Z = 1,575 mm), not of oversized members; lightening it
needs a lower feed train, a layout change. One case (every 75x5 member at 75x4) could not be
solved: S4's face-to-face weld detection left six nodes unjoined, so it is reported, not guessed.
