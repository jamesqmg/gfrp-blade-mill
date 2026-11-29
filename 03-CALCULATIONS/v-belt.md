# V-belt drive: motor to hammer rotor

**Element:** V-belt drive, lecture 3.
**Governing source:** Lec 3, *V-belts and Ropes*. Khurmi Ch. 20 second, where the
lecture is silent.
**Units:** SI. Lengths mm, forces N, stresses MPa, power W, speed rev/min.

This is the reference implementation for the other thirteen element files. The
seven-part structure below is the one fixed in `README.md`, and every other file
should read like this one.

---

## 1. What is being sized, and against what requirement

The main power path. A V-belt drive steps motor speed **up** to rotor speed and
carries essentially all of the grinding power. Everything else on the machine
hangs off the driven shaft: the flywheel, the clutch, the brake and both rolling
bearings.

| Requirement | Value | Source |
|---|---|---|
| Motor rated power | 7.5 kW | `params.json` `power.motor.rated_kW`, status computed |
| Motor speed | 1,760 rev/min | `power.motor.speed_rpm` |
| Target rotor speed | 3,600 rev/min | `rotor.speed_rpm`, status **assumed** |
| Sense | Step-up | `drives.v_belt.sense` |

The drive is sized on the **motor rated power, not on the computed demand**. The
demand is 6.61 kW and the motor is 7.5 kW, so a belt sized on demand would be the
weakest element in the path and would fail first on any excursion the motor can
actually deliver. Sizing on the rated power costs one extra belt and removes that
failure mode.

---

## 2. The governing equations

All from Lec 3 unless marked. The lecture works the problem in this order and so
does this file.

**Velocity ratio** (Lec 3, Sample Problem 1)

    N2 / N1 = D1 / D2

**Belt speed** (Lec 3, Sample Problem 1)

    v = pi * D * N / 60

**Mass per unit length** (Lec 3, Sample Problem 2)

    m = A_belt * rho_belt

Here taken instead from the lecture's own weight-per-metre column, `m = w / g`,
which is the same quantity with one fewer assumed input.

**Centrifugal tension** (Lec 3, Sample Problem 1)

    FC = m * v^2

**Tight side tension** (Lec 3, Sample Problem 1)

    F1 = FT1 - FC

**Ratio of driving tensions for a V-belt** (Lec 3, slide 11). This is the
equation that distinguishes a V-belt from a flat belt, and it is the one the
lecture states as the section's central result.

    F1 / F2 = e^(f * theta * csc(beta))

where `f` is the coefficient of friction between belt and groove side, `theta`
the angle of contact in radians, and `beta` half the groove angle in radians.

**Angle of contact, open belt** (Lec 3, Sample Problem 1)

    sin(alpha) = (D2 - D1) / (2C)
    theta = pi - 2*alpha

**Power per belt** (Lec 3, Sample Problem 1)

    P_per_belt = (F1 - F2) * v

**Number of belts** (Lec 3, Sample Problem 1). Always rounds up.

    n = P_design / P_per_belt

**Pitch length, open belt** (Lec 3, Sample Problem 2)

    L = (pi/2)*(D1 + D2) + 2C + (D2 - D1)^2 / (4C)

**Overhung belt pull on the driven shaft** (Lec 3, Sample Problem 2)

    FB = (F1 + F2 + 2*FC) * cos(alpha)

**Speed for maximum power** (Lec 3, Sample Problem 2)

    FC = FT1 / 3

---

## 3. Every coefficient, with its source

| Symbol | Value | Source |
|---|---|---|
| Belt section | **B** | Lec 3 slide 5, *Dimensions of standard V-belts*. Section B covers 2 to 15 kW |
| Minimum pitch diameter, section B | 125 mm | Lec 3 slide 5, same table |
| Top width `b` | 17 mm | Lec 3 slide 5 |
| Thickness `t` | 11 mm | Lec 3 slide 5 |
| Weight per metre `w` | 1.89 N/m | Lec 3 slide 5 |
| Groove angle `2*beta` | 34 deg | Lec 3 slide 5, *Dimensions of standard V-grooved pulleys*. Section B permits 32, 34 or 38; 34 taken as the mid value |
| Groove pitch `e` | 19 mm | Lec 3 slide 5, pulley table |
| Edge distance `f_edge` | 12.5 mm | Lec 3 slide 5, pulley table |
| Pitch line to groove top `a` | 4.2 mm | Lec 3 slide 5, pulley table |
| Pitch length allowance, section B | 43 mm | Lec 3 slide 7 |
| Coefficient of friction `f` | 0.30 | **Outside the lecture.** See the note below |
| Allowable tensile stress `sigma` | 2 MPa | Khurmi Ch. 20, Example 20.4. See the note below |
| Overload factor `Ks` | 1.5 | **Outside the lecture.** See the note below |

### Three coefficients that are not in the lecture, declared honestly

`README.md` requires that anything from outside the lectures and Khurmi is named
as such rather than passed off quietly. Three values here qualify, and all three
were checked before being used rather than assumed.

**Overload factor, 1.5.** Neither Lec 3 nor Khurmi Ch. 20 tables a service factor
for V-belts. Both supply it per problem: Lec 3 Sample Problem 2 uses 1.3, and
Khurmi Example 20.4 uses 1.5 for a motor-to-compressor drive. Published belt
drive practice puts crushers and hammer mills on AC motor drive at 1.4 to 1.8 for
10 to 16 hours per day. **1.5 is taken because it sits in that band and is also
the value the course's own reference book uses for a comparable shock duty**, so
the number stays defensible from inside the course material. Before this reaches
the paper, replace this with a named manufacturer catalogue citation. Logged as a
task on the bill of materials packet, which is already touching supplier data.

**Coefficient of friction, 0.30.** The lecture's V-belt problems use 0.15 and
0.12, and its rope problem uses 0.3; Khurmi Example 20.4 uses 0.28. All are
problem statements rather than tabulated design values. 0.30 is the standard
textbook figure for rubber on cast iron and is the least favourable of the four
in the sense that matters here, since a **higher** `f` raises the tension ratio
and therefore reduces the belt count. Sensitivity is checked in section 6.

**Allowable tensile stress, 2 MPa.** Lec 3 Sample Problem 2 uses 7 MPa, Khurmi
Example 20.4 uses 2 MPa. The spread is wide because the two describe different
belt constructions. **2 MPa is taken as the conservative end**, which yields more
belts, not fewer.

### Slide 5, both tables transcribed

**"Dimensions of standard V-belts", section B row.** No interpolation: belt
section is a discrete named choice, not read off a continuous scale.

| Type of belt | Power range kW | Min pitch dia. mm | `b` mm | `t` mm | `w` N/m |
|---|---|---:|---:|---:|---:|
| A | 0.7-3.5 | 75 | 13 | 8 | 1.06 |
| **B** | **2-15** | **125** | **17** | **11** | **1.89** |
| C | 7.5-75 | 200 | 22 | 14 | 3.43 |
| D | 20-150 | 355 | 32 | 19 | 5.96 |
| E | 30-350 | 500 | 38 | 23 | - |

**"Dimensions of standard V-grooved pulleys", section B row** (columns `w`,
`d`, `c` are tabled but not used by this file; `a`, `f`, `e` are):

| Type | `a` mm | `f` mm | `e` mm | Sheave grooves | Groove angle deg |
|---|---:|---:|---:|---:|---|
| **B** | **4.2** | **12.5** | **19** | 9 | **32, 34, 38** |

34 degrees is the mid value of the three permitted for section B, which is
what section 3's `2*beta` line already stated.

### Slide 6, standard inside lengths, bracketing rows

The pitch-length calculation in 4.6 gives an inside length of 1,524.1 mm.
**1524 is on the standard list exactly**, no interpolation:

| ... | 1,422 | 1,473 | **1,524** | 1,600 | ... |
|---|---:|---:|---:|---:|---|

Transcribed from the full list (610 to 16,713 mm, 61 values): "...1372, 1397,
1422, 1473, **1524**, 1600, 1626...". Designation `B 1524`.

### Slide 7, pitch length allowance by section

Full list, five values:

| Type | A | **B** | C | D | E |
|---|---:|---:|---:|---:|---:|
| Allowance mm | 36 | **43** | 56 | 79 | 92 |

---

## 4. The arithmetic

### 4.1 Sheave diameters

Step-up means the **small sheave sits on the rotor**, running at rotor speed.
That is the controlling constraint on the whole selection, because belt speed is
set by the small sheave at the high speed.

Section B has a minimum pitch diameter of 125 mm. Taking the rotor sheave at that
minimum:

    D_rotor = 125 mm
    D_motor = D_rotor * (3600 / 1760) = 125 * 2.045 = 255.7 mm

255.7 mm is not a stock size. Taking the nearest preferred size **250 mm** and
accepting the resulting speed:

    N_rotor = 1760 * (250 / 125) = 3,520 rev/min
    actual ratio = 2.000

**The rotor lands at 3,520 rev/min, not the 3,600 target.** This is expected and
allowed: `params.json` `drives._note` states that output speeds are design targets
and will be re-derived from actual sheave sizes. The consequence is checked in
section 6.

Sheave outside diameters, using `a` = 4.2 mm from the pulley table:

    OD_rotor = 125 + 2(4.2) = 133.4 mm
    OD_motor = 250 + 2(4.2) = 258.4 mm

### 4.2 Belt speed

    v = pi * 0.250 * 1760 / 60 = 23.038 m/s

Cross-check on the other sheave, which must give the same number:

    v = pi * 0.125 * 3520 / 60 = 23.038 m/s   OK

Lec 3 slide 10 states centrifugal tension rules V-belts out below 5 m/s and above
50 m/s. 23.04 m/s sits mid-band.

### 4.3 Belt cross-sectional area

The lecture tables top width and thickness but not area, so the trapezoid is
computed from them at the selected groove angle:

    bottom width = b - 2*t*tan(beta) = 17 - 2(11)(tan 17 deg)
                 = 17 - 22(0.30573) = 10.274 mm
    A_belt = 0.5 * (17 + 10.274) * 11 = 150.0 mm^2

### 4.4 Tensions

    m  = w / g = 1.89 / 9.81 = 0.19266 kg/m
    FC = m * v^2 = 0.19266 * (23.038)^2 = 0.19266 * 530.76 = 102.26 N

    FT1 = sigma * A_belt = 2 * 150.0 = 300.0 N
    F1  = FT1 - FC = 300.0 - 102.26 = 197.74 N

### 4.5 Centre distance and angle of contact

Trial centre distance 500 mm, chosen because Lec 3 slide 3 notes V-belts suit
short drives, and because 500 mm keeps the motor inside the frame footprint drawn
in the general arrangement. Section 4.6 then corrects it to the standard belt.

Using the **corrected** centre distance of 485 mm from section 4.6:

    sin(alpha) = (0.250 - 0.125) / (2 * 0.485) = 0.125 / 0.970 = 0.128866
    alpha = 7.4034 deg = 0.129225 rad
    theta = pi - 2(0.129225) = 2.88314 rad = 165.19 deg

### 4.6 Belt length and the standard size

    L = (pi/2)(0.125 + 0.250) + 2(0.485) + (0.125)^2 / (4 * 0.485)
      = 0.589049 + 0.970000 + 0.008054
      = 1.56710 m = 1567.1 mm  (pitch length)

Section B inside length = pitch length - 43 mm:

    1567.1 - 43 = 1524.1 mm

Lec 3 slide 6 lists the standard inside lengths. **1524 mm is on the list
exactly.** Taking `B 1524` and back-solving the centre distance from the
quadratic gives C = 484.9 mm, which rounds to **485 mm**, and that is the value
already used in 4.5. The trial value of 500 mm moved by 3 percent, so the layout
holds.

### 4.7 Slack side tension and power per belt

    csc(beta) = 1 / sin(17 deg) = 1 / 0.292372 = 3.42030

    f * theta * csc(beta) = 0.30 * 2.88314 * 3.42030 = 2.95844
    F1 / F2 = e^2.95844 = 19.268

    F2 = 197.74 / 19.268 = 10.26 N

    P_per_belt = (F1 - F2) * v = (197.74 - 10.26) * 23.038
               = 187.48 * 23.038 = 4,319 W = 4.319 kW

### 4.8 Number of belts

    P_design = P_motor * Ks = 7.5 * 1.5 = 11.25 kW

    n = 11,250 / 4,319 = 2.605  ->  3 belts

### 4.9 Sheave face width

Lec 3 slide 5 note: `B_face = (n - 1)*e + 2*f_edge`

    B_face = (3 - 1)(19) + 2(12.5) = 38 + 25 = 63 mm

### 4.10 Overhung belt pull, which shafting.md needs

    FB_per_belt = (F1 + F2 + 2*FC) * cos(alpha)
                = (197.74 + 10.26 + 204.52) * cos(7.4034 deg)
                = 412.52 * 0.99166 = 409.08 N

    FB_total = 409.08 * 3 belts * 1.5 = 1,840.9 N

**This is the single most important number this file produces for anything
downstream.** It is the radial load the V-belt drive applies to the overhung end
of the rotor shaft, and it is the input that `shafting.md` and `bearings.md` both
depend on. See section 6.

---

## 5. Results, and the standard sizes they round to

| Quantity | Calculated | Selected commercial size |
|---|---|---|
| Belt section | 11.25 kW design power | **B** |
| Rotor sheave pitch diameter | 125 mm minimum | **125 mm** |
| Motor sheave pitch diameter | 255.7 mm | **250 mm** |
| Belt pitch length | 1,567.1 mm | **1,567 mm** (B 1524) |
| Belt inside length | 1,524.1 mm | **1,524 mm**, on the standard list |
| Centre distance | 484.9 mm | **485 mm** |
| Number of belts | 2.605 | **3** |
| Sheave face width | 63 mm | **63 mm** |
| Rotor sheave OD | 133.4 mm | **133.4 mm** |
| Motor sheave OD | 258.4 mm | **258.4 mm** |

**Specification: 3 off B 1524 V-belts on 125 mm and 250 mm pitch diameter,
34 degree groove, 3-groove sheaves, 63 mm face width, 485 mm centres.**

---

## 6. The checks

### 6.1 Belt speed against the lecture's own limits

Lec 3 slide 10: not below 5 m/s, not above 50 m/s. At 23.04 m/s the drive sits
near the middle of the permitted band. **Pass.**

### 6.2 Verification by a second analytical route: the maximum-power condition

`README.md` requires at least one drive element to be checked a second way. Lec 3
Sample Problem 2 gives an independent relation for the speed at which a belt
transmits maximum power, `FC = FT1 / 3`, which does not appear anywhere in the
sizing above. Solving it for speed:

    v_maxpower = sqrt( FT1 / (3*m) ) = sqrt( 300 / (3 * 0.19266) )
               = sqrt( 519.05 ) = 22.78 m/s

Our selected drive runs at 23.04 m/s, which is **1.1 percent above the
theoretical maximum-power speed.**

That agreement is the substance of the check. Sheave diameters were selected from
a minimum-pitch-diameter table and a preferred size, with no reference to this
relation at all, and they landed within about one percent of the speed that
maximises power transfer for this belt. The selection is not merely acceptable,
it is close to optimal for section B, and the reason is that the minimum pitch
diameter in the lecture's table is itself set by the same physics.

Read the other way, this is a warning against going up a sheave size for belt
life: doing so would push the drive past the maximum-power speed, where added
centrifugal tension costs more capacity than the larger diameter returns.

### 6.3 Verification by limiting case

Push the groove angle to `beta = 90 deg`, where the V-groove degenerates into a
flat pulley. Then `csc(90 deg) = 1` and the governing equation must collapse to
the flat belt result from Lec 1:

    F1 / F2 = e^(f * theta)  = e^(0.30 * 2.88314) = 2.375

It does. The V-groove at 34 degrees gives 19.27 against the flat belt's 2.375, so
the wedging action multiplies the tension ratio by **8.1 times** at the same
friction coefficient and angle of contact. That is the quantified version of Lec
3 slide 9 advantage 9, and it is why a V-belt is the right element for the main
power path. **Pass.**

### 6.4 Sensitivity to the coefficient of friction

`f` is the least well-founded input, so the belt count is checked across the full
range of values that appear in the lecture and in Khurmi.

| `f` | Source using it | `F1/F2` | Power per belt | Belts required |
|---|---|---|---|---|
| 0.12 | Lec 3, Sample Problem 2 | 3.27 | 3.16 kW | 4 |
| 0.15 | Lec 3, Sample Problem 1 | 4.39 | 3.52 kW | 4 |
| 0.28 | Khurmi Example 20.4 | 15.82 | 4.27 kW | 3 |
| **0.30** | **taken** | **19.27** | **4.32 kW** | **3** |

The answer is 3 or 4 belts across the whole range, so the selection is not
fragile. **Taking 3 depends on `f` being at least 0.28.** If the manufacturer
catalogue that eventually replaces this coefficient reports lower, the drive goes
to 4 belts, the face width goes to 82 mm and the overhung pull rises by a third.
Flagged rather than buried.

### 6.5 Consequence of the rotor landing at 3,520 rev/min

The target was 3,600. Standard sheaves give 3,520, a shortfall of 2.2 percent.

    tip speed = pi * 0.5 * 3520 / 60 = 92.15 m/s

Lec-independent check against `params.json` `rotor.tip_speed_m_per_s`, whose
source note gives the published hammer mill band as 76 to 117 m/s. At 92.15 m/s
the rotor stays mid-band, against 94.2 m/s at the original target. **Pass, and
the design point survives.**

    T_rotor = P * 60 / (2*pi*N) = 7500 * 60 / (2*pi*3520) = 20.35 N.m

against 19.89 N.m at 3,600. Torque rises 2.3 percent, which is the expected
consequence of the same power at lower speed.

---

## 7. Published parameters

Written into `../02-SPEC/params.json`. Keys marked **new** do not exist yet and
need adding; see the schema note below.

| Key | Value | Status after this file |
|---|---|---|
| `vbelt.ratio.value` | 2.000 | computed, was 2.045 |
| `vbelt.belt_section` **new** | "B" | computed |
| `vbelt.n_belts` **new** | 3 | computed |
| `vbelt.belt_designation` **new** | "B 1524" | computed |
| `vbelt.centre_distance_mm` **new** | 485 | computed |
| `vbelt.driver_sheave_pd_mm` **new** | 250 | computed |
| `vbelt.driven_sheave_pd_mm` **new** | 125 | computed |
| `vbelt.driver_sheave_od_mm` **new** | 258.4 | computed |
| `vbelt.driven_sheave_od_mm` **new** | 133.4 | computed |
| `vbelt.sheave_width_mm` | 63 | computed, was null |
| `vbelt.groove_angle_deg` **new** | 34 | computed |
| `vbelt.overhung_pull_N` **new** | 1840.9 | computed |
| `rotor.speed_rpm.value` | 3520 | **computed**, was 3600 assumed |
| `rotor.tip_speed_m_per_s.value` | 92.15 | computed, was 94.2 |
| `rotor.torque_Nm` | 20.35 | computed, was 19.9 |
| `drives.v_belt.output_rpm` | 3520 | computed, was 3600 assumed |
| `drives.v_belt.ratio` | 2.000 | computed, was 2.045 |
| `vbelt.bore_mm` | still null | **owned by `shafting.md`, not by this file** |

### Two schema problems found while writing this

**One `sheave_od_mm` key cannot describe two sheaves.** The existing `vbelt`
block has a single `sheave_od_mm`, but a belt drive has a driver and a driven
sheave at different diameters. Any CAD script reading the current schema would
build the same sheave twice. Split into `driver_` and `driven_` as above.

**`vbelt.bore_mm` cannot be filled by this file.** Bore is set by the shaft
diameter, which `shafting.md` computes. It stays null, and that is correct
behaviour rather than an omission: a script that reads it fails loudly.

---

## 8. Nomenclature, in order of first appearance

The template requires this at the end of the computation chapter, and `README.md`
warns that rebuilding it afterwards is miserable. Build it as you write.

| Symbol | Meaning | Unit |
|---|---|---|
| `P` | Power transmitted | W |
| `Ks` | Overload (service) factor | dimensionless |
| `N1`, `N2` | Rotational speed, driver and driven | rev/min |
| `D1`, `D2` | Pitch diameter, driver and driven | mm |
| `v` | Belt speed | m/s |
| `b` | Belt top width | mm |
| `t` | Belt thickness | mm |
| `w` | Belt weight per unit length | N/m |
| `m` | Belt mass per unit length | kg/m |
| `A_belt` | Belt cross-sectional area | mm^2 |
| `sigma` | Allowable tensile stress in the belt | MPa |
| `FT1` | Maximum working load in the belt | N |
| `FC` | Centrifugal tension | N |
| `F1` | Tight side tension | N |
| `F2` | Slack side tension | N |
| `f` | Coefficient of friction, belt on groove side | dimensionless |
| `beta` | Half the groove angle | rad |
| `2*beta` | Included groove angle | deg |
| `alpha` | Half the angle between the belt strands | rad |
| `theta` | Angle of contact on the small sheave | rad |
| `C` | Centre distance | mm |
| `L` | Belt pitch length | mm |
| `n` | Number of belts | dimensionless |
| `e` | Groove pitch on the sheave | mm |
| `f_edge` | Edge distance on the sheave | mm |
| `a` | Pitch line to groove top | mm |
| `B_face` | Sheave face width | mm |
| `FB` | Resultant belt pull on the shaft | N |
| `T` | Torque | N.m |

---

## 9. What this file hands to other files

| Goes to | What it needs from here |
|---|---|
| `shafting.md` | `FB_total` = 1,840.9 N overhung radial load, and the 63 mm face width that sets where it acts |
| `bearings.md` | The same load, after `shafting.md` fixes the arrangement. **Open question 6 depends on this number** |
| `keys.md` | Rotor torque 20.35 N.m, and the sheave bore once `shafting.md` sets it |
| `flywheel.md` | Rotor speed 3,520 rev/min in place of 3,600 |
| `brake.md` | Rotor speed 3,520 rev/min for the stopping energy |
| CAD | Both sheave diameters, face width, groove angle, centre distance |

### Note for the bearing arrangement, open question 6

The preliminary loading diagram in `../01-PROPOSAL/figures/fig_moment.py` returns
`R_B` = -19 N on provisional geometry, and that was computed **before any real
belt pull existed**. The overhung load is now 1,840.9 N against an assumed sheave
overhang of 120 mm. That is a substantially larger overhung moment than the
provisional figure carried, so the reactions must be recomputed from scratch
rather than adjusted. Do not carry the -19 N result forward.
