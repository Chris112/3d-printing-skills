# Tool gotchas and working conventions

What applies on any machine. The user's own facts (printer, folders, stock, decisions) are in
their profile, `~/.3d-printing/profile.md`; installing tools is in [setup.md](setup.md).

## Tools and gotchas

| Need | Do this |
|---|---|
| See which tools were found | `python scripts/run.py --check`. A program installed somewhere unusual: add `NAME=path` to `~/.3d-printing/tools.env` (the names are in `scripts/tools.py`) |
| Run the checkers' tests | `python scripts/run.py --tests` |
| Slice | `slice_project.py` / `slice_with_pause.py` via `run.py`. Keep input and output on a local drive: network paths make the slicer slow and fragile. A failed slice keeps its work folder and names it. Trust the exit code and `result.json`, not the slicer's error output: with no display it logs a failed window and still slices |
| Bambu Studio's command line | `--slice 0 --outputdir <dir> --export-3mf out.3mf in.3mf` writes `result.json`; exit 0 = OK; `error_string` explains failures |
| Slicing a project 3MF | **don't** pass `--load-settings`/`--load-filaments` to the command line with a project 3MF: that once ran Bambu Studio to 21 GB and left an "Out of Memory" window on the desktop. If a run times out, list the Bambu Studio processes (`tasklist` on Windows, `pgrep -fl -i bambu` elsewhere) and stop only the one you started: the user's own window is usually open too |
| A file Bambu Studio rejects | open the hand-over file in the app and look for an error window: "Bambu Studio error" means it was rejected |
| Fonts for text geometry | `fontTools` is in the Python environment. Fonts are in `C:\Windows\Fonts` and `%LOCALAPPDATA%\Microsoft\Windows\Fonts` (Windows), `/Library/Fonts` and `~/Library/Fonts` (macOS), or listed by `fc-list` (Linux). Blender's text size is not the font's em: Lilita One at Blender size 22 = 19.25 mm em (factor 0.875, measured) |
| Long jobs | a critique pack with close-ups, or a full rebuild, takes 1-10 minutes: run it in the background or give the command a longer timeout |
| A delivered print file | the user re-saves projects in Bambu Studio, often without slicing. Check for `Metadata/plate_1.gcode` before treating a file as sliced evidence; re-slice a copy if it's missing |
| Editing this skill | other sessions may edit the same files. Re-read a file right before patching it rather than reusing an old read |

## Working conventions

- **Versions** follow SKILL.md, "Versions and files". Printed test pieces don't freeze a
  version. Keep printed versions untouched. Park good-but-behind designs in the prints folder's
  `Archive/`. Ask before deleting a failed experiment; with a yes it goes to the system's bin (so it
  can be recovered), not into a `_superseded/` folder.
- **Project notes:** each design's folder has a `README.md` with its layout, decisions and
  gotchas. Read it before touching that project.
- Put a `PRINT_README.txt` in every deliverable folder covering files, settings,
  pauses, what was verified, and what wasn't physically tested. Its first line is
  `SUPPORTS OFF` for a design built to print without them.
- Show renders and comparison images as soon as they exist (a design drawn from a reference or
  character art: as soon as its critique has run, critique.md): save the image next to the design
  and open it in the user's image viewer (`start ""` on Windows, `open` on macOS, `xdg-open` on
  Linux, each followed by the file).
- The user starts prints. Open the file in Bambu Studio for them; never claim a
  print has started.
