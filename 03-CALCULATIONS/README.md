# Calculations

One file per machine element. This is the graded core of the project, so treat it
as the deliverable rather than as workings behind the model.

Rewritten 2026-08-26 for the mill. The rotating-beam list is in git history.

## File per element

Twelve elements, one per lecture topic, plus the two the course assumes but never
lectures:

```
flat-belt.md      pulleys.md        v-belt.md         wire-rope.md
chain.md          flywheel.md       clutch.md         brake.md
journal-bearing.md  bearings.md     spur-gear.md      helical-gear.md
shafting.md       keys.md
```

**Both `flywheel.md` and `helical-gear.md` are now in**, and both were absent from
the previous machine's list. That is the correction worth understanding rather
than just noting. On the fatigue tester, a flywheel had no speed excursion to
smooth, so including one would have been decoration. Here the load is
intermittent by measurement: Cheng et al. recorded roughly 3,300 VA idle against
6,300 VA peak during comminution. **That is peak-to-idle, not a coefficient of
fluctuation**, and `flywheel.md` must derive `Cs` from the duty cycle rather than
reuse 1.91. See `../02-SPEC/params.json`, key `power.peak_to_idle_ratio`, which
carries the whole warning.

Three notes specific to this machine:

- `shafting.md` is the graded centre of gravity. The rotor shaft carries an
  overhung sheave. **The arrangement is CLOSED as of 2026-09-04**: open question 6
  resolved to a side-mounted motor giving a horizontal belt pull, and the reactions
  are published in `../02-SPEC/params.json` block `rotor_shaft`. Do NOT read
  `../01-PROPOSAL/figures/fig_moment.py` for this: that folder is frozen as the
  record of what was pitched and its -19 N is superseded twice over. The live
  analysis is `scripts/rotor_shaft_reactions.py`.
- **`bearings.md` must not fit the same bearing at both stations.** At 417 N
  running, bearing B sits exactly on the 0.01C minimum load of a bearing sized for
  A. Identical bearings is what makes B skid. See the same spec block.
- `wire-rope.md` is a **sack hoist** duty: low cycle, sized on static strength
  with a `D/d` bending penalty. It is explicitly not a fatigue calculation.
- `journal-bearing.md` covers the **hammer pivot bushings**, which oscillate
  rather than rotate. Check the `pv` limit at oscillating duty, not at continuous
  rotation.

## Where each element's method comes from

**Lectures first, Khurmi second, anything else last and named.** Dr. Honra marks
against what he taught, so where a lecture exists it governs both the method and
the symbols, even where the book does it differently.

| File | Governing source | Units |
|---|---|---|
| `flat-belt.md` | Lec 1, Flat Belts | SI |
| `pulleys.md` | Lec 2, Pulleys | SI |
| `v-belt.md` | Lec 3, V-belts and Ropes | SI |
| `wire-rope.md` | Lec 4, Wire Ropes. `A = 0.38 d^2` | SI |
| `chain.md` | Lec 5 plus the roller and silent chains handout | **English, hp** |
| `flywheel.md` | Lec 6, Flywheels. `I` in kg.m2, `Cs` from the duty cycle | SI |
| `clutch.md` | Lec 7, Clutches | SI |
| `brake.md` | Lec 8, Brakes | SI |
| `journal-bearing.md` | Lec 9, Sliding-Contact Bearings. `Qg = fWv` | SI |
| `bearings.md` | Lec 10, Rolling Contact Bearings. `L = (C/W)^k`, `L = 60 N Lh` | SI |
| `spur-gear.md` | Lec 11, Spur Gears. Lewis, `P = Wt v`, `v = pi D N / 60` | SI |
| `helical-gear.md` | Lec 12, Helical Gears. Tangential and axial load from helix angle | SI |
| `shafting.md` | **No lecture exists.** Khurmi, torsional and bending stresses | SI |
| `keys.md` | **No lecture exists.** Khurmi | SI |

Lecture PDFs are one level above `Project/`, and `../../qot/` holds worked
problems with answer keys in exactly the notation he expects. Check a worked
example there before inventing a symbol.

Symbols from the lectures, not from habit: `I` mass moment of inertia in kg.m2,
never `J`. `W` for load on a bearing. `C` basic dynamic load rating. `N` in
rev/min, `omega` in rad/s, `P` in watts.

## What every file contains

1. **What is being sized, and against what requirement.** Cite the key in
   `../02-SPEC/params.json`.
2. **The governing equation, written out**, naming the lecture and slide it comes
   from, or the Khurmi section if no lecture covers it.
3. **Every coefficient, with its source table.** "Service factor 1.4 (Lec 5,
   moderate shock, 10 h/day)" rather than "service factor 1.4". If it came from
   outside the lectures and Khurmi, say so explicitly rather than quietly.
4. **The arithmetic**, in enough detail to be followed.
5. **The result, and what standard size it rounds to.** Real machines use stock
   sizes, so state the calculated value and the selected commercial size
   separately.
6. **The check.** Compare against the allowable, state the resulting factor of
   safety, and say whether it passes.
7. **The published parameter.** Name the key in `../02-SPEC/params.json` this
   result writes to. Several are currently `null` on purpose so that any script
   depending on them fails loudly rather than inheriting a placeholder.

## Verification, which is where the marks nobody else collected are

Every previous paper computes a number and stops. For at least the rotor shaft and
one drive element, do one of these and write it up:

- **Second analytical route.** Size the shaft by the ASME code method and again by
  a fatigue method with stress concentration, and compare.
- **FEA against hand calculation.** Run a static stress study on the computed
  geometry and compare peak stress against the hand-calculated value. Report the
  difference and explain it. A 15 percent discrepancy explained is worth more than
  a perfect match asserted. Scope and rules are in `../05-CAD/SIMULATION.md`: only
  parts we design are meshed, never catalogue parts.
- **Limiting case.** Push a parameter to a limit where the answer is known and
  confirm the formula returns it.

Write up disagreements rather than hiding them. A discrepancy you explain is
evidence you understand the method.

## Nomenclature

Keep a running list of every symbol in order of first appearance. The template
requires it at the end of the computation chapter, and rebuilding it afterwards
from a finished chapter is miserable.
