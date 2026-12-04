# First-time setup (Windows)

Read this when `local-setup.md` still has `not set` rows, when a script says a tool is missing, or
when the user asks to set the skill up. Work through it with the user: run each check, install
only what fails and what their routes need, then record the result in `local-setup.md`. Ask before
installing anything; installers raise a Windows prompt the user has to accept.

Commands here are for Claude Code's Bash tool, which on Windows is Git Bash: paths are written
`/c/Users/...` and `$HOME` is `C:\Users\<name>`. Run them from the skill folder.

## Contents
- What the skill needs
- Check what is installed
- Install what is missing
- The Python environment
- The bambu-studio-ai skill
- A template project from the user's printer
- The user's printer
- Record it

## What the skill needs

| Tool | Needed for | Tested with |
|---|---|---|
| Git for Windows | Git Bash, which runs `scripts/run.sh` and `scripts/blender.sh` | bash 5.2 |
| Python, 64-bit | every script | 3.12 |
| The skill's Python environment | trimesh, manifold3d, numpy, scipy, Pillow (`requirements.txt`) | the versions noted in `requirements.txt` |
| Bambu Studio | the slicing checks (`rebuild.py`, `slice_project.py`), opening the hand-over file | 2.9.2 |
| print-critique skill | step 5 of SKILL.md | shipped with this skill |
| bambu-studio-ai skill | plain parametric solids, slicing an STL (`slice_with_pause.py`), opening files, printer status | 2.0.0 |
| Blender | the Blender route, and close-up renders in critique packs (`critique_pack.py --no-closeups` goes without) | 5.2 LTS |
| OpenSCAD nightly | only the OpenSCAD / MakerWorld Customizer route. The 2021.01 stable release has no Manifold backend | 2026.10.05 |

Everything above the Blender row is needed for the multi-colour relief route. Install Blender and
OpenSCAD when the user first needs them.

## Check what is installed

```bash
bash --version | head -1
py -3 --version            # must print a version; "Unable to create process" means a stale install
ls "/c/Program Files/Bambu Studio/bambu-studio.exe"
ls -d "/c/Program Files/Blender Foundation"/Blender*/blender.exe
ls "/c/Program Files/OpenSCAD (Nightly)/openscad.com"
ls "$HOME/.claude/skills"  # expect 3d-printing, print-critique, bambu-studio-ai
ls "$HOME/.3d-printing/venv/Scripts/python.exe"
```

A program installed somewhere else is fine: record its path in `local-setup.md` and set the
override (`THREED_PYTHON`, `THREED_BLENDER`, `BAMBU_STUDIO_CLI`, `BAMBU_STUDIO_AI`) in the
user's environment.

## Install what is missing

Package names checked against winget on 4 December 2026:

```bash
winget install -e --id Git.Git
winget install -e --id Python.Python.3.12
winget install -e --id Bambulab.Bambustudio
winget install -e --id BlenderFoundation.Blender
winget install -e --id OpenSCAD.OpenSCAD.Nightly
```

A new program is on `PATH` only in a new shell, so after an install ask the user to restart
Claude Code, or call the program by its full path. Have the user open Bambu Studio once and pick
their printer in its first-run wizard, so they can save the template project below.

## The Python environment

```bash
py -3 -m venv "$HOME/.3d-printing/venv"
"$HOME/.3d-printing/venv/Scripts/python.exe" -m pip install -r requirements.txt
bash scripts/run_tests.sh
```

*Done when* `run_tests.sh` prints 13 `PASS` lines and no `FAIL`. `run.sh` uses that environment
for every script and puts the skill's `scripts/` on the import path. A design needs another
package (a font or image library): install it into the same environment and add it to the table in
`local-setup.md`.

## The bambu-studio-ai skill

A separate, third-party skill (github.com/heyixuan2/bambu-studio-ai). Put it beside this one, so
`slice_with_pause.py` finds it, and give it the same Python environment:

```bash
git clone https://github.com/heyixuan2/bambu-studio-ai "$HOME/.claude/skills/bambu-studio-ai"
"$HOME/.3d-printing/venv/Scripts/python.exe" -m pip install -r "$HOME/.claude/skills/bambu-studio-ai/requirements.txt"
bash scripts/run.sh "$HOME/.claude/skills/bambu-studio-ai/scripts/doctor.py"
```

Then follow that skill's own SKILL.md to set the printer model, and LAN status if the user wants
it. The two skills answer the same kind of request. This one owns design as code (fitted parts,
multi-colour relief, anything copied from a reference); bambu-studio-ai finds, generates, slices,
opens and monitors.

Its `parametric.py` leaves round shapes to manifold3d's default resolution, which is coarse (36
sides at a 10 mm radius) and shows as facets on a print. Either pass `--segments` for each part, or
add one line after the script's manifold3d import so automatic circles stay within 0.003 mm of
true: `m3d.set_min_circular_angle(0.5); m3d.set_min_circular_edge_length(0.12)`. A reinstall of
that skill loses the edit, so note it in `local-setup.md`.

## A template project from the user's printer

The multi-colour route writes its parts into a copy of a Bambu Studio project, and takes the
printer, process and filament settings from it (`filament_project.write_project`). Ask the user to
make one:

1. In Bambu Studio, choose their printer, a 0.4 mm nozzle and the 0.20 mm process.
2. Add filament slots until there are as many as the most colours they expect to print, all PLA.
3. Turn the prime tower on, then File > Save Project As, for example
   `<prints folder>\templates\<printer>_PLA_7slot.3mf`.

Record the path in `local-setup.md`. The first design's `rebuild.py` run then proves the chain from
Python through Bambu Studio on this machine.

## The user's printer

The skill was written on a Bambu Lab H2C (0.4 mm nozzle, 0.2 mm layers, PLA, seven hotends).
Ask which printer the user has and record it. On another printer these still say H2C:

| Where | What it assumes | On another printer |
|---|---|---|
| `rebuild.py` and the references | print files are named `<name>_H2C.3mf` | the name is only a label; the settings come from the template |
| `gcode_witness.py --tower-area` | default `25 325 0 320`, the H2C's multi-colour area | pass the printer's printable area (bed sizes are in verification.md) when the tower check matters |
| `slice_with_pause.py --printer` | default `H2C` | pass the user's model |
| concept-gallery.md, "Before drawing" | at most 7 colours, one per hotend | one AMS holds 4, and on a single-nozzle printer every colour change purges; agree a limit with the user |
| ironing.md | defaults read from the H2C 0.20 mm profile | read the user's profile before quoting numbers |
| makerworld-upload.md, "Print files to make" | the H2C file is the standard and other printers get editions | the user's own printer's file is the standard |
| painted-face-route.md | swapping H2C settings into an A1 project | only applies when the printer is not the template's |

Fit clearances, feature sizes and the checks themselves do not depend on the printer model, but
they were measured at 0.4 mm / 0.2 mm; a different nozzle or layer height needs its own test piece
(print-geometry.md, "Test pieces").

## Record it

Fill every `not set` row of `local-setup.md`: the paths found above, the printer, the prints
folder, the template project, and the user's answers on backup,
filament stock and publishing characters. `hardware-inventory.md` starts empty: add magnets,
springs, inserts and filament as the user mentions them.
