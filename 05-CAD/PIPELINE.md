# CAD pipeline: generating the model instead of sculpting it

Model files live in Fusion cloud. Only exports land here: `exports/` holds
renders, orthographic sheets and exploded views; `fusion-scripts/` holds the
Python that drives geometry from `../02-SPEC/params.json`. Simulation scope is
separate, in `SIMULATION.md`.

The goal is to hand-model as little as possible. This is what actually works,
tested against what the tools can really do rather than what they advertise.

The short version: **no single tool prompts a whole machine into existence.** But
between downloading, generating and hand-modelling, the hand-modelled fraction
comes down to roughly one part in six, and none of the remaining hand work is
sculpting. It is extruding rectangles.

---

## The three sources, in order of preference

### 1. Download it (best, zero risk)

Bearings, motors, fasteners, roller chain, sprockets, V-belt sheaves, shaft
collars, couplings. All of these are catalogue parts, and the catalogues give
away STEP files.

- **McMaster-Carr** has a CAD download on nearly every product page
- **TraceParts** and **GrabCAD** cover manufacturer catalogues
- **SKF** and **NSK** publish bearing models directly

This is not a shortcut, it is what practising engineers do. The bill of materials
names a real supplier and part number anyway, so downloading the matching model
makes the drawing more honest, not less. Expect this to cover **40 percent** of
the part count.

#### Download register

**Opened 2026-09-09, and the first thing it records is that the count is zero.**
The 40 percent above is a plan, not a status. Every `.step` in
`exports/parts/` has a generating script in `scripts/`, and nothing in this
project has been downloaded from a catalogue yet. That went unrecorded for
nineteen days because there was no place to record it, which is what this table
is for.

Fill a row **as you download**, not afterwards, the same rule
`INBOX/CREDITS.md` runs on for photographs. A slot with no supplier is a BOM
row that cannot be priced, and the course template's component table asks for
**Supplier and Cost** columns explicitly, `00-COURSE/requirements.md`.

| Slot | What it must match | Governing spec key | Supplier + part no. | STEP in repo | Status |
|---|---|---|---|---|---|
| Bearing, rotor shaft A and B | 45 mm bore, deep groove ball | `bearings.envelopes` (6209 / 6409 boundary) | | | **not downloaded** |
| Motor | 7.5 kW, 4-pole, 1760 rev/min, IEC frame 132M, 38 mm shaft | SPEC 06, SPEC 08, `OPEN-QUESTIONS` 15 | | | **not downloaded** |
| V-belt sheaves, driver and driven | 125 mm and 250 mm PD | `vbelt.driver_sheave_pd_mm`, `.driven_sheave_pd_mm` | | `driven_sheave.step` and `driver_sheave.step` are GENERATED, not catalogue | **not downloaded** |
| V-belts | section and count per the element file | `vbelt` block | | | **not downloaded** |
| Roller chain | No. 25, 1/4 in pitch, 172 links, single strand | `drives.roller_chain` | | | **not downloaded** |
| Sprockets, driver and driven | 31 and 124 teeth, 1/4 in pitch | `drives.roller_chain.driver_teeth`, `.driven_teeth` | | `sprockets.step` is GENERATED as a PITCH-CIRCLE BLANK (no tooth form, no published roller diameter to cut one from), not catalogue | **not downloaded** |
| Torque limiter | on the countershaft, 28.2 N.m setting inside the 20.8 to 35.2 N.m window (chain.md section 7, referred x4), 30 mm bore | `countershaft.torque_limiter` | **Tsubaki TL500-1L**, 20 to 49 N.m, bore 22 to 42, 3.5 kg, list JPY 21,000; bib `tsubakiTL` | `torque_limiter.step` is an ENVELOPE generated from the catalogue dimensions | **selected 2026-09-15**, OPEN-QUESTIONS 47 closed |
| Wire rope, thimble and clips | regular thimble with clips at 85 percent efficiency | `wire_rope`, `OPEN-QUESTIONS` 35 | | | **not downloaded** |
| Fasteners, chamber mounts | 16 x M12, four per bracket | `chamber_mount` | | | **not downloaded** |
| Flat belt and pulleys | classifier drive | blocked on SPEC 36 | | | **blocked, not a download problem** |

**Not on this list on purpose.** The spur and helical gear pairs, the hammers,
the rotor discs, the shaft, spacers, keys, the chamber, screen, chute, frame and
brackets are all **parts we design**, so they are generated, not bought. The
`SIMULATION.md` rule follows from the same split: only parts we design get
meshed.

### 2. Generate it parametrically (best for anything dimension-driven)

Every part whose shape is fully described by numbers: shafts, spindles, hammer
pivot pins, the brake disc, sheaves, spacers, keys, keyways, bearing housings, the
feed rolls, screen frames, cover plates. These are solids of revolution and
extruded profiles, and they are exactly the parts that change when a calculation
changes.

**Tool: `build123d` driven through its MCP server.** build123d is a Python
parametric B-Rep modeller on the OpenCascade kernel, the same geometry engine
behind FreeCAD. It exports **STEP**, which Fusion imports as a real solid body
that can be edited and meshed for simulation. Not a mesh, not an STL.

The reason to use the MCP server rather than plain scripting is that it exposes
verification as tool calls: after generating a part it can measure volume,
surface area, bounding box and centre of mass, detect holes and bosses, and
validate model integrity. So a part can be generated, measured against the
intended dimension, and corrected in a loop, rather than eyeballed.

**Status: library installed, MCP server WIRED and proven 2026-09-04.** build123d
0.11.1 lives in `.venv` at the repo root and the STEP round trip is proven:
`05-CAD/exports/concept/_smoke_sheave.step` was generated, imported into Fusion and
measured correct at 200 mm OD, 40 mm thick, 30 mm bore.

The server is wired in `.mcp.json` at the repo root, so it is project-scoped
rather than living in one person's global config. Six people share this repo, and
a server only one of us can reach is a server none of us should depend on.

#### The one thing that surprises everybody: the MCP sandbox cannot read files

`execute()` blocks `os`, `pathlib` and `subprocess`. A script pasted into the MCP
session therefore **cannot read `params.json`**, which is the one thing every part
script must do. That is a hard wall, not a setting to argue with.

So the working loop is:

```
05-CAD/scripts/<part>.py   reads params.json, writes STEP     .venv/bin/python
        |
        v
import_cad_file(<step>)    load it into the MCP session
        |
        v
measure() / validate()     numbers, not eyeballs
render_view()              a picture only after the numbers pass
```

This is better than pasting geometry into the chat anyway: the versioned script
stays the only place a dimension lives, and the MCP side never sees a literal it
could silently disagree with. `validate()` is the gate to run before any export
you intend to hand over; it returns PASS only for a watertight manifold solid.

Proven end to end on 2026-09-04 with `driven_sheave.py`: gate PASS, and the
measured bore, OD, face and groove root diameter all matched the spec.

Expect this to cover **45 percent** of the part count.

#### Running it without the MCP server

The MCP layer adds verification as tool calls. Plain scripting works today and is
what the smoke test used.

```python
import json, pathlib
from build123d import *

ROOT = pathlib.Path(__file__).parents[2]
P = json.loads((ROOT / "02-SPEC/params.json").read_text())

with BuildPart() as sheave:
    Cylinder(radius=P["vbelt"]["sheave_od_mm"] / 2, height=P["vbelt"]["sheave_width_mm"])
    Hole(radius=P["vbelt"]["bore_mm"] / 2)

export_step(sheave.part, str(ROOT / "05-CAD/exports/concept/sheave.step"), unit=Unit.MM)
```

Run with `.venv/bin/python 05-CAD/scripts/sheave.py`.

A literal number in a part script is a bug, not a shortcut. It is a dimension that
no calculation owns.

**State `unit=Unit.MM` even though it is the default.** Leaving it implicit is the
most common cause of a part arriving a thousand times too large, and the symptom
looks fine in a screenshot and only shows up when you measure.

#### Verify before building on an import

Every time, no exceptions:

- **Measure one known dimension** against `params.json`. Measure tool, shortcut `I`.
- **Confirm it is a solid, not a surface.** Check under Bodies in the Browser. A
  surface body will not run a stress study and will not section cleanly.
- **Check the origin.** build123d centres primitives on the origin, which is often
  not what an assembly wants.

#### Route 2: the Fusion Python API, for parts you will keep editing

STEP carries geometry only. No sketches, no constraints, no feature history, no
joints, no parameter table. An imported STEP is one finished solid with an empty
timeline. Fine for figures and fine for simulation. Not fine if you want to drag a
dimension and watch the model update.

For that, script inside Fusion. On macOS the Scripts folder is hidden: in Finder
hold **Option** and click **Go**, then navigate to

```
~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/Scripts
```

Mac App Store installs put add-ins elsewhere, under
`~/Library/Containers/com.autodesk.mas.fusion360/...`, but scripts stay at the path
above either way.

In Fusion press **Shift+S** for Scripts and Add-Ins. Use the shortcut rather than
hunting the menu, because Autodesk moves it between the Tools and Utilities tabs
across releases. Click **+** or **Create**, choose **Python**, then **Edit** to open
it and **Run** to execute.

Two things that bite: `ValueInput.createByReal` takes **centimetres** for length, so
prefer `createByString("200 mm")`; and API errors fail silently without a
`try/except` that surfaces them in a message box.

Have the script read `params.json` and write Fusion **user parameters** from it, so
the same numbers govern both routes. Mirror these scripts into `fusion-scripts/`
under version control, because the Fusion Scripts folder is not backed up and is
easy to lose in a reinstall.

Do not start Route 2 until the spec is frozen. A parametric script written against
moving dimensions gets rewritten, and it is the expensive route to rewrite.

### 3. Prompt it (useful, but narrow)

**Zoo Text-to-CAD**, at `text-to-cad.zoo.dev`. Free tier, plain-language prompt
in, editable B-Rep out, exports STEP among other formats. It is genuinely good at
brackets, mounts, enclosures and simple mechanical parts.

Two honest caveats, both from Zoo's own documentation. The free plan meters
reasoning time at **20 minutes per month**, which is a handful of parts, not a
machine. And it explicitly does not guarantee manufacturability or dimensional
intent, works best on specific narrow prompts, and recommends breaking a complex
part into steps rather than asking for the whole thing.

So use it for the odd shape where the exact dimension does not matter: a guard
profile, a motor stand-in, a handle. Do not use it for anything a calculation
feeds, because you cannot drive it from `params.json` and you cannot trust the
dimension it returns.

---

## What is left to hand-model

The frame, the spindle housings if they are weldments rather than turned parts,
and the guarding. All of it is box tubing, plate and angle: extrude a rectangle,
pattern it, cut holes. There is no sculpting, no surfacing, no loft. One person
can do the whole frame in an afternoon.

Expect this to be **15 percent** of the part count.

---

## Putting it together in Fusion

1. Insert each STEP file into the assembly (`Insert > Insert McMaster-Carr
   Component` for catalogue parts, `Upload` then `Insert Derive` for generated
   STEP files).
2. Joint them. This is the one step nobody has automated well, and it is fast by
   hand once the parts exist.
3. For the exploded view, offset occurrences and capture the viewport, per
   the Fusion API. The Animation workspace is not exposed.

**On moving parts.** You do not need the whole machine animated. One driven joint
on the rotor shaft, with the belt and chain as rigid groups, is enough to show
motion in the presentation. Fusion's motion study handles that without any
scripting.

**On FEA.** This is the important one, and it is why the format matters. Fusion's
static stress study needs a solid B-Rep body. STEP gives you that; STL does not.
So generated parts from build123d and downloaded parts from McMaster both mesh
and solve normally. A mesh imported from a text-to-CAD tool that only exports STL
would have to be converted first, and converted meshes solve badly. Stay on STEP
throughout and the simulation step is uneventful.

---

## Why this machine suits the approach

The mill is dominated by solids of revolution: the hammer rotor and its discs,
the rotor shaft, sheaves, sprockets, the feed rolls, the auger, the hoist drum and
sheave. Those are the single easiest class of part to generate parametrically,
since each is a profile revolved about an axis and the profile comes straight from
the calculated diameters.

Had we picked a machine built around sheet-metal forming or castings, the
generated fraction would collapse and most of the model would be hand work. That
is worth remembering if the machine choice ever reopens.

---

## Deliverable views, from the template

The paper requires, under VISUAL REPRESENTATIONS:

- **Orthographic views**: front, top, side and rear, labelled, with descriptions.
- **Isometric view**, labelled.
- **Exploded view**, rendered, components spatially separated, with labels on
  major parts.

The poster additionally needs a rendered view and an exploded view with major
parts labelled, so build the exploded view once at high resolution and reuse it.

Label the exploded view against the bill of materials item numbers rather than
inventing a separate naming scheme. One numbering across the drawing, the table
and the poster.

---

## Working agreement

- Nobody models to a dimension that is not in `params.json`. If a dimension is
  needed and missing, it is a calculation that has not been done yet, so raise it
  rather than inventing a number.
- Concept geometry built to test whether a layout closes goes in
  `exports/concept/` and never supplies a dimension to the paper.
- Export at 300 dpi or better. A poster at A3 will show a low-resolution render.

---

## build123d traps that pass a render and fail the truth

Nine of these have now cost real time. Six share a shape: **an operation that
looks like it acted, while the thing you go on to measure is untouched.**
A render cannot catch any of them, which is why `measure()` and `validate()`
come before looking at a picture, and why every part script asserts that its
cuts removed material.

**1. `Box(...).locate(...)` inside a `BuildPart` cuts nothing.** The subtract
happens at the origin and `.locate()` returns a NEW object that is never added.
The sheave volume came back byte-identical at 567.8 cm3 and the render looked
perfect. Use a `with Locations(...)` context.

**2. A slot starting exactly at a bore surface leaves a tangent face**, which is
a non-manifold edge. It renders correctly and fails the validity gate with
"1 non-manifold edge". Keyways must pass THROUGH the void, not touch it.

**3. `.rotate()` and `.moved()` on a `Compound` move the compound, not its
children.** Found 2026-09-06 in `scripts/machine_assembly.py`. The compound's
own bounding box reports the transformed position, so every positional check
passes, while each child solid is still sitting at its build datum. The exported
STEP then has its parts in the wrong places.

  It was caught by the interference test and by nothing else. Five geometric
  checks all passed, because each of them transformed a freshly imported SINGLE
  solid, which works. The clash volumes gave it away: they landed at Z 298 to
  445 in 12 mm bands at 45 mm pitch, which is disc thickness at disc spacing,
  appearing in Z where the rotor should have been in Y.

  **Fix:** transform each solid and rebuild the compound.

  ```python
  placed = [s.rotate(Axis.X, -90).moved(Location((0, 0, CL)))
            for s in imported.solids()]
  train = Compound(children=placed)
  ```

  **The lesson is not about compounds.** It is that a positional check which
  re-derives its own object tests the derivation, not the assembly. An
  interference test against the real assembled parts is the one check that
  cannot be fooled this way, which is why the assembly scripts run one.

**4. `Compound.intersect()` returns a `ShapeList`, not a `Shape`.** A bare
`.volume` raises `AttributeError`. Guard it explicitly rather than wrapping the
call in a bare `except`, because a swallowed exception in an interference test
reads as "no clash", which is the worst possible default.

**5. `Compound(children=...)` STEALS children, it does not share them.** A
build123d `Shape` has one parent, and constructing a compound sets it. Build a
second compound over the same shapes and the first is silently emptied.

  Found 2026-09-06 in `scripts/machine_assembly.py`, which builds two
  compounds over the same parts: the deliverable, carrying the real perforated
  screen, and a render copy carrying the screen's solid envelope. Nothing
  raised. The tell was the machine envelope printing **572 x 262 x 572 mm**,
  which is the chamber's own bounding box, for an assembly that is 1,275 mm
  across, and the solid count dropping from 32 to 2.

  **Fix:** give the second compound copies.

  ```python
  render_copy = Compound(children=[copy.copy(s) for s in parts.values()])
  ```

  Same family as trap 3. The wrapper is emptied while the geometry is fine, so
  everything read from the wrapper afterwards is wrong and nothing complains.

**6. A heavily perforated part defeats the render, and it fails SLOWLY.** The
1,668-hole screen carries 1,674 faces, and `render_view()` runs for over two
minutes and then errors, in PNG and in SVG. That is worse than a fast failure
because it looks like progress.

  **Fix:** export a solid ENVELOPE alongside the perforated part and render
  that. `scripts/screen.py` writes `screen_envelope.step` for exactly this, and
  `machine_assembly.py` writes a render copy that uses it.

  The envelope is also the right thing to put in an interference test, and not
  as a convenience: the envelope is the perforated part plus the material the
  holes removed, so clearing the envelope PROVES clearing the part. Booleans
  drop from 1,674 faces to 5. Anything dimensioned must still come from the
  real part.

**7. The `Cylinder` BUILDER re-centres a wedge and destroys its angular
datum.** `Cylinder(r, h, arc_size=180)` does not give a half cylinder sitting on
the axis. `align` defaults to CENTER on all three axes and shifts the wedge onto
its own bounding box centre, so a 180 degree wedge of radius 100 comes back
spanning y from -50 to +50 instead of 0 to 100. The shape is the right shape and
it is in the wrong place, which is only visible if you go looking for the apex.

  **Fix:** use `Solid.make_cylinder(r, h, angle=...)`, which puts the apex on
  the axis and sweeps counterclockwise from its local +X with no align logic at
  all. `scripts/chamber.py` and `scripts/screen.py` share a `sector()` helper
  built on it, and both aim the wedge by rotating about its own axis BEFORE
  laying it down, which keeps the angle arithmetic in one place.

**8. A part can FUSE to a member it has no design relationship with, and the
solid count then reports a structure that does not exist.** Found 2026-09-10 in
`scripts/frame.py`. The motor mount rails were documented in the file's own
comments as unsupported, with no leg to the ground or to the frame, and the
model nevertheless welded into ONE solid and passed the validity gate cleanly.
They were touching the old Y_MIN cross rail, purely because they had been put
at the wrong Y. Moving them under the motor they are supposed to carry
separated them, and the gate now returns PASS with a `3 disjoint solid bodies`
warning.

  The lesson is not about frames. **A fused solid is evidence that two things
  touch, and nothing more; it is not evidence that either carries the other.**
  Solid count is still worth watching, because it is the cheapest signal that
  a load path is missing, but it reads in one direction only: a jump from one
  solid to three is informative, and staying at one proves nothing.

**9. `Drawing.note()` CENTRES its text on the point you give it, and a block
of notes written left-to-right is really a ragged column centred on one x.**
Found 2026-09-10 building the general arrangement's dimension block. Eleven
short lines placed at x = 14 mm looked like a tidy left-hand column and
produced eighteen `annotation_out_of_bounds` errors, each overflowing by
roughly half its own extra length, which is the signature. `align=(Align.MIN,
Align.CENTER)` left-anchors them. **An empty string passed to `note()` draws
as `?` and then reports itself out of bounds**, so blank separator lines in a
note block cost one error each and buy nothing.

  The general shape: a placement API's DEFAULT anchor is a decision it made
  for you, and the failure only shows up on the longest member of the set.

Also live, from outside build123d: the MCP sandbox blocks `os`, `pathlib` and
`subprocess`, so code pasted into `execute()` cannot read `params.json`. The
working loop is that a script reads the spec and writes STEP with
`.venv/bin/python`, then `import_cad_file()` brings it into MCP to measure,
validate and render.


---

## Rendering, added 2026-09-08

`scripts/render_iso.py` is the project's renderer. It exists because six PNGs
were in the repository that nothing could regenerate, having been made by hand
through the MCP session. Anything that produces a picture goes through it now.

It is a painter's algorithm: every face is projected, shaded by its normal, and
the whole set is drawn back to front so near faces cover far ones. Two things
about it are worth knowing before using it.

- **`project()` and `visible_anchor()` are exported on purpose.** Anything that
  annotates a view has to place its leader through the same projection the
  renderer used, or the balloon points at the wrong part. `exploded.py` is the
  reason both exist.
- **Faces with inner wires are punched out.** Without that a bored plate renders
  as a solid disc: the chamber's 60 mm shaft penetration simply vanished, which
  is a drawing that lies about the part. Matplotlib fills a compound path by the
  even-odd rule, so an inner ring inside an outer one becomes a hole.

It is not a ray tracer. Coplanar faces can flicker and a strongly concave solid
can show an artefact. For orthographic views of prismatic machine parts it is
correct, and it is fast: the whole 819-face machine renders in about fifteen
seconds against the two minutes the MCP renderer took before it errored.
