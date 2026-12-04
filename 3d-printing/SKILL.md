---
name: 3d-printing
license: MIT
description: "Use when designing, modelling or changing a 3D-printable object as code, such as parametric boxes, lids, enclosures, multi-colour (AMS) relief art, character or name plates, decorative or wrought-iron style surrounds modelled from a reference image, Blender-scripted print parts, or magnet and insert pockets that need a print pause, or parts built around springs or other hardware on hand. Also use for a print report (what came out, flaws seen on the part: record it, step 7) and for a redesign after a print (lid falls in, ledge curled, overhang strands, art looks wrong). Also use before showing the user any render or model of a design drawn from a reference image or character art, and whenever they ask to critique, audit or review a print design against its reference or say it still doesn't look like the reference (the critique, step 5). Use alongside bambu-studio-ai, which finds, slices, opens and monitors prints."
---

# 3D printing: designing parametric parts

Design printable parts as code you can regenerate, then prove each change digitally (mesh, fit,
colours, slice, pause layer) before the user prints. The editable source is the design; print files
are derived from it, and every step between (colour allocation, booleans, cleanup, export, slicing)
can quietly change the shape. So say what must survive, and measure it on the files the user gets.
Never overwrite a design that has been printed or approved.

**Start of a job:** read the user's profile, `~/.3d-printing/profile.md` (their printer, folders,
stock and standing decisions). It is theirs and lives outside this skill; keep it current. When it
is missing or a script reports a missing tool, set up with the user first (references/setup.md).
If the user would rather not install a tool now, carry on, and put every check that needed it in
the not-verified list with that reason.
Paths in this skill are relative to the skill's folder.

## Choose the route

| The job | Route | Read first |
|---|---|---|
| Plain exact solids (brackets, simple boxes, plates) | bambu-studio-ai `parametric.py` | that skill |
| Multi-colour relief (surrounds, lids, plaques), new or rebuilt | Python + manifold3d, one solid per filament, `rebuild.py` | references/colour-relief-pipeline.md |
| Artwork that needs Blender (sculpted or curve-object models), edits to Blender-built designs | Headless Blender scripts | references/blender-modeling.md |

## The steps

Every route follows this sequence. The route's reference says how each step is done there; each
step ends when its criterion is met, and the criterion is what the hand-over reports.

1. **Reproduce before you derive.** For any existing design, re-run its build into a scratch
   folder and match the printed file's triangle counts and volumes before building on it. The user
   re-saves root print files in Bambu Studio (rotation, real spools, tower moved), so read the current
   root file and carry those over. *Done when:* the reproduction numbers are recorded in `validation/`.

2. **Write the contract** (references/geometric-intent.md): fit from measured hardware, straight runs,
   smooth curves, colour allocation, joins and layering, and what the user asked to keep. Label every
   fit dimension measured, nominal or estimated; anything not measured gets a test piece or a
   question (print-geometry.md, "Test pieces"). Relief designs put it in `source/contract.json`
   with G-code witnesses in every light colour, under each small detail on another colour, and on
   the flange when there is one. *Done when:* every fit number carries its label and every witness is placed.

3. **Build from the numbers.** Modelling from a picture: calibrate it to mm, inventory every
   element, measure widths and positions, build each element the way the reference is built
   (references/design-from-reference.md; characters: references/character-art.md). Straight things
   are segments, circles are circles, free curves are sampled by size (pieces ≤ 0.12 mm, arcs within
   0.003 mm), never by a fixed count. Relief elements meet by `union`, `drape` or `set`
   (print-geometry.md, "Elements that meet"), each named, and colours are disjoint solids to the bed.
   Pauses go before the layer that roofs the pocket. *Done when:* the build writes its report and
   its in-build checks (`check_parts`, volume logged after each boolean) pass.

4. **Set up the plates, then check the export** (references/verification.md). The deliverable is a
   **plate-ready**, unsliced Bambu project in the version root, which the user re-saves and slices:
   `filament_project.write_project` with objects, one object per
   physical piece (its colour parts together), and plates grouped logically: pieces that belong
   together share a plate, a separate set (name toppers for hooks) gets its own, so the user can merge
   plates when they choose. Each colour gets a filament slot and a placeholder colour. Material is
   PLA for relief art and TPU for a grip or flexing part; for a functional part, ask, since those
   have been PETG (print-geometry.md, "Fits"). Settings come from the template as
   they are: supports, walls, infill, spool colours and nozzle grouping are the user's. Then run the
   route's checks on the exported file (relief: `rebuild.py <design-dir>`). Slice a copy in
   `development/` for the checks that read G-code (colour depth, pause layers); that slice is
   evidence, never the hand-over. A failing check names the element or step; fix it
   in the source, never in the exported mesh. *Done when:* `plate_check.py` passes and every required
   check passes or sits in the not-verified list with its reason.

5. **Critique before the user sees a render.** Anything drawn from a reference, character art, or
   a print file built from an approved concept goes through the critique (references/critique.md:
   a fresh critic, not your own check). Offering options or an open direction: references/concept-gallery.md.
   Passing checks and a clean critic are not "ready": the user judges the coloured model up close in
   Bambu Studio. So the close-ups of every face, hand and focal feature go to the reviewers, and a
   same-colour seam, a lump or a shape that reads as the wrong thing is blocking (critique.md,
   "Severity"). Fix blocking findings; list the rest for the user.
   *Done when:* 0 blocking findings, or 3 rounds run with the rest listed.

6. **Hand over.** `handover.json` (the final file's SHA-256, each check's result, the not-verified
   list), `PRINT_README.txt` (each slot's part and material, the plates, pause heights, what changed),
   then open the file in Bambu Studio. For a design built to print without supports, `SUPPORTS OFF`
   is the first line of PRINT_README and a line of the hand-over message: the user's template may
   have them on. The user sets up and starts every print. *Done when:* the user has the file and
   the not-verified list.

7. **After the print, close the loop.** A print report asks for this record, so redesign only when
   the user asks. Ask what they saw on the part and record it in `validation/printed.md`. A defect
   seen on a print becomes a build-failing check, so the next version cannot ship it: in the
   design's own source when it belongs to that design. When another design could repeat it, or the
   print gave a fit or material result, offer to add it to the skill (verification.md, "Printed
   results") and do so when the user agrees, since that changes their installed copy.

## Versions and files

- **Bump the version only after the product is printed.** Until the real part (not a test piece)
  has been printed, edit the current version in place. Once it has, leave it
  untouched so it can be reprinted identically; revisions go in the next version folder. A recolour
  is a variant: a subfolder of the current version (`v1/red/`).
  The rule holds per printed part: an unprinted part of a printed design (name toppers beside
  printed hooks) is redesigned in the same folder as its own print file. A complaint may come from
  the Bambu Studio view, so confirm the design itself was printed before starting vN+1.
  Parking and deleting: references/conventions.md.
- Feature sizes, fits by material, ledges, lids, notches, magnets, curve resolution, TPU: references/print-geometry.md.
  Hardware and filament the user owns: the profile. Colour depth, pauses and the prime tower:
  references/multicolour-and-pauses.md. Tool gotchas and working conventions:
  references/conventions.md. Installing the tools: references/setup.md.

## Scripts

`python scripts/run.py <script.py> [args]` runs a skill or project script in the skill's Python
environment, with `scripts/` on the import path; `python scripts/run.py --blender <script.py>` runs
Blender scripts headless. It works the same on Windows, macOS and Linux, and any Python 3.10 or later starts it
(`python3` on macOS and Linux, `python` or `py` on Windows). It finds Python, Blender and Bambu
Studio each run, so no path is stored; `--check` lists what it found.
Every script has `--help`; the catalogue is references/scripts.md. Import the
library modules (`relief_geometry`, `relief_paint`, `filament_project`, `relief_checks`) from the
skill's `scripts/`; never copy them into a design. **After changing any script, run
`python scripts/run.py --tests`**, and add a known-bad test when you fix a checker.

## Common mistakes

Symptoms seen on relief art are in colour-relief-pipeline.md, "Symptoms".

| Symptom | Cause | Fix |
|---|---|---|
| Lid falls into the box | ledge too narrow for a tilted lid | corner pads; `tilt_check.py` |
| Ledge tips curl beside the notch | free overhanging tip at a 45° ledge | gentler ledge + 45° run-out in plan |
| A fit comes out loose, or jams in PETG | clearance widened "to be safe", or tuned in another material | print-geometry.md, "Fits": start tight, test in the real material |
| "G-code conflicts detected" | part sits on the prime tower | pass `tower_xy` from the user's saved project |
| Slicer fills magnet pockets | normals recalculated after cutting voids | cut voids last; `check_mesh.py --voids` |
| Union wipes out part of the model | self-intersecting outline | log volume after each boolean |
| Art "doesn't look right", "too thin", "missing a section", round after round | drawn from memory, or built from a one-off reading of the reference and checked against that reading | design-from-reference.md: measure widths, list fills, `compare_reference.py` overlay before hand-over |
| A check passes in memory and fails on the file, or the critic passed what the print shows | in-memory geometry and pictures stand in for the file the user prints | check the exported and the sliced file; a defect seen on a print becomes a deterministic check with a known-bad test |
| The user regroups the project by hand: splits objects, moves parts to another plate | every part written into one object on one plate | `write_project` with objects (step 4); `plate_check.py` |
| "Improved" version of a product works worse than the original (towel loops only just fit) | a styling or grip choice changed a working dimension (width, throat, bend shape) and only the notes said so | measure the original's model; `openings.py`; ask before changing any dimension the user handles |
| Tree supports fused inside holes of a support-free part | the user's template had supports on and the README mentioned it low down | `SUPPORTS OFF` first (step 6) |
