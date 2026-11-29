# Keys: sheave hub and rotor hub

Element file for ME151P-3 Machine Design 2. Owner: Ilio.

**No lecture covers keys, and `qot/` carries nothing on them.** Per `README.md`
the method is Khurmi throughout, Chapter 13.

Regenerate every number below with:

```bash
.venv/bin/python 03-CALCULATIONS/scripts/key_sizing.py
```

---

## 1. What is being sized, and against what requirement

Two sunk keys transmit torque between the rotor shaft and the two hubs mounted
on it: the driven V-sheave, and the rotor disc stack.

| Input | Value | Spec key |
|---|---|---|
| Shaft diameter | 45 mm | `rotor_shaft.diameter_mm` |
| Transmitted torque | 20.35 N.m | `rotor.torque_Nm` |
| Sheave hub width | 63 mm | `vbelt.sheave_width_mm` |
| Rotor hub width | not fixed | `flywheel.md` owns it |

---

## 2. The governing equations

Khurmi Art. 13.9. A key can fail in shear across its width or in crushing on its
flank, and both are written as a torque capacity at the shaft surface:

$$T = l \, w \, \tau \, \frac{d}{2}
\qquad\qquad
T = l \, \frac{t}{2} \, \sigma_c \, \frac{d}{2}$$

Equating them gives the condition for a key equally strong in both modes:

$$\frac{w}{t} = \frac{\sigma_c}{2\tau}$$

Khurmi Art. 13.10, the weakening effect of the keyway on the shaft, from H.F.
Moore's experimental work:

$$e = 1 - 0.2\left(\frac{w}{d}\right) - 1.1\left(\frac{h}{d}\right)
\qquad h = \frac{t}{2}$$

---

## 3. Every coefficient, with its source

| Symbol | Value | Source |
|---|---|---|
| `w` | 16 mm | **Khurmi Table 13.1**, standard rectangular sunk key, "upto and including 50 mm" band |
| `t` | 10 mm | Khurmi Table 13.1, same band |
| `tau` key | 42 MPa | Khurmi Ex. 13.1, mild steel key. The conservative pair; Ex. 13.3 uses 56 |
| `sigma_c` key | 70 MPa | Khurmi Ex. 13.1, same. Ex. 13.3 uses 112 |
| `l` = 1.571`d` | full-capacity length | Khurmi Art. 13.9, when key and shaft share a material |

**Table 13.1, transcribed, the band bracketing 45 mm and the one below it:**

| Shaft dia. upto and including | Width mm | Thickness mm |
|---|---:|---:|
| 44 | 14 | 9 |
| **50** | **16** | **10** |

**Correction to a claim in an earlier draft of this file.** Table 13.1 does not
tabulate every shaft diameter, it bands them: 45 mm falls inside the "upto and
including 50 mm" row, so the 16 x 10 mm key is a **band lookup, not a value
Khurmi states for exactly 45 mm.** It coincides with **Example 13.1**, whose
worked shaft happens to be 50 mm and lands in the same band, which is why that
example's `tau` and `sigma_c` values (42 and 70 MPa) transfer cleanly: same
band, same key section, same material assumption. Example 13.3, at 40 mm
(inside the 38-44 band, so a *different* key section), is cited only for its
alternative stress pair (56, 112 MPa), not for its key dimensions.

`w/d` = 0.356, against the `d/4` rule of thumb which would give 11.2 mm. The
tabulated key is wider than the rule of thumb, which is the usual direction.

With `sigma_c / tau` = 1.67 rather than the 2.0 that makes a square key balanced,
and `w/t` = 1.6 against the balance condition of 0.833, **crushing governs**.

---

## 4. The arithmetic

### 4.1 Length required by strength

    shearing   l = 2T/(w tau d)     = 2(20,350)/(16 x 42 x 45)  =  1.35 mm
    crushing   l = 4T/(t sigma_c d) = 4(20,350)/(10 x 70 x 45)  =  2.58 mm

**The key needs 2.6 mm of length to carry the torque.** That is not an error,
and it is the most informative number in this file.

The reason is in `shafting.md`: this shaft is sized by **bending, not torque**.
`M/T` = 10.9, so the 45 mm diameter is set by a 220.9 N.m bending moment from
the overhung belt pull, while the key only ever sees 20.35 N.m. A key sized on
torque alone against a bending-limited shaft comes out absurdly short, and its
length has to be decided on other grounds.

### 4.2 Length to match the shaft

Khurmi Art. 13.9 gives the length that makes the key as strong in shear as the
solid shaft is in torsion:

    l = 1.571 d = 1.571 x 45 = 70.7 mm

That is the right criterion for a **torque-limited** shaft. This one is not, so
70.7 mm is an upper bound rather than a requirement.

### 4.3 The practical choice

The key runs the length of the hub. The sheave hub is the 63 mm face width, so
**`l` = 63 mm**. Nothing is gained by cutting it shorter: the keyway is machined
along the hub regardless, and a short key concentrates the load at one end of it.

| Mode | Capacity at `l` = 63 mm | Against 20.35 N.m |
|---|---|---|
| Shear | 952.6 N.m | 46.8 |
| Crushing | 496.1 N.m | 24.4 |

**Factors of safety in the tens, reported rather than massaged.** They are a
consequence of a bending-limited shaft, not a sign that anything was oversized
on purpose. Adjusting the key to bring the factor of safety near unity would
mean a 3 mm key in a 63 mm hub, which is worse engineering and would also hide
the real story of this shaft.

Note that 63 mm is short of the 70.7 mm full-capacity length, so **the key is
deliberately not as strong as the shaft in torsion.** That is correct here. The
shaft never approaches its torsional capacity, and the centrifugal clutch on the
motor sheave is the overload protection, not the key.

---

## 5. Results

| Item | Value |
|---|---|
| Key section, both keys | **16 x 10 mm** rectangular sunk key |
| Sheave key length | **63 mm** |
| Rotor key length | follows the disc stack hub, see 7 |
| Key material | mild steel, `tau` 42 MPa, `sigma_c` 70 MPa |
| Governing failure mode | crushing |

**Specification: 16 x 10 mm rectangular sunk keys, mild steel. Sheave key 63 mm
long, running the full hub.**

---

## 6. The checks

### 6.1 Keyway weakening, which cross-checks `shafting.md`

Moore's relation for this key:

    h = t/2 = 5.0 mm
    e = 1 - 0.2(16/45) - 1.1(5/45) = 1 - 0.0711 - 0.1222 = 0.8067

So this keyway leaves **80.7 percent** of the solid shaft's torsional strength.
Khurmi notes that the usual blanket assumption is 75 percent.

Now the cross-check. `shafting.md` used Khurmi Art. 14.7 allowables:

| | `tau` |
|---|---|
| Solid shaft, no keyway allowance | 56 MPa |
| Shaft with keyway allowance | 42 MPa |
| Ratio | **0.7500** |

The ratio lands **exactly** on Khurmi's stated 75 percent blanket figure. Two
independent parts of the book agree, and the agreement is not circular: one is a
tabulated allowable and the other is an experimental relation.

Two conclusions follow, and the second matters more:

1. `shafting.md`'s 42 MPa **already carries the keyway derate**, and carries it
   conservatively, since Moore gives 0.807 for this specific key against the
   blanket 0.75.
2. **Do not apply `e` again on top of it.** That would be the same
   double-counting error caught in `bearings.md` section 3.1, where the belt
   overload and the bearing service factor charged the same shock twice.

### 6.2 Balance condition

A key is equally strong in shear and crushing when `w/t` = `sigma_c / 2 tau`.
Here that is 70/84 = 0.833, against an actual `w/t` of 1.6. The key is wider
relative to its thickness than balance requires, so it is stronger in shear than
in crushing, and crushing governs. The computed capacities confirm it: 952.6 N.m
in shear against 496.1 N.m in crushing. **Consistent.**

### 6.3 Limiting case

Setting `w` = 0 must give zero shear capacity, and `t` = 0 must give zero
crushing capacity. Both do, trivially, since capacity is linear in each.

---

## 7. What is still open, and why it is safe to leave

**The rotor key length is not fixed.** The rotor disc stack is keyed to the same
shaft and takes the same 16 x 10 section, but its length follows the hub width
of the disc stack, which `flywheel.md` owns.

This is safe to leave open. The strength requirement at the rotor is the same
2.6 mm, because it is the same torque on the same shaft. Any plausible disc
stack hub clears that by orders of magnitude, so no choice `flywheel.md` makes
can invalidate this file. Contrast that with `../OPEN-QUESTIONS.md` item 6,
which genuinely blocked work: this one does not.

---

## 8. Published parameters

| Key in `../02-SPEC/params.json` | Value | Status |
|---|---|---|
| `keys.section_w_mm` | 16 | computed |
| `keys.section_t_mm` | 10 | computed |
| `keys.sheave_key_length_mm` | 63 | computed |
| `keys.rotor_key_length_mm` | null | pending, follows the disc stack hub |
| `keys.keyway_strength_factor` | 0.8067 | computed |
| `keys.material` | mild steel | assumed |

---

## 9. Nomenclature, in order of first appearance

| Symbol | Meaning | Unit |
|---|---|---|
| `T` | Torque transmitted | N.mm |
| `F` | Tangential force at the shaft circumference | N |
| `d` | Shaft diameter | mm |
| `l` | Length of key | mm |
| `w` | Width of key | mm |
| `t` | Thickness of key | mm |
| `tau` | Shear stress in the key material | MPa |
| `sigma_c` | Crushing stress in the key material | MPa |
| `e` | Shaft strength factor, keyed against solid | |
| `h` | Depth of keyway in the shaft, `t/2` | mm |

---

## 10. What this file hands to other files

| Goes to | What it needs from here |
|---|---|
| `../05-CAD/` | 16 x 10 keyway on the shaft and in the sheave bore, 63 mm long at the sheave. **The sheave model currently has no keyway** and this file is what unblocks cutting one |
| `shafting.md` | Confirmation that its 42 MPa allowable already carries the keyway derate, and a warning not to apply Moore's `e` on top |
| `flywheel.md` | The rotor key takes the same 16 x 10 section. Its length follows the disc stack hub, and no plausible hub is too short |
| Bill of materials | Two keys, 16 x 10 mild steel, one 63 mm and one to be confirmed |

### Still owed by this file

- **The rotor key length**, once `flywheel.md` fixes the disc stack hub width.
- **A tolerance and fit for the keyway.** Standard practice is a transition fit
  on the key width. Not sized here and not needed until manufacture.
