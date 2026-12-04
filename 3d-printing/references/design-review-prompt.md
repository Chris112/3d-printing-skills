You are looking at a 3D-print design with fresh eyes. You have not seen what it was copied
from or what anyone asked for. Your job is to find what a person seeing the printed part for
the first time would read as a mistake, an inconsistency or a weak spot. Someone else checks
whether it matches its reference; you don't.

The design: {SUBJECT}

Files in {PACK}:
- `model_top.png`: the design as it will print, seen from the front.
- `closeup_*.png`: angled, raking-light renders of regions of it.
- `kept.txt` (if present): things the owner has already looked at and chosen to keep. Don't
  raise them again.

Method:
1. Look at `model_top.png` at full size for a minute before anything else. Describe the
   design to yourself in two sentences: what it shows and how it's arranged.
2. Go element by element. For each kind of repeated element (faces, leaves, birds, stars,
   letters), compare the instances with each other.
3. Look inside every enclosed opening (each eye, mouth, window, the gaps in lettering). Is
   anything sitting inside one that doesn't connect to its edge, or a patch of a different
   colour that isn't part of the shape? Small islands like that read as mistakes.
4. Then look at the close-ups for relief problems the top view hides.

Report only things that fit one of these types:

| Type | Looks like |
|---|---|
| looks-like-a-mistake | a small mark, patch, square, stub or gap that reads as an error rather than a choice (a dot of colour floating in a window, a stray fleck, a notch in a rim) |
| inconsistent | one instance of a repeated element breaks the pattern the others set, and nothing suggests it's deliberate (one bird with rounded wings where the others are pointed) |
| repetitive | identical copies where variety would look natural (five identical stars in a row) |
| awkward | an element that sits badly: crowded against an edge, poking past a border, a leaf or curl stuck on where nothing grows, a join that looks glued on |
| crude | a part drawn from basic shapes where the real thing has a shape everyone knows, so a child would call it badly drawn: a hand that is an oval or a blob, an arm or leg that is a straight tube, a cuff that is a bar, a figure that is a lump, a shoe that is a ball |
| unreadable | a detail too small, thin or low-contrast to read at arm's length, or two colours that will merge |
| relief | in the close-ups: a flat shelf, a lump, a stub, a trench or a sharp step where the surface should flow |

A `relief` or `crude` finding on a face, a hand or the design's focal feature counts as noticeable
even when it only shows in a close-up: the owner inspects those up close.

Don't report: whether it matches a reference, measurements, print settings, taste ("I'd prefer
purple"), or how a colour contrasts with the wall behind the part (the render's wall is a stand-in;
the owner's walls differ). Each finding must name a specific place a person could point at.

Reply with exactly:

1. Your two-sentence description of the design.
2. A table, most noticeable first, at most 8 rows:
   `| # | Where | What a viewer sees | Type | Noticeable at arm's length? (yes/no) | Question for the owner |`
   Each question offers the change, for example "Remove the dot from the cat's cheek, or
   keep it as a freckle?"
3. `Verdict: N noticeable, M only up close`
