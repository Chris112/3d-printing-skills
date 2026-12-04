# Concept galleries: letting the user pick a design

Use when the user asks for a number of designs, mockups, concepts or options, or "help
me choose". When a new design's direction is open and they haven't asked, offer it in
one line: "Want a gallery of 8–10 options first?"

## Two kinds

| Kind | Example | Vary | Hold fixed |
|---|---|---|---|
| Explore | "15 Halloween surrounds", "5 Eevee puzzle box concepts" | subject, composition, mechanism, style | fit envelope, hardware, mounting |
| Refine | "10 mockups of the spade" | that one element | the rest of the design, rendered in place on the current model |

Explore concepts must differ in direction, not just be variations of one idea. Refine
concepts all sit on the same unchanged model so only the element changes.

## Before drawing

1. **Write the brief** in `concepts/brief.md`: must-haves in the user's words (theme,
   character, names, measurements or envelope, magnets or not, count) and nice-to-haves.
   Pick colours from the user's filament stock (the profile), not only what is loaded.
   Keep to the most colours the printer prints without purging (the profile, "Printer"):
   on an H2C that is 7, one per hotend, and an eighth means a purge per change per layer
   (Christmas Chimney, House and Rudolph had 13, 10 and 8 and were cut back after the build).
2. **For a theme, look it up first.** Search for real examples and list 3–5 motifs that
   make the theme recognisable (Halloween: pumpkins, bats, ghosts, a spider on a thread).
3. **Every concept shows every must-have, visibly at sheet size.** A puzzle box that is
   "Eevee" only by its name fails the brief. Ask: "if the label were gone, would the user
   see the theme?"

## Making the concepts

- One script for all of them (`concepts/designs.py`, one function per concept, plus a
  shared helper library) in the design's version folder.
- **Numbers are fixed for life.** Dropping 4 and 9 doesn't renumber the rest. An added
  concept (including "do one like this image") takes the next free number, and its
  image goes in `concepts/refs/`.
- Rough engineering is fine: 2.5D extrusion or relief, the fixed context (switch plate, box body)
  in place so the size reads, and closed and open views for a mechanism. Don't do fit
  features or slicing yet. **Rough drawing is not.** The user judges the art at sheet size.
- **Figures, hands, limbs and silhouettes are drawn, not assembled from primitives.** Circles
  and rods are fine for baubles, bulbs, berries and stars. A hand that is an oval, an arm
  that is a straight rod, a cuff that is a bar or a figure that is a blob reads as badly drawn
  even to a child, and it ruins an otherwise good concept (Christmas board, Nov 2026: Santa's
  arms, mittens and cuffs, the Grinch's arms, the Santa in the sleigh). Instead:
  - Outline the shape with a smooth closed curve through hand-placed points: a fist with
    finger lobes and a thumb, a sleeve that swells and tapers, a boot with a shaft and a toe.
    Tapered limb outlines with joint bulges beat round-ended rods.
  - Look at a reference picture of the thing before drawing it, even for a rough concept.
  - For a complex silhouette (a sleigh and reindeer, a character's pose), trace a CC0 or
    public-domain reference (Openclipart, Wikimedia Commons) into the relief instead of
    building it, and record its source in `concepts/refs/SOURCES.txt`. Thicken traced strokes
    to printable widths.
  - Stripes and patterns painted on a shape stay inside that shape. Confine them to its
    footprint, or they spill onto whatever is under it (the candy-cane stripes did).
- Render every concept with the same camera, scale, lighting and background, at
  about 600 px.
- Look at the contact sheet, not at each render:
  `python scripts/run.py contact_sheet.py concepts/sheet1.png --title "..." "1 Name: idea=d01.png" ...`
  Use 5 per row and at most 15 per sheet.
- **Design review before the user sees the sheet.** Your own look at the sheet isn't a review:
  the Christmas board went out with crude hands and arms its builder had looked at. Copy every
  card render into `concepts/review/roundN/model_top_<card>.png`, write `kept.txt` (the user's
  approvals so far: "9: love it", "keep the stocking"), and run two fresh
  reviewers in parallel (critique.md, "Running a fresh reviewer") with `design-review-prompt.md`, one prompt covering
  every card: a one-line subject per card, with a note about anything in the picture that isn't part of the
  design (a wall plate behind it). Merge their tables. Fix every finding both reviewers call noticeable, and every
  "crude" one. Re-review the cards you changed, at most 3 rounds. Then show the sheet and list,
  as questions, what you left and why.
- **Check a finding against the render before acting on it.** Tell reviewers to confirm each
  claim on a zoomed crop. On the Christmas board, round 2 reported fur "on the outer edge only"
  and "no elbow" on arms that had both, carried over from the round-1 wording. Crop the spot
  yourself when a finding contradicts what you built.
- **Long straight runs in a `smooth()` outline sag.** A spline through two points 60–110 mm apart
  bulges (Santa's coat grew a red belly, the hat dipped below its band). Put points every
  20–30 mm along long edges.

## What the user gets

Open each sheet for the user in their image viewer (conventions.md, "Working conventions"), then reply with:

| # | Name | Idea | How it meets the brief | Colours | Print risk | Extra parts |
|---|---|---|---|---|---|---|
| 1 | Dangling spider | spider on a thread from the arch | pumpkin crest, spider, bats: all at sheet size | 5: black, orange, green, white, purple | medium: 1.2 mm thread spans 30 mm | none |

- **Print risk:** low, medium or high, plus the reason (a thin hanging feature, an
  overhang, bridging, islands under 1 mm, hairline gaps).
- **Colours:** never more than the printer's limit (the profile, "Printer").

End with this line, then stop:
"Reply with numbers: `3`, `3 but <change>`, `drop 4 and 9`, or send an image for a new one."
Don't do any detailed engineering before the user picks.

## After the pick

- Record the pick and the user's changes in `brief.md`.
- **A pick approves the direction, not every detail.** The user chose from a ~600 px sheet,
  where a stray square in a mouth or one face unlike the others doesn't show. Before any
  engineering, render the chosen concept alone at full size and run the critique's
  design review on it (two reviewers, `design-review-prompt.md`). Ask the user its noticeable
  questions in one message, and record each answer in `brief.md`. Otherwise every flaw in
  the concept becomes "approved" and survives every fidelity check.
- Build the chosen concept properly, starting from its concept function. If it copies a
  reference, follow design-from-reference.md, and run the critique (critique.md) before the
  hand-over.
- Keep the concepts that weren't chosen, so "go with 3 instead" means a rebuild, not a
  redraw.
- For "make all but 4 and 9", build each remaining concept and show them on one sheet
  per round.
