# Multi-colour relief: from editable shapes to a sliced H2C project

The route for any multi-colour relief: surrounds, lids, plaques. Every colour is a closed solid
standing on the bed, built from editable shapes, written into a Bambu project and checked in the
actual G-code. One script, `rebuild.py`, runs every step after the build and prints a pass/fail
line per step; the design itself is two files. It replaced two older routes that each caused
visible defects:

| Older route | What went wrong |
|---|---|
| Art painted into a height/colour raster, traced per colour, extruded and warped (Halloween v1) | straight posts grew teeth, roofs folded, 1,500+ facet kinks, thousands of collapsed triangles |
| One unioned mesh with painted faces (`bambu_studio_ai.color.build_project`) on a base plate | dark filament printed under light colours: a 1 mm yellow skin over black |
| Per-design copies of the pipeline scripts (Halloween v2, before 15 Oct 2026) | seven different `Painter` classes; a layering mode that existed in one design coloured a flat rim of the wood ("bleed"); fixes never reached the other designs |

## Folder layout (per design version)

```
<design>/vN/
  <name>_H2C.3mf            the hand-over: the unsliced, plate-ready project the user opens, re-saves and slices
  PRINT_README.txt
  preview.png
  source/
    build.py                the design: shapes, sizes, layering, slot map, tower position
    contract.json           name, title, fit, reference art, witnesses, allowed exceptions, not-verified list
    accepted_<prev>.3mf     the version the user last accepted (project template and critique --previous)
    render.py, review.py    design-specific helpers only (a preview scene, this design's critique boxes)
  development/              <name>_H2C_unsliced.3mf (the export the checks run on), <name>_H2C_candidate.3mf (a rebuild's slice, evidence only)
  validation/               build.json, every check's JSON, rebuild/<step>.log, slice/, critique/NN, printed.md
```

`build.py` imports the skill's modules (`relief_geometry`, `relief_paint`, `filament_project`,
`surface_health`; `run.py` puts them on the import path); nothing shared is copied into `source/`. A design-specific check (a corner join,
a web fan) is its own small `verify_<thing>.py` there.

## The steps

1. **Reproduce before you derive** (SKILL.md step 1). For a rebuild of an accepted design, keep its
   print file as `source/accepted_<prev>.3mf`, read the user's current root file (rotation, spool
   colours, tower position) and match the printed file's triangle counts and volumes.

2. **Write `contract.json`.** Fit comes from measured hardware; `build.py` reads it from here so there
   is one source of truth. Witnesses go in every light colour, under each small detail that sits on
   another colour, and on the flange.
   ```json
   {"name": "vampire_coffin", "title": "Vampire Coffin v2", "frame": "artwork",
    "fit": {"opening_mm": [78.6, 120.6, 6.3], "flange_inner_mm": [71.6, 115.6, 4.3],
            "flange_thickness_mm": 0.2, "height_mm": 6.6, "tolerance_mm": 0.01},
    "reference_art": {"file": "validation/reference/v1_art.npz", "downsample": 2,
                      "height_tolerance_mm": 0.3, "max_off_share": 0.01},
    "witnesses": {"radius_mm": 0.25, "first_radius_mm": 0.5,
                  "points": [{"label": "cross", "xy": [0, -97], "only": "#FFD21F", "top_mm": 5.6}]},
    "relief_checks": {"allow_recess": ["brown", "lining"], "allow_flush": [["cream", "black"]],
                      "waive": {"hairline_gaps": "reason the user accepted this finding"}},
    "not_verified": ["physical fit", "physical opacity of yellow", "printed surface quality"]}
   ```
   In `fit`, only `height_mm` is required. The opening and flange keys describe a part that fits
   round something (a surround); a design with no opening (a name plate, a plaque) leaves them out,
   and its own fit features (screw holes, an outline) get a `source/verify_<thing>.py` that it runs
   on the export and the slice. `reference_art` is optional (a rebuild of accepted art).
   `"frame": "artwork"` says the fit and the witnesses are in artwork mm (x right, y down the wall), converted to the bed with `build.json`'s
   `bed_center_xy_mm` (bed = (cx + y, cy + x)); `"bed"` takes slicer coordinates as they are.
   On a printer other than the H2C, add `"tower_area": [X0, X1, Y0, Y1]` (its printable area in bed
   mm) to `witnesses`: without it the tower check uses the H2C's multi-colour area.

3. **Build the shapes** in `build.py` with `relief_geometry` (`sweep` rods, `cap` domes, `rr` rounded
   openings, `sample`/`cubic` curves cut by length) and paint them with `relief_paint.Painter`.
   Straight things are straight segments; circles are circles. Give every element a `name=`: the
   defect checks name the element a flagged cluster sits in.

   **Layering.** One of three per element (print-geometry.md, "Elements that meet"):
   | Element | Mode | Result |
   |---|---|---|
   | touches or overlaps a neighbour at its side (a bat behind the coffin, legs on a pot) | `union` | the two merge, no groove; the higher surface's colour wins |
   | lies on another's surface (a cross, finger, leaf or vine on the wood) | `drape` | its whole outline rises at least 0.2 mm from what it covers, crest unchanged |
   | a deliberate step down or recess (a sunk lining, engraved grain, a carved face) | `set` / `recess()` | replaces what is beneath, to its own depth |

   `set` under a dome's low edge digs a groove into a taller neighbour; `relief_checks.grooves`
   fails on it unless the colour or element name is in `allow_recess` (the engraved grain, the sunk
   lining). "Higher of the dome and the surface, coloured
   over the whole outline" is not a mode: it leaves a flat rim of the neighbour in the element's
   colour (the 'bleed'), and `check_parts` fails on it (`flush_tops`).

4. **Check and write the project**, still in `build.py`:
   ```python
   parts = [(c, SLOTS[c], solid.mirror((1, -1, 0)).translate((*center, 0))) for c, solid in art.by_colour(SLOTS).items()]
   checks = check_parts(parts, overlap_method='sections')   # disjoint, one connected first layer, columns on the bed, no flush rim
   write_project(template, unsliced, parts, title, solid_infill=LIGHT, tower_xy=TOWER_XY)
   ```
   Light colours meant to read solid (glow, cream, yellow, orange) get no dark filament beneath them
   and 100 % local infill. Always pass `tower_xy` for more than one filament, from the user's latest
   saved project (they move it). `overlap_method='sections'` is for parts sharing long coincident walls
   (grain grooves beside the wood), where Manifold's 3D union misreports. Write `validation/build.json`
   with `contract`, `steps` (`art.steps`), `parts` (volume and triangles per colour), `bed_center_xy_mm`,
   and `paths.intentional_changes` (the areas this round changed on purpose, left out of the
   reference-art comparison).

5. **Run the pipeline:** `python scripts/run.py rebuild.py <design-dir>` (3 to 10 minutes; run it in the
   background and read `validation/rebuild/<step>.log` on a failure):
   | Step | Proves | Output |
   |---|---|---|
   | build | `build.py` ran and `check_parts` passed | `development/<name>_H2C_unsliced.3mf`, `build.json` |
   | plate_check | one object per physical piece, each inside its plate's bed (a deliberate kit: `"plate_check": {"allow": ["object name"]}` in the contract) | the step's log |
   | verify_intent | opening and flange at every layer (when the contract has them), columns on the bed, tower requested, heights and colours vs the reference art | `exported_intent.json` |
   | relief_checks | no grooves (a cut face beside an element), colour islands, hairline gaps or flush tops (a colour lying flat on a neighbour's top; `allow_flush` lists colour pairs meant to be flush) on the file itself, so a design with its own painter cannot ship the rim; thin features listed as information; a waived finding is recorded, not hidden | `exported_relief_checks.json` |
   | surface_health | closed topology, no collapsed triangles or folds per colour part | `exported_surface_health.json` |
   | slice | Bambu Studio sliced with the embedded settings; tower toolpaths on every plate that prints more than one filament | `development/<name>_H2C_candidate.3mf`, `slice/` |
   | precision | exact coordinates restored, G-code unchanged | `mesh_precision.json` |
   | verify_intent_sliced, surface_health_sliced, relief_checks_sliced | the same on the sliced file | `sliced_*.json` |
   | gcode_witness | one filament from the bed to its top at every witness; tower placed and clear. It reads the first plate's G-code, so keep the witnessed piece on plate 1; with more plates the hand-over lists the others as not verified | `gcode_witness.json` |
   | facets (`--facets`) | advisory: runs of flats standing in for curves | `facets.txt` |
   | handover | every check's result, the file's SHA-256, the estimate and warnings over all plates, the not-verified list. Refused when a check has no passing record for the export, slice and contract as they are now; exit 1 when a check failed | `handover.json` |

   The slice stays in `development/` as evidence. The hand-over is the checked export, unsliced:
   `--write-root` copies it to the root as `<name>_H2C.3mf` once every check passes. The user re-saves
   root files in Bambu Studio, so pass it only when they say the root can be replaced. `--from slice` resumes after an earlier
   step passed (a re-slice). Each step's record names the export, slice, contract and build report it
   ran on, so once one of them changes, the hand-over is refused until the checks have run on it:
   after editing the contract (a witness, a waiver), `--from plate_check` reruns them all without the build. A check that fails names the element (`elements` in the
   cluster) when the build recorded Painter steps: fix that element in `build.py`, not the mesh.

6. **Review** (critique.md): the reference is `colour_plan.py` of the accepted version (not the
   original concept, once the user has accepted changes), boxes over every region, `--critical
   opening=x0,y0,x1,y1,r` with the opening's real corner radius, `--changed` for this round's requested
   areas, `--previous` the accepted file. Run the design review on the first build and after a migration.
   Box every face, hand and focal feature so its close-up reaches the reviewers: a same-colour seam, a
   lump or a shape that reads as the wrong thing is blocking (critique.md, "Severity").

7. **Hand over:** `handover.json` from step 5, then `PRINT_README.txt`, then open the file in Bambu
   Studio: start the program `run.py --check` lists with the file as its argument, without waiting
   for it to exit. Say what was not verified. After the print, ask what the user saw and
   record it in `validation/printed.md` (verification.md, "Printed results").

## Building from an approved concept raster

When the concept is a painted height map (the Halloween/Christmas `hlib.Art` boards), run the same concept
functions on the vector painter instead of tracing pixels, through a small `Art`-compatible adapter over
`relief_paint` that picks `union` or `drape` for each concept call, plus shared code for the opening, flange,
specks, overlaps, witnesses and contract. `flat_drape`, `soft_clip` and `max` below were options of the adapter
the Christmas covers used, which is not part of this skill; `Painter` itself still has three modes.
A second collection that needs them moves them into `relief_paint` with a known-bad test each. What the
first ten builds taught (Nov 2026):

- The concept's `set` sinks an element's low edge into what it covers; the print drapes it on top. So the
  print stands higher than the reference art, never lower: if every `verify_intent` height cluster is "up",
  give that design `reference_art.max_off_share` with a `comment` saying so, rather than reshaping. That is
  a loosened check: put the raised share and its reason in the hand-over's not-verified list, so the
  user sees the height comparison no longer covers that design.
- Draping follows the surface beneath, so hidden parts show through: legs under snow, mortar under a frame,
  presents under a drift, shingle grooves under a window. Give the covering element one flat base at the
  highest point beneath it (`flat_drape`) and enough height to still dome above it.
- An element that passes behind another must round down to meet it (`soft_clip`: re-dome the clipped
  outline). Clipped to a wall it leaves a trench beside the other's low edge; a 0.3-1 mm overlap leaves a
  crease; a long overlap humps the element on top. Same colour meeting itself (head on body): `max`.
- The concept is flat art, where same-colour overlaps merge invisibly; domed one by one they show as
  seams and flaps the user never approved (Santa's hair, tufts and beard, 5 Nov 2026). Shapes of one
  colour meant to read as one mass go in one fill.
- Concept art draws specks the slicer can't print (pinholes between leaves, vein ends): fill each under
  1 mm² with the colour round it, at that colour's height, on `relief_checks`' own pixel grid (bed frame,
  plus a half-pixel pass), and once more after the final trims.
- Simplify moves walls up to 0.0001 mm: trim any colour pair that still overlaps (the earlier colour loses
  the sliver; failing that, its column in the overlap's outline), then drop first-layer specks under
  0.01 mm². A cane draped across a wall's cliff edge left fans of collinear zero-area faces that no repair
  cleared: merge it (`max`) instead.
- The critique reference's empty-wall colour must differ from every filament (beige mortar read as wall).
- Run builds one at a time: each can take several GB of memory.

## Before regenerating a delivered design

The user re-saves projects in Bambu Studio (rotated, real spools mapped, tower moved), often
without slicing. Before rebuilding, read the current root file: carry over its rotation,
filament colours and tower position, and don't assume its bytes are the ones your
validation records describe. A root file with no G-code was re-saved, not sliced.

## Symptoms

What the user has seen on relief art, and where the fix is. A new one gets a row here and, when a
check can catch it, a row in verification.md, "Printed results".

| Symptom | Cause | Fix |
|---|---|---|
| A branch or tendril looks like a hook, or has a stub where it starts | branch leaves its parent at an angle or starts beside it | start it on the parent's centreline, heading along it (print-geometry.md) |
| Hairline cracks between rods after thickening them | rods now under 1 mm apart | `relief_checks.hairline_gaps` / `compare_reference.py --slots 1.0`; move the rods to overlap ≥ 0.5 mm or part ≥ 1 mm |
| "Webbing" between rods | gaps filled with flat filler webs | remove the filler; fix the rods' positions instead |
| Choppy outline along a long shallow edge of a traced character | the reference's one-pixel steps traced as geometry | smooth the trace geometrically (design-from-reference.md, step 4) |
| A groove or trench round an element where it meets its neighbour | the element replaced ('set') what was under its low domed edge | `union` or `drape` (print-geometry.md, "Elements that meet"); `relief_checks.grooves` fails on it |
| A colour seems to bleed: a flat strip of it on the neighbour's surface beside a finger, leaf or cross | the element took the higher of its dome and the surface beneath, coloured over its whole outline | `drape`; `check_parts` / `flush_tops` fail on it |
| Watertight in the build, open edges once the slicer loads the STL | stacked flat bed faces; float32 weld | recut the bed 0.001 mm up; reload check (print-geometry.md) |
| Speckled patches on a watertight relief roof or colour seam | inverted extrusion caps or folded surfaces; export precision can collapse short edges | check unit caps before height warp; `surface_health.py` on exported and sliced files (verification.md) |
| Straight posts acquire repeated teeth after colour cleanup | raster/colour leftovers assigned across an authored structural boundary | preserve the vector primitive and its footprint; `straight_edges.py` with declared runs |
| Each design folder carries its own `geometry.py`, `colour_depth.py`, `verify_intent.py`, drifting apart | shared pipeline code copied per design | import from the skill; a design is `build.py` + `contract.json`; |
| Hearts, corners or circles look faceted in the slicer | a fixed piece count per curve | cut curves by size (print-geometry.md); `facets.py` |
| Seams, flaps or lumps inside one colour (hair over a beard, a hand over a sleeve) | overlapping same-colour shapes each domed on their own | one fill for shapes meant to read as one mass ("Building from an approved concept raster") |
| A decoration came off the printed part | it hangs mostly outside the body's outline | more overlap with the body (print-geometry.md, "Elements that meet") |
