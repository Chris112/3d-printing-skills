# This machine's setup

Facts about the user's own machine, printer and habits. A row that says `not set` has not been
filled in yet: follow [setup.md](setup.md) with the user, then replace it. Keep this file current
when a path, a version or a habit changes.

| Thing | Where / how |
|---|---|
| Python environment | `not set` (default `~/.3d-printing/venv`; `bash scripts/run.sh <script.py> args` uses it for every skill script; `THREED_PYTHON` overrides the interpreter) |
| Bambu Studio CLI | `not set` (default `C:\Program Files\Bambu Studio\bambu-studio.exe`; `BAMBU_STUDIO_CLI` overrides). `--slice 0 --outputdir <dir> --export-3mf out.3mf in.3mf` writes `result.json`; exit 0 = OK; `error_string` explains failures |
| bambu-studio-ai skill | `not set` (default beside this skill; `BAMBU_STUDIO_AI` overrides). Run its scripts with `bash scripts/run.sh <path to its script.py>` |
| Blender | `not set` (`bash scripts/blender.sh <script.py> args` runs it headless and takes skill-script names or project-script paths; `THREED_BLENDER` overrides the executable). Check `--version` |
| OpenSCAD | `not set` (the nightly build; use `openscad.com` for CLI output, with `--backend=manifold`). Check `--version` rather than assuming |
| Printer | `not set`: model, nozzle, layer height, AMS units or hotends, the most colours it prints without purging (setup.md, "The user's printer") |
| Prints folder | `not set`: one folder per design, versions inside it. `Archive/` holds parked designs |
| Project notes | `README.md` in each design's folder: layout, decisions, gotchas, published listings. Read it before touching that project |
| Template for a plate-ready project | `not set`: the user's saved project for their printer with at least as many filament slots as the design uses (setup.md, "A template project"); `write_project` sets only the slot colours |
| Backup | `not set`: ask whether the prints folder is backed up, how, and whether to run it after each project |
| Filament stock | `not set`: ask which colours and materials the user keeps, so designs aren't limited to what is loaded |
| Publishing characters | `not set`: ask once whether the user publishes licensed characters and on what terms (makerworld-upload.md, step 2) |

## Tools and gotchas

| Need | Do this |
|---|---|
| Run the checkers' tests | `bash scripts/run_tests.sh` |
| Slice | `slice_project.py` / `slice_with_pause.py` via `run.sh`. Keep input and output on a local drive: network paths make the slicer slow and fragile. A failed slice keeps its work folder and names it |
| Slicing a project 3MF | **don't** pass `--load-settings`/`--load-filaments` to the CLI with a project 3MF: that once ran Bambu Studio to 21 GB and left an "Out of Memory" window on the desktop. If a CLI run times out, check `tasklist \| grep -i bambu-studio` and kill only the process you started (the user's GUI is usually open too) |
| A file Bambu Studio rejects | open the hand-over file in the GUI and read the window titles: a "Bambu Studio error" window means it was rejected |
| Fonts for text geometry | `fontTools` is in the Python environment. Windows fonts are in `C:\Windows\Fonts`, ones the user installed in `%LOCALAPPDATA%\Microsoft\Windows\Fonts`. Blender's text size is not the font's em: Lilita One at Blender size 22 = 19.25 mm em (factor 0.875, measured) |
| Long jobs | a critique pack with close-ups, or a full rebuild, takes 1-10 minutes: run it in the background or give the command a longer timeout |
| A delivered print file | the user re-saves projects in Bambu Studio, often without slicing. Check for `Metadata/plate_1.gcode` before treating a file as sliced evidence; re-slice a copy if it's missing |
| Git Bash and `/` arguments | Git Bash rewrites an argument that starts with `/` into a Windows path. Write a Windows switch as `//FI`, and pass paths as `/c/...` or `C:/...` |
| Editing this skill | other sessions may edit the same files. Re-read a file right before patching it rather than reusing an old read |

## Working conventions

- **Versions** follow SKILL.md, "Versions and files". Printed test pieces don't freeze a
  version. Keep printed versions untouched. Park good-but-behind designs in `Archive/`. Failed
  experiments are deleted (to the Recycle Bin), not kept in a `_superseded/` folder.
- Put a `PRINT_README.txt` in every deliverable folder covering files, settings,
  pauses, what was verified, and what wasn't physically tested. Its first line is
  `SUPPORTS OFF` for a design built to print without them.
- Show renders and comparison images as soon as they exist: save the image next to the design
  and open it with `explorer.exe <file>` (run from its folder).
- The user starts prints. Open the file in Bambu Studio for them; never claim a
  print has started.
