# Print hardware on hand

Non-printed parts the user owns, for designing around real stock. Check here
before choosing a magnet, spring or insert size, and prefer something on hand
over something that has to be bought. When the user mentions new hardware,
add it here, citing where the numbers came from (box label, calipers or an order).
The tables start empty: ask the user what they have.

## Contents
- Magnets
- Springs
- Bearings
- Filament (beyond the everyday PLA)
- Not recorded yet

## Magnets

| Item | Size | Count | Source | Used in |
|---|---|---|---|---|
| | | | | |

A 6 mm Ø × 2 mm neodymium disc takes a 6.3 Ø × 2.2 mm pocket in a base, a hand press fit with no
glue (print-geometry.md, "Magnet pockets").

## Springs

| Type | OD × free length (mm) | Count | Source |
|---|---|---|---|
| | | | |

An assortment case usually gives only outside diameter and free length: no wire diameter, inside
diameter, spring rate or solid height. Measure with calipers before designing a tight fit.

### Designing with them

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

## Bearings

| Item | Size | Count | Source |
|---|---|---|---|
| | | | |

A 608ZZ (8 mm bore × 22 mm OD × 7 mm wide) takes a printed seat of 22.1–22.2 mm for a press fit
(test first, PLA varies) and a printed axle of 7.8–7.9 mm. Steel weight: about 12 g each, which
is what gives a spinner its momentum.

## Filament (beyond the everyday PLA)

| Filament | Colour | Notes (hardness, temperatures, how it feeds on this printer) |
|---|---|---|
| | | |

Confirm specs against the spool's RFID or slicer profile before printing. What printing TPU has
taught so far (Bambu TPU 90A and 95A HF on an H2C, which feeds TPU from the external spool, not
the AMS):

- Dry before printing and keep below about 20 % RH. Wet TPU strings and bubbles.
- Single material from an external spool means no AMS colour changes in TPU parts.
  Multi-colour means a pause and a manual spool swap.
- For outdoor/sun-exposed parts prefer **black**: the carbon-black pigment
  protects against UV. White TPU yellows and weakens faster in sun.
- Soft TPU stretches over a bar, so an interference fit grips without glue. Make
  short test rings (several bores, told apart by height) before the full part.
  **Measured:** TPU 90A at 0.2 mm layers, a 21.4 mm bore on a 22.08 mm steel bar
  (0.68 mm interference) pushes on by hand and sits snug (scooter grips).
  Full 88 mm-deep grips at 21.4 (0.68) and 21.2 (0.88) both pushed on but slipped
  under a kid's twist, so both were glued. **Glue TPU grips on smooth bars.**
  Hairspray didn't hold; superglue on the bar did (a sleeve stretched over a
  rigid bar barely flexes at the glue line). Interference alone doesn't hold them.
- Infill, walls and squish for soft parts: print-geometry.md, "Soft TPU".

## Not recorded yet

Ask the user, and fill in when known: heat-set inserts, screws and nuts, bearings,
NFC tags, glue, felt or rubber feet, spare magnet sizes, and other filament stock (the
AMS contents can be read live with bambu-studio-ai `bambu.py status`).
