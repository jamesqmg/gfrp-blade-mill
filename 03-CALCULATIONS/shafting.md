# Rotor shaft: arrangement, diameter and material

Element file for ME151P-3 Machine Design 2. Owner: Ilio.

**There is no shafting lecture.** Per `README.md`, the method is Khurmi
throughout, and every coefficient names its article, table or worked example.

This file does three things, and the first is not a calculation:

1. It **fixes the bearing arrangement**, closing `../OPEN-QUESTIONS.md` item 6.
2. It sizes the shaft by the ASME code.
3. It checks that size by an independent fatigue route, and in doing so picks a
   material.

Supporting scripts, both of which regenerate every number below:

```bash
.venv/bin/python 03-CALCULATIONS/scripts/rotor_shaft_reactions.py
.venv/bin/python 03-CALCULATIONS/scripts/shaft_sizing.py
.venv/bin/python 03-CALCULATIONS/scripts/shaft_fatigue.py
```

---

## 1. What is being sized, and against what requirement

The rotor shaft carries the hammer rotor and takes the whole grinding power
through an overhung V-belt sheave. It is the part every other element on the
high-speed side waits on: sheave bore, both hub bores, keys and the rolling
bearings all follow its diameter.

| Input | Value | Spec key |
|---|---|---|
| Overhung belt pull | 1,840.9 N | `vbelt.overhung_pull_N`, computed |
| Rotor torque | 20.35 N.m | `rotor.torque_Nm`, computed |
| Rotor speed | 3,520 rev/min | `rotor.speed_rpm`, computed |
| Sheave face width | 63 mm | `vbelt.sheave_width_mm`, computed |
| Rotor mass | 40 kg | provisional, `flywheel.md` owns it |

The rotor mass is the one provisional input. Section 6.4 shows the result does
not depend on it across any plausible range, which is why the file did not wait.

---

## 2. The arrangement, which had to be settled first

`../OPEN-QUESTIONS.md` item 6 asked whether bearing B unloads into uplift. The
preliminary diagram returned `R_B` = -19 N, then -356 N once the real belt pull
existed. **The question was mis-framed, and correcting the framing is most of the
answer.**

A radial bearing carries load in any direction. A reversed reaction is not a
fault. The failure mode is `|R_B|` near **zero**, where the rolling elements skid
instead of rolling and an `L10` life computed on that load means nothing. So the
target is not "make `R_B` positive", it is "keep `|R_B|` decisively away from
zero across the whole duty cycle".

### 2.1 Geometry cannot deliver it

Taking moments about bearing A, with the rotor a distance `x_r` inboard:

$$R_B = \frac{W x_r - F_b a}{L}$$

The belt pull is 4.69 times the rotor weight, so the overhung term dominates and
all three options originally named walk `R_B` **toward** zero:

| Option | `R_B` crosses zero at | Practical? |
|---|---|---|
| Shorten the overhang | `a` = 43 mm | No, the sheave face alone is 63 mm |
| Lengthen the span | `L` = 1,126 mm | No, a 1.2 m rotor shaft |
| Move the sheave inboard | removes the moment | Needs a much longer shaft, rejected on length |

Holding `a` = 120 mm and `L` = 400 mm, the rotor would have to sit 563 mm inboard
of A to bring `R_B` positive, inside a 400 mm span. It is not reachable.

### 2.2 Orientation delivers it

Every step above assumed the belt pull acts straight down, in the same plane as
gravity and pointing the same way. **That is true only if the motor sits directly
underneath the rotor**, and it was never declared. Mount the motor beside the
rotor and the pull is horizontal, perpendicular to rotor weight. Perpendicular
components add in quadrature and cannot cancel:

| Motor position | `theta` | `|R_B|` design | `|R_B|` running |
|---|---|---|---|
| Directly below | 0 deg | 356 N | 172 N |
| **Beside** | **90 deg** | **586 N** | **417 N** |
| Directly above | 180 deg | 749 N | 749 N |

`theta` = 0 is the worst case, so the collinear answer was also the conservative
one. Beside is chosen. The horizontal term, 368 N running, is a **floor that
rotor weight cannot erode**, and that has a consequence beyond this file: at
`theta` = 0 the rotor mass is capped near 63 kg before `R_B` walks back into the
near-zero band, while at `theta` = 90 there is no mass ceiling at all. The
decision removes a constraint on `flywheel.md` rather than merely easing one.

### 2.3 What actually binds

Not geometry. **Bearing selection.** At 417 N running, bearing B sits exactly on
the 0.01`C` minimum load of a bearing sized for A, a margin of 1.00, which is no
margin. Fitting the same bearing at both stations, which is the natural instinct,
is what would make it skid. `bearings.md` must drop bearing B a series.

The 0.01`C` ball and 0.02`C` roller minimum-load fractions are **manufacturer
catalogue rules of thumb, outside the lectures and Khurmi**, and are declared as
such here. They need a named catalogue citation before reaching the paper.

---

## 3. The governing equations

### 3.1 Reactions and bending moment

Statics. With the sheave overhung a distance `a` outboard of bearing A, only the
belt pull acts outboard, so the bending moment at A is:

$$M_A = F_b \, a$$

### 3.2 ASME code, combined twisting and bending

**Khurmi Art. 14.12, Shafts Subjected to Fluctuating Loads** (Art. 14.11 gives
the same relation without `K_m`, `K_t` for constant torque and bending; 14.12
adds the shock and fatigue factors, which this shaft needs since the load is a
hammer mill on impact-fed GFRP, not a steady drive). For a shaft under
fluctuating torque and bending, with combined shock and fatigue factors:

$$T_e = \sqrt{(K_m M)^2 + (K_t T)^2} = \frac{\pi}{16} \tau d^3$$

$$M_e = \tfrac{1}{2}\left[K_m M + T_e\right] = \frac{\pi}{32} \sigma_b d^3$$

### 3.3 Soderberg fatigue, the second route

Khurmi Art. 6.22, combined variable normal and shear stress:

$$\sigma_{ne} = \sigma_m + \frac{\sigma_v \, \sigma_y \, K_{fb}}{\sigma_{eb} \, K_{sur} \, K_{sz}}
\qquad
\tau_{es} = \tau_m + \frac{\tau_v \, \tau_y \, K_{fs}}{\tau_e \, K_{sur} \, K_{sz}}$$

and by the maximum shear stress theory, used for ductile materials:

$$\tau_{es(max)} = \tfrac{1}{2}\sqrt{\sigma_{ne}^2 + 4 \tau_{es}^2} = \frac{\tau_y}{FS}$$

`sigma_eb = sigma_e = sigma_u/2` is **Khurmi Art. 6.8**, "Relation Between
Endurance Limit and Ultimate Tensile Strength," the empirical relation for
steel (0.4 for cast steel, 0.35 for cast iron, 0.3 for non-ferrous, so the
material matters to which fraction applies and steel is the right one here).

This is the **textbook rotating-shaft case**. The belt pull is fixed in space
while the shaft turns under it, so bending is completely reversed and
`sigma_m` = 0. Torque is steady, so `tau_v` = 0.

---

## 4. Every coefficient, with its source

| Symbol | Value | Source |
|---|---|---|
| `tau` allowable | 42 MPa | **Khurmi Art. 14.7**, ASME code, **with** keyway allowance |
| `sigma_b` allowable | 84 MPa | Khurmi Art. 14.7, same, with keyway allowance |
| `K_m` | 2.0 to 3.0 | **Khurmi Art. 14.12, Table 14.2**, rotating shaft, suddenly applied load with **heavy shocks** |
| `K_t` | 1.5 to 3.0 | Khurmi Table 14.2, same row |
| `K_fb` | 1.6 | **Khurmi Art. 6.23, Ex. 6.14**, keyway at a pulley, bending |
| `K_fs` | 1.3 | Khurmi Ex. 6.14, keyway at a pulley, torsion |
| `K_sur` | 0.88 | Khurmi Ex. 6.14, surface effect factor |
| `K_sz` | 0.85 | Khurmi Ex. 6.14, size effect factor |
| `sigma_e` | `sigma_u / 2` | **Khurmi Art. 6.8**, endurance limit in reversed bending, steel, `K_b` = 1 |
| `tau_y` | `0.5 sigma_y` | Khurmi Art. 6.21 note 3 |
| Steel properties | Table 14.1 | **Khurmi Art. 14.2, Table 14.1**, grades 40 C 8 to 50 C 12 |
| Minimum bearing load | 0.01`C` ball, 0.02`C` roller | **Outside the lectures and Khurmi.** Manufacturer catalogue practice. Needs a named citation |

**Table 14.1, transcribed in full**, Khurmi Art. 14.2:

| Indian standard designation | Ultimate tensile strength, MPa | Yield strength, MPa |
|---|---:|---:|
| 40 C 8 | 560-670 | 320 |
| 45 C 8 | 610-700 | 350 |
| **50 C 4** | **640-760** | **370** |
| 50 C 12 | 700 min. | 390 |

This file takes the **low end** of each ultimate-strength range (5.4), which is
the conservative reading and the figure a mill certificate must at least meet.

**Table 14.2, transcribed in full**, Khurmi Art. 14.12:

| Nature of load | `K_m` | `K_t` |
|---|---:|---:|
| Stationary, gradually applied | 1.0 | 1.0 |
| Stationary, suddenly applied | 1.5-2.0 | 1.5-2.0 |
| Rotating, gradually applied or steady | 1.5 | 1.0 |
| Rotating, suddenly applied, minor shocks | 1.5-2.0 | 1.5-2.0 |
| **Rotating, suddenly applied, heavy shocks** | **2.0-3.0** | **1.5-3.0** |

The row used is the last one: a hammer mill fed with irregular GFRP scrap,
suddenly applied load, rotating shaft. Both ends of the band are swept in 5.3
rather than a single value picked from it.

**Art. 14.7, transcribed**: "According to the American Society of Mechanical
Engineers (ASME) code for the design of transmission shafts, the maximum
permissible working stresses... may be taken as (a) 112 MPa for shafts without
allowance for keyways, (b) 84 MPa for shafts with allowance for keyways,"
and correspondingly "(a) 56 MPa... (b) 42 MPa" in shear. This shaft carries a
keyway at both the sheave and the rotor, so row (b) applies to both: 84 MPa
bending, 42 MPa shear, which is what section 3.2's `sigma_b` and `tau` use.

### A trap not taken, and why it matters

Khurmi Art. 14.7 offers a second allowable, for shafts bought to a definite
physical specification: `tau` = 0.3`sigma_el` or 0.18`sigma_u`, whichever is less.
For 40 C 8 that is 96 MPa against the 42 MPa blanket value, and it would shrink
the shaft from 45 mm to roughly 33 mm.

**It is not used.** Art. 14.7 attaches no keyway allowance to it. The 42 MPa
figure is explicitly "with allowance for keyways" and the definite-specification
figure is not. Taking 96 MPa would more than double the allowable while silently
dropping the keyway, on a shaft that carries a keyway at both the sheave and the
rotor. The keyway is handled properly in the fatigue route instead, with a stress
concentration factor.

---

## 5. The arithmetic

### 5.1 Reactions, motor beside the rotor

Vertical plane carries the rotor weight, horizontal plane carries the belt pull,
and the station resultants are the quadrature sums.

    W       = 40 x 9.81            = 392.4 N
    F_b                            = 1,840.9 N
    R_Bv    = W x_r / L            = 392.4 x 0.2 / 0.4     = 196.2 N
    R_Bh    = -F_b a / L           = -1,840.9 x 0.12 / 0.4 = -552.3 N
    |R_B|   = sqrt(196.2^2 + 552.3^2)                      = 586.1 N
    |R_A|   = sqrt(196.2^2 + 2,393.2^2)                    = 2,401.2 N

### 5.2 Bending moment

    M_A = F_b a = 1,840.9 x 0.120 = 220.9 N.m

    M / T = 220.9 / 20.35 = 10.9

**Bending dominates torque by a factor of eleven.** The shaft is a bending
member that happens to transmit torque, not the reverse, and that is a direct
consequence of the overhung sheave.

### 5.3 ASME sizing

At the mild end of the heavy-shock band, `K_m` = 2.0 and `K_t` = 1.5:

    T_e = sqrt((2.0 x 220,900)^2 + (1.5 x 20,350)^2) = 442,853 N.mm
    d^3 = 16 T_e / (pi tau) = 16 x 442,853 / (pi x 42) = 53,700 mm^3
    d   = 37.73 mm

At the worst corner, `K_m` = 3.0 and `K_t` = 3.0, the same working gives
**43.21 mm**. The band is swept in full rather than picked from, because `K_m`
and `K_t` are a range and the selection must survive all of it.

### 5.4 Fatigue route, per material

At `d` = 45 mm, `Z` = 8,946 mm3 and `Z_p` = 17,892 mm3:

    sigma_v = M / Z   = 220,900 / 8,946  = 24.69 MPa   (fully reversed)
    tau_m   = T / Z_p = 20,350 / 17,892  =  1.14 MPa   (steady)

`tau_m` is negligible against `sigma_v`, which is the same conclusion as 5.2
reached from the other side. Carrying a 3x impact allowance on the reversed
bending, the factor of safety by grade:

| Grade | `sigma_u` MPa | `sigma_y` MPa | FoS, belt only | FoS, 3x impact |
|---|---|---|---|---|
| 40 C 8 | 560 | 320 | 5.30 | 1.77 |
| 45 C 8 | 610 | 350 | 5.77 | 1.92 |
| **50 C 4** | **640** | **370** | **6.05** | **2.02** |
| 50 C 12 | 700 | 390 | 6.62 | 2.21 |

Ultimate strengths are taken at the **low end** of Khurmi's ranges, which is the
conservative reading and the figure a mill certificate must at least meet.

---

## 6. Results, and the standard sizes they round to

| Quantity | Calculated | Selected |
|---|---|---|
| Shaft diameter, ASME mild end | 37.73 mm | 40 mm |
| Shaft diameter, ASME worst corner | 43.21 mm | **45 mm** |
| Shaft length | computed from the stations | 611.5 mm |
| Material | FoS 2.02 at the worst corner | **50 C 4** |
| Bending moment at A | 220.9 N.m | governing |

**Specification: 45 mm diameter, 611.5 mm long, 50 C 4 carbon steel, motor
mounted beside the rotor with a horizontal belt pull.**

The worst corner is taken rather than the mild end. The extra 5 mm costs a few
hundred grams of steel, and a hammer mill on GFRP blade sections is genuinely a
series of impacts.

---

## 7. The checks

### 7.1 The two ASME expressions are NOT a verification

They agree to 0.0 percent, and **that agreement proves nothing.** Khurmi's keyed
allowables are exactly 2:1, 84 MPa and 42 MPa, which makes the equivalent
twisting and equivalent bending expressions algebraically near-identical at any
`M/T`. They are one route written twice.

This is recorded rather than quietly presented as a check, because
`../00-COURSE/prior-art-review.md` makes the verification loop the
differentiator, and claiming this pair as verification would be precisely the
failure the project is trying to avoid.

### 7.2 Verification by a genuine second route

The Soderberg route in 5.4 is independent in every way that matters: real
material properties instead of a blanket allowable, the keyway handled by a
stress concentration factor instead of a lump, and an actual fatigue mechanism.

The two routes **disagree**, and the disagreement is the useful part:

1. **Material.** Route A uses 42 MPa for unspecified commercial steel. Route B
   uses the grade. For 50 C 4 the yield in shear is 185 MPa, over four times the
   blanket figure. Naming the steel is worth more than any geometry change
   considered anywhere in this file.
2. **Impact.** Route A carries impact in `K_m` and `K_t`. Route B does not carry
   it at all unless it is put there by hand. The "belt only" column in 5.4 is
   **not** the design case for a hammer mill and must not be quoted as one.

Once impact is carried in both, the routes land in the same territory: FoS 1.13
by the ASME code at the worst corner, FoS 2.02 by Soderberg at the same corner.
The remaining gap is the blanket allowable, explained above.

### 7.3 Verification by limiting case

Both scripts self-check. Setting `M` = 0 must return the pure-torsion diameter,
and setting `T` = 0 must return the pure-bending diameter. Both pass exactly.
In the fatigue route, doubling both strengths must double the factor of safety,
and doubling the impact allowance must halve it. Both pass to three decimals.

One of these checks was initially written wrong: it asserted that an infinitely
strong material should drive the factor of safety up without limit, and reported
a failure when it reached only 95. The formula was right and the test was wrong.
`sigma_e` is tied to `sigma_u`, so the factor of safety grows **linearly** with
strength here, not hyperbolically. Recorded because a verification suite that is
never wrong is a suite nobody is really running.

### 7.4 Sensitivity to the provisional rotor mass

Rotor mass is the one input this file did not own. At the selected `theta` = 90
layout, `|R_B|` has a hard floor of 368 N running, set by the horizontal
component alone, and rises monotonically with mass. There is no upper bound to
respect. **The result does not depend on the provisional 40 kg**, which is why
this file did not wait for `flywheel.md`.

Had the motor gone underneath, the same sweep caps rotor mass near 63 kg. The
layout decision is what makes the sensitivity disappear.

### 7.5 First bending critical speed

Dunkerley, on the uniform 45 mm shaft, with the 40 kg rotor at mid-span and the
4.09 kg sheave overhung. **The sheave mass is measured off the generated CAD
model**, `../05-CAD/scripts/driven_sheave.py`, not estimated:

    first bending mode  = 135.3 Hz
    operating           =  58.7 Hz   (3,520 rev/min)
    margin              =   2.31

Clears the 1.3 rule of thumb for a stiff rotor. This is a **lower-bound hand
estimate**: it ignores bearing stiffness, the step at bearing B, gyroscopic
effects and the hammer masses. Study M1 in `../05-CAD/SIMULATION.md` owes the
real modal, and `ross-rotordynamics` is installed for it.

---

## 8. Published parameters

| Key in `../02-SPEC/params.json` | Value | Status |
|---|---|---|
| `rotor_shaft.arrangement` | overhung sheave, A, rotor mid-span, B | computed |
| `rotor_shaft.belt_pull_orientation` | horizontal, motor beside | computed |
| `rotor_shaft.diameter_mm` | 45 | computed |
| `rotor_shaft.length_mm` | 611.5 | computed |
| `rotor_shaft.stations_mm` | sheave 51.5, A 171.5, rotor 371.5, B 571.5 | computed |
| `rotor_shaft.bending_moment_at_A_Nm` | 220.9 | computed |
| `rotor_shaft.bearing_A_radial_load_N` | 2,401.2 design, 1,607.5 running | computed |
| `rotor_shaft.bearing_B_radial_load_N` | 586.1 design, 417.2 running | computed |
| `rotor_shaft.first_critical_Hz` | 135.3 | computed |
| `rotor_shaft.material` | 50 C 4 | computed, **04-MATERIALS may override** |
| `vbelt.bore_mm` | 45 | computed, was null |

---

## 9. Nomenclature, in order of first appearance

| Symbol | Meaning | Unit |
|---|---|---|
| `F_b` | Overhung belt pull on the shaft | N |
| `W` | Rotor weight | N |
| `a` | Sheave overhang, sheave centre to bearing A | mm |
| `L` | Bearing span, A to B | mm |
| `x_r` | Rotor position inboard of bearing A | mm |
| `R_A`, `R_B` | Bearing reactions | N |
| `theta` | Belt pull angle from straight down | deg |
| `M` | Bending moment | N.mm |
| `T` | Torque | N.mm |
| `T_e` | Equivalent twisting moment | N.mm |
| `M_e` | Equivalent bending moment | N.mm |
| `K_m`, `K_t` | Combined shock and fatigue factors, bending and torsion | |
| `d` | Shaft diameter | mm |
| `Z`, `Z_p` | Section modulus, polar section modulus | mm3 |
| `tau`, `sigma_b` | Allowable shear and bending stress | MPa |
| `sigma_m`, `sigma_v` | Mean and variable normal stress | MPa |
| `tau_m`, `tau_v` | Mean and variable shear stress | MPa |
| `sigma_u`, `sigma_y` | Ultimate tensile and yield strength | MPa |
| `sigma_e`, `tau_e` | Endurance limit, bending and shear | MPa |
| `tau_y` | Yield strength in shear | MPa |
| `K_fb`, `K_fs` | Fatigue stress concentration factors, keyway | |
| `K_sur`, `K_sz` | Surface finish and size factors | |
| `C` | Basic dynamic load rating | N |
| `FS` | Factor of safety | |

---

## 10. What this file hands to other files

| Goes to | What it needs from here |
|---|---|
| `bearings.md` | `R_A` 2,401 N and `R_B` 586 N design. **Bearing B is not the same bearing as A**, see 2.3, and it is loaded in reversed sense so the pillow block is bolted down, not merely seated |
| `keys.md` | Shaft diameter 45 mm and torque 20.35 N.m, at both the sheave and the rotor |
| `flywheel.md` | **No rotor mass ceiling applies**, see 7.4. Had the motor gone underneath there would have been one near 63 kg |
| `../05-CAD/` | Diameter 45 mm, length 611.5 mm, station positions. The step at bearing B waits on `bearings.md`, the fillets on a fatigue check of the shoulder |
| `../04-MATERIALS/` | 50 C 4 recommended, with the full comparison in 5.4. **Indian Standard notation**, so a Philippine supplier needs a cited AISI or JIS equivalent for the BOM |
| Study S1 | Restraint loads, and the warning in 7.1 not to check S1 against the ASME pair |
| Study M1 | 135.3 Hz to beat, and the reasons it is a lower bound |

### Still owed by this file

Two of the three items below were **closed on 2026-09-05** by
`scripts/shaft_rigidity.py`. The third is not ours to close alone.

- ~~**Shoulder fillet stress concentration, IF a shoulder is ever cut.**~~
  **CLOSED, and the answer is that there is nothing to check.** This was
  originally written as waiting on `bearings.md` to fix the step at bearing B.
  There is no step: `bearings.md` section 4.3 showed 6409 and 6209 both bore
  45 mm, so the shaft runs one diameter end to end and section 7.2's plain-shaft
  fatigue check is the right check rather than a placeholder. The only stress
  raiser on the shaft is the keyway, and section 7.2 already carries it at
  `Kfb` 1.6 and `Kft` 1.3, which are Khurmi's own figures for a keyway at a
  pulley. **The debt survives in one form only**: axial location of the
  bearings is still an open fastening decision, and if it is taken with a
  circlip groove rather than a shoulder, that groove is a *sharper* raiser than
  the fillet would have been and this check comes back.
- ~~**Deflection and slope at the bearings.**~~ **CLOSED.** Results in
  `params.json` at `rotor_shaft.rigidity`. Slope 0.737 mrad at bearing A and
  0.376 at B, against a 1.75 mrad allowance, so 2.4x and 4.6x. Sheave tip
  deflects 0.114 mm, rotor mid-span 0.012 mm against an `L`/3000 limit of
  0.133 mm, so 11.3x. Torsional deflection 0.0116 degrees against Khurmi's
  0.356, so 31x.

  **Read those margins correctly.** They are not a design achievement and the
  paper must not present them as one. A shaft sized on the ASME code at the
  worst corner of the heavy-shock band, against a bending moment 10.9 times its
  torque, is far stiffer than rigidity requires. The finding is that **strength
  governs and rigidity never binds**, which is worth one sentence. Reporting a
  31x margin as a result would be exactly the empty verification
  `00-COURSE/prior-art-review.md` criticises in the previous submissions.

  **One caveat that is not a margin.** Khurmi Art. 14.14 gives the *method* for
  lateral rigidity and **no limit**. The torsional limit is his, 1 degree per
  20 diameters, so that half of the check is fully inside course material. The
  1.75 mrad bearing misalignment allowance and the `L`/3000 deflection limit are
  **outside sources** and are declared as such in the script and the spec.
- **A named manufacturer catalogue citation** for the minimum bearing load
  rule, and now for the bearing misalignment allowance too. Both were confirmed
  absent from the course material on 2026-09-05: lecture 10 was searched and
  mentions neither, and Table 6 was rendered and read and carries capacities
  only. Tracked at `OPEN-QUESTIONS.md` item 15.
