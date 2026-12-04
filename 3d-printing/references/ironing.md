# Ironing

Ironing runs the hot nozzle back over a finished top surface, extruding a trickle
of filament to fill the gaps between top-layer lines. It only affects flat,
upward-facing surfaces and adds print time on each surface it irons.

## Contents
- When to use it
- Bambu Studio settings
- Tested results per filament
- Running a new test
- Reading a test grid

## When to use it

- Use it for large flat tops that people see or touch: lids, plaques, name plates,
  the faces of boxes.
- On multi-colour relief, every flat top of every colour band gets ironed, and the
  time adds up. Set Ironing type to "Topmost surface" to iron only the final top.
- Don't iron on curved or sloped tops. Ironing works on flat layers only.

## Bambu Studio settings

Process → Quality → Ironing (or per object via object settings). Values in the
installed `0.20mm Standard @BBL H2C` profile (read from
`resources/profiles/BBL/process/`, 2026-10-09):

| Setting | H2C 0.20 mm Standard default |
|---|---|
| Ironing type | no ironing |
| Ironing flow | 15 % (the common base is 10 %) |
| Ironing line spacing | 0.15 mm |
| Ironing inset | 0.21 mm |
| Ironing speed | 30 mm/s |

When ironing a part, set the type and override flow and speed with the tested
values below for that filament. Leave spacing and inset at their defaults; the
tests below didn't vary them.

## Tested results per filament

Record every grid the user prints here: filament, date, test model, the user's
pick and why. A setting from one filament doesn't carry over to another, even
from the same brand.

| Filament | Speed | Flow | Tested | Notes |
|---|---|---|---|---|
| Bambu PLA Matte, Black | **25 mm/s** | **20 %** | 2026-10-09 | User's pick: most consistent square. Less shiny and smooth than higher-flow squares, but the matte finish hides small imperfections. |

### Bambu PLA Matte, Black (2026-10-09)

Model: [Quick Filament Ironing Test, MakerWorld 2125456](https://makerworld.com/en/models/2125456-quick-filament-ironing-test-smoother-surfaces).
Columns are ironing speed (25, 35, 45, 55 mm/s), rows are ironing flow (15, 20,
25, 30 %). Other settings were the H2C defaults above (assumed: the test
modifies only speed and flow). Photo: `ironing/2026-10-09_bambu-pla-matte-black.jpg`.

What the grid showed:
- **15 % flow:** under-ironed. At 35 and 45 mm/s the top-layer crosshatch still
  shows through as rough patches.
- **20 % flow:** even and matte across all four speeds; the most consistent row.
  The user chose 25 mm/s.
- **25 % flow:** shinier, with light streaks and scuffs starting to appear.
- **30 % flow:** over-ironed at 25 and 35 mm/s: heavy drag streaks and a small
  blob or pit. Faster speeds (45, 55) hide it better but are no more even than
  20 %.

Matte PLA trades gloss for hiding: a lower flow that stays matte looks better
than a glossy surface that shows every streak. Expect the same for other matte
filaments until a grid proves otherwise.

## Running a new test

Before ironing a part in a filament that has no row in the table above, suggest a
test grid first. It's quick, and a bad setting ruins the most visible face of the
part.

1. Print the same MakerWorld test (2125456) in that filament, so results compare
   across filaments. Make sure the filament's flow ratio and pressure advance are
   calibrated first, or the ironing result won't mean much.
2. Ask the user for a photo in raking light (light across the surface at a
   low angle shows the streaks) and which square they like.
3. Add a row to the table and a short section with what each row showed. Save the
   photo in `references/ironing/` as `<date>_<filament>.jpg`.

## Reading a test grid

| Looks like | Means | Move |
|---|---|---|
| Visible top-layer lines or crosshatch | too little flow | up a row |
| Glossy drag streaks, ridges, blobs at the edges | too much flow | down a row |
| Uniform but dull | about right, especially for matte filaments | keep it |

Pick the most uniform square, not the shiniest. The user prefers a consistent
finish that hides flaws over maximum gloss.
