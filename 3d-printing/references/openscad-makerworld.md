# Parametric models in OpenSCAD for MakerWorld's Parametric Model Maker

## Contents
- What MakerWorld expects
- Customizer syntax
- OpenSCAD language traps
- Generating the .scad (template + data)
- Colour art without overlaps
- Testing locally
- Verifying a variant matrix

## What MakerWorld expects

- Upload the `.scad` instead of a 3MF. MakerWorld adds a **Customize** button and
  builds the UI from the top-level parameters.
- **Plates:** define `module mw_plate_1()`, `mw_plate_2()`, … (one per plate) and
  optionally `mw_assembly_view()` (preview only, not exported). With multi-plate
  output, users can't download STL.
- **Colour:** `color("#RRGGBB")` on solids becomes separate filaments in the exported
  3MF. Colour regions must not overlap (see below).
- Plates are about 240 × 235 mm, so cap size sliders so each part fits.
- **Fonts:** MakerWorld's installed Google Fonts only; custom fonts aren't allowed.
  Mark the parameter `// font` for a font picker. Pacifico is a good bold script
  that prints well.
- **Libraries available:** BOSL2, UB, KeyV2, gridfinity-rebuilt-openscad,
  threads-scad, Getriebe, knurledFinishLib_v2.
- MakerWorld's OpenSCAD version isn't published. Guard newer functions
  (`textmetrics()`) with a fallback. Heavy CSG can time out, so keep geometry lean.
- MakerWorld can't add print pauses. Echo the pause heights and print them in the
  description and README.

## Customizer syntax

```openscad
/* [Box size] */
// Outside width (X), mm
box_width = 200;        // [162:1:240]          slider: min:step:max
character = "Minnie";   // [Minnie, Eevee, Name only]   dropdown
name = "Alex";          //                      text box (empty allowed)
font = "Pacifico";      // font                 font picker
magnets = true;         //                      checkbox
/* [Hidden] */
part = "assembly";      // not shown
```

- A comment line directly above a parameter is its help text.
- Tabs come from `/* [Group] */`.
- Prefer sliders with sensible limits (for example magnet diameter `[2:1:8]`,
  thickness `[2:1:4]`) over free numbers. Back them with `assert()` so desktop and
  CLI users get a clear error too.
- Enforce minimum sizes where artwork would become unprintable, with an `assert`
  message that says the minimum.

## OpenSCAD language traps

- **Set `$fa = 1; $fs = 0.15;` once at the top.** OpenSCAD's defaults ($fa 12, $fs 2)
  and a global `$fn` leave circles and rounded corners visibly faceted. See
  print-geometry.md, Curve resolution. Whether MakerWorld's online generator renders
  this finely within its time limit hasn't been tested. If it times out, raise `$fs`
  before `$fa`.
- **Top-level assignments are evaluated in order.** Data defined at the bottom of the
  file is `undef` where it's used, with only a warning. Put generated data before
  the code that reads it.
- `textmetrics(text=, size=, font=, halign=, valign=)` returns `{position, size, ...}`
  in 2025+ snapshots. Older versions warn and return `undef`, so test with
  `is_undef()` and fall back to an estimate (about 0.62 × size × characters).
  Offer a name-size slider for the remaining error.
- Function literals (`f = function(v) ...`), `v.x` / `v.y`, and `polygon(points, paths)`
  with several paths (even-odd holes) are all fine.
- `polyhedron` faces go clockwise seen from outside. For a lofted cutter with rings
  `j` along the axis: `[j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i]`, first cap reversed,
  last cap forward. Verify by volume.
- Convex frustums and rounded-rectangle transitions: `hull()` of two thin slabs.

## Generating the .scad (template + data)

Keep a hand-written **template** with a `// ART_DATA` marker, and a Python
**generator** that fills in data and writes the final `.scad`. Edit the template or
the generator, never the output. Regenerate and `cmp` against the previous output
to prove a refactor changed nothing.

To port artwork from Blender:

1. Record its prisms (see blender-modeling.md).
2. Run `scripts/prisms_to_scad.py art.json art.scad --prefix name --base-z <plate top>`.
3. Scale and place the result from the template with `scale(art_s)` in XY.

Lift with `art_dz` when the plate thickens. Never scale Z: the colour heights are
layer-aligned.

## Colour art without overlaps

- Resolve overlapping prisms into disjoint bands: in each height band the piece with
  the highest top wins. `prisms_to_scad.py` does this.
- **Never simplify bands one at a time.** Neighbouring bands then lose their
  identical shared edges, and after scaling or lifting, whole layers come out as
  separate floating bodies.
- **Don't add "seam" overlaps** between colours to force fusion. They created
  zero-volume slivers along every colour boundary.
- Scaling art down (for example to 0.8) can still leave one or two zero-volume
  slivers. They hold no plastic; confirm with a slice that shows no warnings.

## Testing locally

Use the OpenSCAD nightly (local-setup.md; setup.md installs it). Check `--version` first:

```bash
"/c/Program Files/OpenSCAD (Nightly)/openscad.com" --backend=manifold -D 'part="lid"' -o lid.3mf model.scad
```

- **Fonts:** download the Google Font TTF and run with `OPENSCAD_FONT_PATH=<dir>`.
- **PNG previews with colours:**
  `--render --colorscheme=Tomorrow --imgsize=1200,1000 --viewall --autocenter --camera=0,0,0,50,0,25,500`.
  Pass a single `--camera`; two silently skip the image.
- Read the 3MF *as written* (`check_mesh.py`). Merging near-duplicate vertices joins
  colour regions and fakes defects.

## Verifying a variant matrix

List variants in JSON (each lid option, blank name, minimum and maximum size,
features off, extreme magnet sizes, shortest height). Render every base and lid,
then check each one:

- Watertight, one solid body, the expected sealed voids, colour count.
- `lid ∩ base` at the seat height has zero volume, and the void XY centres match.
- The default variant matches the hand-built Blender parts to within about 0.1 % by
  volume.
- A sample (default, smallest, largest, extreme magnets) built into a Bambu project
  with pauses slices with no warnings and the pause on the right layer.

Rendering 11 variants took about 4 s with the manifold backend. Slicing is the slow
part, so sample it.
