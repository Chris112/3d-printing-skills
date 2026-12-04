# Installing the tools on Linux

Part of [setup.md](setup.md). The script tests, the Python builds and headless Blender are tested
on Ubuntu. Slicing through Bambu Studio on Linux is described from Bambu Studio's own sources and
is the least proven step: the first `rebuild.py` or `slice_project.py` run is the test. If it
fails, say so to the user and record what fixed it.

**Python 3.12** with its `venv` module. Ubuntu 24.04 has it (`sudo apt install python3.12
python3.12-venv`); on 22.04 and other distributions whose own Python is older or newer, use a
version manager (`uv python install 3.12`, pyenv). Start the environment setup with that Python.

**WSL** counts as Linux here. A Bambu Studio installed on the Windows side is not used: the
scripts would hand it Linux paths. Install the Linux build below, or run the agent on Windows.

**Blender:** the official archive from blender.org unpacked anywhere with `blender` on `PATH`,
or `sudo snap install blender --classic`.

**Bambu Studio** ships for Linux in two forms (checked 4 December 2026, version 2.9.2):

| Form | Get it | Notes |
|---|---|---|
| AppImage | github.com/bambulab/BambuStudio/releases: `BambuStudio_ubu24-...AppImage` (Ubuntu 24.04) or `ubu22` (22.04) | save it in `~/Applications` or `~/.local/bin` and `chmod +x` it; the scripts find the newest one there |
| Flatpak | `flatpak install flathub com.bambulab.BambuStudio` | its sandbox sees only the home folder and `/media`, so keep designs under the home folder |

- **No FUSE** (containers, some servers): an AppImage cannot mount itself. Set
  `APPIMAGE_EXTRACT_AND_RUN=1` in the environment the agent runs in.
- **No display.** Slicing works without one: Bambu Studio logs "Failed to create GLFW window",
  slices, and exits 0. The plate thumbnails are missing from that file, which only matters for a
  file the user opens. The scripts already judge by the exit code and `result.json`.
- **Missing libraries.** The program links GTK, WebKit and GStreamer even for command-line use. If
  it fails to start, run it once by hand and install the libraries it names.
- **Somewhere else:** put `BAMBU_STUDIO_CLI=<path>` in `~/.3d-printing/tools.env`.
