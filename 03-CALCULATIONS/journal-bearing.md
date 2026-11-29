# Hammer pivot bushing

**Element 9, sliding contact bearing. Lecture 9.**
Author: Johann Sebastian R. Benito. Returned 2026-09-02.
Source: `INBOX/journal-bearing-return-template.pdf`, 8 pages.
Reconciliation: `03-CALCULATIONS/scripts/journal_bearing_reconciliation.py`.

**Status: RETURNED, NOT CLOSED.** The method is sound and reproduces exactly.
The sizing does not survive contact with our hammer, and the reason is a date.

---

## The date, which is most of the story

His file is dated **2 September** and its *SPEC sheet revision used* field is
**blank**. The ten ownerless design inputs, SPEC 42, 43 and 44 among them, were
not set until **5 September**. So he was working from a sheet on which the three
rows he was asked to publish showed PENDING, and the brief correctly told him to
derive them himself.

He did exactly that, and he flagged every assumption he had to make to do it.
**Nothing below is a mistake by him.** It is the cost of a three-day gap between
a file going out and its prerequisites being set, and it is the first hard
evidence for how much that gap costs.

---

## Pass 1: his method reproduces

Re-running his arithmetic on his own inputs returns all six of his published
intermediate values to within 1 percent: `F_c` 1161.7 N, `F` 2904.1 N, `p` 5.67,
`tau` 7.22 MPa, `Q_g` 57.12 W, `Q_d` 60.93 W. The method is read correctly, so
everything after this is a disagreement about inputs and not about method.

His method is also **better than ours in one respect and it should be kept**. He
sizes the hammer from a *single-strike fracture energy* criterion, `(1/2) m v² >=
K_f E_f`, which asks the question we never asked: is the hammer heavy enough to
break what it hits? Our 309 g came from geometry, the bar that reaches the swing
circle. His is the functional requirement, ours is the packaging one, and a
design wants both.

**Our hammer passes his criterion 14.0x over.** That is a genuine independent
confirmation of SPEC 43 and it is worth stating in the paper.

---

## Pass 2: the same method on our numbers

| Input | His | Ours (canonical) | Why they differ |
|---|---|---|---|
| Hammer mass | 45 g | **309 g** | SPEC 43, set 5 Sep. His is a *minimum* of 20.4 g plus his own selection |
| CG radius | 190 mm assumed | **182.5 mm measured** | Off `05-CAD/scripts/hammer.py` |
| Hammer tip radius | 230 mm | **250 mm** | See the error below |
| Hammer thickness | 25 mm assumed | **6 mm** | SPEC 58 |
| Rotor axial width | 300 mm assumed | **147 mm modelled** | 4 discs at 45 mm pitch |
| Hammer count | 14, as 7 rows x 2 | **18**, as 6 pins x 3 gaps | SPEC 42 |
| Pivot pin | 16 mm | **16 mm** | **Agree** |
| Bushing length | 32 mm | **6 mm available** | The eye is only as deep as the plate |

**Design load goes from 2,904 N to 19,156 N, a factor of 6.60.** Then:

| Check | His result | On our hammer | Verdict |
|---|---|---|---|
| Pin, double shear | 7.22 MPa, FS 19.4 | 47.6 MPa, **FS 2.94** | **Still passes** |
| Bushing pressure `p` | 5.67 N/mm², FS 1.85 | 199.5 N/mm², **FS 0.05** | **Fails 19x** |
| Heat balance | FS 1.07 | Qg 377 W vs Qd 11 W, **FS 0.03** | **Fails 33x** |

Bushing length the pressure check needs: **114 mm**. Length the heat check
needs: **198 mm**. Length a 6 mm hammer plate offers: **6 mm**.

---

## One real error in the returned file

He places the hammer tip at a **230 mm** radius, "rotor radius 250 mm less 20 mm
running and housing clearance". That double-counts a clearance that lives
*outside* the swing circle. `rotor.diameter_mm` = 500 mm **is the hammer swing
circle**, not the disc and not the housing bore; the 30 mm of tip clearance sits
between it and the screen, in `chamber.tip_clearance_mm`.

His own file contains the contradiction: he verifies `omega x 0.25 m = 92.15 m/s`
against SPEC 13 on the previous line, which puts the tip at 250 mm, and then
places it at 230 mm. At 230 mm the tip speed would be 84.8 m/s and SPEC 13 would
be wrong.

The effect is small here, 3.9 percent on `r_cg`, and it is dwarfed by the mass
difference. It is recorded because it is a **units-of-meaning** error rather than
an arithmetic one, and those propagate silently.

---

## The one useful analytical result

**A bigger pin cannot fix the heat check, and that is the first thing anyone
will try.**

    Q_g = f F (d_p . dTheta . f_osc)        generation
    Q_d = C (d_p . L_b) . dT                dissipation

`d_p` appears once on each side and **cancels exactly**. Only `L_b`, the load,
the duty assumptions or the cooling can move this check. Which also means the
16 mm agreement between his pin and SPEC 44 confirms nothing: neither route was
constrained by pin diameter.

---

## The reductio: no hammer at all satisfies this allowable

Write the hammer as what it is, a flat bar, and note that the eye is only as
deep as the plate, so `L_b = t`:

    m   = rho . L . w . t
    p   = K_s . m . omega^2 . r_cg / (d_p . L_b)
        = K_s . rho . L . w . omega^2 . r_cg / d_p

**Thickness cancels.** Thickening the hammer adds bearing length and mass in
exactly the same proportion, so bearing pressure does not move at all. At our
length, speed and CG radius this leaves `p = 4.106 N/mm² per mm of hammer
width`, and therefore:

| | |
|---|---|
| our 50 mm wide hammer | `p` = 205.3 N/mm² |
| widest hammer meeting 10.5 N/mm² | **w = 2.56 mm** |
| pin needed to carry 50 mm at 10.5 | **d_p = 313 mm**, inside a 320 mm disc |

**No geometry that reaches the 500 mm swing circle satisfies `p_allow` = 10.5
N/mm² at `K_s` = 2.5.** That is not a tight design, it is an impossible one,
and an impossible constraint is usually the wrong constraint.

### What therefore does not work, so nobody spends a week on it

- **A thicker hammer.** Thickness cancels exactly.
- **More hammers.** Each keeps its own pivot and its own centrifugal load, so
  per-pivot pressure is unchanged and the *pin* then carries three hammers
  instead of one. This makes `OPEN-QUESTIONS` item 13 worse, not better.
- **A bigger pin.** It helps `p` linearly but **cancels out of the heat balance
  entirely**, so it cannot fix both checks at once.

---

## Where the resolution probably is, and where it is not

**The heat check is built on a deliberately brutal duty assumption.** He bounds
the oscillation frequency at `f_osc <= N/60` = 58.67 Hz, one kick-back per
revolution, continuously, and says so. At full swing the hammer is pinned out by
7.66 kN of centrifugal force and does not oscillate continuously; it moves on
impact. So the real duty is intermittent by a large and unquantified factor, and
he flagged this himself. **This check is probably recoverable.**

**The pressure check is not.** `p = F / (d_p L_b)` is projected area against
load. It carries no duty assumption, no friction coefficient and no cooling
model. At 199.5 N/mm² against a 10.5 N/mm² allowable it fails on arithmetic that
has nowhere to hide.

Two of its three inputs are still worth challenging:

- **`p_allow` = 10.5 N/mm²** is the footstep intermittent bracket from
  **lecture 9 slide 74**, applied "by analogy". Transcribed in full, all four
  bands the slide gives for allowable footstep bearing pressure:

  | Condition | Allowable `p` |
  |---|---|
  | Rubbing speed 15-60 m/min | `p v <= 42` (N/mm2, m/min) |
  | Rubbing speed over 60 m/min | 0.7 N/mm2 |
  | **Intermittent service** | **10.5 N/mm2** |
  | Very slow speeds | 14 N/mm2 |

  The slide also gives `f = 0.015` for the footstep coefficient of friction,
  not used here since this is a pivot bushing check, not a footstep design.
  No interpolation: "intermittent service" is a named band, not a value read
  off a continuous scale. A hammer pivot is not a footstep bearing, which is
  exactly why this input is flagged rather than trusted outright.
- **`K_s` = 2.5** is carried over from **Lec 10 Table 5** (see `bearings.md`
  section 3, slide 42), "heavy shock load", applied here by the same analogy
  as `p_allow`: lecture 9 has no service-factor table of its own for sliding
  bearings, so the rolling-bearing lecture's factor is borrowed. It is applied
  on top of a centrifugal load that is steady, not shock. The shock is what
  the *hammer face* sees, not what holds the pin.

---

## What this changes

Nothing in `params.json` moves. Under the canonical rule his file is a second
route, and on the one row where both routes speak, SPEC 44 pin diameter, **they
agree at 16 mm**. SPEC 42 and 43 stay at 18 and 0.309 kg.

What changes is that **an unresolved item has been found in our own geometry**,
not in his: a 6 mm hammer plate does not give enough bearing length to carry its
own centrifugal load on a plain bushing. Raised as `OPEN-QUESTIONS` item 19.

**This is the verification catch the project is differentiated on.**
`00-COURSE/prior-art-review.md` records that no previous submission checked a
result by a second route. This is what happens when you do: two files that were
each internally consistent, and the disagreement between them was a real design
problem in neither of them alone.
