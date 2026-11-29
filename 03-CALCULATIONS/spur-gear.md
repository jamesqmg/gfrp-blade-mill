# Spur gears: counter-rotating feed rolls

**Element 11, lecture 11.** Owner: design lead. Closed 2026-09-09.

**Closes the second half of the ANSI/CEMA 350 blocker** in `SPRINT-PLAN.md`
section 3. Read `helical-gear.md` first: this file's torque basis comes from
its section 4.2.

Regenerate every number below with:

```bash
.venv/bin/python 03-CALCULATIONS/scripts/spur_gear.py
```

---

## 1. What is being sized, and against what requirement

Two meshes. A reduction pair drops auger-shaft speed to feed-roll speed;
a 1:1 pair between the two rolls makes them counter-rotate, because external
spur gearing always turns its two members opposite ways (Lec 11 slide 7),
which is the kinematic reason this joint is spur gears and not a belt.

| Input | Value | Spec key |
|---|---|---|
| Auger shaft speed | 90 rev/min | SPEC 31 |
| Feed roll speed | 30 rev/min | SPEC 33 |
| Reduction ratio | 3.0 | SPEC 34 |
| Auger shaft total torque | 92.63 N.m | `helical_gear.gear_torque_Nm` |
| Feed roll diameter | 200 mm | `feed_rolls.roll_diameter_mm`, design input, 2026-09-05 |
| Feed roll face width | 250 mm | `feed_rolls.roll_face_width_mm`, design input, 2026-09-05 |
| Throughput | 200 kg/h | SPEC 01 |

**The feed roll diameter and face width were already fixed** on 2026-09-05,
before this file existed, matched to `feed_auger.diameter_mm`. This file
does not re-derive them. It **verifies** them against the angle-of-nip and
throughput conditions the original brief specified and which had never been
run, then designs the gears that drive them.

---

## 2. The governing equations

Lec 11 unless marked.

**Minimum pinion teeth to avoid interference** (slide 32):

$$T_p = \frac{2A_w}{G\left[\sqrt{1+\tfrac1G(\tfrac1G+2)\sin^2\phi}-1\right]}$$

**Tangential tooth load** (slide 59):

$$W_T = \frac{P}{v}\,C_S \qquad v = \frac{\pi D N}{60}$$

**Lewis equation**:

$$W_T = S_w\,b\,P_c\,y = S_w\,b\,\pi m\,y \qquad P_c = \pi m, \quad S_w = S_o\,c_v$$

**Corrected 2026-09-26:** this line read $S_w\,b\,m\,y$ until then, which drops the
$\pi$ of $P_c = \pi m$. Lecture 11 slide 42 writes $S_w b \pi m y$; its text layer
loses the $\pi$ glyph, which is how it was dropped. Every Lewis capacity and
static load below was $\pi$ times too low, on the safe side. Found by study G1,
the tooth FEA, which read below a Lewis figure it had to exceed.

**Buckingham dynamic load**:

$$W_D = W_T + \frac{21v(bC+W_T)}{21v+\sqrt{bC+W_T}}$$

**Buckingham wear load**:

$$W_w = D_p\,b\,Q\,K \qquad Q = \frac{2T_g}{T_g+T_p}
\qquad K = \frac{S_{es}^2\sin\phi}{1.4}\left(\frac1{E_p}+\frac1{E_g}\right)$$

**Angle of nip**, roll-crusher/roll-feeder mechanics, outside the lecture:

$$\cos\theta = \frac{R_r + s/2}{R_r + d/2} \qquad \theta \le \arctan\mu$$

**Screw-conveyor-style throughput through a metering gap**:

$$\dot m = 3600\,K\,\rho_b\,s\,L_r\,v_r \qquad v_r = \frac{\pi D_r N_r}{60}$$

---

## 3. Every coefficient, with its source

| Symbol | Value | Source |
|---|---|---|
| Min pinion teeth (20 deg FD) | 18 | **Lec 11 slide 32**, reproduced below |
| Service factor `Cs` | 1.80 | **Lec 11 slide 60**, heavy shock, 8-10 h/day, same table `helical-gear.md` reproduces |
| `So`, `Se`, `Ses` | 230, 525, 770 MPa | Khurmi Tables 28.4, 28.8, 28.9, same material as `helical-gear.md`, one BOM entry |
| Tooth error `e` (module 6) | 0.065 mm | Khurmi Table 28.7 |
| `k` factor (20 deg FD) | 0.111 | Lec 11 (same constant Lec 12 slide 10 uses) |

### Reproduced: Lec 11 slide 32, minimum pinion teeth

| System | Min. teeth on pinion |
|---|---:|
| 14.5 deg composite | 12 |
| 14.5 deg full depth | 32 |
| **20 deg full depth** | **18** |
| 20 deg stub | 14 |

### The ANSI/CEMA 350 blocker

Full sourcing argument is in `helical-gear.md` section 3. Same working
value carried here for the same reason: one material figure, cited once,
used by both files.

| Quantity | Value | Source |
|---|---|---|
| Bulk density `rho_b` | 481 kg/m3 (30 lb/ft3) | ANSI/CEMA 350 analogue, "Asbestos, Shredded," cross-checked against the superseded brief's independent 270-640 kg/m3 bracket |
| Coefficient of friction, grip, `mu` | 0.25 to 0.35 | Roll-crusher/roll-feeder nip mechanics (Wills, *Mineral Processing Technology*; 911Metallurgist reference), applied to GFRP as the closest documented analogue |
| Coefficient of friction, traction, `mu'` | 0.35 | Knurled roll surface, same practice, driving-torque side |
| Fill factor `K` | 0.29 | Midpoint, roll-crusher capacity practice, 0.25 to 0.33 |

---

## 4. The arithmetic

### 4.1 Feed roll geometry, verified against the angle of nip

The 200 mm roll diameter was a design input, never checked against the
condition that actually governs whether a roll self-feeds at all.

    Rr = 100 mm, gap s = 15 mm (declared, > an assumed 8-10 mm laminate thickness)

    mu = 0.25 (unmodified roll): d_max = 2[(100+7.5)/cos(arctan 0.25) - 100] = 21.6 mm
    mu = 0.35 (knurled roll):    d_max = 2[(100+7.5)/cos(arctan 0.35) - 100] = 27.8 mm

**Specification following directly from this: pre-cut GFRP sections must be
sized under about 22 to 28 mm to self-feed at the fixed 200 mm roll
diameter.** A knurled or rubber-lined surface, already anticipated in the
original brief for the traction coefficient, is **specified here** and
raises the practical limit toward the upper end. This is a real, binding
geometric constraint the fixed roll diameter carries and which nobody had
checked before this file.

### 4.2 Throughput, verified

    vr = pi x 0.200 x 30/60 = 0.3142 m/s   (matches feed_rolls' own published
                                             0.314 m/s exactly)
    m_dot = 3600 x 0.29 x 481 x 0.015 x 0.25 x 0.3142 = 591.6 kg/h

**Against 200 kg/h required: PASS, 2.96x.** Throughput does not govern.
The nip condition in 4.1 does, exactly the way the discharge chute's outlet
is governed by arching and not by flow (`chamber_mount.py`'s own
`THROUGHPUT_DOES_NOT_GOVERN` finding, same shape of result).

### 4.3 Feed roll torque, worked backward from the closed power budget

The original brief's Part B would derive `F_n` (and hence `T_r`) from a
crush-strength ceiling that does not exist in this project (no GFRP
transverse crush strength is cited anywhere). Rather than inventing one,
this file works from the power budget that **is** already closed and cited:
`power.auxiliary_power_kW.breakdown_kW.auger_and_feed_rolls` = 0.9 kW,
sourced from published grinding-energy-rate literature (`DECISIONS.md`
2026-08-25), the same figure `chain.md` and `flywheel.md` already anchor to.

    T_spur_pinion (auger shaft, after its own 2.33 W conveying draw)
        = 92.63 N.m x [1 - 2.33 W / (92.63 N.m x omega_auger)] ~= 92.38 N.m

    P at feed roll A's shaft, after the reduction mesh (eta 0.97)
        = 92.38 x (2 pi x 90/60) x 0.97 = 844.6 W

**Feed roll A's shaft is not a simple through-route, and this is the
finding worth carrying into the paper.** It supplies its own gripping
torque `T_r` directly, AND it drives the 1:1 mesh so roll B gets `T_r` too.
So the power arriving at roll A's shaft splits two ways, not one:

$$P_{rollA} = T_r\,\omega_{roll}\left(1 + \frac1{\eta_{1:1}}\right)$$

    T_r = 844.6 / [ (2 pi x 30/60) x (1 + 1/0.97) ] = 132.37 N.m
    T_gear, reduction pair (feed roll A shaft) = T_r(1+1/eta) = 268.83 N.m
    T_pinion, 1:1 pair (feed roll A side)       = T_r/eta       = 136.46 N.m

**An earlier brief summary said the reduction pair's gear "carries the full
`T_r`."** That undercounts roll B's share by very close to a factor of two.
The reduction pair's output gear actually carries `T_r` plus what it costs
to drive roll B through the 1:1 mesh, not `T_r` alone. Corrected here.

**Cross-check via traction:**

    F_n = T_r / (mu' x Rr) = 132.37 / (0.35 x 0.100) = 3,782 N
    line load = 3,782 / 250 mm = 15.1 N/mm

A plausible nip squeeze for chunky composite scrap, though not checked
against a real GFRP crush limit, which is still an uncited materials figure
(the original brief's own `KNOWN BLOCKER`, unresolved by this file and
flagged again in section 9).

### 4.4 Tooth counts, both meshes

    Reduction pair: pinion 18 teeth (slide 32 minimum), gear 18 x 3 = 54 teeth
    1:1 pair: 18 teeth on both members

**Exact 3.0 ratio on the reduction pair, no rounding needed.** Both meshes
share the same module and face width (one cutter, one face-width setting),
since neither mesh's strength check forces otherwise (section 4.5).

### 4.5 Strength, both meshes, module 6 mm, face width 60 mm, 20 deg full depth

    y (18 teeth) = 0.154 - 0.912/18 = 0.1033
    D_pinion = 18 x 6 = 108 mm
    Table 28.7 e (module 6) = 0.065 mm; C = 0.111 x 0.065 x 100,000 = 721.5 N/mm

**Reduction pair** (pinion, weaker member, T=92.38 N.m at 90 rev/min):

| Check | Value | Required | Result |
|---|---:|---:|---|
| `v`, `cv` | 0.5089 m/s, 0.8550 | | |
| `WT_design` | 3,079.4 N | | |
| Lewis capacity | 22,980.9 N | >= 3,079.4 N | PASS, 7.46x |
| `WD` (Buckingham, raw `WT`) | 3,869.3 N | | |
| `WS` | 61,355.3 N | >= 1.5 x `WD` = 5,803.9 N | PASS, 10.57x |
| `Ww` (`Q`=1.500) | 14,079.0 N | >= `WD` | PASS, 3.64x |

**1:1 pair** (either member, equal teeth, T=136.46 N.m at 30 rev/min):

| Check | Value | Required | Result |
|---|---:|---:|---|
| `v`, `cv` | 0.3393 m/s, 0.8984 | | |
| `WT_design` | 2,274.4 N | | |
| Lewis capacity | 30,068.6 N | >= 2,274.4 N | PASS, 13.22x |
| `WD` (Buckingham, raw `WT`) | 2,718.4 N | | |
| `WS` | 76,397.3 N | >= 1.5 x `WD` = 4,077.6 N | PASS, 18.74x |
| `Ww` (`Q`=1.000) | 18,772.0 N | >= `WD` | PASS, 6.91x |

`Cs` is folded into `WT` once, at the top, and used for both the Lewis and
wear checks (Khurmi Example 28.5's own structure). `WD`'s internal formula
uses the raw, non-`Cs` load, since it models manufacturing precision, not
service shock; see `helical-gear.md` section 6.1 for the full argument,
shared by both files.

---

## 5. Results, and the standard sizes they round to

| Quantity | Calculated | Selected |
|---|---|---|
| Reduction pair teeth | 18 / 54 | **18 / 54** |
| 1:1 pair teeth | 18 / 18 | **18 / 18** |
| Module, both meshes | sized on strength | **6 mm** |
| Pressure angle | | **20 deg full depth** |
| Face width, both meshes | | **60 mm** |
| Feed roll torque `T_r` | | **132.37 N.m** per roll |
| Max self-feeding piece | 21.6 to 27.8 mm | **28 mm**, knurled roll specified |

**Specification: 18/54 and 18/18 spur gears, 6 mm module, 20 deg full depth,
60 mm face width, forged carbon steel heat treated to BHN 300 (same steel as
`helical-gear.md`). Knurled roll surface specified. Feed sections limited to
28 mm.**

---

## 6. The checks

| Check | Result |
|---|---|
| Feed roll nip condition (spec follows from it, not a pass/fail) | 22 to 28 mm max piece |
| Feed roll throughput | PASS, 2.96x |
| Reduction pair: Lewis, static, wear | PASS, 7.46x / 10.57x / 3.64x |
| 1:1 pair: Lewis, static, wear | PASS, 13.22x / 18.74x / 6.91x |

### 6.1 Verification by an independent power route

`T_r` x `omega_roll` x 2 (both rolls) = 132.37 x (2 pi x 30/60) x 2 =
831.5 W, against the 844.6 W arriving at roll A's shaft. **The 1.6 percent
gap is exactly the 1:1 mesh's own efficiency loss** (844.6 x 0.97 = 819.3 W
useful into roll B plus roll A's own share, reconciling within rounding of
the hand arithmetic above). Not an independent derivation, since both
routes share the same power budget, but the round trip catches an
arithmetic slip the same way `helical-gear.md` section 6.2 uses one.

### 6.2 Sensitivity to the friction coefficient

| `mu` | Max feed piece `d` |
|---:|---:|
| 0.25 | 21.6 mm |
| 0.30 | 24.7 mm |
| **0.35** | **27.8 mm** |

The spread is real but the conclusion does not change qualitatively: a
smooth roll needs small, deliberately pre-sized pieces; a knurled surface
buys real headroom. **Specifying the knurled surface is not decorative, it
is what makes a 28 mm piece self-feed at all.**

---

## 7. Published parameters

| Key in `../02-SPEC/params.json` | Value | Status |
|---|---|---|
| `spur_gear.reduction_pinion_teeth` | 18 | computed |
| `spur_gear.reduction_gear_teeth` | 54 | computed |
| `spur_gear.oneone_pair_teeth` | 18 | computed |
| `spur_gear.module_mm` | 6.0 | computed |
| `spur_gear.pressure_angle_deg` | 20 | computed |
| `spur_gear.face_width_mm` | 60.0 | computed |
| `spur_gear.material` | forged carbon steel, HT, BHN 300 | computed |
| `spur_gear.feed_roll_torque_Nm` | 132.37 | computed |
| `spur_gear.nip_normal_force_N` | 3,782 | computed |
| `feed_rolls.max_feed_piece_mm` | 28 | **new**, knurled roll specified |
| `feed_rolls.roll_surface` | knurled or rubber-lined | **new**, design input |
| `feed_rolls.roll_diameter_mm` | 200 | **verified, was assumed** |
| `feed_rolls.roll_face_width_mm` | 250 | **verified, was assumed** |
| `drives.spur_gear.output_rpm` | 30 | computed, matches SPEC 33 exactly |

---

## 8. Nomenclature, in order of first appearance

| Symbol | Meaning | Unit |
|---|---|---|
| `T_p`, `T_g` | Pinion, gear tooth count | |
| `G` | Gear ratio | |
| `A_w` | Wheel addendum factor | |
| `W_T` | Tangential tooth load | N |
| `P` | Power transmitted | W |
| `v` | Pitch line velocity | m/s |
| `Cs` | Service factor | |
| `S_w`, `S_o` | Working, allowable static stress | MPa |
| `b`, `m`, `y` | Face width, module, Lewis form factor | mm, mm, |
| `W_D`, `W_S`, `W_w` | Dynamic, static, wear tooth load | N |
| `C` | Buckingham deformation factor | N/mm |
| `Q`, `K` | Ratio factor, load-stress factor | , N/mm2 |
| `theta` | Angle of nip | deg |
| `R_r` | Feed roll radius | mm |
| `s` | Nip gap | mm |
| `d` | Feed piece size | mm |
| `mu`, `mu'` | Grip, traction friction coefficient | |
| `rho_b` | Bulk density | kg/m3 |
| `K` (fill) | Fill factor | |
| `L_r` | Feed roll face width | mm |
| `v_r` | Roll surface speed | m/s |
| `T_r` | Feed roll gripping torque | N.m |
| `F_n` | Nip normal force | N |

---

## 9. What this file hands to other files

| Goes to | What it needs from here |
|---|---|
| `../05-CAD/` | Both gear pitch geometries, the 28 mm max feed piece spec, the knurled roll surface callout |
| Bill of materials | Two gear pairs, one steel spec shared with `helical-gear.md` |
| Feed system / hopper design (**not yet an element file**) | The 28 mm feed piece ceiling is now a real upstream requirement on however the sacks are pre-cut before hoisting |

### Still owed by this file

- **GFRP transverse crush strength**, uncited. Needed to check `F_n` = 3,782 N
  and its 15.1 N/mm line load against a real material limit rather than a
  plausibility bound. The same blocker the original brief named and this
  file did not resolve.
- **The countershaft**, OQ31, carries the helical pinion this file's torque
  ultimately traces back through. No element file owns it.
- **A named traction citation for the knurled roll surface**, `mu'` = 0.35
  here is a reasoned midpoint, not a manufacturer's rating.
