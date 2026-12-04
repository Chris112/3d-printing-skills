# First-time setup

Read this when the user's profile (`~/.3d-printing/profile.md`) is missing, when a script says a
tool is missing, or when the user asks to set the skill up. Work through it with the user: run the
check, install only what is missing and what their routes need, then write the profile. Ask before
installing anything, the Python packages included.

Commands are run from the skill's folder. `python` means any Python 3.10 or later: `python3` on
macOS and Linux, `python` or `py` on Windows. The one exception is `--setup-python`, which builds
the environment from the Python that starts it: start that with Python 3.12.

*Done when* `--check` finds the Python environment and the profile, the tests pass, and the user
has been told what is still `NOT FOUND`, what that blocks and how to install it.

## Contents
- What the skill needs
- Check what is installed
- Install what is missing
- The Python environment
- The bambu-studio-ai skill
- A template project from the user's printer
- The user's printer
- The profile

## What the skill needs

| Tool | Needed for | Tested with |
|---|---|---|
| Python, 64-bit | every script | 3.12 |
| The skill's Python environment | trimesh, manifold3d, numpy, scipy, Pillow and the rest of `requirements.txt` | the versions noted in `requirements.txt` |
| Bambu Studio | the slicing checks (`rebuild.py`, `slice_project.py`), opening the hand-over file | 2.9.2 |
| Blender | the Blender route, and close-up renders in critique packs (`critique_pack.py --no-closeups` goes without) | 5.2 LTS |
| bambu-studio-ai skill | plain parametric solids, slicing an STL (`slice_with_pause.py`), opening files, printer status | 2.0.0 |
| An agent that reads images, ideally with subagents | the critique (critique.md) | |

The multi-colour relief route needs the first three rows. Blender and the bambu-studio-ai skill
can wait until the user first needs them.

## Check what is installed

```
python scripts/run.py --check
```

It prints one line per tool with the path it found, or `NOT FOUND` and what needs that tool. It
exits 0 when the Python environment is complete, whatever else is missing, and it does not start
the programs or read their versions: run `blender --version` to compare with the table. Before
the environment exists its row reads `NOT FOUND`; that says nothing about whether Python 3.12 is
installed. It looks every time it runs (the environment variable, `~/.3d-printing/tools.env`, `PATH`, then the
usual install places), so nothing about tool paths needs recording. A program installed somewhere
it does not look: add a line to `~/.3d-printing/tools.env`, for example
`BAMBU_STUDIO_CLI=/opt/bambu/BambuStudio.AppImage`. The names are `THREED_PYTHON`,
`THREED_BLENDER`, `BAMBU_STUDIO_CLI` and `BAMBU_STUDIO_AI`.

## Install what is missing

The commands differ by system. Read the one page that applies:

- Windows: [setup-windows.md](setup-windows.md)
- macOS: [setup-macos.md](setup-macos.md)
- Linux: [setup-linux.md](setup-linux.md)

Have the user open Bambu Studio once and pick their printer in its first-run wizard, so they can
save the template project below. Use Bambu Studio 2.9.2 or later: earlier versions can hang when
the command line finishes a slice.

## The Python environment

Start the first command with Python 3.12, the tested version (`python3.12`, `py -3.12`, or its
full path when it is not on `PATH`; a version manager such as `uv python find 3.12` or `pyenv`
can say where it is). The newest Python may not have builds of every package yet.

```
python3.12 scripts/run.py --setup-python
python scripts/run.py --tests
```

The first creates `~/.3d-printing/venv`, installs `requirements.txt` (and the bambu-studio-ai
skill's, once that skill is installed) and ends with the check. Run it again after installing that
skill or updating this one. *Done when* `--tests` prints only `PASS` lines. A design needs another
package (a font or image library): install it into the same environment with its `python -m pip`.

## The bambu-studio-ai skill

A separate, third-party skill (github.com/heyixuan2/bambu-studio-ai). Put it in the same skills
folder as this one, so the scripts find it:

```
git clone --branch v2.0.0 --depth 1 https://github.com/heyixuan2/bambu-studio-ai <skills folder>/bambu-studio-ai
python scripts/run.py --setup-python
python scripts/run.py <skills folder>/bambu-studio-ai/scripts/doctor.py
```

v2.0.0 is the release this skill was tested with. Then follow that skill's own SKILL.md to set the printer model, and LAN status if the user wants
it. The two skills answer the same kind of request. This one owns design as code (fitted parts,
multi-colour relief, anything copied from a reference); bambu-studio-ai finds, generates, slices,
opens and monitors.

Its `parametric.py` leaves round shapes to manifold3d's default resolution, which is coarse (36
sides at a 10 mm radius) and shows as facets on a print: pass `--segments` for each round part.
Only when the user asks for a lasting fix, add one line after that script's manifold3d import so
automatic circles stay within 0.003 mm of true:
`m3d.set_min_circular_angle(0.5); m3d.set_min_circular_edge_length(0.12)`. A reinstall of that
skill loses the edit, so note it in the profile.

## A template project from the user's printer

Every hand-over project is written into a copy of a Bambu Studio project the user saved, and takes
the printer, process and filament settings from it (`filament_project.write_project`). Ask the user
to make one for multi-colour work:

1. In Bambu Studio, choose their printer, a 0.4 mm nozzle and the 0.20 mm process.
2. Add filament slots until there are as many as the most colours they expect to print, all PLA.
3. Turn the prime tower on, then File > Save Project As, for example
   `<prints folder>/templates/<printer>_PLA_<slots>slot.3mf`.

A single-material part (a box, a bracket) uses a template of its own: one slot in the material the
user chose for it, no prime tower, saved the same way when they first need one.

Record each path in the profile. The first design's `rebuild.py` run then proves the chain from
Python through Bambu Studio on this machine.

## The user's printer

The skill was written on a Bambu Lab H2C (0.4 mm nozzle, 0.2 mm layers, PLA, seven hotends).
Ask which printer the user has and record it. On another printer these still say H2C:

| Where | What it assumes | On another printer |
|---|---|---|
| `rebuild.py` and the references | print files are named `<name>_H2C.3mf` | the name is only a label; the settings come from the template |
| `gcode_witness.py --tower-area` | default `25 325 0 320` (X0 X1 Y0 Y1), the H2C's multi-colour area | put the printer's printable area in each relief design's contract as `witnesses.tower_area` (bed sizes are in verification.md; a 256 mm bed is `[0, 256, 0, 256]`); `rebuild.py` passes it on. Record it in the profile's Printer row |
| `slice_with_pause.py --printer` | default `H2C` | pass the user's model |
| concept-gallery.md, "Before drawing" | at most 7 colours, one per hotend | one AMS holds 4, and on a single-nozzle printer every colour change purges; agree a limit with the user |

Fit clearances, feature sizes and the checks themselves do not depend on the printer model, but
they were measured at 0.4 mm / 0.2 mm; a different nozzle or layer height needs its own test piece
(print-geometry.md, "Test pieces").

## The profile

Copy `assets/profile-template.md` to `~/.3d-printing/profile.md` and fill in every `not set` row
with the user: the printer, the prints folder (as a full path; create it if it does not exist),
the template project, and their answer on filament stock. A value that cannot exist
yet (a template before Bambu Studio is installed) is recorded as pending, with what it waits for. Add magnets, springs, inserts and special filament to "Hardware on hand" as the
user mentions them, and standing decisions to "Decisions and habits". The file belongs to the user
and is never part of the skill, so a skill update leaves it alone.
