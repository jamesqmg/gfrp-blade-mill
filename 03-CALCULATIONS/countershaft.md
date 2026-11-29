# Countershaft

Not a lecture element. Written 2026-09-09 to close `OPEN-QUESTIONS` 31.
Script: `03-CALCULATIONS/scripts/countershaft.py`. Every number below is printed by it.

**There is no shafting lecture in this course**, so the method is Khurmi, the
same as `shafting.md`. That is deliberate: the two shafts are then directly
comparable, and the rotor shaft's own conclusions carry over where they apply.

**Who derived this.** Ilio, 2026-09-09.

---

## Result

| | |
|---|---|
| Design torque | **28.20 N.m**, the torque limiter setting, not the running torque |
| Shaft diameter | **30 mm**, from 24.74 mm required at the worst Km/Kt corner; held at 30 for the line shaft's 6206 and key |
| Bearing span | 240 mm, sprocket at 60, pinion at 180 |
| Max bending moment | **30.61 N.m** at the pinion, the thrust couple in the plane of W_R, worse helix hand |
| Reactions | A 290.1 N, B 421.6 N, plus 190.1 N axial |
| Max deflection | 0.0194 mm against the L/3000 rule of 0.0800 mm, **4.1x** |
| Bearings | 30 mm bore deep groove, **one must locate axially** |

Twelve checks, all passing.

> **CORRECTED 2026-09-26, found while setting up study B1.** The helical
> pinion's thrust couple $W_A r_p$ was carried in the plane of $W_T$. $W_A$ acts
> at the pitch point, on the line of $W_R$, so its moment bends the shaft in
> $W_R$'s plane. Moved there, with the worse of the two helix hands, the maximum
> moment is 30.61 N.m (was 33.38), reactions 290.1 and 421.6 N, and the shaft
> needs 24.74 mm. The series rule would now take 25 mm; the shaft is **held at
> 30 mm** so it shares the 6206 bearing and the 10 x 8 key with the line shaft.
> Sections 4 onward below are the 2026-09-09 working and carry the old plane;
> the script and the table above are current.

---

## 1. Three files loaded this shaft and none of them owned it

`chain.md` put a 124-tooth sprocket and a torque limiter on it. `helical-gear.md`
put a pinion on it and published the pinion's three force components.
`spur-gear.md` traced its whole torque chain back through it. None of the three
could check that the shaft survives, because there was no shaft.

That is what `OPEN-QUESTIONS` 31 has been recording since the chain closed, and
it is the last structural gap in the drivetrain.

---

## 2. The design torque is the limiter setting, and that is the finding

| Case | Torque at this shaft | |
|---|---:|---|
| Running, from the helical pinion | 19.53 N.m | normal operation |
| **Torque limiter setting**, `chain.md` section 7 | **28.20 N.m** | **design case** |
| Motor breakdown, if no limiter were fitted | 101.75 N.m | prevented |

**A limiter exists so that nothing upstream can deliver more than its setting.**
The shaft below it therefore sees the setting as its worst case, and never the
breakdown torque.

Both of the obvious alternatives are wrong in opposite directions. Sizing on the
running torque leaves the shaft undersized for the one event the limiter is
installed to survive. Sizing on breakdown torque needs **1.53x the diameter**,
for an event the limiter prevents.

> **This is the argument for fitting the limiter, stated as a number.** `chain.md`
> justified it by protecting the chain. It also shrinks this shaft by a factor of
> 1.53 on diameter, which is roughly 2.3x on section area and on material cost.

---

## 3. Loads, and a bending term that is easy to drop

At the 28.20 N.m design torque:

| Load | Arithmetic | |
|---|---|---:|
| Chain pull at the sprocket | $T/r = 28.20/0.12533$ | 225.0 N |
| Pinion tangential $W_T$ | $2T/D = 2(28.20)/0.108$ | 522.2 N |
| Pinion radial $W_R$ | $W_T\tan 20^\circ$ | 190.1 N |
| Pinion axial $W_A$ | $W_T\tan 20^\circ$ | 190.1 N |
| **Thrust couple** | $W_A \times r_{pinion}$ | **10.26 N.m** |

> **The thrust couple is not optional and it is easy to miss.** $W_A$ does not act
> on the shaft axis, it acts at the pitch radius, so it applies a bending couple
> as well as an axial force. A helical shaft calculation that carries $W_A$ only
> as a bearing load has silently dropped a bending term. Including it moves the
> maximum bending moment from 20.5 to **33.4 N.m** and the required diameter from
> 23.3 to **25.1 mm**, which is the difference between a 25 mm and a 30 mm shaft.

**Orientation is stated, not assumed.** The chain pull is taken horizontal, from
the motor-beside-the-rotor layout settled in `DECISIONS.md` 2026-09-04. The
pinion's $W_R$ is taken in the same plane and the same sense, which is the worst
relative orientation rather than a chosen one.

---

## 4. Reactions and moment, solved numerically

Layout, simply supported: bearing A at 0, sprocket at 60, pinion at 180,
bearing B at 240 mm.

| | Horizontal | Vertical | Resultant |
|---|---:|---:|---:|
| Reaction at A | 216.3 N | 173.3 N | **277.2 N** |
| Reaction at B | 198.8 N | 348.9 N | **401.6 N** |

| Station | Resultant moment |
|---|---:|
| Sprocket, x = 60 | 16.63 N.m |
| Pinion, x = 180, before the couple | 24.09 N.m |
| **Pinion, after the couple** | **33.38 N.m** |

> **A sign error was caught here by an equilibrium check, not by inspection.**
> The first version of the beam solve added the thrust couple with the same sign
> in the reaction equation and in $M(x)$, which left the moment at **20.53 N.m at
> bearing B** instead of zero. A simply supported beam has zero moment at its
> supports; that is a property, not an opinion, so it makes a free test. The
> check `M returns to zero at both supports` is now in the script permanently.
> **Every beam solve in this project should carry it.**

---

## 5. ASME sizing, across the whole band rather than at one corner

**Khurmi Art. 14.7**, $\tau$ = 42 MPa and $\sigma_b$ = 84 MPa, both **with** the
keyway allowance, which this shaft needs at both ends.

$$T_e=\sqrt{(K_mM)^2+(K_tT)^2}=\frac{\pi}{16}\tau d^3 \qquad M_e=\tfrac12\left[K_mM+T_e\right]=\frac{\pi}{32}\sigma_b d^3$$

**Khurmi Table 14.2**, rotating shaft, gradually applied load: $K_m$ 2.0 to 3.0,
$K_t$ 1.5 to 3.0. All four corners are reported rather than one:

| $K_m$ | $K_t$ | $T_e$, N.m | $d$ torsion | $M_e$, N.m | $d$ bending |
|---:|---:|---:|---:|---:|---:|
| 2.0 | 1.5 | 79.0 | 21.24 | 72.9 | 20.68 |
| 2.0 | 3.0 | 107.8 | 23.55 | 87.3 | 21.95 |
| 3.0 | 1.5 | 108.7 | 23.62 | 104.4 | 23.31 |
| **3.0** | **3.0** | **131.1** | **25.14** | 115.6 | 24.11 |

**Required 25.14 mm, selected 30 mm** from the preferred series.

> **The two ASME expressions are not a check on each other.** They share $M$, $T$,
> $K_m$ and $K_t$, so agreement between them proves arithmetic and nothing more.
> `shafting.md` section 7.1 makes the same point about the rotor shaft and it
> holds identically here. The paper must not present the pair as a verification.

---

## 6. Rigidity, which the ASME code does not cover

| | | |
|---|---:|---|
| Second moment of area | 39,761 mm4 | |
| Max deflection | 0.0198 mm | |
| Khurmi span rule, $L/3000$ | 0.0800 mm | **PASS, 4.0x** |
| Slope at bearing A | 0.000242 rad | |
| Slope at bearing B | 0.000281 rad | |
| Deep groove ball bearing limit | 0.001 rad | **PASS, 4x** |

---

## 7. The bearings are selected on bore and thrust, not on life

$$L_{10}=\left(\frac{C}{P}\right)^3=\left(\frac{19{,}500}{401.6}\right)^3=114{,}507\ \text{million revolutions}$$

At 440 rev/min that is 4.34 million hours, or 495 years.

**That number is not a design result.** It is a signal that life does not select
this bearing. The bearing is selected by the shaft bore and by the need to
locate a 190 N axial thrust. Reporting a 495-year life as though it were an
achievement is the same error as presenting a rounded-up standard belt width as
a strength result, which `flat-belt.md` section 6 also had to resist.

**Two things this section owes outward:**

1. **One bearing must locate the shaft axially.** The 190.1 N thrust from the
   helical pinion is equal and opposite to the $W_A$ that `helical-gear.md`
   published as the **auger** shaft's bearing load. This file is the other half
   of that pair, and the two must be located consistently or the mesh will walk.
2. **`bearings.md`'s 0.01C minimum load rule bites here**, and more tightly than
   at the rotor. $0.01C$ = 195 N against 277.2 N at the lighter bearing:
   **PASS, but only 1.42x**. A lighter bearing series would fail it and skid.
   The 30 mm bore is doing double duty, satisfying the shaft **and** keeping both
   bearings loaded enough to roll. That is a coincidence rather than a design,
   and it is worth knowing before anyone optimises the bearing down. The rule
   itself is still uncited, `OPEN-QUESTIONS` 15.

---

## What this publishes and what it asks for

**Publishes to `params.json` `countershaft`:** 18 fields, including the design
and running torques, the full load set, the thrust couple, the maximum bending
moment, both reactions, the required and selected diameters, and the deflection.

**Asks for one thing.** The torque limiter is now specified by two independent
requirements, `chain.md`'s window and this file's design case, and it is still
**not a purchased part**. It has no entry in the `05-CAD/PIPELINE.md` download
register and no supplier. Until it does, the shaft is sized for a component the
machine does not yet have.

**Declared outside the lectures and Khurmi:** nothing in the method. The bearing
$C$ ratings are catalogue figures carrying the same caveat `bearings.md` already
records at `OPEN-QUESTIONS` 15, and the selection does not turn on their exact
value.
