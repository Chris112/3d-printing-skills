# Multi-colour projects, embedded pauses and slicing on Bambu printers

## Contents
- Colour projects
- Colour depth and backing
- Embedding pauses (magnets, nuts, inserts)
- Proving the pause and the hollow pocket
- Slicing for a printer other than the project's
- Inserting magnets

## Colour projects

Multi-colour relief follows [colour-relief-pipeline.md](colour-relief-pipeline.md): one closed
solid per filament written into an H2C project template (`filament_project.py`), sliced with
`slice_project.py` and checked with `gcode_witness.py`. A single-body print where colour depth
doesn't matter (a colour logo on a flat tag) can paint the faces of one mesh instead:
[painted-face-route.md](painted-face-route.md).

Follow [geometric-intent.md](geometric-intent.md) when deriving filament parts.
Assigning a material changes appearance; physical colour partitioning and cleanup
can change geometry. Preserve the authored envelope, surfaces and declared
properties through that partition, and validate the combined result against the
editable source before slicing. Resolve unprintable colour details explicitly.

## Colour depth and backing

`build_project(vertices, faces, labels, ...)` paints exterior triangles. Face
labels surviving a union or a 3MF round trip do not preserve the interior filament
volumes of the original solids. Choose painted faces when the resulting sliced
allocation meets the design; use disjoint closed filament volumes when internal
colour depth or backing must be controlled.

For light, glow or translucent regions intended to read as a solid colour, declare
contiguous colour depth, the backing material and permitted buried dark details.
Treat these as geometric intent alongside the external shape. Keep dark outlines
and decoration at their intended surface depth; partition the underlying material
explicitly where a deep dark column would show through a light region. Preserve
fit, cavities and the authored envelope when reallocating filament.

Opacity depends on the actual filament and lighting. Choose depth from a printed
thickness/backing coupon or a known result with that spool; record an untested
depth as an assumption. A thicker light volume or compatible light backing can
remove a dark underlayer without changing the visible relief. There is no universal
PLA thickness that guarantees opacity.

Record colour sections at an interior point, an edge and a detail overlap. Measure
contiguous same-filament depth, identify the material underneath and check for
buried dark structures or visible infill patterns. Specify solid infill locally
when the optical intent needs a solid colour body; a closed model volume can
otherwise slice into a sparse interior. Colour count, closed topology and opaque renders establish
other properties; physical opacity still needs filament evidence. Purge contamination
is a separate cause of blended colour: changing purge volume does not remove a
deliberately printed dark underlayer.

## Embedding pauses (magnets, nuts, inserts)

Pauses live in the project as `Metadata/custom_gcode_per_layer.xml`.
`scripts/pauses.py add` writes it:

```xml
<custom_gcodes_per_layer><plate><plate_info id="1"/>
<layer top_z="71.6" type="1" extruder="1" color="" extra="Insert magnets" gcode="M400 U1"/>
<mode value="SingleExtruder"/></plate></custom_gcodes_per_layer>
```

- `type="1"` is a pause, and `M400 U1` is Bambu's pause command.
- The mode is `SingleExtruder` for one filament and `MultiAsSingle` for an AMS
  project.
- The printer pauses **before** printing the layer whose top is `top_z`. So use the
  first layer that roofs the pocket: pocket top + layer height. A pocket at Z
  69.2–71.4 gets `top_z="71.6"`.
- Put pocket tops on the 0.6 mm grid (print-geometry.md, "Magnet pockets"): a whole number
  of layers at both 0.2 and 0.3 mm. Off the grid, the roof layer is ambiguous.
- Drop any G-code already embedded in a project you add pauses to. A stale slice
  without the pause can be printed by mistake, which seals the pockets empty.
- Several pauses on one plate work, for example test pieces with pockets at
  different heights.

## Proving the pause and the hollow pocket

- `scripts/pauses.py list sliced.3mf` prints the `; Z_HEIGHT:` of the layer each
  `M400 U1` precedes. Compare it with what you asked for.
- **Hollow check** (did the slicer leave the void empty?): parse the plate G-code and
  count extrusion segments passing within r−1 mm of each pocket centre, on a layer
  inside the pocket and on the roof layer. Expect about 13 on a solid roof layer.
  Inside the pocket, expect a small constant count: those are G2/G3 wall arcs, whose
  chords cross the circle. Infill would vary and be larger.
- Find the part centre from a layer where only the part prints. The prime tower
  skews bounding boxes.

## Slicing for a printer other than the project's

- `bambu-studio-ai slice.py <file> --printer H2C` slices an **STL** with that
  printer's profiles. It fails (code -100) on a project that already embeds the A1
  profile.
- For single-colour parts use `scripts/slice_with_pause.py part.stl out.3mf --z ...`.
  It slices the STL for the printer, adds the pauses, re-slices with the embedded
  settings, and verifies the pause layers. The output is ready to print.
- Multi-colour projects built with `filament_project.write_project` already carry the H2C
  settings of their template; slice them with `slice_project.py`. A painted project built from
  the A1 template needs the H2C settings swapped in first (painted-face-route.md).
- **Keep the prime tower.** A project derived from a template inherits that
  template's `enable_prime_tower`, so an old file with the tower off silently passes
  it on. Set it explicitly in the derived project when more than one filament
  prints, and keep the user's saved tower position if they moved it. Separately,
  Bambu Studio's CLI turns the tower off when a colour 3MF is sliced with one filament
  preset reloaded for every slot and no `--filament-colour` palette (its
  `disable_wipe_tower_after_mapping`). bambu-studio-ai `slice.py` now passes the
  palette and fails if the tower goes missing. A custom command that reloads presets
  must pass `--filament-colour` with the project's colours itself. After slicing,
  check the saved `enable_prime_tower` is 1, the plate G-code has `; FEATURE: Prime
  tower` blocks, and the tower sits on the bed inside the multi-colour area without
  conflicting with the part. A one-filament print needs no tower; don't force one.
- Hand over the one H2C project (makerworld-upload.md, "Print files to make"). Anyone on
  another printer selects theirs in Bambu Studio, maps the AMS colours and
  slices. If the file has pauses, ask them to check the pause marker on the layer
  slider: whether it survives a printer switch hasn't been verified. Give the manual
  fallback: right-click the layer and Add Pause.
- Starting a print is the user's job. bambu-studio-ai's `bambu.py open file.3mf`
  hands the file to Bambu Studio.

## Inserting magnets

- **Orientation:** stack every magnet into one column and dot the top face of each
  as you take them off. Insert every magnet dot side up in both parts. When both
  parts print in their assembled orientation, dot-up magnets attract.
- **Seat:** press each magnet down onto the pocket floor. The press-fit pocket
  (magnet + 0.3 mm) holds it with no glue. A magnet that sits loose can jump to the
  nozzle as it passes 0.2–0.4 mm above, so only a loose one gets a dab of glue first.
- **Child safety:** seal every pocket under the covers in print-geometry.md, "Magnet
  pockets", and tell the user to check each one is covered. Swallowed neodymium
  magnets are dangerous.
