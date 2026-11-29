# Chamber mounting brackets

**Not an element. Geometry, the same standing as the frame, the chamber and the
chute: no element file owns it and none ever will.**
Author: design lead. Written 2026-09-08.
Script: `03-CALCULATIONS/scripts/chamber_mount.py`, five passes, all PASS.
Model: `05-CAD/scripts/chamber_mount.py`. Spec: `params.json` `chamber_mount`,
revision 18.

**Status: CLOSED. Closes `OPEN-QUESTIONS.md` item 16 and unblocks study S4.**

---

## What was open

Three files said the same thing in three places. `chamber.py`: *nothing attaches
this to the frame*. `chute.py`: *this part hangs off the chamber and the chamber
hangs off nothing*. `machine_assembly.py`: *the interference test above cannot
catch that, because a part that touches nothing clashes with nothing*.

That last sentence is the reason this stayed open for a day rather than being
noticed and fixed in ten minutes. **The model reported six clear interference
pairs whether the chamber was bolted down or floating in mid air.** Every
automated check in the CAD pipeline passed a machine whose 59.8 kg grinding
chamber was not connected to anything.

The standing rule from `frame.py` is that a guessed member is geometry
pretending to be structure, which is why the bracket was not simply drawn. It
was sized first, and this file is that sizing.

---

## Sources

There is no lecture on brackets, on bolted joints or on welded joints, so under
the precedence rule in the rule book this is **Khurmi throughout**.

| Used for | Source |
|---|---|
| Cleat bolts | Art. 11.18 to 11.20, eccentric load **perpendicular** to the bolt axis. Its worked Example 11.14 is a wall bracket bolted to a column, which is exactly this joint |
| Bolt allowable, 84 N/mm2 | The figure Example 11.14 is handed. Art. 8.12 explains why it is kept low: initial tightening stress |
| M12 dimensions | Table 11.1, coarse series. `dc` 9.858 mm, stress area 84.0 mm2 |
| Post weld | Art. 10.23, Case 1, direct shear plus bending, and the combined stress relations |
| Weld allowables | Table 10.5, coated electrode. **35 N/mm2 fatigue**, 98 N/mm2 steady |
| Edge distance | 1.5 d on the clearance hole |

**Declared outside the course material**, in the same way `shaft_rigidity.py`
declared its deflection limits rather than slipping them in: the **1.25
separation ratio** between a mount frequency and a forcing frequency, and the
**shear deformation term** in pass 5. Khurmi tables neither.

**Table 11.1, coarse series, the M12 row transcribed**, bracketing M10 and M14:

| Designation | Pitch mm | Core dia. `dc` mm | Stress area mm2 |
|---|---:|---:|---:|
| M10 | 1.5 | 8.160 | 58.3 |
| **M12** | **1.75** | **9.858** | **84.0** |
| M14 | 2 | 11.546 | 115 |

No interpolation: M12 is a discrete standard size chosen for the reason stated
in Pass 3 (Khurmi's caution on bolts under 12 mm), not read off a curve.

**Table 10.5, fillet welds row transcribed**, all four columns:

| Type of weld | Bare, steady | Bare, fatigue | Coated, steady | **Coated, fatigue** |
|---|---:|---:|---:|---:|
| Fillet welds (all types) | 80 | 21 | 98 | **35** |

Coated electrode is the row used, fatigue is the column held (Pass 4).

---

## Pass 1: the load, and the operating case is not the design case

Dead weight, measured off the models rather than estimated: chamber 31.9 +
screen 4.3 + chute 23.6 = **59.8 kg**.

Material holdup is where the honest work is. **Running, the chute is a transport
chute and not a bin.** 200 kg/h is 0.056 kg/s in free fall, so the holdup is
seconds of throughput and weighs almost nothing. The case that matters is the one
`chute.py` already names: a **plugged chute**, which is the arching failure its
outlet is sized against, where the volume fills.

| Volume | m3 |
|---|---|
| Chute collar void | 0.0459 |
| Chute transition void | 0.0346 |
| Chamber below the axis | 0.0308 |
| **Total, filled solid** | **0.1112** |

The bulk density that would settle this is the ANSI/CEMA 350 figure
`spur-gear.md` and `helical-gear.md` both still owe. **It is bounded rather than
assumed**, which is the same move `chute.py` made on the outlet:

| rho kg/m3 | Holdup kg | Total kg | Per bracket N |
|---|---|---|---|
| 200 | 22.2 | 82.0 | 201.2 |
| 400 | 44.5 | 104.3 | 255.8 |
| **1000** | **111.2** | **171.0** | **419.4** |

**The 1,000 kg/m3 row is held.** That is a plugged chute packed solid at the
density of water, and milled GFRP at preserved aspect ratio is nowhere near it.
It costs nothing to carry a bound this crude because nothing downstream comes
close to its limit.

---

## Pass 2: where a bracket can attach at all

This is the pass that fixed the shape of the part, and it happened before any
load was applied.

| | |
|---|---|
| Chamber end plate outer faces | Y = 240.5 and 502.5 mm |
| Chute end walls **cover them** | Z = 644.0 up to 950 mm |
| Bearing cross rails | Y = 171.5 and 571.5 mm, top face Z = **890.0** mm |

The chute is a shroud. Its end walls cover **the whole lower half of each end
plate**, from the knuckle to the horizontal joint at the rotor axis. There is no
exposed chamber below Z = 950 to bolt to. The frame, meanwhile, stops 60 mm
**below** that line.

**So the bracket has to rise 60 mm and reach 69.0 mm in Y at the same time**, and
the load line leaves the frame at 41 degrees. It is a knee and not a foot, and
the chute decided that rather than anyone choosing it.

Bolt positions then have to land on a 286 mm radius disc:

| Bolt | r mm | Edge mm | Need mm |
|---|---|---|---|
| X 160, Z 992 | 165.4 | 120.6 | 19.5 |
| X 240, Z 992 | 243.6 | 42.4 | 19.5 |
| X 160, Z 1042 | 184.6 | 101.4 | 19.5 |
| **X 240, Z 1042** | **257.0** | **29.0** | 19.5 |

The last row is what sets `bracket_x_offset_mm` at 200. Further out and the edge
distance runs out; further in and the bracket pair stops resisting roll about the
rotor axis.

---

## Pass 3: cleat bolts, Khurmi Art. 11.20

The load arrives at the plate face, Y = 240.5, and leaves through the post,
centred on the rail at Y = 171.5. **e = 69.0 mm.**

**Which edge it tilts about, because getting it backwards swaps L1 and L2.**
Load down at the face, reaction up inboard of it, so the couple presses the
**top** of the cleat into the end plate and pulls the **bottom** away. Tilting
edge is the top at Z = 1067 and the **lower bolts are the loaded pair**.

| | |
|---|---|
| L1, L2, n | 25 mm, 75 mm, 4 |
| Direct shear per bolt, `Ws = W/n` | 104.9 N |
| Tensile from the moment, `Wt = W e L2 / 2(L1^2 + L2^2)` | 173.6 N |
| Equivalent tensile `Wte` | 222.9 N |
| Equivalent shear `Wse` | 136.1 N |
| Core diameter required at 84 N/mm2 | **1.84 mm** |
| M12 actual | 2.65 N/mm2, **margin 32x** |

**The bolt is therefore not sized by load.** A 1.8 mm core diameter is not a
fastener, it is an arithmetic result, so the size has to come from somewhere else
and the somewhere is named rather than left implied: Khurmi's caution against
bolts under 12 mm where heavy initial tightening stress can be induced, and the
edge distances in pass 2, which need a 12 mm cleat to bear on. **M12 is the
smallest size satisfying both.**

Bolt bearing on the 6 mm end plate is 1.46 N/mm2. Not a case.

---

## Pass 4: post weld, Khurmi Art. 10.23 Case 1

**Two joint types, one each, and it is a maintenance decision as much as a
structural one.** The post is **welded** to the rail; the cleat is **bolted** to
the chamber. The bracket therefore stays with the frame and the chamber lifts
straight out once sixteen bolts come off, which is the same withdrawal path
`OPEN-QUESTIONS` 17 needs for the screen.

The post is the **same 75 x 75 x 5 section as the rail it stands on**, so its
footprint matches exactly and it welds along both edges without a spreader
plate. Only the two runs lying in the bending plane are counted, l = 75 mm each.
Ignoring the two transverse runs is conservative and keeps this on Khurmi's Case
1 as written.

| | |
|---|---|
| Throat area, `1.414 s l` | 636 mm2 |
| Section modulus, `s l^2 / 4.242` | 7,956 mm3 |
| Direct shear `tau = P/A` | 0.659 N/mm2 |
| Bending `sigma_b = P e / Z` | 3.637 N/mm2 |
| **Max shear `tau_max`** | **1.934 N/mm2** |
| Max normal `sigma_max` | 3.753 N/mm2 |

Against Table 10.5: **18x on the fatigue row**, 51x on the steady row.

**The fatigue row is the one held.** A mill housing is not a steady load case,
and reaching for the steady column because the number is bigger is the same move
as taking a footstep bearing allowable for a hammer pivot, which cost this
project a full reconciliation two days ago.

---

## Pass 5: the check that governs, and it nearly went unasked

Two forcing frequencies reach this mount through the frame.

| | Hz |
|---|---|
| 1x rotor, unbalance, 3520 rpm | **58.67** |
| Pin pass, 6 hammer stations | **352.00** |

A mount frequency must clear each by 1.25, above or below.

### (a) As first drawn, and it is kept in the record

A 12 mm plate web with the cleat cantilevered off its **top**, so the cantilever
ran the full 115 mm from rail to bolt group.

**57.3 Hz. That is 0.98x running speed, the worst value the ratio can take.**

**Every strength check in passes 3 and 4 passes this bracket by more than thirty
times, and none of them can see the problem.** It is not weak. It is resonant.

### (b) Fix one, and it is free

Put the horizontal arm at the **bottom** of the cleat instead of the top. The
bolts do not move and the cleat does not move, but the load now enters the post
71 mm above the rail instead of 115, and `f` goes as `h^-1.5`.

**117.4 Hz, 2.00x running. Reordering two plates bought twice the frequency at
zero cost.** Worth recording that the first fix reached for was a thicker web,
14.1 mm computed and 16 mm in stock, which would have paid metal for something a
fabrication sequence gives away.

### (c) Fix two, adopted

A **75 x 75 x 5 post, which is an offcut of the rail it stands on**:
`frame.main_member`, already specified, no new stock.

`I = 1,149,167 mm4` about **either** axis, because it is square and closed.

**589.9 Hz. 10.06x on 1x rotor, 1.68x on pin pass.**

| Flexibility term | mm/N | Share |
|---|---|---|
| Bending, `h^3 / 3EI` | 5.191e-07 | 30 percent |
| **Shear, `h / (G As)`** | **1.183e-06** | **70 percent** |

The post is 0.95 section depths tall, so **shear dominates**. On the Euler term
alone this would read 1,068 Hz, 1.8 times too stiff, which is a number worth
nothing. For the slender plate in (a) the same term is worth under 1 percent,
which is the honest reason it is usually left out and the reason it cannot be
left out here.

### Why (c) rather than stopping at (b)

(b) passes, and stopping there would have been easy. But **(b) sits between the
two forcing frequencies**, 2.00x above one and 0.33x below the other, and it
holds that place only if the lumped model is right. The model openly excludes
rocking about the rotor axis and the local flexibility of a 6 mm end plate around
a bolt group, and **both of those can only push the frequency down**, toward the
1x line it is 2.00x clear of.

(c) sits **above both**. A margin of 2.00 survives being somewhat wrong. A margin
of 10.1 survives being wrong.

---

## What this model does not cover

One lumped mass on four springs, finding translation only. Rocking about the
rotor axis and local end plate flexibility are outside it. **Those are exactly
what a finite element model is for**, they belong to study S4 and to the modal
study, and 590 Hz is the figure those now have to beat.

Until this file existed **S4 had no load path to apply at all**, which is
precisely why `05-CAD/SIMULATION.md` said it could not be run honestly.

---

## The finding worth carrying into the paper

**A bracket can be thirty times strong enough and still be the wrong bracket.**

Bolt stress runs at 3.2 percent of allowable. The weld runs at 5.5 percent of its
fatigue allowable. Strength never had a vote in this design. What decided it was
where the chute left room, and a natural frequency that no stress calculation
computes.

This is the verification-loop argument from `00-COURSE/prior-art-review.md` in
its cleanest form: not a second route to the same number, but a **second question
that the first route cannot ask**.

---

## Verification

| Check | Result |
|---|---|
| Bolt edge distances on the end plate | PASS, worst 29.0 against 19.5 mm |
| Cleat bolts, Khurmi 11.20 | PASS, 32x |
| Post weld, Khurmi 10.23, **fatigue** row | PASS, 18x |
| Mount frequency clear of 1x rotor | PASS, 10.06x |
| Mount frequency clear of pin pass | PASS, 1.68x |

In the model, `05-CAD/scripts/machine_assembly.py`:

- integration checks 12 to 14: the brackets **stand on the rails**, **span both
  end plates**, and **clear the chute crown**
- interference: 15 pairs, all clear
- **two-sided contact probe**: the bracket set shifted +0.5 mm in Y must hit the
  chamber and shifted -0.5 mm must also hit, because contact and a gap both read
  as 0.00 cm3. Both hit at **12.909 cm3**, against **12.909 cm3** by hand from two
  cleats of 120 x 100 less four holes plus two arm ends of 120 x 12, swept half a
  millimetre. Exact.

The probe matters more here than anywhere else in the model: a bracket that
misses the chamber is precisely the failure `OPEN-QUESTIONS` 16 was about, and it
is invisible to every other test in the file.
