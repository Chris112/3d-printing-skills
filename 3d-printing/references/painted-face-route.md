# Painted-face colour projects (single-body prints only)

One mesh with every triangle painted a filament (`bambu_studio_ai.color.build_project`). The
paint colours only the outside of the mesh, so the slicer decides what prints beneath: a dark
filament can end up under a light colour. Use it when colour depth doesn't matter (a colour logo
on a flat tag) and check the result with `gcode_witness.py`. Multi-colour relief uses
colour-relief-pipeline.md.

## Building the project

```python
import tools                                                    # run with run.py, which finds the skill's scripts
sys.path.insert(0, str(tools.bambu_studio_ai() / 'scripts'))
from bambu_studio_ai.color import build_project, read_project
data = build_project(vertices, faces, labels, palette_hex, 'Object name')   # bytes of a .3mf
```

- The project carries the Bambu A1 0.4 profile, and each triangle is painted with
  its label. Walls, infill and supports are the user's; set only the prime tower
  (`enable_prime_tower`, `wipe_tower_x`, `wipe_tower_y`) in
  `Metadata/project_settings.config`.
- The object is centred on the 256 mm bed, so large multi-colour parts collide with
  the prime tower ("G-code conflicts detected"). Move the object forward in
  `3D/3dmodel.model` with a regex that doesn't assume Z:
  `re.subn(rb'128\.0000 128\.0000 (\d+\.\d+)', rb'128.0000 85.0000 \1', item)`.
  **Assert the count.** An exact-string replace that silently missed once (the part
  height had changed) left the lid on the tower.
- Check the result with `read_project`: labels round-trip, extents match.
- An OpenSCAD 3MF instead uses `<basematerials>` plus a per-triangle `p1`. `scripts/check_mesh.py`
  reads both formats.

## Colour depth in a painted project

For painted projects, inspect `top_color_penetration_layers` and
`bottom_color_penetration_layers` separately from solid top/bottom shell settings.
Verify their effect in the actual slice, especially at edges and overlapping
details. A modifier changes allocation only within its coverage and can recolour
intentional decoration; check coverage and precedence in the sliced paths.

## Slicing a painted project on the H2C

- Multi-colour projects: `build_project` writes the A1 template, which won't slice
  on the H2C (code -100). Swap in `Metadata/project_settings.config` from a
  Bambu-written H2C job, then slice with every filament loaded. The H2C
  prints multi-colour only at X 25–325, so place the part and prime tower inside it.
- `slice.py --printer H2C` fails on a painted project because it embeds the A1 profile. For a
  single-colour part, slice the STL with `slice_with_pause.py` instead.
