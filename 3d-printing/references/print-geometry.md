# Print geometry that works (PLA, 0.4 mm nozzle, 0.2 mm layers)

## Contents
- Feature sizes
- Fits: start tight, test in the real material
- Curve resolution
- Overhangs and ledges
- Rods that touch, branch or cross
- Elements that meet: union, drape or set
- Unions of many flat-bottomed parts
- Drop-in lids that don't fall in
- Lid locks and clicks
- Finger notches
- Magnet pockets
- Test pieces
- Soft TPU: infill, walls and squish

## Feature sizes

| Feature | Use | Why |
|---|---|---|
| Raised line width | ≥ 0.9–1.0 mm | 2+ extrusion lines; thinner strokes vanish or blob |
| Colour gap between two details | ≥ 1.0 mm | thinner gaps of the background colour don't print |
| Relief step | multiples of 0.2 mm | each colour change lands on a layer |
| Total relief above a plate | ~4 mm | keeps the lid low and prints fast |
| Lid fit in an opening | 0.4 mm clearance per side | drops in without binding |
| Hole for a pin | +0.4 mm on diameter | FDM holes print small (magnet pockets: see below) |

These are PLA numbers. Fits by material, and what has been measured on prints: next section.

## Fits: start tight, test in the real material

The user's prints from agent-chosen clearances have fitted loose, never tight (16 Oct 2026). Pick
the tight end of a range and loosen only when a test piece binds. A fit is never widened "to be
safe" or to leave room for glue: superglue bonds best between near-touching surfaces.

Ask which material the part prints in before choosing fit numbers. The functional parts so far
(Kirby containers, Shower Hooks, Workbench Tower) were all printed in PETG, while the project
template says PLA. PETG is slippery and less stiff: a smooth PETG lid gives nothing to grip, and an
L-bracket flexes. A clearance tuned on a PLA test ring jammed on the PETG part (Kirby v1), and a thin
test ring flexes where the real part does not, so test in the real material at the real part's
stiffness.

| Fit | Material | Result on the print | Print |
|---|---|---|---|
| Lugs turning in a groove | PETG | 0.15 mm radial: free, no wobble | Kirby v2 |
| Plain plug sliding in a bore | PETG | 0.15 mm over 10 mm of height jammed; keep it ≥ 0.5 mm clear | Kirby v1 |
| Vertical hole for a 12.5 mm toy bolt | PETG | 13.5 easy; 15 sloppy | Workbench Tower |
| Horizontal teardrop hole, same bolt | PETG | 14.5 easy; 14 untried | Workbench Tower |
| Printed bolt in a printed nut | PETG | fits, about 0.2 mm loose; crest 12.5 → 12.7 for snug (untried) | Workbench Tower |
| Clip on 10 mm glass, TPU ribs in a PETG slot | PETG + TPU 90A | 8.7 mm rib-tip gap still slides a little; 8.6 next | Shower Hooks v1 |
| Socket for a glued-in part, printed on its side | PETG | about 0.1 mm per side (the user's guidance; the socket itself is unprinted) | Shower Hooks v1 |
| Ring a child slides a toothbrush handle through | not recorded | about 2 mm over the handle is easy; 0 mm over is "very snug" | Toothbrush Holders v1 |

When a print reports a fit, add its row here.

## Curve resolution

### Preserve authored straight geometry

Apply [geometric-intent.md](geometric-intent.md) to intended straight boundaries.
Retain their defining controls and relevant dimensions in the editable source.
A constant-section extrusion or sweep is one suitable construction; another method
is valid when it preserves the same declared properties. A fine triangle count
alone does not preserve straightness.

Declare the uninterrupted runs and excluded caps/joins in a straight-edge contract,
then check actual exported sections with `straight_edges.py` (verification.md).
This is one property check; intentional scallops, bark and curved ornament need
their own shape criteria.

### Sample curves by size

Cut intended smooth curves into pieces by size, never by a fixed count per curve. A fixed count
looks fine on a small curve and faceted on a big one. Six pieces per Bézier left 17 mm
hearts with 5–6 mm flats and 30° kinks that showed in the slicer (Minnie Switch
Surround, October 2026). The printed Eevee surround was built the same way, and
`facets.py` finds 410 kinks on it.

| Toolkit | Setting |
|---|---|
| Python + manifold3d | Circles and round offsets: `CrossSection.circle(r, segs(r))` and `offset(d, JoinType.Round, 2.0, segs(d))`, with `segs(r) = max(16, ceil(pi / acos(1 - 0.003 / r)))`. Flatten each cubic Bézier into `ceil(control-hull length / 0.12)` pieces. |
| Blender | Sample curves by arc length, one point per 0.12 mm, not a fixed number per span. For curve objects, raise `resolution_u` until `facets.py` passes. |

- Measure in millimetres at print scale. A trace drawn in pixels and scaled by 0.12
  needs its flattening length divided by 0.12.
- It costs about twice the triangles (Minnie: 29k to 62k) and under a minute of slice
  time. Print time doesn't change.
- Check the finished mesh with `scripts/facets.py part.3mf`. It slices under every
  colour layer's top and fails on runs of flats that stray 0.02 mm or more from the
  curve they replace. Single shallow corners, where two shapes meet, are allowed.
- For deliberately textured or faceted models, scope this check to intended smooth
  geometry using a focused project check or a subset of the actual export. Record
  that coverage. Whole-file faceting warnings alone do not establish a violation
  of the artistic intent.

## Overhangs and ledges

- 45° from vertical is the usual limit. Vertical faces and **open-topped cuts never
  overhang**: material is always above material.
- An internal lid ledge that grows inward 3 mm over 3 mm (45°) curled where it
  ended in a free tip beside a notch. Growing 3 mm over 6 mm (about 27°) prints
  cleanly. Prefer gentle ledges.
- A layer-by-layer check of "no area beyond 45° support" is necessary but not
  sufficient: the design that curled passed it. Free overhanging corners and tips
  are the risk. Remove them geometrically, then print a test piece.

## Rods that touch, branch or cross

For relief made of swept rods (ironwork, vines, scrolls):

- **Rods either overlap clearly or part clearly.** Where two rods run alongside each
  other less than 1 mm apart, the slicer walls each one and leaves a hairline crack
  or a ragged seam. Such gaps appear whenever rods get thicker. Fix them by moving the
  rods: overlap their edges by 0.5 mm or more (they merge, with a natural groove
  between the crowns, as touching rods do in the reference) or part them by 1 mm or
  more. Measure the edge gap along the rod from the centrelines and half-widths;
  don't eyeball it. If a rod must follow a curved neighbour, offset it from that
  neighbour's centreline at a fixed spacing; straightening it to clear the gap
  breaks the no-straight-runs check.
- **Don't paper over a gap with a filler shape.** A flat web filling every slot
  under 1 mm (October 2026) read as "webbing everywhere": flat shelves with squared
  ends between rods that should simply touch. A filler is an element the reference
  doesn't have.
- **Shallow-angle V's are normal.** Where a wavy rod meets a straight one at a
  shallow angle, the V between them is narrow for a few mm. `compare_reference.py
  --slots 1.0` lists these too (about 1–1.5 mm² each). Only gaps that stay under
  1 mm along a run (several mm², or a near-miss with a positive edge gap of 0–1 mm)
  need fixing. To tell a V from a lens, print the edge gap along the rod. A V opens
  steadily. A lens opens to under 1 mm and closes again, and prints as a crack: open
  it to 1.2 mm or more, or close it into an overlap.
- **Branches leave their parent tangentially.** Start the branch's centreline on the
  parent's centreline, heading along it. A branch started beside its parent leaves its
  rounded start cap standing proud as a stub. One that leaves at an angle with a
  straight stalk reads as a hook.
- **Bends no tighter than the rod:** centreline radius ≥ 1.15 × half-width everywhere,
  or the swept surface folds over itself. Assert it in the sweep.
- **Over and under is height.** Where one element passes under another, drop its
  height below the other's surface across the overlap, not only its width.
- **Close flat-backed ends on the bed.** A leaf or lobe whose end closes on a single
  point raised above the bed (0.3 mm) leaves a small wedge leaning out over nothing.
  Every leaf tip had one: 0.03 mm² of unsupported area per layer, hidden while another
  part covered it. Close the end on two points, one at the crown and one on the bed
  beneath it, so the end face is vertical.
- **Tangent contacts make slivers.** Two rods (or a knob and a rod) that just touch
  give near-zero-width contact. Make them overlap clearly (≥ 0.5 mm) or part them
  clearly (≥ 1 mm).

## Elements that meet: union, drape or set

Where two relief elements meet (a bubble on a frame, legs on a pot, a band on a hat, a cross on
a lid), they overlap and unite, or the upper one lies on the lower one's surface. Never cut the
lower one away under the upper one's footprint: the upper element's low domed edge then leaves a
notch, groove or trench round itself. The user saw these "cut out" gaps on almost every Halloween
v2 print (14 Oct 2026); the cause was the v1 painter's 'set' mode (a later element replaces the
heights under it, low edge included), copied into v2 and locked in by a height check against v1.
It was never a slicer limitation. Joined elements should be stronger and look physical: a drip
leaks over the rim and down the pot.

`relief_paint.Painter` offers exactly three ways to meet, chosen per element:

| Element | Mode | Result |
|---|---|---|
| touches or overlaps a neighbour at its side | `union` | the higher surface wins and its colour follows it (a cat's feet stay off the frame crest) |
| lies on another's surface | `drape` | its whole outline rises at least 0.2 mm from what it covers, crest unchanged |
| a deliberate step down or recess (a sunk lining, a carved face, engraved grain) | `set` / `recess` | replaces what is beneath, to its own depth |

Never build "lies on" as the higher of the element's dome and the surface beneath, coloured over its
whole outline: where the element's low edge is under the surface, its colour lands on the neighbour's
flat top as a flat rim that looks like the colour bleeding (Vampire Coffin v2 'cover', 15 Oct 2026).
`filament_project.flush_tops` fails on the rim; `relief_checks.grooves` fails on the trench.

An element that hangs mostly outside the body's outline needs real overlap with the body. The bat on
the Vampire Coffin's top edge came off the printed part (16 Oct 2026), detached or snapped at the
plate. No check measures this yet: name such elements in the hand-over, or give them more of the body
to sit on.

Colour parts in the 3MF stay disjoint. Bambu Studio gives an overlap to whichever part comes later in
its list, not to the higher surface (tested 14 Oct 2026). Disjoint parts that abut print fused, with no
gap.

## Unions of many flat-bottomed parts

Every swept rod, leaf, dome and web has its own flat face on the bed (z = 0). Where
several overlap, the union keeps near-duplicate points on that plane. The STL stores
float32 coordinates, and a slicer welds equal coordinates, so a triangle between two
such points collapses to zero area or leaves a hole. The mesh checks watertight in
memory and fails after export.

- **Always re-check after a reload:** export, `trimesh.load(stl, process=True)`, then
  assert watertight and one body. The in-memory mesh passing proves nothing about
  the file.
- **Recut the bed face:** after the union, `trim_by_plane((0, 0, 1), 0.001)` and then
  `translate((0, 0, -0.001))`. The bed face becomes one fresh section through the
  walls, with no stacked flat faces. Cutting at exactly 0 lands on those faces and
  makes it worse. Check that no vertex sits between 0 and the cut height (rod
  end-caps get down to about 0.01 mm).
- After a reload, drop any zero-area triangles (`nondegenerate_faces()`), as slicers
  do, and re-save. Assert it's still watertight with consistent winding.
- Prefer sweeps and plain extrusions. A surface subdivided and warped
  (`refine_to_length` + `warp_batch`) and unioned with rods gave 20–34k collapsed
  triangles; the same fill as a sweep gave none.

## Drop-in lids that don't fall in

A recessed lid resting on a narrow ledge can slip past it when tilted.
`scripts/tilt_check.py` finds the smallest tilt that passes.

- On real prints, a 2.6 mm ledge measured 36° and the lids fell in.
- Corner pads with 35 mm legs raised that to about 60°. Aim for 55°+.
- **Corner pads:** a triangular shelf in each inside corner, flush with the lid seat.
  Give it a 4 mm vertical front face, then a 45° underside back into the corner (no
  supports). Clip it inside the wall so it never reaches the outer surface.
- Pads beat widening the ledge everywhere: they block the corner-first tilt that
  actually happens, keep the opening large, and give magnets a seat.
- Old lids keep fitting a new base when the pads sit at the seat height. Check with
  `check_mesh.py base.stl --lid old_lid.stl --seat Z`.

## Lid locks and clicks

From the Kirby containers (October 2026), all in PETG:

- **No multi-turn screw thread on a round, smooth lid.** v1's 1.75-turn thread at 0.15 mm
  clearance jammed before its stop, and a dome gives no grip to undo it. Use a drop-in
  quarter turn instead: lugs on the lid drop into vertical slots in the neck, then ride a
  helical groove (about 70°, 6 mm lead per turn, so it pulls down 1.2 mm) to a radial hard stop.
  Space the three lugs unevenly (0/112/232°) so the lid goes on one way round only.
- **Only the lugs touch.** Keep the plain plug at least 0.5 mm clear of the bore; v1's plug
  at 0.15 mm rubbed over 10 mm of height. Lug clearance of 0.15 mm turned freely without wobble.
- **A click needs a spring.** A nub on a rigid lug or in the groove gave no click at 0.2 or
  0.4 mm interference, only a jam. Cut tangential arms from the plug bottom (4 mm tall,
  1.6 mm thick, one under each lug, an 0.8 mm bridged slit above and a 3° gap at the free tip),
  so they bend along the layers, with a nub on each tip riding over a bump on the bore.
  At 0.30 mm interference: snug, no wobble, no stress marks, firm over the last few degrees.
- **A smooth hill both ways drags; it doesn't snap.** Half-sine nubs and bumps let the arm
  unload as slowly as it loaded, so nothing is heard. For an audible click, the side the nub
  drops off at shut needs a steep face (untested).
- **Prove the motion on the solids:** sweep the lid along its open path (turn, then lift) and
  measure base ∩ lid volume at each step: zero everywhere except the click zone, colliding
  when lifted shut or turned past the stop, and no other angle drops in.
- **Give a round lid something to twist.** The v2 Kirby lid fitted snugly but its smooth dome
  (56 mm across, 12 mm tall) was "just hard to grip" for adults and impossible for kids. A fin on
  top, front to back, 13 mm tall, 7 mm thick at the root and 5 at its rounded edge, was
  "fantastic" (29 Oct 2026). Build it as the hull of two spheres buried in the dome and two at
  the top edge, so it narrows upward and prints with no supports (`v2/source/tab_lid.py`).
- **Test piece:** a cap cut from the real lid and rings cut from the real neck, one per
  interference, told apart by dimples. The cap has nothing to grip, so the real lid turns
  more easily than the test suggests.
- A lid printed plug-down with sprung arms meets the bed in one arc per arm:
  `check_parts(..., bed_regions=3)`, and assert the lid itself is one solid.

## Finger notches

- A big V cut through wall and ledge avoids overhangs but looks crude.
- Better: a **semicircular notch through the outer wall** (about 22 mm wide, 9.5 mm
  deep, 1.5 mm fillets at the rim). Behind the wall, widen the cut at 45° in plan.
  The ledge then tapers into the wall instead of ending in a square, free tip.
- Build the cutter as a loft of the XZ outline at three Y stations: outside the
  wall, at the inner wall face, and 6 mm further in with the outline 6 mm wider each
  side.

## Magnet pockets

| Parameter | Value |
|---|---|
| Pocket diameter | magnet + 0.3 mm (0.15 per side): a hand press fit, no glue. + 0.2 was too tight to press in; + 0.4 needed glue |
| Base pocket height | magnet + 0.2 mm only, so the magnet sits right under the roof (it presses onto the pocket floor). Only the pocket top needs to be on the grid |
| Lid pocket height | from the floor up to the grid (6 × 2 → 2.6, 8 × 3 → 3.2) |
| Cover over base pockets | 0.6 mm (the lid sits on it; it bridges over a magnet the lid pulls upward, so keep two whole layers at 0.3 mm) |
| Lid pocket floor / roof | 0.4 mm / 1.2 mm → 4.2 mm lid plate (6 × 2), 4.8 mm (8 × 3). The floor is a solid first layer, not a bridge; the roof is the lid's visible top |
| Position | identical XY in both parts; in corner pads, about 16 mm in from each outer edge |
| Pause height | pocket top + one layer: + 0.2 mm at 0.2 mm layers, + 0.3 mm at 0.3 mm (see multicolour-and-pauses.md) |

**Pull falls fast with distance; count every 0.1 mm between the magnets.** Deep pockets
leave the base magnet at the wrong end. A 6 × 2 pair through about 1 mm held a lid but
pulled weakly; prefer 8 × 3 for a lid that should snap shut.

**Put every pocket top, roof, lid top and seat height on a 0.6 mm grid.** It is a
whole number of layers at both 0.2 mm (0.4 nozzle) and 0.3 mm (0.6 nozzle; Bambu's 0.6
profiles use a 0.3 mm first layer too). The slicer decides each layer at its mid-height,
so a 0.4 mm cover sliced at 0.3 mm becomes one layer. A real print with a 0.4 mm lid
roof at 0.3 mm left a single gappy bridge layer over the magnet, and the 0.3 mm floor
showed the magnet through it. Any cutaway test piece must also drop by a grid multiple.

- Four 6 × 2 mm pairs through about 1 mm of plastic make a positive close. Leave
  out two diagonal pairs if the pull is too strong for the notch.
- Recompute the lid plate, seat height and pause heights whenever magnet thickness
  changes. Nothing else should need to move.

## Springs and bearings

Use what the user has (the profile, "Hardware on hand") before choosing a size to buy.

- **Springs from an assortment case** usually come with only outside diameter and free length:
  no wire diameter, inside diameter, rate or solid height. Measure with calipers before designing
  a tight fit.
- **Bore for a compression spring:** OD + 0.5 mm, deeper than the solid height so
  the coils bottom out on the spring, not on the plastic. Estimate solid height as
  wire diameter × total coils (measure both).
- **Guide pin inside a spring:** the measured ID − 0.5 mm. Print the pin vertically
  or it will snap along its layers.
- **Travel:** design for at most about 60 % of (free length − solid height), so the
  spring isn't run solid every time and keeps its force.
- **Extension spring anchors:** a printed post or a hole about 1 mm bigger than the
  wire, with ≥ 2 mm of plastic around it. Hooks pull out of thin walls along the layer lines.
- **Strength:** untested. Before relying on a spring to lift or close something, make
  a quick test piece (bore plus plunger) and feel the force.
- **608ZZ bearing** (8 mm bore × 22 mm OD × 7 mm wide): a printed seat of 22.1–22.2 mm for a
  press fit (test first, PLA varies) and a printed axle of 7.8–7.9 mm. About 12 g of steel each,
  which is what gives a spinner its momentum.

## Test pieces

**Label every fit-critical dimension by its source before building:** *measured* (calipers on
the user's own part), *nominal* (a datasheet or a seller's drawing) or *estimated* (a photo or
a guess). Record the label beside the number in the build. Anything not measured gets a test
piece of that feature before the full print, or a one-line question asking the user to measure
it. Include access clearances, not only the part outline: a plug body and its cable bend, a
screwdriver's path, a snap cover's room to flex. The garage opener enclosure (October 2026)
printed with supplied carrier holes that were wrong (two of four screws aligned), a USB-C
opening that needed 2 mm cut by hand, and a cover lane too close to the edge to clip on.

- Cut the risky region out of the real part (manifold `part ^ Manifold.cube(...)`),
  drop it to the bed, and check it's one body (plus its sealed voids).
- Examples: a 64 × 6 × 18 mm front-wall section with the notch, and a base corner
  with its pad and pocket plus a matching lid corner.
- Test pieces get their own project file (`<test>_H2C.3mf` beside the real one), so the real
  file holds only parts to keep. Thread rings added to plate 2 of the Workbench Tower set had to
  be printed alone (31 Oct 2026). Several test pieces share a plate in that file; pauses at
  different heights are fine together.
- Measure a thread's pitch across ten ridges or on a side-on photo. A pitch read as "about 3.5"
  was 4.1, and the photo gave 4.05 to 4.12; the wrong pitch cost two test rounds (Workbench Tower).
- A test piece's layer times differ from the full part's, so it shows geometry
  problems, not every cooling problem.
- Keep the tested feature at the real part's size, width included: cut the test
  piece shorter, never narrower. Shower Hooks v1's grip clips were printed half the
  hook's width to save time (9.75 h to 3 h), and the user found the real hook
  "really unexpected" beside them (16 Oct 2026). If a test piece must differ, say how
  in plain words in the message that hands it over, not only in PRINT_README.

## Soft TPU: infill, walls and squish

For squishy parts (grips, bumpers, feet) in the user's TPU 90A or 95A HF. Researched
2026-10-06 for the scooter grips. Only the stock 15 % grid has been printed.

- **Bambu's stock TPU 90A H2C slice is firm:** grid 15 %, 2 walls, 5 top / 3 bottom
  shell layers (read from a sliced 3MF). The user has found 15 % too firm before,
  but for the scooter grips' ring bumper it was fine (2026-10-06).
- **Default for soft parts: gyroid 10 %, 2 walls.** Gyroid squashes evenly in every
  direction. Grid stacks into vertical columns that resist end-on compression.
- **Hardness rises steeply up to about 50 % infill, then flattens.** One study of
  gyroid TPU 82A measured about 44 / 76 / 86 Shore A at 10 / 50 / 100 %. 90A is firmer
  at every density, but the curve has the same shape. Grip makers use 10–20 % for soft
  grips and 45–50 % for heavy-duty ones.
- **Walls stiffen more than infill.** Thick walls make soft TPU feel rigid. Keep 2
  walls on thin flexing features: a third wall makes a 2.4 mm ring lip almost solid.
- **Thin TPU liners on PETG (printed once, Shower Hooks v1, 16 Oct 2026):** a 1.2 mm TPU
  base with 1 mm ribs, the hook printed on its side. The ribbed bands gripped the glass, but
  the straight runs between them came out rough and hairy, with strings across the slot
  (the user had switched to Arachne walls and Bambu's 0.20 mm High Quality process). Cause
  not established; next time make the base at least 3 line widths with no ribs, or test a
  short straight run first. Dovetail keys (one per rib band per side, two into the crown)
  held the liner, but its free ends curled up a little between keys: put a key at each
  free end and roughly every 20 mm.
- **Thin sections ignore infill.** Walls on both faces (about 0.85 mm each at 2 loops)
  fill a 2.5 mm sleeve almost completely. Infill only matters in bulky regions, so put
  the squish where there's volume (bumpers, solid ends).
- **Floor about 10 %** on parts that scrape the ground or pad something hard. Below
  that, the thin skin does all the work, and tears or lets the hard part press through.
- **Apply per part in Bambu Studio** (or re-slice), then save over the sliced 3MF in
  the release folder so a reprint matches what was printed.
- **Interference fits (measured):** soft TPU stretches over a bar, so make short test rings
  (several bores, told apart by height) before the full part. TPU 90A at 0.2 mm layers, a 21.4 mm
  bore on a 22.08 mm steel bar (0.68 mm interference) pushes on by hand and sits snug. Full
  88 mm-deep grips at 21.4 (0.68) and 21.2 (0.88) both pushed on but slipped under a kid's twist,
  so both were glued. **Glue TPU grips on smooth bars:** hairspray didn't hold; superglue on the
  bar did. Interference alone doesn't hold them.
- **Handling:** dry TPU before printing and keep it below about 20 % RH (wet TPU strings and
  bubbles). On a printer that feeds TPU from an external spool there are no automatic colour
  changes: a second colour means a pause and a manual spool swap. For parts left in the sun
  prefer black, whose carbon-black pigment protects against UV; white TPU yellows and weakens
  faster.

Sources: PMC12526991 (TPU infill density vs hardness); MakerWorld grips 2816143 and
2939452; BCN3D "stretch the flexibility of your parts"; ColorFabb varioShore infill notes.

