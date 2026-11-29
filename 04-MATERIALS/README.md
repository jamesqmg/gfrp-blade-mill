# Materials

The materials layer only counts if it changes a number in the design. A paragraph
about how steel is stronger than aluminium changes nothing and reads as padding.

Rewritten 2026-08-26 for the mill. The rotating-beam version is in git history.

Three pieces of work live here.

## 1. Material selection, properly

For each structurally significant part, run a real selection rather than an
assertion.

- State the function, the objective, and the constraints.
- Derive the performance index that follows from them, rather than quoting one.
- Build a property table for the candidates, with sources.
- Score in a weighted decision matrix, with the weights justified against the duty
  in `../02-SPEC/params.json`.
- State what the choice cost. Every selection trades something away, and naming it
  is what separates a selection from a preference.

The part that carries this section is the **hammer**, not the frame. A hammer is
a small, cheap, replaceable component whose material choice is governed by a
genuine three-way conflict: hardness to resist abrasion, toughness to survive
impact against an uncrushable tramp inclusion, and cost, because they are
consumables replaced in sets. Frames are governed by stiffness and are boring.

Output: the chosen material and its properties, written into
`../02-SPEC/params.json`, used by the calculations in `../03-CALCULATIONS/`.

## 2. Reliability, or what the factor of safety was actually buying

A factor of safety of two corresponds to some probability of failure. Stating
which one requires treating strength as a distribution rather than a table value.

Method:

- Take the ultimate strength and endurance limit as distributions rather than
  point values, with the spread sourced from published scatter for the material
  class.
- Propagate through the governing calculation.
- Report the dimension required for a stated reliability, next to the
  deterministic answer.

Keep the deterministic result as the primary answer in the paper. The
probabilistic result sits beside it and says what the safety factor bought. That
framing matters: the course teaches the deterministic method, and the point is to
illuminate it rather than to replace it. Khurmi section 6.7 gives the reliability
factor on the endurance limit, and section 27.14 the Weibull relation between
bearing life and reliability.

## 3. Degradation, and here the environment genuinely drives it

On the previous machine the honest answer was that the environment was benign. On
this one it is the opposite, and the difference is worth stating because it is
what makes the materials work load-bearing rather than decorative.

Glass fibre is harder than most tool steels. A mill reducing GFRP is running its
hammers, its liners and its screen against an abrasive continuously, so wear is
not a maintenance footnote, it is a design variable that sets a replacement
interval and a running cost.

Three mechanisms are real here:

1. **Abrasive wear of hammer tips and chamber liners.** This is the one that
   changes a number. Compare hardfacing, case hardening and carbide overlay
   against a published wear rate, and convert to a hammer set life in tonnes
   processed. That figure then feeds the cost-benefit analysis in the paper.
2. **Screen aperture growth.** The screen sets the coarse cut, so as its apertures
   wear open, the product drifts coarser and the classifier cut moves with it.
   This connects wear directly to product quality, which is the argument the whole
   machine rests on.
3. **Fretting at the hammer pivot bushings.** Oscillating rather than rotating
   contact, so it sits with `journal-bearing.md` in `../03-CALCULATIONS/`.

**Do not invent a corrosion story.** The feed is dry cured thermoset, indoors.
Corrosion is not the mechanism here and claiming it would be padding of exactly
the kind this file exists to prevent.

## A note on the materials-science temptation

James's side interest is materials science and this machine processes composites,
so there is an open invitation to write a materials paper. Resist it. The course
grades twelve power transmission elements. Materials work earns its place here
only where it changes a dimension, a life, or a cost. See the rule book.
