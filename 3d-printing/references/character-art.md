# Character and relief art for multi-colour lids

## Contents
- Work from a reference, not memory
- Measuring proportions
- Drawing in head units
- Layering colours
- Iterating with the user
- Publishing characters

## Work from a reference, not memory

The general loop (calibrate, inventory, measure, build, compare by overlay with
`compare_reference.py`) is in design-from-reference.md. This file adds what is
specific to characters: head units and colour layers.

Drawing a well-known character from memory gives something that is recognisable
but "not quite right". Proportions (eye spacing, mask shape, bow size, mouth
curve) are what people notice. When the user says it looks off, ask for a
reference image and measure it. Don't keep nudging one feature.

## Measuring proportions

Run `scripts/measure_reference.py ref.jpg --class black=0,0,0:80 --class white=255,255,255:20 ...`.

- Give one class per flat colour: outline or head, mask or face, eye whites, bow,
  tongue.
- It reports blobs (eyes, nose and mouth show up as separate blobs inside the face)
  and the left and right edges every N rows (mask width at each height, the head's
  silhouette).
- `--unit CLASS` normalises to that class's widest row. Pick a class whose widest
  row is the head itself. If the ears are the same colour, measure the head width in
  pixels and normalise by hand.
- Reference art is often in 3/4 view: the left and right halves differ and features
  shift toward the turned side. Measure both sides, average them, and draw the
  result symmetric about the face axis.
- Record what you measure as positions and sizes in head units. Then you can check
  each feature against the reference.

## Drawing in head units

- Define `R` (half the head width in mm) and an origin, and draw every feature as
  `P(x, y) = (x*R, CY + y*R)`. The whole character then rescales from one number,
  and the measured fractions go straight in.
- Fit the full silhouette (ears and bow included) inside the lid art area and leave
  room for a name plate. Tall features like a bow decide `R`.
- Use smooth curves through the measured control points (see blender-modeling.md). A trace
  of a small reference needs geometric smoothing first (design-from-reference.md, step 4,
  "Smooth a low-resolution trace").
- Keep printable widths (print-geometry.md, "Feature sizes"): raised lines ≥ 0.9 mm, background-colour gaps ≥ 1 mm. Thin
  features are wider in mm than they look in head units at small sizes.

## Layering colours

The **highest top wins** the visible colour. Typical tops on a plate whose top is 3.0 mm:

| Top at | Layer |
|---|---|
| 5.0 | dark head and ears |
| 5.8 | face mask |
| 6.7 | eye outline, then eye white 0.2 higher, then pupil 0.2 higher |
| ~6.8 | small highlights, shines |
| 6.0 | bow loops over the head |

Build each colour as its own closed solid standing on the bed (colour-relief-pipeline.md), so
a light face has no dark head printed beneath it. Stacked prisms united into one painted mesh
lose their interior filament allocation (painted-face-route.md); colour depth and backing:
[multicolour-and-pauses.md](multicolour-and-pauses.md#colour-depth-and-backing).

- 0.2 mm steps make each colour change land on a layer.
- Keep the tallest detail under about 7 mm on a 3 mm plate.

## Iterating with the user

- Make the lab render, put it side by side with the scaled reference, and fix what
  differs. Typical fixes: eyes too small or too far apart, mask too round, missing
  cheek shelf, smile too shallow.
- Offer the comparison image, and say what you changed and why.
- Keep the user's approved artwork as the source of truth (script or recorded art
  JSON). Later variants (blank name plate, other sizes) should reuse it, not redraw
  it.
- A blank name plate is the same lid without the lettering. Build it from the same
  function with `name=None`.

## Publishing characters

Whether the user publishes licensed characters (Disney, Pokémon) is their call, recorded in
local-setup.md (makerworld-upload.md, step 2). Anything for sale uses original art.
