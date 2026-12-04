# Modelling from a reference image or design

How to turn a picture (ironwork, ornament, a product photo, a sketch) into a model
that reads like it. Character art is the same loop with colour layers on top
(character-art.md).

Follow [geometric-intent.md](geometric-intent.md) alongside this loop. Carry the
important measured shapes and relationships into the editable source and check
that tracing, colour processing and export preserve them. The reference does not
usually reveal the original construction method; choose a suitable method and
record material assumptions.

## Contents
- Why reference models drift
- The loop
- 1. Calibrate the reference to millimetres
- 2. Inventory the elements
- 3. Measure, and write down where each number came from
- 4. Build each element the way the reference is built
- 5. Compare against the reference, not against the plan
- 6. Hand over with the comparison
- Reading the user's feedback

## Why reference models drift

The reference gets interpreted once ("an arch, two scrolls, some vines"), the model
is built from that interpretation, and then it's checked against the interpretation:
does it have an arch, two scrolls, vines? It does, so it looks done. Everything the
first reading missed or simplified survives every self-check. It only comes out when
the user compares the model with the picture, one complaint per review.

The fix is to keep the reference in the loop at every step. Turn it into numbers and
an element list before building, then compare the model with the reference itself:
overlaid in millimetres, at zoom, in 3D.

## The loop

1. Calibrate the reference to model millimetres.
2. Inventory every element: what it is in 3D, how it joins, what passes over what,
   and which solid areas no element accounts for.
3. Measure everything you can. Decide the rest, and say so.
4. Build each element from its measured shape and relationships, using a suitable editable representation.
5. Compare with the reference: an overlay in mm, rod widths, slots, angled renders.
   Tick every inventory line, not just the ones the user raised.
6. Hand over with the overlay, and list the deliberate differences.

Repeat 5 after every change. A change that fixes one element often moves its
neighbours: thicker rods closed a gap in one place and opened sub-millimetre slots
in another.

## 1. Calibrate the reference to millimetres

- Fit-critical sizes come from the hardware (a measured switch, a magnet, a box), not
  from the picture. The picture positions and sizes the art around them.
- Pick features of known size in the picture (the plate the art surrounds, the
  overall width) and solve image pixels → model mm: the pixel where the model origin
  sits, plus pixels per mm across and down, measured separately. Unequal scales mean
  the photo is at an angle or stretched, or the subject's proportions differ from your
  part. Say which, and decide which axis to trust for sizes.
- Keep the four numbers in the build script and pass the same ones to every tool
  (`compare_reference.py --calib cx,cy,sx,sy`). One calibration for building,
  measuring and comparing means the numbers agree.

## 2. Inventory the elements

Work from zoomed, contrast-stretched crops with a millimetre grid
(`compare_reference.py --zoom`), never the thumbnail. A phone photo of a 230 mm part
gives about 2.5 px per mm. At thumbnail size a 6 mm rod and a 4 mm rod look the same,
and a filled pocket looks like shadow.

For each element, record:

| Field | Question to answer from the picture |
|---|---|
| Kind | Rod, flat leaf or lobe, knob, filled web or plate, frame? A solid lobe and a curled thin rod can look alike in a small photo; zoom until it is unambiguous |
| Construction | Free curve, circular arc, or a spiral? Which spiral: evenly wound, or tightening fast like a golden comma (radius × φ every quarter turn)? Note how the curvature changes along it |
| Section | Width, how it tapers, height, crown shape |
| Ends | Knob, taper, rolled end, or buried in a neighbour |
| Joins | Does it branch tangentially out of its parent's centreline, cross over, butt in at an angle, or merge? Natural and wrought forms branch tangentially; a straight stalk leaving at an angle reads as a hook |
| Path end to end | Follow each rod on the zoom from one end to the other and write down where it ends. In a symmetric design, does each half join its mirror on the centre line or turn away from it? The scrollwork arch's halves each curve over and turn down beside each other; modelled as one joined arch, it took a review round to find |
| Over / under | Where two elements overlap, which is on top? In relief, the lower one must dip below the upper one's surface there |
| Fills | Which dark (material) regions are not explained by any element? First assume an element is misplaced, too small, or rises or reaches further than you drew it. The "empty" triangle under the arch was the scrolls' own tops. Only when no element can account for a region, and the zoom shows it really is solid (no edges or highlights of rods), list it as a fill |
| Gaps | Which enclosed light regions (eyes, pockets) the reference has. A gap the model adds or loses is the most visible kind of error |
| Oddities | Anything that reads as a mistake in the artwork at print scale (a stray stroke, an oddly coloured patch). Ask whether to keep it before building, and name it with the first render: a faithfully copied knob above Pikachu's tail cost a review round |

Then ask: "if I built only this list, what part of the picture would be empty?" The
overlay in step 5 answers that exactly. Run it on a first rough build early.

## 3. Measure, and write down where each number came from

- **Widths:** measure across the rod at right angles, at the mid-tone edge between
  material and background (the Otsu threshold does this), on a stretch where the rod
  stands alone. Rods that touch merge into one dark run, so measure them elsewhere.
  `compare_reference.py --line x0,y0,x1,y1` prints the runs for the reference and
  the model side by side.
- **Positions:** extremes, tangent points, where elements meet or touch. These become
  fitting targets in step 4, not control points to eyeball.
- **Curvature character:** radius at a few points along each curve, and for spirals,
  how fast the radius shrinks per turn. A designer's "nice curve" has no long gentle
  stretch: a 20 mm run at 60–100 mm radius read as straight on a 230 mm part.
- **What can't be measured** (height, crown, the back): choose a value, keep it
  consistent across similar elements, and state it in the README.
- Keep the numbers in a table in the build script or README with their source
  (for example "arch 5.6 mm: reference, mid-tone edge"). Guessing them is how a whole
  model ends up 25–40 % thin.

## 4. Build each element the way the reference is built

- **Analytic where the design is analytic.** Arcs are arcs, and a log or golden
  spiral is that formula. Fit the free parameters (pole, size, start angle) to the
  measured targets with least squares (`scipy.optimize.least_squares`): extremes,
  where it meets the centre line, clearance to a neighbour. Don't hand-place control
  points until it looks right.
- **When the pure form collides with a neighbour,** keep it pure where it shows and
  blend it in the parameter that defines it, matching value, slope and curvature. A
  golden spiral sized to the scroll would have cut through the arch. Easing its log
  radius with a t³ + t⁴ + t⁵ term before the top kept the visible comma exact and the
  shoulder smooth. A spline bridging a rail to the spiral left a visible peak instead.
- **Smooth a low-resolution trace geometrically before it becomes geometry.** A small reference
  (a 400 px character at 0.25 mm per pixel) has 1-2 px lines with little anti-aliasing, so its
  one-pixel steps print as a visible wobble along long shallow edges and the top of a mouth, and
  upsampling the image (bicubic) or a light 0.2 mm blur leaves the steps. What worked (Pikachu,
  11 Oct 2026): blur the silhouette mask with sigma 0.5 mm, then blur every colour-class indicator
  with sigma 0.4 mm and take the argmax, so there are no gaps between colours and 1 mm lines survive.
  Drop details that merge into blobs once widened to 1 mm (toe lines about 0.5 mm apart). Before the
  first render, look at a zoomed crop of the trace on a long shallow edge, and run a thin-feature check
  (opening by 0.45 mm; `relief_checks.colour_islands` lists them) after smoothing.
- **Fit simple shapes rather than eyeballing control points.** If a traced curve is
  nearly a circle (or an ellipse or spiral), fit that shape to the traced points by
  least squares and build from it. The scrollwork arch was a 33 mm circle within
  0.6 mm. Eyeballed control points through the same trace gave radii of 24, 45 and
  26 mm along it, which reads as uneven.
- **Build parallel elements as offsets.** A rod that runs alongside another (a scroll
  inside an arch) is the same shape with the same centre, smaller by the spacing. It
  then stays parallel and merges evenly. Fitted correction terms gave the same
  shoulder radii of 16, 60, 21 and 85 mm.
- **Chained arcs make corners.** Arcs and spirals joined end to end keep the direction
  smooth, but the bend jumps at every join. A tight arc between two gentle ones reads
  as a hard angle: a 4.4 mm turn between a 28 mm shoulder and a 22 mm spiral did.
  When a curve must change character, build it from its bend along its length (1/radius
  as a function of arc length): hold, ease with a smootherstep over 9-12 mm, hold, then
  hand over to the spiral's own law. Integrate that to get the path, and solve its few
  numbers (take-off point, turn radius, spiral size) for the measured targets. Then
  print the radius every few mm and look for jumps. Make things parallel only where the
  reference shows them parallel; copying the arch's tight turn into the scroll created
  the corner.
- **One model element per reference element.** Wherever two of your pieces meet end to
  end, check the reference: if it shows one continuous rod there, build one. Two
  pieces butted together leave a seam that reads as a kink, however well their ends
  are placed. The side curl, built as its own branch beside the end of a separate
  twin strand, showed a kink. The reference's S simply runs on into the curl, and one
  vine built from its bend along its length fixed it.
- **Vines that merge meet in a Y and run on as one stem.** Make each vine's last turn a
  circle tangent to the centre line, so the centrelines meet tangentially and continue as
  one stem of the same width. Sweep one vine whole, stem included, and mirror only its
  off-centre part, 0.1 mm thinner, so the mirrored end sits inside the stem: exactly
  coincident mirrored stems break the union. A separate stem placed where the vines meet
  shows a ring where it starts and read as "an ice cream cone ... placed to fuse 2 vines
  together"; rods that only touch, or taper out side by side, were rejected as well.
- **Ease every transition.** A hard cut-off (vein grooves switched on by a threshold, a
  clipped height envelope, an outline widened by `max()` plus smoothing) shows as an indent.
- **Check for back-and-forth:** compute signed curvature along each rod. A sign
  change where the reference curves one way is a wobble the eye picks up.
- **Free curves:** C2 splines sampled every 0.12 mm (print-geometry.md). Fail the
  build on long gentle runs (for vines, radius > 40 mm for more than 25 mm, or radius > 150 mm for more than 10 mm), not only
  on near-straight ones.
- **Your own rules are proxies.** Before following a rule of yours (like the gentle-run
  limit), check that the reference passes it. A wave added to break up a "too gentle"
  arch became the back-and-forth the user then asked to remove. When the reference
  breaks the rule, follow the reference and adjust the rule.
- **Width as a profile along the path,** not one number per rod. Real vines thicken
  and thin.
- **Joins by construction.** Start a branch on its parent's centreline, heading along
  it, and let it peel away; its start cap is then buried. Check the tightest bend
  against the rod: radius ≥ 1.15 × half-width.
- **Over / under by height.** The under element drops below the upper surface where
  they overlap, for example a stem whose height falls from 4.2 to 1.0 mm as it runs
  under a leaf.
- **Real fills (rare: see Fills in step 2) from the model's own footprint, not drawn by hand:** slice the union built
  so far, subtract it from a box, `decompose()`, and take the piece that contains a
  probe point (`CrossSection` square minus `solids` union `.slice(1.0)`). Open it by 0.4 mm
  (shrink, then grow) so hairline cusps drop out. Grow it 0.8 mm into the
  neighbours, and keep its top below their crowns so the rods still read.
- **Every piece of material traces to an inventory line.** When elements clash
  (too close, a crack, a stub), fix the elements themselves: move, offset, overlap
  or part them. A shape added only to repair the print (a filler web, a bridge, a
  patch) is an element the reference doesn't have, and it shows. Slot-filling webs
  read to the user as "webbing everywhere".
- **Compatible geometry at joins.** Validate interfaces when different
  representations meet. In the scrollwork build, subdivided/warped surfaces and
  stacked offsets created thousands of near-coincident vertices at rod joins;
  sweeps and plain extrusions avoided that failure. Choose for this model's intent
  and verify the exported joins (print-geometry.md, "Unions of many flat-bottomed parts").

## 5. Compare against the reference, not against the plan

| Look at | Tool | What it shows |
|---|---|---|
| Material in mm | `compare_reference.py ref.jpg part.stl --calib ... --box name=...` | red = in the reference only: thin red rims are rods too thin, red blobs are missing elements; blue = invented or displaced. Read it region by region at zoom; red over things that aren't part of the model (the switch plate) is expected |
| Rod widths | `--line` across each rod type | reference run vs model run, in mm |
| Hairline slots | `--slots 1.0` | long gaps under 1 mm print as cracks: move the rods to overlap or part (print-geometry.md); small V-tips are normal |
| Relief in 3D | `python scripts/run.py --blender blender_closeups.py part.stl out top=x,y ...` at every area you changed | the overlay is flat. A web at one height read as a flat plate, a fill swept to the pocket's width read as a lump, a branch's start cap stood proud as a stub |
| Curve character | the build's straightness report; signed curvature along each rod; `facets.py` | gentle runs, back-and-forth, faceting |

Go down the inventory line by line against the overlay and the close-ups before
handing over, including the lines the user hasn't mentioned.

## 6. Hand over with the comparison

First run the critique (critique.md): a fresh critic compares the reference and the model,
and you fix its blocking findings. Your own pass in step 5 doesn't replace it. Then send the render, the side-by-side and the overlay. List what still differs from the
reference and why (kept on purpose, not attempted, or a print limit), and ask about
those rather than leaving them for the user to find.

## Reading the user's feedback

When the user circles an area and says something is missing there, the missing thing
is whatever elements occupy that area in the reference. It isn't the area itself.

- Before building, name the reference's elements inside the circle from the
  inventory: "the tops of the two scrolls run along the arch and turn down here".
  Red in the overlay is the same: material that belongs to some element of the
  reference. Find that element and correct it (move, reshape, extend); don't add a
  new shape to cover the red.
- If the circle could mean either "these elements are missing or wrong" or "this area
  should be solid", ask in one line before building. A wrong guess costs a whole
  review round and adds something the user then has to ask you to remove.
- Say back what you changed in the user's terms, element by element, so a misreading
  shows up in your reply instead of in their next review.
- **If the fix lands in code other designs import** (a shared motif such as the pumpkin face
  in a collection's `motifs.py`), name those designs and ask in one line: "This face comes
  from the shared pumpkin motif; Black Cat and Cauldron use it too. Change this design only,
  or those as well?" Default to this design only: copy the motif into its own build before
  changing it. Never change another design without a yes. Decisions about one design don't
  carry over to the others otherwise.
