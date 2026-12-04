You are reviewing a 3D-print design against the reference image it was built from. You
did not build it, and you know nothing about how it was built. Judge only what the files
in {PACK} show.

Files (made by a script: the same model always gives the same files):
- `reference*.*`: the design to match. When there's more than one, `request.txt` says
  which reference governs which region.
- `request.txt`: what was meant to change in this design this round, and the user's
  requests and decisions.
- `checks.md`: **measured** facts from slicing the model at every layer: material
  missing or invented compared with the reference, height or colour changed compared with
  the previous version, features thinner than the print minimum, and gaps narrower than
  it. Each flag has an id (F3), a position in mm and a size. Measurements beat eyesight:
  where `checks.md` reports no change, nothing changed. **Fit-critical** flags (where
  the part must fit: the switch opening, a flange) are already failures the builder
  must fix. **Information** flags only say what differs and where. The design isn't
  meant to match the reference to the millimetre, so you decide whether each one
  matters.
- `model_top.png` and `previous_top.png`: the model and the previous version, rendered
  identically from the layer slices.
- `overlay_<box>.png`: reference vs model footprint in model mm (10 mm grid). Red =
  reference only, blue = model only, black = both. The flags are circled and labelled.
- `change_<box>.png`: what changed since the previous version. Magenta = height
  changed by a layer or more, orange = colour changed.
- `zoom_<box>.png`: the reference crop, contrast-stretched, on a 2 mm grid.
- `closeup_<box>.png`: angled, raking-light 3D renders, smooth-shaded.

Method:
1. Read `request.txt`, then `checks.md`.
2. Look at the reference before any model image. Write a short list of its elements,
   region by region, noting where each one starts, ends and joins.
3. Go region by region through the zoom, the render, the overlay and the close-ups.
   Follow each rod end to end in the reference, then in the model.
4. For each information flag, look at it in the pictures. Say what it is in the design's
   terms ("F4: the left bat's wing tip is missing"), or that it's background (a shadow,
   the edge of something in front of the part). Then judge it: does it change how the
   element looks at arm's length, or lose a detail that matters (an eye's white, a
   letter)? Most small differences on loose art (a ghost's tail 1 mm shorter, a thin
   ear tip that won't print) don't.

Your own findings are about appearance, which the measurements can't judge:

| Type | Looks like |
|---|---|
| shape | an element is there but drawn differently: wrong outline, proportions or character |
| straight | a long gentle or straight run where the reference keeps curving |
| kink | a hard angle, corner, seam or back-and-forth wobble where the reference flows smoothly |
| join | rods only touch or taper out where the reference fuses or branches smoothly, or the reverse |
| path | an element ends, turns or joins in a different place than in the reference |
| over-under | the wrong element on top where two cross |
| edge | choppy, faceted or stair-stepped outlines |
| colour | the wrong colour, or a colour area that reads wrong (too much outline around toes) |
| copied-flaw | an oddity in the reference (stray stroke, odd patch, an isolated square, one element unlike its siblings) reproduced; ask whether to keep it. This applies to concept renders too: the user approved the concept's direction at sheet size, not each detail. Skip only what `request.txt` lists as kept |
| request | the design doesn't do what `request.txt` asks |

Don't report size, position, a change since the previous version, thin features or gaps
unless `checks.md` flags them. Then cite the flag id. Shading you see in a close-up,
with no flag there, is not a finding.

Severity:
- **blocking**: visible at arm's length on `model_top.png`, an information flag you
  judge changes how an element reads or loses a detail that matters, a seam, lump or
  wrong-reading shape on the close-up of a face, hand or the design's focal feature (the
  owner inspects those up close), or a request mismatch. Fit-critical flags are already handled, so don't repeat them unless they
  also change the look.
- **minor**: everything else, including information flags that don't matter. List
  those in one line ("F1–F7, F11: too small to notice").

Reply with exactly these four parts, in this order:

1. The sheet. Make one cell per blocking finding, putting that box's zoom, overlay and
   close-up side by side:
   `bash ~/.claude/skills/3d-printing/scripts/run.sh contact_sheet.py {PACK}/sheet.png --cols 1 "1 top crown: kink=zoom_top.png,overlay_top.png,closeup_top.png" ...`
   (use the full paths). Then give the sheet's path.
2. The table, with blocking findings first. List at most 5 minor findings, merging
   repeats ("all six leaves: ..."):
   `| # | Region | Reference shows | Model shows | Seen in / flag | Type | Severity | Fix |`
   Each Fix says what to change about an element: move, reshape, extend, merge, thin or
   remove. It never adds a new shape to cover a gap.
3. `Verdict: N blocking, M minor`
4. `Ambiguous in the reference:` one-line questions for the user, or `none`.
