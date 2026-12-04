# Uploading to MakerWorld

Workflow for publishing (or privately testing) a model on MakerWorld. The agent drafts
every field, then walks the user through the form one field at a time. The user
clicks everything; the agent never logs in or submits.

## Contents
- Print files to make
- Workflow
- Form fields (live form, license questions, covers)
- Parametric (.scad) uploads
- Clipboard on this machine
- Checking a live listing
- Known unknowns

## Workflow

1. **Is the model proven?** Ask the user to print it first (or confirm they have). Say
   what was and wasn't verified. Don't draft a public listing for an unprinted design.
   Editions derived from the printed model (fewer colours, art shrunk to fit a bed,
   fit-critical geometry unchanged) don't need their own print. Say in the description which edition the photos show.
   **Print profiles:** the files from "Print files to make" below. The form takes
   one 3MF (see the Bambu Studio File row below), so upload the H2C one, the
   photographed print, and add the others as print profiles after the model exists.
2. **Character IP is the user's call.** local-setup.md, "Publishing characters", records it.
   When it is `not set`, ask once whether the user publishes licensed characters (Pokémon,
   Disney and so on) and accepts the takedown risk, and record the answer. When they do, use
   character names in titles, tags and descriptions where they help people find the model, and
   don't repeat the trademark warning on later listings.
3. **Draft all fields** (table below) in one message, from the design files. Start the
   message with the upload page link,
   https://makerworld.com/en/my/models/publish?type=original (the "3D Original Model"
   form), so the user can open it while reading. Save the description as
   `makerworld_description.md` next to the print files, and also paste its full text
   in the message: a file path alone is no use to someone reading the draft. When the
   part fits one specific product (a switch, a bar size, a device), the description
   opens by naming that product, says it fits nothing else, and says what the user
   fitted it to. Keep it short:
   say how the part works ("the skin holds it in place"), not what it doesn't need
   ("no glue or screws"). Sections: what it fits, fitting, print profiles, filaments.
4. **Photos and covers:** copy the user's print photos into `vN/makerworld/photos/` (they
   also go in each design's `validation/` with a `printed.md` entry) and save the covers in
   `vN/makerworld/covers/`, made from the user's photo or a render (see below). The form's
   photo and cover fields upload from those two folders.
5. **Before pasting the description, re-copy the final file.** On the scooter grips listing an
   older clipboard copy went live with a line we had already removed.
6. **Hand-hold.** One field per turn: say what to click, give the value, copy it to the
   clipboard for long text, then wait for "done" or a screenshot. If the screen doesn't
   match this file, stop, ask what the options are, and update this file.
7. **Test before publishing.** For parametric models use Creator Portal > Open SCAD
   File first. Find the privacy option before pressing publish.

## Print files to make

While planning, ask: "Is this likely to go on MakerWorld?" If it is, also ask whether they want an
A1 mini edition and a no-AMS edition.

**The user's own print:** one unsliced, plate-ready `<name>_H2C.3mf` in the version root. The user slices
it, and their re-save is the printed file. Exports and any slice made for checks stay in `development/`;
there is no 3MF for another printer.

**MakerWorld:** the files go in `vN/makerworld/`, one print profile each. The H2C file is the standard:
exactly what the user printed and photographed. Every other file is named by how it differs from the
photos, so downloaders can tell.

| File | Printer profile | Make it |
|---|---|---|
| `<name>_H2C.3mf` | H2C | always: a copy of the printed file, whatever its colour count |
| `<name>.3mf` | A1, standing in for every 256 x 256 bed (A1, P1S, X1C, P2S) | when the pictured design already fits 256 x 256 with the prime tower at 4 filaments or fewer |
| `<name>_4colour.3mf`, `<name>_256bed.3mf`, `<name>_4colour_256bed.3mf` | A1 | instead of `<name>.3mf` when it has to differ: cut to 4 filaments (one AMS or AMS lite holds 4) and/or shrunk to fit 256 x 256. Shrink or move the art, never the fit-critical part |
| `<name>_A1mini.3mf` | A1 mini | when the user wants an A1 mini edition and the part misses 180 x 180 |
| `_noAMS` added to each size's name | as its size | when the user wants no-AMS: one filament, or colours stacked by height with colour-change pauses |

Name the MakerWorld print profiles the same way (for example "4 colours, fits 256 mm beds").

## Form fields

The "Edit Model Draft" page, top to bottom, as captured 2026-10-06 (scooter grips
upload, from the user's full-page screenshot). Required fields are marked *.

| Field | Options on the form | What to give |
|---|---|---|
| Original / Remix / Share | radio at the top right | Original for our own designs |
| * Raw Model Files | drag and drop or Browse; accepts 3mf, stl, step, **scad** and more. Each file has a **note** line and an **Open Source** checkbox ("users can download raw models" when ticked); a passed check shows "Passed" | the `.scad` (or 3MF). Tick Open Source for parametric models; it fits a CC license. Note: one line on what to enter |
| Bambu Studio File (Print Profile) | takes **one** 3MF only (seen 2026-10-09, Eevee surround) | the H2C file, which matches the photos. Any Bambu Studio 3MF works, sliced or not (user, 2026-10-16), so don't raise slicing. The other editions go up as extra print profiles once the model exists (the user expects this; the exact route is unconfirmed, so record it here when found) |
| * Includes a Laser & Cut model? | Yes / No | No |
| Model Covers | * Web/App cover 4:3 and an App cover 3:4; jpg/gif/png up to 30 MB; "please use real print photos" | see Covers below |
| Model Videos | optional, up to 30 s, mp4/mov; shows first on the page | optional |
| * Real life photos (n/16) | at least 3 photos of the printed model "covering 3 views" | the user's photos; put a before/after early |
| Model Pictures (n/16) | optional; photos or renders, 4:3 recommended | a render of the plate helps show print orientation. For a part that fits one product, add a drawn fit picture of that product with its size. Draw it: a manufacturer's photo isn't ours to republish, and clipsal.com returns 403 to fetches. Save it in `vN/makerworld/pictures/` |
| * Model Name | 50 characters max | plain and descriptive; include the character name when there is one |
| * Category | type-ahead search ("Quick search by entering category keywords") | search a keyword; top levels seen: Household, Toys & Games, Art & Design, Tools, Hobby & DIY, 3D Printer, Miniatures. The keepsake box went in Household > Other House Models |
| Tags (n/100) | Enter separates tags; the dropdown suggests existing tags, which helps discoverability | 8–12 lowercase tags; prefer suggested matches |
| * License | four questions instead of a license list (below) | |
| * Visibility | Public / Private | Private first to test, then Public |
| * Description | rich-text editor (Paragraph style, bold, lists, tables, images); a site-wide header/footer can be set in Creator center > Customization | copy with `python3 scripts/md_to_clipboard.py makerworld_description.md` (rendered HTML), then Ctrl+V. Pasted Markdown stays raw |
| Community Post | toggle | off unless the user wants a post |
| Documentation | "+ Add Documentation" for an assembly guide and other files | optional; the description usually covers fitting |
| Join the Exclusive Model Program | shown with an eligibility badge ("Not Eligible" for the grips) | skip |
| Add Bill of Materials | toggle; links Maker's Supply parts for commission | off unless the model uses parts Bambu sells |
| Buttons | Previous / Save to draft / Publish | Save to draft until the user has checked everything |

### License questions (how the CC licenses map)

| Question | Options |
|---|---|
| Allow adaptations of your work to be shared? | Yes / Yes, as long as others share in the same way / Yes, but derivatives only on MakerWorld / Yes, MakerWorld-only and under the Standard Digital File License – Community Use (SDFL-C) / No (default) |
| Allow commercial uses of your work? | Yes / No (default) |
| Allow sharing or redistributing of your work or its derivatives? | Yes / No (default) |
| Supported only for printing through Bambu Handy? | greyed out at No |

The defaults (No, No, No) are MakerWorld's Standard Digital File License. For a CC license:
- CC BY-NC-SA: adaptations "same way", commercial No, sharing Yes.
- CC BY: adaptations Yes, commercial Yes, sharing Yes.
- CC BY-ND: adaptations No, commercial Yes, sharing Yes.
- CC0 isn't one of the answers; the closest is Yes / Yes / Yes.

### Covers

JPG or PNG, 2000 × 1500 and 1500 × 2000. Prefer plain crops of the user's best photo.
Insetting a feathered photo on a blurred copy of itself looked like a cheap vignette
frame (scooter grips, rejected). A portrait phone photo is already 3:4: resize it, and
soften background clutter with a vertical gradient blur that fades out before the
subject. Only for a landscape photo in a 3:4 slot, put the whole photo across a
blurred, darkened copy of itself.

## Parametric (.scad) uploads

From a third-party walkthrough (unconfirmed by Bambu documentation):
1. Upload > 3D Original Model (https://makerworld.com/en/my/models/publish?type=original).
2. When asked about the file format, pick "I have STL/CAD files or other types of 3MF
   files". The default 3MF-only path rejected a `.scad`.
3. Drop the `.scad` into **Raw Model Files**. Confirmed 2026-10-06: the scooter grip
   `.scad` uploaded there and showed "Passed", with the Open Source box ticked.
4. Click the thumbnail: the Customize screen should show the parameters.

To test without a listing: **Creator Portal > Open SCAD File** loads it straight into
Parametric Model Maker. Check the build renders, the parameters change the model, the
colours become filaments, and nothing times out. MakerWorld can't add print pauses, so
put the pause heights in the description. The local parametric README has the table.

## Clipboard

For the description, use `bash scripts/run.sh md_to_clipboard.py <file.md>`. It renders the Markdown to HTML and sets it with `Set-Clipboard -AsHtml`,
so MakerWorld's editor pastes real headings, lists, bold and links (verified on the
Eevee surround listing, 2026-10-09). No Dillinger round trip. `--print` shows the HTML without copying.

For plain text:

Use PowerShell, not `clip.exe`. Piping UTF-16 with a BOM into `clip.exe` leaves a
stray U+FEFF at the start of the text. This form is verified (2026-10-06):

    powershell -NoProfile -Command "\$t = Get-Content -Raw -Encoding UTF8 'C:\path\to\desc.txt'; Set-Clipboard -Value \$t; \$c = Get-Clipboard -Raw; 'len ' + \$c.Length + ' first ' + [int]\$c[0]"

The first code should be the first letter's code (not 65279 for a BOM, and not 0).

## Checking a live listing

Record each published listing in its project's README (local-setup.md, "Project notes").
MakerWorld returns 403 to WebFetch, and headless agent-browser gets a Cloudflare
"Verify you are human" challenge (2026-10-06). Don't try to get past it. Ask the
user for a screenshot when the listing needs checking.

## Known unknowns

These are open questions to settle when one comes up, not warnings for every upload. Don't
add worries of your own to a draft: on 2026-10-16 an unsourced "it may need slicing" warning
went into the Halloween bundle draft and was wrong.

- the full category tree (search by keyword on the form)
- how Print Profile works for a `.scad` model: no profile section appeared on the
  scooter grips form after the `.scad` upload
- whether Customize works while a model is Private
- the file size and triangle limits. Forum users (no staff confirmation) report 150 MB per print
  profile, raised to 200 MB in March 2024, 250 MB combined for raw models, and a "too many
  triangles" notice above about 1M triangles. The Halloween v2 bundle was 156 MB with 11.5M
  triangles over 10 plates (2026-10-16); record what MakerWorld did with it here
- what makes a model eligible for the Exclusive Model Program

Sources: the live form (screenshot 2026-10-06), Bambu community forum, and a
third-party walkthrough (note.com/merest/n/n1bfa256eed20).
