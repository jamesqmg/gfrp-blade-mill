# Auger shaft

**Closes `OPEN-QUESTIONS` 48.** Written 2026-09-10. Script:
`scripts/auger_shaft.py`, 15 checks, exits non-zero on any failure.

The last undesigned shaft in the machine. With the countershaft closed on
2026-09-09 this was the only member of the chain-to-auger-to-feed-roll train
without a file, and three closed element files published loads onto it:
`helical-gear.md` its 528 mm wheel and the 131.7 N thrust, `spur-gear.md` the
reduction pinion that drives the feed rolls, and `chain.md` the torque limiter
that caps what can reach it.

There is no shafting lecture in this course, so Khurmi governs, per the source
precedence rule in the rule book. **Nothing here is declared outside the
course material**: every coefficient is Khurmi or one of the two gear lectures.

---

## Result

| Quantity | Value |
|---|---|
| Speed | 90 rev/min, the slowest in the machine |
| Design torque | **133.75 N.m**, the limiter setting referred through the mesh |
| Running torque | 92.63 N.m |
| Bearing span | 300 mm |
| Maximum bending moment | **203.16 N.m**, case J1, helix hand specified |
| Diameter required | 44.56 mm at the worst Km/Kt corner |
| **Diameter selected** | **45 mm**, Khurmi Art. 14.5 preferred series |
| Maximum deflection | 0.0430 mm against L/3000 = 0.1000 mm |
| Angle of twist | 0.0714 deg against 0.25 deg/m = 0.0750 deg, **1.05x** |
| Locating bearing thrust | 190.1 N |

The two tightest margins in the file are the diameter at 1.02x, which is a
preferred-size selection and so is expected to sit just above the requirement,
and **the angle of twist at 1.05x, which is a real margin and is the tightest
number in this element**. It is reported rather than buried because a shaft
that clears its twist limit by five percent is a shaft where a later increase
in torque matters.

> **CORRECTED 2026-09-26, found while setting up study B1.** The helical
> wheel's thrust couple $W_A r_g$ (50.18 N.m) was carried in the plane of $W_T$.
> $W_A$ acts at the pitch point, on the line of $W_R$, so it bends the shaft in
> $W_R$'s plane. Its sign follows the helix hand. **The hand is specified**: the
> thrust on the wheel acts toward bearing A, away from the spur pinion, and J1
> peaks at 203.16 N.m, needing 44.56 mm. The other hand gives 212.98 N.m and
> 45.06 mm, just over the 45 mm fitted, so the hand is a drawing requirement.
> Reactions in J1 are now 1,678.4 and 2,138.6 N. The sections below are the
> 2026-09-10 working; the script and the table above are current.
>
> **Hand, closed 2026-09-26 (OPEN-QUESTIONS 84).** The feed rolls must nip
> inward, which fixes the motor's direction (+Y in the assembly, as
> motion_loop.py draws it); through the train the auger turns with its angular
> velocity along -Y, toward bearing A. A left-hand wheel driven by a right-hand
> pinion takes its thrust along its own angular velocity, so the CAD's pinion
> RH, wheel LH (gears.py) already puts the thrust toward A. The auger flight is
> RIGHT hand, which with that rotation conveys +Y, away from A, to the throat.

---

## 1. Two findings, and the second is the one that normally gets dropped

**The shaft has two distinct worst cases and neither contains the other.**

The torque limiter caps what reaches this branch. It does not say *where* the
jam is, and the two possibilities load different parts of the shaft:

| Case | What jams | Where the torque leaves | Consequence |
|---|---|---|---|
| **J1** | the feed rolls | through the spur pinion | pinion tooth load at maximum, torsion over 110 mm only |
| **J2** | the auger | through the flighting | no tooth load at the pinion at all, torsion over the full 300 mm |

J1 governs the bending at 193.99 N.m against J2's 96.33 N.m, a **50.3 percent
difference**, so the choice is not academic. The shaft is sized on the
envelope of both. A shaft sized on whichever case came to mind first is
undersized for the other, and which one came to mind first is not an
engineering argument.

**The wheel's own weight governs the bending, not the tooth loads.**

| Load at the gear station | Value |
|---|---|
| Tangential `W_T` | 522.2 N |
| Radial `W_R` | 190.1 N |
| Axial `W_A` | 190.1 N |
| **Wheel weight** | **695.5 N** |

The wheel weighs more than its tangential tooth load pulls, by 1.33x. This
shaft runs at 90 rev/min, so its torque is large and its tooth loads are not,
and the mass that a 528 mm wheel needs in order to deliver that torque is what
actually bends the shaft. A force-triangle treatment that carries `W_T`, `W_R`
and `W_A` and stops there understates the bending at the gear.

The wheel mass is taken as a solid disc reduced by a web factor:

```
solid disc   pi/4 x 528^2 x 75 x 7.85e-6   = 128.9 kg
x web factor 0.55, rim and web not solid    =  70.9 kg
weight                                      = 695.5 N
```

The 0.55 is a stated modelling assumption, not a computed result. It is
conservative in the direction that matters less: a heavier wheel would
increase the bending, and the sensitivity is worth noting because the wheel
weight is the largest single term. At a solid disc, 128.9 kg, the required
diameter rises to roughly 47 mm and the selection moves to 50 mm.

---

## 2. The design torque is still the limiter setting

Same argument as `countershaft.md` section 2, and it has to be, because this
is the other side of the same mesh.

```
limiter setting at the countershaft            28.20 N.m   (chain.md sec 7)
helical ratio, 88/18                            4.8889
mesh efficiency implied by the closed element   0.9702
DESIGN TORQUE at this shaft                   133.75 N.m
running torque, helical-gear.md                92.63 N.m
```

The mesh efficiency is not assumed. It is *implied* by two numbers
`helical-gear.md` already published, `pinion_torque_Nm` 19.53 and
`gear_torque_Nm` 92.63, whose ratio against the 4.8889 gear ratio is 0.9702.
Reading it out rather than assuming a textbook 0.97 keeps this file consistent
with the closed element rather than merely close to it.

---

## 3. The thrust couple, five times the countershaft's

`W_A` does not act on the shaft axis. It acts at the pitch radius, so it
applies a bending couple as well as an axial force:

```
M = W_A x r_gear = 190.1 x 264 = 50.18 N.m
```

against 10.26 N.m on the countershaft, from the same `W_A` at the 54 mm pinion
radius. `OPEN-QUESTIONS` 48 predicted this in advance and it is confirmed at
4.89x. It is the largest bending contribution at the gear station.

The sign trap that `countershaft.md` section 4 documents applies here too: a
concentrated couple enters the support-reaction equation with the opposite
sign to the one it carries in `M(x)`. Getting it wrong leaves `M` non-zero at
the far support, and the equilibrium check at the end of the script is what
catches it. Both cases return residuals below 1e-10 N.mm.

---

## 4. Reactions and moment, solved numerically

Layout, a design choice and stated as one. The flighting continues past
bearing B into the trough and is carried by its own tail bearing at the
chamber end, so this is the **drive section**: both gears between two
bearings, with the auger's torque reaction passing out through B. That is
Khurmi Example 14.9's arrangement, the same one the line shaft uses.

```
bearing A 0 | helical wheel 95 | spur pinion 205 | bearing B 300    (mm)
```

| Case | `R_A`, N | `R_B`, N | `M_max`, N.m | at x, mm |
|---|---|---|---|---|
| J1 feed rolls jam | 1838.6 | 2042.0 | **193.99** | 205 |
| J2 auger jams | 1015.1 | 241.9 | 96.33 | 95 |

Horizontal plane carries `W_R` and the spur `W_R`; vertical carries `W_T`, the
weights and the thrust couple. Solved on a 3001-point grid rather than by
hand, the same routine as `countershaft.py`.

---

## 5. ASME sizing, across the whole band

Khurmi Art. 14.7, `tau` 42 MPa and `sigma_b` 84 MPa **with the keyway
allowance**, which this shaft needs at both the wheel and the pinion.
Khurmi Table 14.2, rotating shaft with gradually applied load, reproduced with
the rows used:

| Load type | `K_m` | `K_t` |
|---|---|---|
| Stationary shaft, gradually applied | 1.0 | 1.0 |
| Stationary shaft, suddenly applied | 1.5 to 2.0 | 1.5 to 2.0 |
| **Rotating shaft, gradually or steadily applied** | **1.5** | **1.0** |
| **Rotating shaft, suddenly applied, minor shocks** | **1.5 to 2.0** | **1.5 to 2.0** |
| **Rotating shaft, suddenly applied, heavy shocks** | **2.0 to 3.0** | **1.5 to 3.0** |

The heavy-shock row is the one used, and the whole band is swept rather than
taken at one corner:

| `K_m` | `K_t` | `T_e`, N.m | d torsion, mm | `M_e`, N.m | d bending, mm |
|---|---|---|---|---|---|
| 2.0 | 1.5 | 436.8 | 37.55 | 412.4 | 36.84 |
| 2.0 | 3.0 | 558.2 | 40.75 | 473.1 | 38.57 |
| 3.0 | 1.5 | 615.6 | 42.11 | 598.8 | 41.72 |
| **3.0** | **3.0** | **706.9** | **44.09** | **644.4** | **42.75** |

Governing 44.09 mm, selected **45 mm** from Khurmi Art. 14.5.

Both ASME expressions are reported because the code contains both, **not** as
a verification of each other. They share `M`, `T`, `K_m` and `K_t`, so
agreement between them proves arithmetic and nothing more.
`shafting.md` section 7.1 makes the same point about the rotor shaft.

**The 45 mm result is the same diameter as the rotor shaft**, which is a
coincidence of two very different load cases, not a shared design choice. It
is convenient rather than meaningful: `keys.md` already transcribed Khurmi
Table 13.1's `upto and including 50` band for the rotor shaft, so the key
section for this shaft is already on the page.

---

## 6. Rigidity, which the ASME code does not cover

| Check | Value | Allowable | Margin |
|---|---|---|---|
| Maximum deflection | 0.0406 mm | L/3000 = 0.1000 mm | 2.46x |
| Slope at the worst bearing | 0.000448 rad | 0.001 rad | 2.23x |
| **Angle of twist** | **0.0714 deg** | **0.25 deg/m = 0.0750 deg** | **1.05x** |

The twist limit is the tightest margin in this element and it is the one to
watch. It is proportional to the design torque, so it is set by the torque
limiter: if the limiter is ever specified higher than the 28.2 N.m
`chain.md` section 7 sets, this check is the first thing that fails, before
either strength expression.

---

## 7. Bearings, and the thrust debt this file pays

`helical-gear.md` published `W_A` as a load "owed to the auger shaft bearing"
and `countershaft.md` located the equal and opposite half on its own side.
This file is where that debt is paid.

**One bearing on this shaft is the locating bearing and takes the whole
190.1 N thrust; the other floats.** A deep groove ball bearing carries axial
load, so no separate thrust bearing is needed at this magnitude.

| Quantity | Value |
|---|---|
| Heaviest bearing load | 2042.0 N |
| Lighter bearing load | 1838.6 N |
| `L10` at a 45 mm bore, C about 33.2 kN | 4,298 million revolutions |
| At 90 rev/min | 795,869 hours |
| 0.01C minimum load | 332 N against 1838.6 N, **5.54x** |

As on the countershaft, the life figure is **not a design result**. At
90 rev/min this bearing turns so slowly that life cannot select it; it is
selected by the shaft bore and by the thrust. Reporting 796,000 hours as
though it were an achievement would be the same error as presenting a
rounded-up standard belt width as a strength result.

The 0.01C rule still carries the citation gap that `OPEN-QUESTIONS` 15 opened
and `bearings.md` records. It is not in lecture 10 and not in Khurmi. The
margin here is 5.54x, so unlike the countershaft's 1.06x this selection does
not turn on the exact figure.

---

## What this publishes and what it asks for

Published to `../02-SPEC/params.json` block `auger_shaft`, 25 keys.

| Key | Value | For |
|---|---|---|
| `auger_shaft.diameter_mm` | 45 | `05-CAD/scripts/feed_auger.py`, `keys.md` |
| `auger_shaft.design_torque_Nm` | 133.75 | study S1 comparison, keys |
| `auger_shaft.bearing_span_mm` | 300 | CAD layout |
| `auger_shaft.gear_station_mm` | 95 | CAD placement of the 528 mm wheel |
| `auger_shaft.spur_pinion_station_mm` | 205 | CAD placement of the reduction pinion |
| `auger_shaft.locating_bearing_thrust_N` | 190.1 | bearing selection, and it closes the `helical-gear.md` debt |
| `auger_shaft.gear_mass_kg` | 70.9 | the BOM, and study S4's dead weight |

**What it asks for.** A key at the wheel and a key at the pinion, neither of
which `keys.md` currently sizes. That is the keyway gap this project carries
on four shafts and it is being closed separately. The 45 mm diameter puts both
in Table 13.1's `upto and including 50` band, which `keys.md` has already
transcribed, so the section is 16 x 10 mm at both stations and only the
lengths remain to be set by the hub widths.
