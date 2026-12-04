# 3D printing profile

Facts about this user that the 3d-printing skill cannot discover: their printer, folders, stock
and standing decisions. The skill reads this file at the start of a job and keeps it current. It
lives outside the skill folder (`~/.3d-printing/profile.md`), so updating the skill never
overwrites it and every agent on this machine reads the same one. Program paths are not recorded
here: the skill finds them each run (`python scripts/run.py --check`).

A value of `not set` has not been asked yet: ask the user, then replace it. If the answer cannot
exist yet, write `pending` and what it waits for.

## Printer and files

| Thing | Value |
|---|---|
| Printer | not set (model, nozzle, layer height, AMS units or hotends, bed size, and the most colours per design: what it prints without purging, or the limit agreed with the user on a single-nozzle printer) |
| Prints folder | not set (full path; one folder per design, versions inside it) |
| Template project | not set (a saved Bambu Studio project for this printer with enough filament slots; setup.md, "A template project") |
| Backup | not set (whether the prints folder is backed up, the command, and whether to run it after each project) |
| Filament stock | not set (the colours and materials the user keeps, so designs aren't limited to what is loaded) |

## Hardware on hand

Check here before choosing a magnet, spring, bearing or insert size, and prefer something on hand
over something that has to be bought. Add what the user mentions, with where the numbers came from
(box label, calipers or an order).

| Item | Size | Count | Source | Used in |
|---|---|---|---|---|
| | | | | |

## Decisions and habits

Things the user has decided once, so they are not asked again (a material for functional parts,
supports, how they like renders shown).

-
