# Scripted modelling in Blender

Use for artwork-heavy parts: decorated lids, relief characters, authored meshes and
curves. Keep the existing representation when it carries the intended shape. For
flat relief built from outlines, model in millimetres as prisms and loft profiles
joined with exact booleans.

Follow [geometric-intent.md](geometric-intent.md): retain meaningful object names,
parameters, curves, constraints or mesh controls as the editable source. Choose
construction operations for the design rather than forcing every feature into the
same helper. Generate export geometry from that source and validate conversions.

## Contents
- Headless builds
- Building blocks
- Debugging booleans
- Gotchas that cost real time
- Export for printing
- Look-development renders

## Headless builds

Run Blender headless through `python scripts/run.py --blender <script.py> [args]`. It accepts
skill-script names or project-script paths and starts a fresh factory session.
Make output paths explicit and create their directories.

Work with `bpy.context.scene` and explicit scene/object references. Headless
Blender has no UI window, so adapt scripts that use `bpy.context.window`, screen
areas, or viewport operators. Persist state in a `.blend` file between processes.
Blender's bundled Python is separate from the skill's Python environment (setup.md);
check third-party imports before reusing a script that needs them.

Save the editable scene, export the print geometry, and record dimensions and
volume. Render useful views and close-ups on CPU first, inspect the images, and
run the checks in verification.md. Keep command output and artifacts when a
build fails. Before adopting a converted existing design, reproduce it in a
scratch directory and compare triangle count, dimensions and volume to its
approved export. When changing an existing design, copy its folder first and
repoint the copied script's output path before running it.

## Building blocks

Model coordinates are millimetres. Set `scene.unit_settings.scale_length = 0.001`.
Preview scenes link the same mesh data into metre-scale objects (`scale = 0.001`).

```python
def mesh_object(name, verts, faces, color=0):        # recalc normals, assign material index
def loft(name, rings, color=0)                        # rings = [(xy_points, z), ...], equal point counts
def prism(name, points, z0, z1, color, edge=0)        # flat extrusion, optional small bevel
def boolean(target, other, op='UNION')                # EXACT solver, apply, delete `other`,
                                                      # raise if any edge is non-manifold
```

- **Rounded-rectangle profiles:** loft a box shell from `[(w, d, r, z), ...]` rows.
  A ledge or chamfer is just two rows with different sizes.
- **Smooth outlines:** use Catmull-Rom or cubic Bézier through control points. For a shape copied
  from a reference, fit circles, arcs and spirals to measured points first
  (design-from-reference.md, step 4): a spline through near-collinear points runs straight.
  - Sample them by arc length, a point every 0.12 mm at print scale, never a fixed
    count per span. See print-geometry.md, Curve resolution.
  - For a symmetric shape, draw the right half from top-centre to bottom-centre and
    mirror it.
  - Use a phantom end point to keep a sharp corner (a widow's peak) or a smooth join
    (a chin).
- **Strokes (smiles, lashes):** offset a polyline by ±width/2 with round end caps.
  For tapered strokes, vary the width per point.
- **Clipping** (a pupil inside an eye, a tongue inside a mouth): use Sutherland-Hodgman
  with a convex clip polygon.
- **Outline backing** (a rim behind a shape, when a design calls for one): offset the closed
  outline outward by a printable line width (print-geometry.md, "Feature sizes") and extrude
  it lower than the shape.
- **Colour:** set `material_index` on each prism's faces. The union keeps it per face, which
  gives a painted single-body mesh (painted-face-route.md). Where a light colour must have no
  dark filament beneath it, export one closed solid per colour (colour-relief-pipeline.md).

## Debugging booleans

When a union suddenly produces garbage (wrong size, the lid slab vanishes, volume
collapses), re-run the build with a patched `boolean()` that logs
`(label, volume_after, dimensions.z)` after every operation. The first big drop
names the culprit. It is almost always a self-intersecting outline:

- A polygon assembled from two curves in the wrong order.
- Near-duplicate points where two curves meet. Make the joining curve start and end
  *exactly* on the other curve's points.

## Gotchas that cost real time

- **Long exec'd scripts share one namespace.** A helper variable named `base` (an
  eyelash root point) overwrote the box `base` object and export crashed. Use
  distinctive names inside art code.
- **Functions that rebind a global** (`def make_lid(): global lid`) affect everything
  built later. When building two variants (a named and a blank lid), build the one
  you'll export as `lid` *last*, or return objects explicitly.
- **`bmesh.ops.recalc_face_normals` turns sealed internal voids inside out**, so the
  slicer fills magnet pockets. Cut sealed cavities *after* any weld or normal
  recalculation.
- To extract art for another tool, patch `prism()` at its definition line to record
  `(name, points, z0, z1, colour)`, then exec the build script. Builds that produce
  two lids record everything twice, so dedupe. Remember any scale the original
  script applies at union time (one script scaled art by 1.25 inside `boolean()`).

## Export for printing

- Write binary STL directly with `struct` from `loop_triangles` in world space. That's
  version-independent and in millimetres.
- For colour, dump `{'vertices', 'faces', 'labels' (material_index per triangle),
  'palette' (sRGB hex from material.diffuse_color)}` to JSON. Then build a Bambu
  project from it (painted-face-route.md).
- Record dimensions and volume after the build. Volume deltas are the quickest check
  that a change did what you meant. For example, four 6.3 × 2.2 mm pockets remove
  about 274 mm³.

## Look-development renders

Iterate on artwork in a temporary lab scene before building the real model:

- Put the separate prisms in place without booleans.
- Use a top-down orthographic camera and Cycles at about 24 samples, 800 px.

Things to know:
- Under area lights, black PLA renders grey and red renders pink. Use matte materials
  (roughness about 0.85) and dimmer lights, and warn the user that render colour
  differs from filament.
- To compare with a reference, scale the reference to the same unit (head width) and
  paste it beside the render (`PIL`). Proportion errors that look subtle in isolation
  are obvious side by side.
