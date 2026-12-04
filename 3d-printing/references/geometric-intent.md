# Keep the design's shape intact from source to slice

The editable build script is the design. Print files are generated from it, and every step
between (colour allocation, booleans, cleanup, export, slicing) can quietly change the shape.
Say what must survive, then measure it on the files the user will print.

## What went wrong without this (Haunted House, October 2026)

The porch posts were drawn as straight 4.5 mm rods. The v1 generator rasterised the art,
traced each colour, removed thin colour features and handed the leftover pixels to the largest
colour. The post's edge picked up 0.21 mm teeth spaced like the neighbouring plank lines. The
roof's charcoal region was triangulated with backward caps, which folded after the height
warp. Every check passed: the meshes were watertight, the slice succeeded, and the visual
comparison used a 0.5 mm threshold. The user found both in Bambu Studio.

## Before building: write the contract

A relief design keeps it in `source/contract.json` (colour-relief-pipeline.md, step 2). Any other
route keeps a `CONTRACT` dict next to the parameters in its build script, stored in
`validation/build.json`. Either way it holds only what matters for this design:

| Kind | Examples | Checked by |
|---|---|---|
| Fit (from hardware, measured) | opening 78.6 × 120.6 R6.3 above a 0.2 mm flange; magnet pocket Ø6.3 | `verify_intent.py`, at every layer, ≤ 0.01 mm |
| Straight runs | left post inner edge from (-45.75, -48) to (-45.75, 8) | `straight_edges.py` with a contract (verification.md) |
| Smooth curves | splines sampled every 0.12 mm, arcs within 0.003 mm | `facets.py` |
| Colour allocation | glow moon: one body to the bed, 100 % infill, no black beneath | `gcode_witness.py` |
| Joins and layering | stem passes under the leaf; tail over the frame; rods overlap ≥ 0.5 mm or part ≥ 1 mm | close-ups, `--slots`, a focused `verify_<join>.py` |
| Things the user asked to keep | the v1 arrangement, faces and heights outside the changed areas | `verify_intent.py` against the accepted version (top height and colour maps) |
| Working dimensions of the product being improved | a hook's width (what a towel loop goes round), its throat at every height, where the tips end | `openings.py` against the original's model; a change needs the user's yes, not only a line in the notes |

Separate the user's requirements, measurements from the reference, and your own choices, and
say which is which. A simple bracket's contract is two dimensions and a hole.

## Building: one representation per kind of shape

- Straight things are segments or constant-section sweeps; circles are circles; free curves
  are splines sampled by length (`relief_geometry.py`). A dense trace of a straight line is
  not straight once a cleanup step touches it.
- Colour regions are built from those shapes, not traced from pixels. When making one colour
  printable would move another shape's edge (a sliver under 0.8 mm beside a post), change the
  element in the source (move, widen, merge) and say so. Don't let cleanup reassign it.
- A rasterised height field is fine for organic texture (bark, fur) that has no edge to keep.
  Record it as such in the contract so the straightness and facet checks skip it.

## Checking: measure the files the user gets

1. Check the contract on the in-memory build, then **reload the exported file** and check
   again. In-memory geometry passing proves nothing about the export (float32 welds, collapsed
   triangles).
2. Check again on the **sliced** project. The slicer re-centres parts and rounds coordinates,
   and the user may re-save it.
3. When a property fails, find the first step that broke it by checking before and after each
   operation (unit extrusion, refinement, warp, simplify, export). Fix that step, not the
   exported mesh.
4. Keep the failing result and the passing one in `validation/`, so the check is shown to
   catch the defect.

Watertight, a successful slice and a clean colour count are separate properties. None of them
shows the shape survived.
