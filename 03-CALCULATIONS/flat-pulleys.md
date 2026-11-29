# Flat belt pulley bodies

Written 2026-09-10. Script: `scripts/flat_pulleys.py`, 11 checks.

**Extends `pulleys.md`**, which designed the two V-belt sheave bodies and left
the two flat belt pulleys undesigned. `flat-belt.md` closed the drive itself,
publishing 224 mm on the line shaft and 140 mm on the classifier fan, but
nothing sized the metal.

---

## 0. Why Khurmi and not the lecture, which is worth saying out loud

Lecture 2 **is** "Flat Belt Pulleys" and is therefore first by the source
precedence rule in the rule book. It was read on 2026-09-10 and it is
**descriptive**: it names the rim, arms, hub and boss, explains crowning,
covers fast and loose pulleys and paper pulleys, and states **no design
formula at all**.

So Khurmi Art. 19.5 governs, by precedence rule 2. That is recorded here
rather than left implicit, because a reader who knows a lecture exists on this
exact topic will otherwise reasonably assume it was skipped.

---

## 1. Both diameters were already standard, which nothing had said

Khurmi Art. 19.8, the standard diameter series (corrected 2026-09-25: Table 19.1 is the spoke table), the part of the series this machine reaches:

```
80, 90, 100, 112, 125, 140, 160, 180, 200, 224, 250, 280, 315
```

| Pulley | Diameter | On the series |
|---|---:|---|
| Driver, line shaft | 224 mm | yes |
| Driven, classifier fan | 140 mm | yes |

`flat-belt.md` selected both by searching for a pair that landed belt speed
inside lecture 1's efficient band, and never noticed that both results are
standard sizes. Confirming it costs nothing and closes a gap a reader would
otherwise have to check themselves.

---

## 2. Face width, IS 2122 (Part I) 1973

Khurmi Art. 19.5, Table 19.2, transcribed:

| Belt width, mm | Pulley wider than the belt by, mm |
|---|---|
| **upto 125** | **13** |
| 125 to 250 | 25 |
| 250 to 375 | 38 |
| 475 to 500 | 50 |

The belt is 40 mm, so the face must exceed 53 mm. Khurmi's standard pulley
widths are 16, 20, 25, 32, 40, 50, **63**, 71, 80, 90, 100, 112, 125, so the
face is **63 mm**.

Khurmi also gives `B = 1.25 b`, which returns 50 mm. **The IS table is the
stricter of the two and governs.** Both are quoted because the book quotes
both and a reader who applies the other rule should be able to see why it was
not used.

---

## 3. Rim and crown, and both are governed by the foundry

Khurmi Art. 19.5 (iii), single belt: `t` from `D/300 + 2` to `D/200 + 3` mm.
Khurmi Art. 19.1: crowning is 9 mm per 300 mm of face width.

| Pulley | D | `D/300+2` | `D/200+3` | Used | Crown |
|---|---:|---:|---:|---:|---:|
| Driver | 224 | 2.75 | 4.12 | **6** | 1.9 |
| Driven | 140 | 2.47 | 3.70 | **6** | 1.9 |

**Both rims are set by the casting minimum, not by Khurmi's rule.** The rule
returns 4.12 and 3.70 mm, and about 6 mm is the thinnest section a cast iron
pulley of this size is made in. Reported that way rather than presented as a
computed result, the same way `flat-belt.md` reported a belt width governed by
the section table rather than by stress.

The crown **is modelled in the CAD**. It is the whole reason a flat belt
tracks, and a drawing that omits it misrepresents the part.

---

## 4. The finding: Khurmi's 200 mm rule makes these two different parts

Khurmi Art. 19.5, 2 (i) and its Note:

| Diameter | Construction |
|---|---|
| 200 to 600 mm | 4 arms |
| 600 to 1500 mm | 6 arms |
| **under 200 mm** | **solid disc**, web thickness equal to the rim thickness |

| Pulley | D | Construction |
|---|---:|---|
| Driver, line shaft | 224 | **4 elliptical arms** |
| Driven, fan | 140 | **solid disc web** |

The 224 mm pulley is over the threshold and the 140 mm pulley is under it.
**They are different kinds of part**, and a project that drew the fan pulley
as a scaled copy of the line shaft pulley would have drawn one of them wrong.
`05-CAD/scripts/flat_pulleys.py` builds both from one function so that the
difference is a spec value rather than two separately drawn shapes.

---

## 5. The arm is the one part governed by stress

Khurmi Art. 19.5, 2 (ii): the arm is designed as a cantilever, elliptical with
major axis `a1 = 2 b1`, and **only half the arms transmit torque at any
time**.

```
net belt pull   T1 - T2  = 102.5 - 41.2   =   61.3 N
torque at rim   T = (T1-T2) R             =   6.86 N.m
load per arm    WT = 2T/(R n)             =  30.6 N
bending moment at the hub, x 1.75         =   6.01 N.m
Z needed = M / sigma, sigma 15 MPa CI     = 400.4 mm3
Z = (pi/32) b1 a1^2 = pi b1^3 / 8           (Khurmi Ex. 19.1)
b1 required                               =  10.06 mm
SELECTED  b1 = 13 mm, a1 = 26 mm          (held, see below)
```

**Corrected 2026-09-26, found by study P1.** Until then this section took
`Z = pi a1 b1^2 / 32 = pi b1^3 / 16`, half of Khurmi's modulus: his arm bends in
the plane of rotation, about the MINOR axis, so the major axis is squared
(`Z = (pi/32) b1 a1^2`, Art. 19.5 2 (ii), and Example 19.1 says the major axis
lies in the plane of bending). The slip was on the safe side. It had asked for
12.68 mm and called the 13 mm arm the tightest number in the file at 1.08x.
Correctly the arm needs 10.06 mm, and the 13 mm already modelled, drawn and in
the bill of materials is **held** at 2.15x in section modulus, 6.96 MPa against
15. Shrinking a cast arm to 11 mm would change the CAD and drawings to save
grams.

The 1.75 load factor for dynamic effects is Khurmi's own, from the exercise
following Art. 19.5.

---

## 6. Hubs

The same two rules `pulleys.md` section 2 used on the V-belt sheaves, so that
all four pulley bodies in the machine are proportioned alike:

```
hub OD = 2 d
hub L  = (pi/2) d, bounded to [2B/3, B]
```

| Pulley | Shaft `d` | Hub OD | `L` raw | Bounds | `L` used |
|---|---:|---:|---:|---:|---:|
| Driver, line shaft | 30 | 60 | 47.1 | [42, 63] | **47** |
| Driven, fan | 28 | 56 | 44.0 | [42, 63] | **44** |

The driver's 47 mm hub is also what sets the flat pulley key length in
`keys-drivetrain.md`.

---

## 7. One interface requirement, not a calculation

The fan is a **purchased item** and its shaft is a catalogue dimension this
project does not have. `classifier.fan_shaft_dia_mm` is therefore set at
28 mm as an **interface requirement on the fan**, at `status: assumed`, in
exactly the same standing as `lineshaft.motor_second_shaft_extension`.

If the fan supplied has a different shaft, only the pulley hub bore and its
key change. Nothing upstream moves, which is why this is recorded as a
purchasing note rather than treated as a risk.

---

## What this publishes

`../02-SPEC/params.json` block `drives.flat_belt`, 13 new body keys, plus
`classifier.fan_shaft_dia_mm`. Revision 39.
