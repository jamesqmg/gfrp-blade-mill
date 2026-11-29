# Keys, drivetrain extension

Written 2026-09-10. Script: `scripts/key_sizing_drivetrain.py`, 19 checks.

**This extends `keys.md`, the graded element. It does not replace it and it
changes no number in it.**

---

## The gap

`keys.md` closed on 2026-09-05 against the rotor shaft, and at that date the
rotor shaft was the only designed shaft in the machine. Five more have been
designed since:

| Shaft | Closed | Joints it carries |
|---|---|---|
| Rotor shaft | 2026-09-05, in `keys.md` | 2 |
| Countershaft | 2026-09-09 | 3 |
| Line shaft | 2026-09-10 | 3 |
| Auger shaft | 2026-09-10 | 2 |
| Feed roll shaft, driven | 2026-09-10 | 3 |
| Feed roll shaft, idler | 2026-09-10 | 2 |

Thirteen joints beyond the two `keys.md` sized, every one of them transmitting
torque through a key that nothing had specified. **A sprocket that is not
keyed to its shaft does not turn it.**

---

## Khurmi Table 13.1, transcribed in full

IS 2292 and 2293-1974 (Reaffirmed 1992). Reproduced in full, not as the rows
this file happened to need, because a **partial** transcription is exactly
what caused the error in the next section.

| d upto | w | t | | d upto | w | t | | d upto | w | t |
|---:|---:|---:|---|---:|---:|---:|---|---:|---:|---:|
| 6 | 2 | 2 | | 65 | 20 | 12 | | 200 | 50 | 28 |
| 8 | 3 | 3 | | 75 | 22 | 14 | | 230 | 56 | 32 |
| 10 | 4 | 4 | | 85 | 25 | 14 | | 260 | 63 | 32 |
| 12 | 5 | 5 | | 95 | 28 | 16 | | 290 | 70 | 36 |
| 17 | 6 | 6 | | 110 | 32 | 18 | | 330 | 80 | 40 |
| 22 | 8 | 7 | | 130 | 36 | 20 | | 380 | 90 | 45 |
| 30 | 10 | 8 | | 150 | 40 | 22 | | 440 | 100 | 50 |
| 38 | 12 | 8 | | 170 | 45 | 25 | | | | |
| 44 | 14 | 9 | | | | | | | | |
| 50 | 16 | 10 | | | | | | | | |
| 58 | 18 | 11 | | | | | | | | |

The column heading is **"Shaft diameter (mm) upto and including"**, so every
band is closed at its upper bound.

---

## A citation corrected

`params.json` `lineshaft.key_section_mm` read **12 x 8** and cited
*"Khurmi Table 13.1's 30 to 35 mm diameter BAND"*.

**There is no 30 to 35 row in Table 13.1.** Two errors were live in
`lineshaft.py`:

1. The band test was written half-open, `lo <= d < hi`. The table is "upto
   **and including**", so the upper bound is closed and a 30 mm shaft belongs
   in the "upto 30" row. The half-open test pushed it out into the next one.
2. The rows themselves were shifted. The real rows are "upto 30" giving
   10 x 8 and "upto 38" giving 12 x 8.

The same file also used a stress pair of 42 and 84 MPa. **84 is not one of
Khurmi's pairs**: Example 13.1 uses 42 and 70, which is what the graded
`keys.md` chose, and Example 13.3 uses 56 and 112. Both are corrected at
source and `lineshaft.py` re-runs clean.

The error was in the **safe** direction, a larger key than required, so
nothing built on it is unsafe. It cited a row that does not exist, which is
what gets marked. `keys.md` section 3 already had to correct one
band-versus-rule-of-thumb mistake in the opposite direction; this is the same
mistake the other way, and transcribing the whole table is the fix for both.

---

## Every joint

Key length is set by the **hub** in every case and by strength in none.

| Shaft | d | Section | Joint | Hub, mm | vs strength |
|---|---:|---|---|---:|---:|
| Rotor | 45 | 16 x 10 | driven V-sheave | 63 | 24.4x |
| Rotor | 45 | 16 x 10 | rotor disc stack | 147 | 56.9x |
| Countershaft | 30 | 10 x 8 | chain driven sprocket | 40 | 6.0x |
| Countershaft | 30 | 10 x 8 | helical pinion | 75 | 11.2x |
| Countershaft | 30 | 10 x 8 | torque limiter hub | 45 | 6.7x |
| Line shaft | 30 | 10 x 8 | driven feed sheave | 44 | 13.3x |
| Line shaft | 30 | 10 x 8 | flat belt pulley | 50 | 15.1x |
| Line shaft | 30 | 10 x 8 | chain driver sprocket | 40 | 12.1x |
| Auger | 45 | 16 x 10 | helical wheel | 75 | 4.4x |
| Auger | 45 | 16 x 10 | spur reduction pinion | 60 | 3.5x |
| Feed roll, driven | 60 | 20 x 12 | spur reduction gear | 60 | **1.9x** |
| Feed roll, driven | 60 | 20 x 12 | one-to-one gear | 60 | **1.9x** |
| Feed roll, driven | 60 | 20 x 12 | feed roll | 250 | 8.1x |
| Feed roll, idler | 60 | 20 x 12 | one-to-one gear | 60 | 3.9x |
| Feed roll, idler | 60 | 20 x 12 | feed roll | 250 | 16.2x |

The tightest is 1.9x on the feed roll shaft, the loosest 56.9x on the rotor
disc stack. **`keys.md`'s central finding generalises to the whole machine**:
these shafts are sized by bending, so a key sized on torque alone is always
far shorter than the hub it has to fill.

Four hub widths are stated **design choices** rather than published values,
and are marked as such in the script: the two chain sprocket hubs at 40 mm,
the torque limiter hub at 45 mm (pending the catalogue part, `OPEN-QUESTIONS`
47) and the flat belt pulley at 50 mm (belt width plus a 10 mm crown
allowance).

---

## The keyway derate, checked two ways

This is the verification the project exists to do, and it is nearly free.

Khurmi Art. 14.7 applies a flat derate to every keyed shaft: `tau` 42 MPa with
a keyway against 56 MPa without, a ratio of **0.750**. Art. 13.10 gives
H.F. Moore's expression for the same thing computed from the **actual keyway
geometry**:

```
e = 1 - 0.2 (w/d) - 1.1 (h/d),   h = t/2
```

| Shaft | d | w x t | `w/d` | `h/d` | Moore `e` | vs 0.750 |
|---|---:|---|---:|---:|---:|---:|
| Rotor shaft | 45 | 16 x 10 | 0.356 | 0.111 | 0.807 | 1.08x |
| Countershaft | 30 | 10 x 8 | 0.333 | 0.133 | **0.787** | **1.05x** |
| Line shaft | 30 | 10 x 8 | 0.333 | 0.133 | 0.787 | 1.05x |
| Auger shaft | 45 | 16 x 10 | 0.356 | 0.111 | 0.807 | 1.08x |
| Feed roll, driven | 60 | 20 x 12 | 0.333 | 0.100 | 0.823 | 1.10x |
| Feed roll, idler | 60 | 20 x 12 | 0.333 | 0.100 | 0.823 | 1.10x |

**Moore is the more generous of the two on every shaft**, worst case the
countershaft at 0.787 against 0.750. The flat ASME derate is therefore
conservative, and that matters for a specific reason worth stating plainly
rather than burying in a PASS line:

> The keyways cut for these fifteen keys do **not** invalidate any of the five
> shaft calculations that were done before the keys existed.

Had Moore returned below 0.750 on any shaft, that shaft would have been sized
against an optimistic allowable and would have needed redoing.

---

## What this publishes

`../02-SPEC/params.json` block `keys`, 19 new entries plus four explanatory
keys, revision 32. `keys.md` and every number in it are unchanged.
