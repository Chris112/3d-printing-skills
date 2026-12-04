# Script catalogue

Run them with `python scripts/run.py <script.py> [args]`: the skill's Python environment, on
Windows, macOS or Linux. Every script has `--help`, which is the authority on its arguments. Run
Blender scripts with `python scripts/run.py --blender <script.py> [args]`.

**After changing any script, run `python scripts/run.py --tests`** (the tests are in
`scripts/tests/`). Checkers have shipped false passes
(facets.py and check_mesh.py ignored 3MF transforms); each test fails on the bug it guards. Add a
known-bad case when you fix a checker.

## Launcher

| Script | Does |
|---|---|
| run.py | runs a script in the skill's Python environment or in headless Blender; `--tests` runs every checker's behavioural and known-bad tests; `--check` lists the tools found; `--setup-python` creates or updates the environment |
| tools.py | finds Python, Blender, Bambu Studio and the bambu-studio-ai skill each run (environment variable, `~/.3d-printing/tools.env`, `PATH`, the usual install places); nothing is stored |

## Pipeline (multi-colour relief; colour-relief-pipeline.md)

| Script | Does |
|---|---|
| rebuild.py | build → plate_check → verify_intent → relief_checks → surface_health → slice → precision → the last three again on the slice → gcode_witness [→ facets] → handover.json, one PASS/FAIL line per step; the hand-over is refused for an export or slice its checks did not run on |
| verify_intent.py | the design's `contract.json` on an actual 3MF: opening and flange at every layer (when the contract has them), columns on the bed, tower requested, heights and colours vs reference art |
| relief_checks.py | grooves round an element's low edge, colour islands, hairline gaps and a colour flush on a neighbour's flat top (`--allow-flush A:B` for a deliberate inlay), on the file; names the Painter step each sits in |
| slice_project.py | slice a project keeping its embedded settings and pauses; keeps logs; fails when any plate prints more than one filament without a tower; removes an earlier attempt's output first |
| plate_check.py | the plate setup of any project (the user's saves too): one body per object, each object on its plate's bed |
| preserve_mesh_precision.py | restore exact coordinates after slicing when indexing, positions (< 0.0001 mm) and G-code are unchanged |
| gcode_witness.py | the first plate's actual G-code at chosen points: one filament from the bed up to its top (no dark under light), tower present, placed and clear; `--first-radius` for narrow strokes |
| surface_health.py | per-part topology, collapsed triangles and sampled ray-crossing folds; unit-extrusion cap check for relief builds (verification.md) |
| facets.py | runs of flat edges standing in for curves (faceting), at every colour layer's top; advisory, minutes |
| straight_edges.py | declared straight-run fidelity at several section heights (verification.md) |
| openings.py | a working opening (hook throat, clip slot) and the part's depth vs the reference product it improves on: clear width every 0.25 mm up from the floor, where the walls end, the width a loop goes round; `--allow-depth` only for a width the user agreed |

## Libraries (import from `scripts/`, never copy)

| Module | Provides |
|---|---|
| relief_geometry.py | `sweep`, `cap`, `rr`, `cs`, `sample`, `cubic`, `footprint`, `top_height`, `drape`; curves cut by length |
| relief_paint.py | `Painter` (union / drape / set / recess, step log), `dome`, `stroke`, `spiral`, `ellipse`, `qb`, `densify` |
| filament_project.py | `check_parts` (overlap, first layer, columns, `flush_tops`), `write_project` into a template project from the user's printer (a parts list for one object, or objects with plates and slot colours: the plate setup), `plate_offset`, `man`, `tm`, `union`, `shell` |
| relief_checks.py | `top_maps`, `grooves`, `colour_islands`, `hairline_gaps`, `attribute` |
| surface_health.py | `load_parts` (3MF parts with transforms applied), `inverted_caps`, `collapse_degenerate_edges` |

## Other checks and tools

| Script | Does |
|---|---|
| check_mesh.py | watertight, bodies, sealed voids, colours, volume vs reference, lid fit + magnet alignment (STLs and single-body parts) |
| tilt_check.py | smallest tilt at which a drop-in lid slips past its ledge, optionally with corner pads |
| pauses.py | `add` pauses to a Bambu project; `list` the pause layers in a sliced 3MF |
| slice_with_pause.py | slice an STL for the user's printer with pauses, verified, print-ready |
| measure_reference.py | blob and row-span measurements of a reference image, in head units |
| compare_reference.py | overlay of reference vs model in mm (missing / too thin / invented), zoomed crops, rod widths along lines, hairline slots |
| critique_pack.py | the critique's evidence pack (critique.md): identical renders of model and previous version, footprint vs reference, measured changes, thin features and gaps |
| colour_plan.py | flat colour plan of a print file: the critique reference once the user has accepted a version |
| contact_sheet.py | numbered, labelled grid of images: concept galleries and critique sheets |
| blender_closeups.py | angled, raking-light close-ups of chosen points of an STL (run with `run.py --blender`) |
