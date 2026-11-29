# Helical gears: countershaft to auger reduction

**Element 12, lecture 12.** Owner: design lead. Closed 2026-09-09.

**Closes the ANSI/CEMA 350 blocker** in `SPRINT-PLAN.md` section 3: unowned
work, resolvable from a named outside source, not a design decision.

Regenerate every number below with:

```bash
.venv/bin/python 03-CALCULATIONS/scripts/helical_gear.py
```

---

## 1. What is being sized, and against what requirement

A single helical pair carries the countershaft's whole downstream branch,
440 rev/min, down to the screw auger at 90 rev/min, target ratio 4.889.

| Input | Value | Spec key |
|---|---|---|
| Countershaft speed | 440 rev/min | `drives.roller_chain.output_rpm` |
| Auger speed target | 90 rev/min | SPEC 31 |
| Reduction ratio target | 4.889 | SPEC 32 |
| Branch power | 0.9 kW | `power.auxiliary_power_kW.breakdown_kW.auger_and_feed_rolls` |
| Auger diameter | 200 mm | `feed_auger.diameter_mm`, design input |

**Helical rather than spur**, because this stage runs continuously under
load, and the gradual, diagonal tooth engagement is quieter than a spur
tooth's sudden full-face contact at every mesh (Lec 12 section 01). The price
is an axial thrust the helix angle throws into the mesh, which this file has
to size and hand to whoever designs the auger shaft bearing, not merely
compute a module and stop.

---

## 2. The governing equations

Lec 12 unless marked.

**Normal and transverse planes** (slides 3, 4):

$$m_N = m\cos\alpha \qquad \cos\alpha = \frac{\tan\phi_N}{\tan\phi}$$

**Formative or virtual number of teeth** (slide 7):

$$T_E = \frac{T}{\cos^3\alpha}$$

**Force components** (slide 5, and Lec 11 slide 19 for the radial term, which
Lec 12 never restates):

$$W_T = \frac{2T}{D} \qquad W_A = W_T\tan\alpha \qquad W_R = W_T\tan\phi$$

**Overlap condition** (slide 5):

$$b_{min} = \frac{1.15\,\pi m}{\tan\alpha}$$

**Lewis equation, helical form** (slide 9):

$$W_T = S_o\,c_v\,b\,\pi m\,y'$$

(The $\pi$ was missing here until 2026-09-26; slide 9 has it.)

**Dynamic load, Buckingham's helical form** (slide 10):

$$W_D = W_T + \frac{21v\left(bC\cos^2\alpha + W_T\right)\cos\alpha}{21v + \sqrt{bC\cos^2\alpha + W_T}}$$

**Wear load** (slides 13-14):

$$W_w = \frac{D_p\,b\,Q\,K}{\cos^2\alpha} \qquad Q = \frac{2T_g}{T_g+T_p}
\qquad K = \frac{S_{es}^2\sin\phi_N}{1.4}\left(\frac{1}{E_p}+\frac{1}{E_g}\right)$$

**ANSI/CEMA 350 screw conveyor horsepower** (outside both the lecture set
and Khurmi, declared in full in section 3):

$$FHP = \frac{DF \times HBF \times L \times S}{1{,}000{,}000}
\qquad MHP = \frac{CFH \times W \times MF}{1{,}000{,}000}
\qquad TSHP = \frac{FHP+MHP}{e}$$

---

## 3. Every coefficient, with its source

| Symbol | Value | Source |
|---|---|---|
| Helix angle `alpha` | 20 deg | **Lec 12 slides 6, 8**, AGMA single-helical range 20-35 deg. Lower half chosen: this stage does not need the extra quietness double helical buys, and a smaller angle keeps `W_A` down |
| Transverse pressure angle `phi` | 20 deg | Lec 12 slide 8, AGMA range 15-25 deg |
| Min pinion teeth (20 deg FD) | 18 | **Lec 11 slide 32**, checked on the formative count, see section 4 |
| Service factor `Cs` | 1.80 | **Lec 11 slide 60**, heavy shock load, 8-10 hours/day. Verified against the source PDF: a two-way table (load type x duty cycle), not the single-axis range an earlier brief summarised. 8-10 h/day matches `bearings.md` section 3.2's own 15,000 h design life (8 h/day x 250 days/yr) |
| Allowable static stress `So` | 230 MPa | **Khurmi Table 28.4**, forged carbon steel, heat treated, range 210-245 MPa |
| Flexural endurance limit `Se` | 525 MPa | **Khurmi Table 28.8**, steel, BHN 300 |
| Surface endurance limit `Ses` | 770 MPa | **Khurmi Table 28.9**, steel, BHN 300 |
| Tooth error `e` (module 6) | 0.065 mm | **Khurmi Table 28.7**, first-class commercial gears |
| `k` factor (20 deg FD) | 0.111 | Lec 12 slide 10 |
| `E` (both members, steel) | 200,000 MPa | Standard |

### Reproduced: Khurmi Table 28.4, the row used and its neighbours

| Material | Allowable static stress `So` MPa |
|---|---:|
| Cast steel, heat treated | 196 |
| **Forged carbon steel, heat treated** | **210 to 245** |
| Alloy steel, case hardened | 350 |

### Reproduced: Khurmi Tables 28.8 and 28.9, the BHN 300 row

| BHN | `Se` (Table 28.8) | `Ses` (Table 28.9) |
|---:|---:|---:|
| 280 | 490 | 721 |
| **300** | **525** | **770** |
| 320 | 560 | 826 |

### The ANSI/CEMA 350 blocker, resolved

**ANSI/CEMA 350, 6th ed., "Screw Conveyors for Bulk Materials," Conveyor
Equipment Manufacturers Association.** The full standard's material
classification tables and horsepower formulas are proprietary; the formulas
and bulk material table below are reproduced as published in **KWS
Manufacturing's Screw Conveyor Engineering Guide**, which states it follows
this standard's method, and KWS is a CEMA member manufacturer whose formula
structure (Friction HP + Material HP, divided by drive efficiency) matches
the standard's own published structure.

**Diameter Factor table, the row bracketing a 200 mm (7.874 in) screw:**

| Screw dia. in | DF |
|---:|---:|
| 6 | 18 |
| **7.874 (interpolated)** | **26.1** |
| 9 | 31 |

**Hanger Bearing Factor**: 1.0, ball/roller hangers, the standard choice.

**Bulk material table, the closest documented row to milled/chipped GFRP.**
No entry names fiberglass or GFRP. The closest documented analogue is a
**shredded fibrous mineral**, which matches the character of chipped,
fibrous composite far better than a granular or powder entry would:

| Bulk material | Bulk density lb/ft3 | Material factor MF |
|---|---:|---:|
| **Asbestos, Shredded** | **20-40** | **1.0** |

**Independent cross-check.** The superseded `09-BRIEFS/src/spur-gear.md`
brief bracketed GFRP bulk density at 270 to 640 kg/m3 (16.9 to 40.0 lb/ft3)
from an unrelated source, the Dynamic Air Bulk Material Density Property
Chart. That range **overlaps** the CEMA-analogue bracket almost exactly.
Two independent sources landing on the same band is not a coincidence worth
discarding: **30 lb/ft3 (481 kg/m3)**, the CEMA row's midpoint, is taken as
the working value, and it sits inside both brackets.

**Velocity factor below 5 m/s is not tabulated for helical gears** (the
lowest lecture band starts at 5 m/s). The lowest band's own form,
`cv = 6/(6+v)`, is extended down to this drive's actual speed, the same move
`v-belt.md` and `spur-gear.md` make extending their own lowest-speed spur
formula. Declared here rather than applied silently.

---

## 4. The arithmetic

### 4.1 Auger's own power, ANSI/CEMA 350

    DF = 18 + (31-18) x (7.874-6)/3 = 26.1
    FHP = 26.1 x 1.0 x 0.984 ft x 90 rpm / 1e6 = 0.00231 hp

    CFH = 200 kg/h (440.9 lb/h) / 30 lb/ft3 = 14.70 ft3/h
    MHP = 14.70 x 30 x 1.0 / 1e6 = 0.00044 hp

    TSHP = (0.00231+0.00044)/0.88 = 0.00313 hp = 2.33 W

**The CEMA "corrected material HP" chart is not applied.** It exists to
protect a *bought* packaged conveyor drive against a jam or a lump, since
MHP is under 5 hp. This project instead carries shock/jam allowance through
the lecture's own service factor `Cs` on the gear tooth check (section 4.4),
the same mechanism `v-belt.md`'s `Ks` and `bearings.md`'s `Ks` already use.
Applying both would double the allowance.

**Sanity anchor, not a result**: 200 kg/h over a 0.3 m run should draw well
under a kilowatt. 2.33 W clears that by three orders of magnitude, because
this is a short connecting auger dropping feed into the chamber, not a
conveying run of any real length.

### 4.2 Power at the auger shaft, from the closed 0.9 kW branch

    T_countershaft = 60 x 900 / (2 pi x 440) = 19.53 N.m
    P after one mesh loss (eta 0.97) = 0.9 x 0.97 = 0.873 kW
    T_auger_shaft_total = 60 x 873 / (2 pi x 90) = 92.63 N.m

This is what the auger shaft carries in total. Its own conveying duty,
2.33 W, is **0.27 percent** of that. The other 99.7 percent continues to the
spur gear train, `spur-gear.md`. This is why gripping the feed, not
conveying it, is the real torque sink in this branch, exactly as
`power.auxiliary_power_kW`'s own `WHO_OWNS_THE_REMAINDER` note anticipated
before either calculation existed.

### 4.3 Tooth counts and the realised ratio

    Pinion: 18 teeth (Lec 11 slide 32 minimum, 20 deg full depth)
    Gear:   18 x 4.889 = 88.002  ->  88 teeth

    Realised ratio: 88/18 = 4.8889 against 4.889 target, 0.002 percent off
    Realised auger speed: 440 / 4.8889 = 90.00 rev/min

**The ratio lands almost exactly on a whole number of teeth**, the same kind
of coincidence `chain.md` found at 31/124 teeth. 18 teeth was chosen for the
interference floor, not for the ratio, and it happened to fall a hair off a
perfect 4.889.

    Formative teeth, pinion: TE = 18/cos^3(20 deg) = 21.69

**Helical gears clear interference far more easily than spur.** 21.69
against the 18-tooth minimum is a real margin, unlike the razor-thin
tooth-count-at-the-floor situation this file would have if it were a spur
pair at 18 actual teeth.

### 4.4 Force components at the pinion

    D_pinion = 18 x 6 mm = 108 mm
    WT = 2000 x 19.53 / 108 = 361.7 N
    WA = 361.7 x tan(20 deg) = 131.7 N
    WR = 361.7 x tan(20 deg) = 131.7 N

**`WA` = 131.7 N is a published result of this file, not a footnote.** It is
the axial thrust the auger shaft bearing has to carry, and sizing that
bearing is a different file's job. A helical calculation that stops at the
module without stating what carries `WA` has designed a spur gear's worth of
thrust handling for a helical gear's worth of noise reduction.

### 4.5 Overlap condition

    b_min = 1.15 x pi x 6 / tan(20 deg) = 59.6 mm
    Chosen face width = 75 mm (12.5m, AGMA maximum multiple)

PASS, 1.26x over the minimum. A face width picked without this check risks a
pair that never achieves a full pitch of overlap, functionally a noisy spur
gear that also carries axial thrust for no benefit.

### 4.6 Strength: Lewis, Buckingham dynamic, wear

    y' (TE=21.69, 20 deg FD) = 0.154 - 0.912/21.69 = 0.1120
    v = pi x 0.108 x 440/60 = 2.488 m/s
    cv = 6/(6+2.488) = 0.7069   (extended below the 5 m/s band floor)

    WT_design = 361.7 x 1.80 = 651.1 N
    Lewis capacity = 230 x 0.7069 x 75 x pi x 6 x 0.1120 = 25,733 N
    PASS, margin 39.52x
    (Corrected 2026-09-26: the pi of Lec 12 slide 9, W_T = S_o c_v b pi m y', was
     dropped until then; the capacity read 8,191 N, pi times low. Found by G1.)

    Table 28.7, module 6: e = 0.065 mm
    C = 0.111 x 0.065 x 100,000 = 721.5 N/mm
    WD = 361.7 + 21(2.488)(75x721.5x0.883+361.7)(0.940) / (21x2.488+sqrt(...))
       = 9,063 N

    WS = 525 x 75 x pi x 6 x 0.1120 = 83,096 N
    Required: WS >= 1.5 x WD = 13,595 N (shock load, Khurmi Table 28.8 note)
    PASS, margin 6.11x

    phi_N: tan(phi_N) = cos(20 deg) x tan(20 deg)  ->  phi_N = 18.88 deg
    Q = 2x88/(88+18) = 1.660
    K = (770^2 x sin(18.88 deg)/1.4) x (2/200,000) = 1.3705 N/mm2
    Ww = 108 x 75 x 1.660 x 1.3705 = 18,432 N
    PASS, margin 2.03x against WD

---

## 5. Results, and the standard sizes they round to

| Quantity | Calculated | Selected |
|---|---|---|
| Pinion teeth | interference floor 18 | **18** |
| Gear teeth | 88.002 | **88** |
| Realised ratio | 4.889 target | **4.8889** (0.002 percent off) |
| Transverse module | sized on strength/wear | **6 mm** |
| Helix angle | chosen | **20 deg** |
| Transverse pressure angle | chosen | **20 deg full depth** |
| Face width | overlap min 59.6 mm | **75 mm** |
| Pinion pitch diameter | | **108 mm** |
| Gear pitch diameter | | **528 mm** |

**Specification: 18/88 teeth, 6 mm transverse module, 20 deg helix and
pressure angle, 75 mm face width, forged carbon steel heat treated to
BHN 300. Realised ratio 4.8889, auger at 90.00 rev/min.**

The 528 mm gear is large for a 0.9 kW branch, and that is a direct
consequence of the 4.889 reduction ratio, not a sizing error: pinion pitch
diameter is bounded below by the strength checks (roughly 100-120 mm
regardless of module/tooth-count trade), so the gear, at ratio times that,
lands near 500 mm whichever way the module is chosen. It is roughly the same
scale as the 500 mm rotor and the chamber, not disproportionate to the rest
of the machine.

---

## 6. The checks

| Check | Result |
|---|---|
| Formative pinion teeth clear interference | PASS, 21.69 against 18 |
| Face width clears the overlap condition | PASS, 1.26x |
| Lewis strength, pinion, Cs-loaded | PASS, 39.52x |
| Static/endurance against 1.5x dynamic load (shock) | PASS, 6.11x |
| Wear load against dynamic load | PASS, 2.03x |

### 6.1 Why WD uses the raw tangential load, not the Cs-loaded one

Buckingham's dynamic load formula models manufacturing precision and
meshing impact, a physically different cause from service duty shock. Cs is
folded into `WT` once for the Lewis and static checks (Khurmi's own Example
28.5 does the same and never removes it downstream); `WD`'s internal formula
uses the raw transmitted load. Using the Cs-loaded load inside `WD` as well
would apply the same shock allowance twice.

### 6.2 Verification by an independent power route

Section 4.2's `T_auger_shaft_total` = 92.63 N.m at 90 rev/min implies
92.63 x (2 pi x 90/60) = 872.9 W, against the 873.0 W the 0.9 kW branch
gives after one mesh loss. **The two routes agree to within rounding**,
because they are the same power stated two ways rather than two independent
derivations, but the round trip catches an arithmetic slip the same way
`bearings.md` section 6.1 uses one.

---

## 7. Published parameters

| Key in `../02-SPEC/params.json` | Value | Status |
|---|---|---|
| `helical_gear.pinion_teeth` | 18 | computed |
| `helical_gear.gear_teeth` | 88 | computed |
| `helical_gear.ratio_realised` | 4.8889 | computed, was 4.889 assumed |
| `helical_gear.transverse_module_mm` | 6.0 | computed |
| `helical_gear.helix_angle_deg` | 20.0 | computed |
| `helical_gear.transverse_pressure_angle_deg` | 20.0 | computed |
| `helical_gear.face_width_mm` | 75.0 | computed |
| `helical_gear.pinion_pitch_dia_mm` | 108.0 | computed |
| `helical_gear.gear_pitch_dia_mm` | 528.0 | computed |
| `helical_gear.pinion_torque_Nm` | 19.53 | computed |
| `helical_gear.gear_torque_Nm` | 92.63 | computed |
| `helical_gear.axial_thrust_N` | 131.7 | computed, **owed to the auger shaft bearing** |
| `helical_gear.radial_load_N` | 131.7 | computed |
| `helical_gear.material` | forged carbon steel, HT, BHN 300 | computed |
| `drives.helical_gear.output_rpm` | 90.00 | computed, was 90 assumed |
| `drives.helical_gear.ratio` | 4.8889 | computed, was 4.889 assumed |
| `feed_auger.bulk_density_kg_m3` | 481 | **new**, ANSI/CEMA 350 analogue |

---

## 8. Nomenclature, in order of first appearance

| Symbol | Meaning | Unit |
|---|---|---|
| `alpha` | Helix angle | deg |
| `phi`, `phi_N` | Transverse, normal pressure angle | deg |
| `m`, `m_N` | Transverse, normal module | mm |
| `T`, `T_E` | Actual, formative tooth count | |
| `W_T`, `W_A`, `W_R` | Tangential, axial, radial tooth load | N |
| `D`, `D_p` | Pitch diameter, pinion pitch diameter | mm |
| `b` | Face width | mm |
| `Pc` | Transverse circular pitch | mm |
| `S_o`, `S_e`, `S_es` | Allowable static stress, flexural and surface endurance limit | MPa |
| `c_v` | Velocity factor | |
| `y'` | Lewis form factor, formative teeth | |
| `Cs` | Service factor | |
| `C` | Deformation factor, Buckingham | N/mm |
| `k`, `e` | Deformation constant, tooth error in action | , mm |
| `W_D`, `W_S`, `W_w` | Dynamic, static, wear tooth load | N |
| `Q`, `K` | Ratio factor, load-stress factor | , N/mm2 |
| `FHP`, `MHP`, `TSHP` | Friction, material, total shaft horsepower | hp |
| `DF`, `HBF`, `MF` | Diameter, hanger bearing, material factor | |
| `e` (drive) | Drive efficiency | |

---

## 9. What this file hands to other files

| Goes to | What it needs from here |
|---|---|
| `spur-gear.md` | `T_auger_shaft_total` = 92.63 N.m and the auger's own negligible power draw, both needed before the reduction pair's torque can be derived |
| Auger shaft design (**not yet an element file**) | `WA` = 131.7 N axial thrust, the bearing load a shaft calculation has to carry. Same standing as the countershaft, OQ31: a real load with no owner yet |
| `05-CAD/` | Both pitch diameters, face width, helix angle, for the reduction gearbox model. The gear remainder listed in `SPRINT-PLAN.md` section 4 |
| Bill of materials | Two gears, one steel spec, real teeth counts, ready for a supplier |

### Still owed by this file

- **GFRP transverse crush strength**, still uncited, needed to check the nip
  normal force `spur-gear.md` derives against a real material limit rather
  than a plausibility bound. Same blocker the original brief named.
- **The countershaft itself has no element file and no owner** (OPEN-QUESTIONS
  31). It now carries the chain sprocket, the torque limiter, and this
  helical pinion. Someone has to design that shaft.
- **The auger shaft bearing**, sized against `WA` = 131.7 N plus whatever
  radial load the auger's own weight and the reduction pinion add.
