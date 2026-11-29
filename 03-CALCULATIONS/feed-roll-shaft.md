# Feed roll shafts

**Corrects `OPEN-QUESTIONS` 48.** Written 2026-09-10. Script:
`scripts/feed_roll_shaft.py`, 15 checks, exits non-zero on any failure.

Two shafts, a driven and an idler, both sized here and both made to the same
diameter.

---

## Why this file exists

`OPEN-QUESTIONS` 48 called the auger shaft "the last undesigned shaft in the
drivetrain". **That was wrong, and writing the auger shaft is what exposed
it.** Before today:

| | State on 2026-09-09 |
|---|---|
| Feed roll running torque | 132.37 N.m, **the largest in the machine**, published by `spur-gear.md` |
| Nip normal force | 3,782 N, published by `spur-gear.md` |
| Feed roll shaft diameter in `params.json` | **absent** |
| Feed roll shaft in `05-CAD/scripts/feed_rolls.py` | **absent** |

The rolls were modelled as cylinders driven by a gear pair that had nothing
to turn. Two closed element files published loads onto a member that existed
in neither the spec nor the geometry.

---

## Result

| Quantity | Driven | Idler |
|---|---|---|
| Speed | 30 rev/min | 30 rev/min |
| Design torque | 389.21 N.m | 194.61 N.m |
| Maximum bending moment | 289.56 N.m | 277.04 N.m |
| `R_A` / `R_B` | 3798.5 / 5295.2 N | 1679.0 / 5847.8 N |
| **Diameter** | **60 mm** | **60 mm** |

The idler's moment is **96 percent** of the driven shaft's, which is the
reason both are made the same. It is not a trivial case and it is not sized by
inspection: it loses the reduction gear's tooth loads but keeps the full nip,
and the nip is what governs. Two part numbers, two bearing sizes and two
keyway sections to save four millimetres of diameter is not a trade a machine
maintained in a workshop should make.

---

## 1. The nip governs, and it is not a tooth load

`spur-gear.md` section 4.3 derived 3,782 N as the normal force the rolls must
squeeze the feed with in order to grip it at all. That force acts **between**
the rolls, so it pushes each shaft directly away from the other.

| Load | Value |
|---|---|
| Reduction gear tangential `W_T` | 2,403 N |
| Reduction gear radial `W_R` | 875 N |
| One-to-one gear tangential | 3,604 N |
| Roll weight | 605 N |
| **Nip normal force** | **3,782 N** |

The nip is **1.57x** the largest tooth load either shaft sees. A feed roll
shaft sized on gear tooth loads, which is the natural thing to reach for once
the gear element has closed, is sized on the wrong load entirely.

---

## 2. The layout is worth 2.8x in shaft section

The rolls must touch. Nothing can live between the bearings but the roll
itself, so **both** gears are overhung. The first arrangement tried stacked
them at the drive end, and it produced a **100 mm** shaft: the 324 mm
reduction gear sat on the far end of a doubled overhang, where its own 21.4 kg
drove the requirement.

Putting one gear at **each** end halves both overhangs and lets each bearing
carry the gear next to it:

```
reduction gear 0 | bearing A 70 | roll centre 235 | bearing B 400 | 1:1 gear 470   (mm)
```

That takes the shaft from 100 mm to 60 mm, **2.8x in section area**, with no
change to any load. It is the largest single saving in the file and it came
from moving parts rather than from calculating harder.

---

## 3. ASME sizing

Khurmi Art. 14.7, `tau` 42 MPa and `sigma_b` 84 MPa with the keyway allowance.
Table 14.2's heavy-shock band swept, exactly as on the other four shafts:

| `K_m` | `K_t` | `T_e`, N.m | d torsion, mm | `M_e`, N.m | d bending, mm |
|---|---|---|---|---|---|
| 2.0 | 1.5 | 822.3 | 46.37 | 700.7 | 43.96 |
| 2.0 | 3.0 | 1303.4 | 54.07 | 941.2 | 48.51 |
| 3.0 | 1.5 | 1046.6 | 50.25 | 957.7 | 48.79 |
| **3.0** | **3.0** | **1455.3** | **56.09** | **1162.0** | **52.04** |

Governing 56.09 mm, selected **60 mm** from Khurmi Art. 14.5.

The design torque is the limiter setting referred **three** stages down,
through the helical mesh and then the 3:1 spur reduction at 0.97 efficiency.
This is the last stage, so the referred torque is largest here, and it is why
a 30 rev/min shaft is not small.

---

## 4. The nip is uncertain, so it is swept

`OPEN-QUESTIONS` 38 is still open. The 3,782 N nip is cross-checked against a
plausibility bound, **not** against a cited GFRP transverse crush strength,
because nothing in the project cites one. Because the nip governs this shaft,
that uncertainty lands here, and it is reported as an envelope rather than
hidden inside a single number, the same way M1 reported bearing stiffness.

| Nip, N | `M_max`, N.m | d required, mm | Selected |
|---:|---:|---:|---:|
| 1,891 (half) | 269.96 | 55.65 | 60 |
| 2,836 | 269.96 | 55.65 | 60 |
| **3,782 (as published)** | **289.56** | **56.09** | **60** |
| 5,673 | 426.22 | 59.44 | 60 |
| 7,564 (double) | 572.85 | 63.16 | **70** |

**The selection is not robust to this input.** Across half to double the shaft
moves 60 to 70 mm. `OPEN-QUESTIONS` 38 has to close before this shaft is
final, and that is stated here rather than left for a panel to find.

---

## 5. Rigidity, and the criterion that is not in the book

| Check | Value | Allowable | Margin |
|---|---|---|---|
| Maximum deflection | 0.0490 mm | L/3000 = 0.1100 mm | 2.24x |
| Angle of twist | 0.0723 deg | 0.25 deg/m = 0.0825 deg | 1.14x |

**Roll parallelism is the real rigidity criterion here and Khurmi does not
state it.** Two rolls that bow apart under the nip open the gap at mid-face
and stop gripping there, so the deflection that matters is what the **pair**
opens by, which is twice one shaft's: **0.0981 mm** across a 250 mm face, or
0.39 mm per metre of face. Both shafts bow in opposite directions, so the two
deflections add rather than cancel.

---

## 6. Bearings

| Quantity | Value |
|---|---|
| Heaviest bearing load | 5,847.8 N |
| `L10` at a 60 mm bore, C about 47.5 kN | 536 million revolutions |
| At 30 rev/min | 297,740 hours |
| 0.01C minimum load | 475 N against 3,798.5 N, **8.00x** |

**No axial load on either shaft.** Both gear meshes here are spur, and spur
gears throw no thrust. It is the one simplification these shafts get that the
auger shaft and the countershaft do not.

---

## What this publishes and what it asks for

`../02-SPEC/params.json` block `feed_roll_shaft`, 35 keys, revision 31.

**What it asks for.** Three keys on the driven shaft and two on the idler,
sized in `keys-drivetrain.md`. A 60 mm shaft in `05-CAD/scripts/feed_rolls.py`,
which currently models rolls with no shaft at all. And `OPEN-QUESTIONS` 38
closed, because until it is, the diameter above carries a stated 60 to 70 mm
band rather than a single value.
