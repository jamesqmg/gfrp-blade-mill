# Line shaft

Not a lecture element. Written 2026-09-10 to close `OPEN-QUESTIONS` 55.
Script: `03-CALCULATIONS/scripts/lineshaft.py`. Every number below is printed by it.

**There is no shafting lecture in this course**, so the method is Khurmi, the
same as `shafting.md` and `countershaft.md`. Khurmi names this part outright,
which is why the file is called what it is. Art. 14.4:

> Transmission shafts. These shafts transmit power between the source and the
> machines absorbing power. The counter shafts, **line shafts**, over head
> shafts and all factory shafts are transmission shafts. Since these shafts
> carry machine parts such as pulleys, gears etc., therefore they are
> subjected to **bending in addition to twisting**.

**Who derived this.** Ilio, 2026-09-10.

---

## Result

| | |
|---|---|
| Why it exists | Three drives leave the motor; an IEC 132M has **one** 38 x 80 mm shaft extension |
| Feed drive | **1:1**, two B-section belts, 125 mm sheaves, off a second motor shaft extension |
| Design torque | **13.91 N.m**, chain branch 7.05 plus flat belt branch 6.86 |
| Shaft diameter | **30 mm**, from 26.77 mm required at the worst Km/Kt corner |
| Bearing span | 280 mm; sheave at 55, flat pulley at 145, sprocket at 225 |
| Max bending moment | **50.85 N.m** at the sheave, all three pulls stacked |
| Reactions | A 924.6 N, B 453.4 N, no axial component |
| Max deflection | 0.0482 mm against the L/3000 rule of 0.0933 mm, **1.9x** |
| Bearings | 30 mm bore deep groove, 88,800 hours |

Seventeen checks, all passing.

---

## 1. The gap was invisible to every check the project had

`machine_assembly.py`'s interference sweep reads clear on all sixteen parts. It
cannot see this, and the reason is worth stating: **nothing is touching**. The
driver sheave and the chain sprocket are placed correctly with respect to one
another and there is no shaft underneath either of them. A clearance test
answers "do two solids overlap", and the failure here is that a solid is
missing.

Three drives leave the motor:

| Drive | To | Power | Element file |
|---|---|---|---|
| V-belt | rotor | 4.61 kW | `v-belt.md` |
| Roller chain | countershaft | 0.9 kW | `chain.md` |
| Flat belt | classifier fan | 1.1 kW | `flat-belt.md` |

The third had never been modelled at all. `drives.flat_belt.driver_pulley_mm`
is 224 mm and its own source note calls it the **motor** pulley.

An IEC 132M motor's shaft extension is 38 mm diameter by 80 mm long. The driver
sheave's hub is 60 mm of that on its own, leaving 20 mm. Two more hubs do not
fit, and no amount of moving them makes them fit.

---

## 2. Four architectures, and why three were rejected

**Rejected: widen the motor sheave and take the line shaft off extra grooves.**
Mechanically sound, and the load path is already sized, because `clutch.md`
sized the centrifugal clutch on **1.5 times the motor's full rated torque**
(40.7 N.m), not on the rotor's share. It fails on a coupling nobody had looked
at: `vbelt.sheave_width_mm` is read by nine files, including
`driven_sheave.py`. Widening the **driver** face would silently widen the
**driven** sheave on the rotor shaft, which needs no extra grooves at all, and
would carry into `clutch.py`, `key_sizing.py` and `rotor_shaft_reactions.py`.
One spec key is standing in for two different parts.

**Rejected: re-split the existing three belts, two to the rotor and one to the
line shaft.** Geometrically free: it needs no new sheave and no wider face, and
the capacity works out (two belts carry 8.64 kW against the rotor's 6.92 kW
design). It fails on the one result in this project known to be sensitive.
`vbelt.overhung_pull_N` would fall from 1840.9 N to 1227.2 N, and
`OPEN-QUESTIONS` 6 closed on the finding that **the belt pull is what keeps
`|R_B|` out of the near-zero band** where a bearing's rolling elements skid
instead of rolling. Cutting that pull by a third walks bearing B back toward
the failure the whole motor-beside-the-rotor layout was chosen to avoid. The
cheapest option on the page is the one that undoes the most careful decision
in the project.

**Rejected: hang the auxiliaries off the rotor shaft.** Wrong speed (3520
against the 1760 both auxiliary drives are sized for) and it loads the rotor
shaft's overhang, a closed element.

**Chosen: a second shaft extension on the motor drives a 1:1 V-belt to a line
shaft, and the line shaft carries the flat-belt pulley and the chain sprocket.**
This is Khurmi Art. 18.11 item 5, the compound belt drive, and **Example 18.1
is the same arrangement worked**: an engine drives a line shaft by belt, and a
second pulley on that line shaft drives onward to a machine.

**Why 1:1.** A ratio was free to choose and every ratio except unity costs a
re-opened element. `chain.md`'s `input_rpm` is 1760 and `flat-belt.md`'s driver
pulley turns at 1760. At unity this shaft is a **relocation of two drives, not
a reduction**, and both closed files stay closed. The feed V-belt does no speed
work, and that is the right answer rather than a wasted one.

**What it costs, stated plainly.** The motor must be **ordered** with a second
shaft extension. That is a standard IEC option, and it is recorded in
`lineshaft.motor_second_shaft_extension` as a requirement placed on the
purchase, not as a claim about a catalogue part this project has opened.
`frame.MOTOR_FRAME_NOT_CITED` already records that this motor is an uncited
envelope; this joins that record rather than hiding behind it.

---

## 3. The feed drive, at unity ratio

Lecture 3's equations, unchanged from `v-belt.md`. The mass per metre is
back-derived from that file's own published pair (`FC` = 102.26 N at
`v` = 23.038 m/s) rather than re-read from the lecture table, so the two files
cannot drift apart.

| | |
|---|---|
| `v` = pi D N / 60 | 11.519 m/s, inside Lecture 3's 5 to 25 m/s window |
| `FC` = m v^2 | 25.57 N |
| `F1` = `FT1` - `FC` | 274.43 N |
| Arc of contact | **180 deg**, exactly, because the sheaves are equal |
| `F1/F2` = e^(f theta csc beta) | 25.117 |
| `F2` | 10.93 N |
| Power per belt = (`F1` - `F2`) v | 3,035 W |
| Design power = 2.0 kW x 1.5 | 3,000 W |
| n = P_design / P_per_belt | **0.988** |

### The rounding rule lands just the right side of a line, and two belts are fitted anyway

Lecture 3 says n always rounds up, and 0.988 rounds up to **one belt**. That is
a 1.2 percent margin, which is not a margin: it is a rounding rule landing on
the correct side of a line by accident. A single V-belt also has no redundancy,
and this drive carries both the fan the classifier needs and the feed the mill
needs.

**Two belts are fitted, and this is declared as a departure from the rule
rather than presented as its result.** The second belt costs 19 mm of face
width and takes capacity to 2.02x design.

---

## 4. Loads, and the one that matters

| Load | Value | Station |
|---|---|---|
| V-belt pull, (`F1` + `F2` + 2`FC`) x 2 x 1.5 | **1,009.5 N** | 55 mm |
| Flat belt pull, from `flat-belt.md` | 143.5 N | 145 mm |
| Chain pull, limiter-capped | 225.0 N | 225 mm |

**The chain branch is sized on the limiter, referred.** `countershaft.md`
established that a torque limiter's setting is the design torque for everything
the limiter protects. At 4:1 that 28.2 N.m appears here as 7.05 N.m.

**A cross-check that holds and was not arranged.** A chain has one tension.
`T/r` at this sprocket gives **224.6 N** against the **225.0 N** that
`countershaft.chain_pull_N` publishes at the driven sprocket, two files and one
derivation apart.

---

## 5. Reactions, and a worst case rather than a chosen one

Every one of the three pull directions is a **free layout call**. Rather than
choose three angles and collect a flattering answer, all three are taken
coplanar and in the same sense. `countershaft.py` made the same choice for the
same reason.

| | |
|---|---|
| Reaction at A | 924.6 N |
| Reaction at B | 453.4 N |
| M max, all pulls stacked | **50.85 N.m** at the sheave |
| M max, Khurmi Example 14.9 arrangement | 45.04 N.m |

Khurmi **Example 14.9** is this shaft's textbook twin: a line shaft on two
bearings carrying two pulleys, one driven by a motor belt and one driving
onward, with the two belt pulls in **perpendicular** planes. That arrangement
is 1.13x cheaper here and this machine could be built to give it. It is not
claimed, because nothing fixes the directions yet, so fixing the layout later
can only make this shaft safer.

---

## 6. ASME sizing, and the finding

| Km | Kt | `Te`, N.m | d torsion | `Me`, N.m | d bending |
|---|---|---|---|---|---|
| 2.0 | 1.5 | 103.8 | 23.26 | 102.8 | 23.18 |
| 2.0 | 3.0 | 109.9 | 23.71 | 105.8 | 23.41 |
| 3.0 | 1.5 | 154.0 | 26.53 | 153.2 | 26.49 |
| 3.0 | 3.0 | 158.1 | 26.77 | 155.3 | 26.61 |

Governing **26.77 mm**, selected **30 mm** from Khurmi Art. 14.5's series.

### Bending governs this shaft and torsion does not

This is the opposite of the countershaft beside it, and the reason is the belt
that feeds it. The shaft carries **13.91 N.m**, the smallest design torque
anywhere in this machine, while the V-belt pulls **1,009 N** between its
bearings, **4.5 times** the chain pull it delivers. The shaft is sized by the
drive that arrives, not by the power that leaves.

**A line shaft is a bending problem wearing a transmission's clothes**, which
is exactly what Art. 14.4 is warning about when it says these shafts see
bending *in addition to* twisting. The intuition runs the other way: the shaft
that transmits the least power in this machine is not the smallest one, and it
is not the smallest one for a reason that has nothing to do with its power.

---

## 7. Rigidity, bearings and keys

| | |
|---|---|
| Max deflection | 0.0482 mm against L/3000 = 0.0933 mm, **1.9x** |
| Slope at bearings | 0.00063 and 0.00051 rad against the 0.001 limit, **2x** |
| Bearings | 30 mm bore deep groove, C about 19.5 kN, **88,800 hours** |
| Key | **12 x 8 mm**, Khurmi Table 13.1's 30 to 35 mm band |

Khurmi Ch. 27's own service-life table names this shaft's duty:
**"ventilating fans, counter shafts"**, at 20,000 to 30,000 hours. The
selection clears that by 3x, so **life does not select this bearing**: the bore
does, and the bore was set by bending. Same conclusion the countershaft
reached.

The key's governing length is **2.76 mm** against hubs of 30 to 50 mm, so every
hub clears by at least 11x. `keys.md` reached the same place on the rotor
shaft: a key long enough to hold a pulley is far longer than a key long enough
to carry its torque.

---

## What this publishes and what it asks for

**Publishes** the `lineshaft` block in `params.json`, revision 29.

**Asks for** one thing, and it is not a calculation: the motor must be ordered
with a second shaft extension. If the motor finally bought has only one, the
fallback is rejected option 1 above, and it costs a recomputation of `vbelt`,
`clutch` and the driven sheave.

**Leaves open**: `OPEN-QUESTIONS` 47, the torque limiter is still not a
purchased part, and it now protects two shafts rather than one.
