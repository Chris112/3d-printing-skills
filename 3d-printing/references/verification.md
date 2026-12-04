# Verifying a printable design before handing it over

Run the checks that apply, report what passed, and say plainly what wasn't tested
(physical fit, magnet pull, cooling). Digital checks aren't a successful print.

Select fidelity checks from the model's declared intent, following
[geometric-intent.md](geometric-intent.md). Retain the source and the relevant
before/after stage evidence. The checks below are available methods, not a fixed
feature catalogue; use a focused project check where the property needs one.

## Required checks by route

Run every line for the route you took; the table below says how. A check you skip goes in
the hand-over's "not verified" list with the reason.

| Route | Required before hand-over |
|---|---|
| Every print | mesh health on the file you hand over (`surface_health.py` for a 3MF, `check_mesh.py` for an STL); `plate_check.py` (one object per piece, each on its plate's bed); fits the bed; `PRINT_README.txt` |
| Functional part that must fit (box, lid, enclosure, mount, grip) | every fit dimension labelled measured / nominal / estimated, with a test piece or a question for each one not measured (print-geometry.md, "Test pieces"); lid fit + magnet alignment and tilt check for a drop-in lid; sealed pockets, pause layer and hollow pocket for magnets; overhangs; `facets.py` where curves show |
| Multi-colour relief (colour-relief-pipeline.md) | `rebuild.py <design-dir>` passes every step, and close-ups of every face, hand and focal feature show no same-colour seam, lump or wrong-reading shape: `check_parts` in the build (disjoint, one first layer, columns on the bed, no flush rim); `verify_intent.py` (the contract: fit and flange at every layer, tower, reference art) on the export **and** the slice; `relief_checks.py` (no grooves, colour islands or hairline gaps); `surface_health.py` on both; `gcode_witness.py` in every light colour and on the tower; `straight_edges.py` for declared straight runs; `facets.py` with `--facets` (advisory); the critique (critique.md): fidelity critic every round, design review on the first build and after a migration |
| Art from a reference, any colours | `compare_reference.py` or the critique pack, `--slots 1.0`, relief close-ups, the critique as above |

| Check | Command or method | Pass |
|---|---|---|
| Mesh health | `python scripts/run.py check_mesh.py part.stl` | watertight, 1 solid body |
| Geometric intent survives derivation | declared properties checked before/after risky transformations and on the actual export | measured results within their tolerances; uncertain or uncovered properties reported |
| Relief defects on the top surface | `python scripts/run.py relief_checks.py part.3mf --json validation/relief_checks.json --build validation/build.json [--allow-recess brown]` | no grooves (a valley under 2 mm wide with a vertical cut face over 1.5 mm beside an element), no colour islands under 1 mm², no hairline gaps (slots under 1 mm wide over 2 mm², empty or more than 2 mm deep over a surface); thin features listed for judgement; a waived finding is recorded in the hand-over |
| Exported surface health | `python scripts/run.py surface_health.py part.3mf --spacing 0.25 --json validation/surface_health.json` | each built colour part has consistent closed topology, no collapsed triangles and no invalid sampled ray crossings |
| Survives the slicer's weld | in the build: export, reload with `trimesh.load(stl, process=True)`, assert watertight + 1 body (print-geometry.md, "Unions of many flat-bottomed parts") | passes on the file, not just in memory |
| Sealed pockets | `check_mesh.py part.stl --voids 4` | exact count, each volume ≈ π(d/2)²·h |
| Colours | `check_mesh.py lid.3mf --colours 4` | expected count |
| Colour depth and backing | `python scripts/run.py gcode_witness.py sliced.3mf witnesses.json` at interior, edge and detail-overlap points; see [multicolour-and-pauses.md](multicolour-and-pauses.md#colour-depth-and-backing) | contiguous colour depth and backing match declared intent; physical opacity evidence or untested assumption stated |
| Change did what you meant | `check_mesh.py new.stl --reference old.stl --tolerance 0.5` | volume delta = what you added or removed |
| Lid fit + magnet alignment | `check_mesh.py base.stl --lid lid.stl --seat 72` | overlap 0 mm³; void XY centres identical |
| Lid can't fall in | `python scripts/run.py tilt_check.py --lid WxDrR --opening WxDrR --corner-pads 35` | ≥ 55° |
| Curves smooth, not faceted | `python scripts/run.py facets.py part.3mf` | OK: no runs of flats straying ≥ 0.02 mm |
| Declared straight edges | `python scripts/run.py straight_edges.py part.3mf --contracts edges.json --json validation/straight_edges.json` | full sampled coverage and normal deviation within each declared tolerance |
| Overhangs | bambu-studio-ai `analyze.py`; layer-difference check on the risky region | no new area beyond 45°, and no free overhanging tips |
| Plate setup | `python scripts/run.py plate_check.py project.3mf` | every object one body (`--allow` for a deliberate kit) and inside its plate's bed |
| Pause on the right layer | `python scripts/run.py pauses.py list sliced.3mf` | listed Z = pocket top + layer |
| Pocket left hollow | segment-crossing count in the G-code (see multicolour-and-pauses.md) | small constant count inside, ~13 on roof |
| Matches the reference | `python scripts/run.py compare_reference.py ref.jpg part.stl --calib cx,cy,sx,sy --box ...` (design-from-reference.md) | no red (missing, too thin) or blue (invented) beyond what you will report as deliberate; widths on `--line` within about 0.5 mm |
| No hairline slots | `compare_reference.py ... --slots 1.0` | no long slot left (several mm²); only V-tips of about 1.5 mm² or less where rods meet at a shallow angle |
| Relief reads right | `python scripts/run.py --blender blender_closeups.py /path/part.stl /path/out name=x,y ...` at every changed area | no flat plates, lumps or stubs where the reference has rods and fills |
| Reviewed by a fresh critic (reference-based art) | critique.md | 0 blocking findings, or 3 rounds run with the rest listed in the hand-over |
| Looks right | render it and send it; compare to reference | the user agrees |

Also check that the part fits the bed: A1 mini 180 × 180; A1 / P1P / P1S / P2S / X1C / X1E / X2D
256 × 256; A2L 330 × 320; H2S 340 × 320; H2D / H2D Pro 350 × 320; H2C 330 × 320 (multi-colour
only at X 25–325). Source: bambu-studio-ai `assets/printers.json`.

**Report the numbers:** size; pause heights; what changed versus the previous version
(for example "removes 245 mm³ less than the V cut"). Print time and filament are the
user's, from their own slice. Keep a `validation/*.json` next to the deliverables.

## Printed results

The printed part is the only evidence that counts, and the user's observations on it are the most
valuable signal the loop has. After a print, ask what they saw and record it in the design's
`validation/printed.md`: date, file SHA-256 from `handover.json`, photo filename, what was seen,
which element, and what fixed it. Every defect seen on a print so far has become a deterministic
check with a known-bad test, which is the standard: a critic can pass what a print shows (Vampire
Coffin round 3 passed the colour rim), a check cannot.

| Seen on a print | Check | Known-bad test (in `scripts/tests/`) |
|---|---|---|
| grooves round every element (Halloween v2, 14 Oct 2026) | `relief_checks.grooves` | `test_relief_checks.py` |
| a colour "bleeding" as a flat rim on the wood (Vampire Coffin v2, 15 Oct 2026) | `filament_project.flush_tops` via `check_parts` | `test_drape_flush.py` |
| the same rim on a design built with its own painter, which never calls `check_parts` (Graveyard v2's grass, found by the printed-defect eval, 15 Oct 2026) | `relief_checks.py` runs `flush_tops` on the exported and sliced file | `test_flush_file.py` |
| hairline cracks between thickened rods (Scrollwork, Oct 2026) | `relief_checks.hairline_gaps`, `compare_reference.py --slots` | `test_relief_checks.py` |
| teeth on straight posts (Haunted House v1) | `straight_edges.py` | `test_straight_edges.py` |
| speckled roof patches (Haunted House v1) | `surface_health.py` | `test_surface_health.py` |
| dark filament under a light colour (Bat Moon) | `gcode_witness.py` | `test_gcode_witness.py` |
| faceted hearts and circles | `facets.py` | `test_facets.py` |
| the bat on the coffin's top edge came off (Vampire Coffin v2, 16 Oct 2026) | none yet: named in the hand-over (print-geometry.md, "Elements that meet") | none yet |
| seams and flaps inside one colour, seen in Bambu Studio before printing (Christmas Santa, 5 Nov 2026) | none: the reviewers' close-ups (critique.md, "Severity") | none |
| towels and flannels "only just fit": the hook grew from the original's 15 mm to 25 mm wide, and round U bends narrowed the bottom of each J throat (Shower Hooks v1, 16 Oct 2026) | `openings.py` against the reference product | `test_openings.py` |

When a printed defect has no row here, it gets a check before that design's next version. A defect
of this one design goes in its own `source/verify_<thing>.py`. A defect another design could repeat
belongs in the skill: a checker with a known-bad test, a row here, and the lesson once
(colour-relief-pipeline.md, "Symptoms", for relief art, otherwise SKILL.md's Common mistakes); a
fit or material result goes in print-geometry.md, "Fits". Those change the user's installed copy of
the skill, which an update replaces: offer the change, and make it when the user agrees.

## Relief surfaces and colour-region extrusions

Run `surface_health.py` on the exported file and again on the sliced 3MF. It follows
3MF component/build transforms and checks each colour part separately, so touching
colour interfaces are allowed. Use `--axes xyz` for shapes with surfaces that turn
away from the print Z direction. This is a sampled test at the reported spacing,
not an exhaustive triangle-intersection proof. Use finer spacing and actual-mesh
close-ups where a narrow feature or a visible artifact remains uncertain.

For a colour region extruded vertically before a height warp, check the unit
extrusion with `surface_health.inverted_caps(mesh)`: every top cap must face up.
Run this before refinement, warp or simplification, where an inverted cap can
become a folded relief surface. Boolean remainders with nearly coincident contour
edges may need reconstruction from their polygon contours and a bounded contour
cleanup. Measure the resulting outline/fit change and validate the cap again.

Export enough precision to preserve short edges, then reload and check the actual
coordinates. `Manifold.to_mesh64()` avoids float32 collapse before serialization.
The health report distinguishes collapsed triangles, which fail, from tiny but
nonzero triangles, which are reported for investigation. Repair the geometry
rather than hiding a defect by changing normals or increasing tolerances.
For a numerical zero-area remnant, `collapse_degenerate_edges(mesh)` is an
explicit repair helper: it contracts only edges within 0.00001 mm and accepts a
contraction only when closed, consistent topology survives. It raises if that
bounded repair cannot work. The verification command itself never repairs files.

If the slicer's project export quantizes intact input vertices into collapsed
faces, compare both files with component transforms applied. Precision can be
restored only when triangle indexing is identical, every vertex matches within
an explicit numerical error budget and the embedded G-code hashes stay identical.
Keep those comparisons in validation. This preserves coordinates of the geometry
already sliced; a shape, colour or placement change requires a fresh slice.

Compute verification fields from the mesh. Watertight topology, positive volume,
part-overlap volume and a successful slice do not establish intersection-free
surfaces. A height-map check that excludes steep transitions cannot clear those
excluded regions; use the surface check there and inspect marked areas in the
actual exported mesh and toolpaths.

## Straight-edge contracts

For intended straight structural edges, retain their geometric definition through
colour processing (print-geometry.md). Check the actual exported and sliced files
with `straight_edges.py`. It measures boundaries in mesh sections; it does not
infer intent from triangle count or automatically straighten artwork.

A contract uses assembled millimetre coordinates. Name each part and uninterrupted
edge run; exclude rounded ends and intended joins. Check several heights, including
the low shoulder and upper surface. Choose a tolerance at print scale; 0.02 mm is
the default for visibly straight relief posts. Keep the search band narrow enough
to select that edge alone. Missing boundary coverage fails rather than silently
passing the few points that were found. Inspect the reported worst location in an
actual-mesh close-up, since layer-map comparisons can hide sub-layer edge defects.

```json
{
  "runs": [{
    "name": "left post inner edge",
    "part": "charcoal",
    "start": [-45.75, -48], "end": [-45.75, 8],
    "heights_mm": [1.21, 3, 4.2, 5],
    "search_mm": 1.8, "spacing_mm": 0.025, "tolerance_mm": 0.02
  }]
}
```

For transformed 3MF assemblies, provide a 4×4 row-vector `coordinate_transform`
to convert assembled coordinates to these design coordinates. The report includes
maximum normal error, RMS, peak-to-peak variation, coverage and worst XY location.
The fit is a straightness check; placement and width still need their own checks.
Automatic detection of suspicious near-straight runs can be advisory, while hard
failure requires a declared straight run so intentional texture remains intact.
