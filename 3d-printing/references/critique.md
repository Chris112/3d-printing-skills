# Critique: a fresh critic before the user sees it

Read this before showing the user any render, screenshot or model of a design drawn from a
reference image or character art, or a print file built from a concept render they approved, and
whenever they ask to critique, audit or review a design against its reference or say it still
doesn't look like the reference.

## Contents
- Overview
- The loop
- Running a fresh reviewer
- After the print
- Hand-over format
- Severity
- Common mistakes

## Overview

The agent that built a model checks it against its own reading of the reference. Whatever
that reading missed passes every self-check and only surfaces when the user looks, one
complaint per review round. A fresh critic that never saw the build compares the
reference and the model and finds those problems first. **The builder never grades its
own work.**

Use with design-from-reference.md and character-art.md. Not for plain
parametric parts with no reference (use verification.md). Concept galleries have nothing
to match yet, so the fidelity critic doesn't run on them, but the design reviewers
(`design-review-prompt.md`) do, on every card before the user sees the sheet
(concept-gallery.md, "Design review before the user sees the sheet").

## The loop

Run it before every hand-over: the first build and each revision.

1. **Write `request.txt` for this design.** Start with what was meant to change in
   **this** design this round ("nothing visible: rebuilt for printability" counts).
   Then add:
   - the user's request for this round, word for word, and any earlier requests still open
   - which reference governs which region ("crown: reference_crown.jpg; everything
     else: reference.jpg")
   - the differences the user already approved ("veined leaves: keep")
   - whether the reference is a concept render the user approved

   These are the user's decisions, not your notes. The critic judges the pictures, so
   it gets no build script, no inventory and no notes about what you changed.
2. **Build the pack with the script.** Never assemble one by hand. Hand-built packs
   caused most of the false findings: renders that changed between rounds, overlays
   masked from shaded renders, and close-ups cropped from one image.
   ```
   python scripts/run.py critique_pack.py <design>/vN/validation/critique/NN \
     --model print.3mf --previous accepted.3mf --reference ref.png --calib cx,cy,sx,sy \
     --request request.txt --box top=x0,y0,x1,y1 --box ... \
     [--rotate DEG] [--ref-empty empty.png] [--ignore plate=...] [--extra-reference crown=ref2.jpg]
   ```
   - **Boxes:** 4–8 that together cover every region, not only the one you changed. Give every
     face, hand and focal feature its own box, so a close-up of it reaches the reviewers: the
     user inspects those up close in Bambu Studio.
   - **`--previous`:** the print file of the version the user last accepted. Keep a
     copy of it when they accept one. Without it there's no change check.
   - **`--ignore`:** whatever sits in front of the part in the reference (a switch
     plate), plus 1 mm.
   - **`--critical`:** where the part has to fit: an opening and flange, mounting
     holes, a lid seat. Give a rounded opening its corner radius (`opening=x0,y0,x1,y1,r`), or
     the square box corners catch the frame. Colour changes never fail a fit zone. Always
     name it: with none, nothing can fail. Only flags there fail. Art (ghosts, spiders, vines) is never
     critical: a flag there tells the reviewer what differs and where, and the reviewer
     decides whether it matters.
   - **`--ref-empty`:** for a rendered reference, the same scene without the part.
   - **Once the user has accepted a version, it is the reference.** Make its flat colour plan
     with `colour_plan.py accepted.3mf OUT --rotate .. --shift ..` and pass `colour_plan.png`,
     `background.png` and the printed `--calib`. Comparing against the original concept after
     the user accepted changes lists every accepted change as a flag (Pumpkin Patch round 4:
     16 of 26 flags were tendrils the user had already approved).
   - **`--changed name=x0,y0,x1,y1`:** each area the user asked to change this round. Flags
     wholly inside go in their own section, checked against `request.txt`. If `checks.md`
     still warns of more than 30 information flags, fix the reference or the boxes first.
   - **A concept you drew yourself:** pass its flat colour plan (exact shapes and
     colours, no lighting or shadows) as `--reference`, with a background-only image
     as `--ref-empty`. Pass the lit concept render with `--extra-reference` so the critic
     still sees the look. On Bat Moon the flat plan cut the information flags from 13 to 3.
   - **`--shift dx,dy`:** when the print file's coordinates are offset from the
     design's, give the offset once so boxes, `--critical` and `--calib` stay in design mm.
   - **`--model`:** the actual print file, not a separate render copy. A render-only
     mesh drew shapes the print doesn't have (a black wedge beside the cat).
   - **Calibration:** if the calibration line in `checks.md` says FLAG, rerun with the
     `--calib` it suggests before reading anything else. A wrong calibration turns every
     element into a missing and an invented flag.

   The script settles size, position, change and print-limit questions with numbers
   (`checks.md`): a change of under one layer, or narrower than 0.5 mm, can't show. The
   same files always give the same pack.
3. **Fix every fit-critical flag before the critic runs.** These decide whether the part
   fits, so no judgement is needed. Leave the information flags alone: the critic
   decides which of them matter. A flag that is the reference's background (a shadow,
   the plate edge) means `--ignore` needs widening.
4. **Run the critic as a fresh reviewer** ("Running a fresh reviewer" below). The prompt is
   `references/critic-prompt.md` with `{PACK}` and `{SKILL}` (this skill's folder, as a full path)
   filled in. The critic judges appearance only.
5. **First build, rebuild or migration: also run two design reviewers** in parallel, each a fresh
   reviewer with `references/design-review-prompt.md`, `{SUBJECT}` (one line: what the design shows) and `{PACK}`
   set to a folder holding only `model_top.png`, the `closeup_*.png` files and `kept.txt`
   (the user's earlier "keep" answers for this design). No reference, no request: they judge the design itself, so they
   catch flaws the reference shares. A critic that matches the model to the reference can't
   catch them: on Pumpkin Patch v2 it passed round 2 with 0 blocking findings, and the user
   then found orange squares in two mouths, one round-eyed pumpkin and a stray curl on the
   frame. In a test on that round, one design reviewer found all three and another
   found one; the two together found all three. Merge their tables. A `relief` or `crude`
   finding on a face, hand or focal feature is blocking (Severity): fix it. Their other findings
   are questions for the user (hand-over format); the user decides which to apply.
6. **Read only its table and `sheet.png`.** Drop any finding about size, position or
   change that `checks.md` doesn't flag: the measurement wins. An information flag the
   critic calls minor, or doesn't mention, stays as it is. Fix each blocking finding
   by correcting the element itself: move, reshape or extend it (design-from-reference.md,
   "Reading the user's feedback").
7. **Repeat with the next NN** until `checks.md` and the critic show no blocking
   findings, for at most 3 rounds. Then hand over with whatever remains listed.

## Running a fresh reviewer

A reviewer is useful only if it starts with none of your context: no build script, no notes, no
earlier turns. It needs to read image files, so it must be a model that can see pictures. Use the
first of these your agent offers:

1. **A subagent tool** (Claude Code's Agent tool, or your agent's equivalent). Start a new
   general-purpose agent with the prompt file's text. Never one that inherits this conversation
   (a "fork"): it shares your reading and finds nothing new.
2. **A separate headless run of your agent's own command line** (for example `claude -p` or
   `codex exec`), started in the pack folder with the prompt file's text and read access to the
   pack. Save its answer beside the pack.
3. **Neither exists:** run the prompt yourself and make the hand-over's first line
   `⚠️ Self-critique: no fresh critic available`.

## After the print

The printed part is the evidence the loop exists for. When the user reports a print (or sends a
photo), ask what they saw on it and record it in the design's `validation/printed.md`: date, the
file's SHA-256 from `handover.json`, the photo filename, what was seen, which element, what fixed it.
Then make the lesson durable: a defect the checks and critic both passed (the cut-out grooves on
Halloween v2, the colour rim on Vampire Coffin) becomes a build-failing check
(verification.md, "Printed results": in the design's own source, or in the skill when the user
agrees to change it).
Memory notes vanish outside the project folder; a check runs every build.

## Hand-over format

Send the sheet, then:

```
Measured (checks.md): calibration PASS; fit-critical PASS; 13 information flags, 2 judged visible (fixed below)
Critique: round 2, fresh critic: 0 blocking, 2 minor
Blocking, left for you (a review-only round, or still open after 3 rounds): none
Fixed since your last look:
  1. Left scroll turn: kink removed (now one eased curve)
  2. Crown: filler web removed; the arch halves turn down separately, as in the reference
Still differs (minor):
| # | Region | Reference | Model | Why left |
Ambiguous in the reference: <one-line questions, or "none">
A fresh eye questioned (design review; answer any, or "keep"):
  1. Bottom-centre and top pumpkins: an orange square floats inside each mouth. Remove them?
  2. Bottom-right pumpkin: round eyes where the others are carved triangles. Match the others?
After printing: tell me what you see on the part (it goes in validation/printed.md).
```
Every line stays each round, with "none" when it is empty, so the user reads the same shape
every time; a review-only round puts its blocking findings under "Blocking, left for you" with the
fix each needs, and "Fixed since your last look" reads "nothing". List the design reviewers'
"noticeable" findings as questions, most noticeable first, at most five; add the up-close ones in
one line. Record each "keep" in `kept.txt`.
## Severity

| Severity | Test |
|---|---|
| Blocking | A fit-critical flag in `checks.md`, **or** something the critic judges visible at arm's length on `model_top.png` (an information flag included), **or** a same-colour seam, a lump or a shape that reads as the wrong thing on the close-up of a face, hand or focal feature, **or** the change doesn't match `request.txt` |
| Minor | Elsewhere, only visible on a zoom or close-up; or detail lost to the print limits without changing what the element reads as |

Fix blocking findings and list minor ones for the user. Christmas Santa went out as "ready" with 0
blocking findings; the user then found seams through the boots, hair and beard that a critic had
listed as minor (5 Nov 2026).

## Common mistakes

| Mistake | Result |
|---|---|
| Critic is a fork, or you critique your own build | It shares your reading and finds nothing new |
| Pack includes the build notes or the inventory | The critic checks your plan instead of the picture |
| Pack built by hand instead of `critique_pack.py` | Renders that differ between rounds, overlays masked from shading, close-ups cropped from one image: shading reported as blocking "regressions" (10 of 22 blocking findings on the Halloween set; the surface had moved 0.01 mm) |
| Footprint flags read before the calibration line passes | Every element shows up as both missing and invented |
| Every flag treated as must-fix, or art marked `--critical` | Rounds spent chasing 1–2 mm² differences on a ghost or spider that nobody would notice |
| Fit areas not marked `--critical` | A real problem at the switch opening is only information, and the critic can wave it through |
| No `--previous` | No measured change check, so the critic guesses at regressions from pictures |
| Only the first reference in the pack | The critic flags a region the user redesigned from a later reference (a crest picked later, judged against the original) |
| Boxes cover only the region you changed | Regressions elsewhere ("webbing appeared", "a line now pokes through") reach the user |
| You read every overlay and close-up yourself | The context fills with images and compacts mid-design; read the critic's sheet only |
| A finding fixed by adding a patch shape | The patch becomes the next "invented" finding |
| Hand-over without the remaining differences | The user finds them, and that costs a review round |
| Only the fidelity critic on a first build or migration | Flaws the reference shares (a stray square, one odd face, a curl stuck on the frame) pass every round and the user finds them one at a time |
| `request.txt` lists an odd detail under "preserve" because the earlier version had it | The critic is told to keep a flaw. Preserve what the user approved; ask about what only the earlier build had |
