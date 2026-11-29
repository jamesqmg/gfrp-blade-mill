# Sack hoist drum and sheave rim

Lecture 4, Khurmi Art. 20.20. Written 2026-09-15.
Script: `03-CALCULATIONS/scripts/hoist_drum.py`, 6 checks, exits non-zero on
any failure. Every number below is printed by it.

**Who derived this.** Ilio, 2026-09-15. The groove proportions and the
turns-and-barrel method were cross-checked against Montemayor's wire rope
return of 2026-09-11 (`INBOX/MONTEMAYOR - wire-rope-return-template.docx`),
which cited lecture 4 slide 11 for $p = 1.15d$ correctly. His drum was sized
on his own 8 mm rope and 240 mm diameter, so his numbers are not ours; his
method is.

**Why this file exists.** `SPRINT-PLAN.md` section 4: the one calculation still
owed. `wire-rope.md` closed the rope and the sheave and published no drum, so
the sack hoist, a closed graded element, had nothing its CAD (B1) could be
built from.

---

## Result

| Quantity | Value |
|---|---|
| Drum diameter to the rope centre, $D$ | **360 mm**, 60d, the sheave's own |
| Groove pitch, $p$ | 6.90 mm |
| Groove depth, radius, shell | 1.50, 3.18, 6.60 mm |
| Turns for the 3.0 m lift | 2.653 |
| Dead turns (declared) | 3 |
| Grooves cut, grooved length | **6, 41.40 mm** |
| Drum speed | 13.26 rev/min |
| Drum torque, working / starting | **55.34 / 108.00 N.m** |
| Lift power | 76.9 W |

---

## 1. The factor of safety row, settled first

Khurmi Table 20.11, p.747, the two rows in dispute:

| Application | FoS |
|:---|---:|
| **Small electric and air hoists** | **7** |
| Miscellaneous hoists | 5 |

Montemayor's return used the miscellaneous row. This hoist *is* a small
electric hoist, and a named row beats the catch-all, so **7 stands**, and with
it `wire-rope.md`'s 6 mm rope and 360 mm sheave. At 5 his own starting case
landed at $FS = 5.14$ against 5, the same one-percent coin toss `wire-rope.md`
refused at 45d.

$$FS_{actual} = 8.67 \ \geq \ 7 \qquad \text{PASS}$$

---

## 2. Drum diameter

Lecture 4 slide 13 writes the bending stress as

$$S_b = \frac{E_r \, d_w}{D}$$

and defines $D$ as the **"diameter of sheave or drum"**. The rope bends round
both, so the bending load that governs `wire-rope.md` section 5 applies at the
drum too, and the factor of safety proven at $D = 360$ mm holds only for a drum
no smaller:

$$D_{drum} = D_{sheave} = 60d = 60 \times 6 = 360 \text{ mm}$$

---

## 3. The groove, transcribed from the figure

Lecture 4 slide 11 reproduces Khurmi Fig. 20.9. **It is an image**: pdftotext
returns nothing of it, and it was rendered and read on 2026-09-15.

**Fig. 20.9(b), grooved rope drum:**

| Symbol | Proportion | At $d = 6$ mm |
|:---|:---|---:|
| $p$, groove pitch | $1.15\,d$ | 6.90 mm |
| $h_1$, groove depth below the land | $0.25\,d$ | 1.50 mm |
| $r$, groove radius | $0.53\,d$ | 3.18 mm |
| $h$, shell below the groove root | $1.1\,d$ | 6.60 mm |

Khurmi Art. 20.20 gives the reason for the first row in words: *"A hoist
operated by a motor or an engine has a drum with helical grooves ... The pitch
of the grooves must be made slightly larger than the rope diameter to avoid
friction and wear between the coils."*

$$p = 6.90 \text{ mm} > d = 6 \text{ mm} \qquad r = 3.18 \text{ mm} > \tfrac{d}{2} = 3 \text{ mm} \qquad \text{PASS}$$

The rope rests on the groove root, so its centre is $d/2$ above it:

$$D_{root} = D - d = 360 - 6 = 354.00 \text{ mm}$$

$$D_{land} = D_{root} + 2h_1 = 354.00 + 2(1.50) = 357.00 \text{ mm}$$

$$D_{shell,\,inside} = D_{root} - 2h = 354.00 - 2(6.60) = 340.80 \text{ mm}$$

**The shell thickness is a proportion, not a stress check.** No course source
gives a drum shell stress, and none is invented here.

---

## 4. Turns and barrel length

$$n_{lift} = \frac{L}{\pi D} = \frac{3000}{\pi \times 360} = 2.653 \text{ turns}$$

$$n_{total} = n_{lift} + n_{dead} = 2.653 + 3 = 5.653 \ \Rightarrow \ 6 \text{ grooves}$$

$$L_{grooved} = 6 \times p = 6 \times 6.90 = 41.40 \text{ mm}$$

**Declared outside the course material: the 3 dead turns.** Neither lecture 4
nor Khurmi gives a number for the turns left on the drum at the bottom of the
lift. It cannot move a verdict, only a length:

| Dead turns | Grooves | Grooved length |
|---:|---:|---:|
| 2 | 5 | 34.5 mm |
| **3** | **6** | **41.4 mm** |
| 4 | 7 | 48.3 mm |

---

## 5. Speed, torque and power

Khurmi Example 14.16 sizes a hoisting drum shaft from the load times the drum
radius, and its power from the load times the rope speed. Same method, with
`wire-rope.md`'s own loads:

$$W = (m_{sack} + m_{carrier})\,g = (25 + 5)(9.81) = 294.3 \text{ N}$$

$$w = 0.0383\,d^2 \times 4 = 0.0383 (6^2)(4) = 5.5 \text{ N} \qquad \text{(Khurmi Table 20.7)}$$

$$W_a = \frac{W + w}{g}\,a = \frac{299.8}{9.81} \times \frac{0.25}{1.0} = 7.64 \text{ N}$$

$$N_{drum} = \frac{v}{\pi D} = \frac{0.25 \times 60}{\pi \times 0.360} = 13.26 \text{ rev/min}$$

$$T_{working} = (W + w + W_a)\frac{D}{2} = 307.5 \times 0.180 = 55.34 \text{ N.m}$$

$$T_{starting} = W_{st}\frac{D}{2} = 600.0 \times 0.180 = 108.00 \text{ N.m}$$

$$P = (W + w + W_a)\,v = 307.5 \times 0.25 = 76.9 \text{ W}$$

These size the hoist's drive, which no element file owns yet (CAD B1).

---

## 6. Sheave rim, so the CAD can build it from keys

**Fig. 20.9(a), wire rope sheave rim**, same slide:

| Symbol | Proportion | At $d = 6$ mm |
|:---|:---|---:|
| $r$, groove radius | $0.53\,d$ | 3.18 mm |
| $r_1$, rim radius | $1.1\,d$ | 6.60 mm |
| $a$, rim width | $2.7\,d$ | 16.20 mm |
| $b$, groove width | $2.1\,d$ | 12.60 mm |
| $c$, lip | $0.4\,d$ | 2.40 mm |
| $h$, groove depth | $1.6\,d$ | 9.60 mm |
| $l$, web | $0.75\,d$ | 4.50 mm |

$$b = 12.60 \text{ mm} > d = 6 \text{ mm} \qquad \text{PASS}$$

---

## What this publishes

`02-SPEC/params.json` block `hoist`, revision 42: `drum_diameter_mm`,
`drum_groove_pitch_mm`, `drum_groove_depth_mm`, `drum_groove_radius_mm`,
`drum_shell_thickness_mm`, `drum_groove_root_diameter_mm`,
`drum_land_diameter_mm`, `drum_turns_for_lift`, `drum_dead_turns`
(`status: assumed`, declared), `drum_grooves`, `drum_grooved_length_mm`,
`drum_speed_rpm`, `drum_torque_working_Nm`, `drum_torque_starting_Nm`,
`hoist_lift_power_W`, `sheave_rim_mm`.
