"""Find the programs the skill runs, on Windows, macOS and Linux.

Nothing is stored: every call looks again, so a moved or upgraded program is found without editing
anything. For each tool the order is its environment variable, the same name in
~/.3d-printing/tools.env (one NAME=path per line, for a program installed somewhere unusual), PATH,
then the usual install places for this OS.

    python scripts/run.py --check      what was found on this machine

| Tool | Variable |
|---|---|
| the skill's Python environment | THREED_PYTHON |
| Blender | THREED_BLENDER |
| Bambu Studio's command line | BAMBU_STUDIO_CLI |
| the bambu-studio-ai skill folder | BAMBU_STUDIO_AI |

Standard library only: run.py imports this before the skill's Python environment exists.
"""
from pathlib import Path
import os
import platform
import re
import shutil
import subprocess

SYSTEM = platform.system()                 # 'Windows', 'Darwin' or 'Linux'
USER = Path.home()
STATE = USER / '.3d-printing'              # venv/, profile.md and tools.env: the user's, outside the skill
SKILL = Path(__file__).resolve().parents[1]
FLATPAK_ID = 'com.bambulab.BambuStudio'
SNAP_BLENDER = Path('/snap/bin/blender')


def override(name):
    """The user's own path for a tool: the environment variable, else its line in tools.env."""
    if os.environ.get(name):
        return os.environ[name]
    env = STATE / 'tools.env'
    if env.is_file():
        for line in env.read_text(encoding='utf-8').splitlines():
            key, sep, value = line.partition('=')
            if sep and key.strip() == name and value.strip():
                return value.strip().strip('"')
    return None


def newest(paths):
    """Install paths sorted by the version in them, newest first: the last dotted number in the path
    ("Blender 4.10", "...-v02.09.02.62-..."), so 4.10 is newer than 4.9."""
    def version(path):
        dotted = re.findall(r'\d+(?:\.\d+)+', path)
        return [int(n) for n in (dotted[-1].split('.') if dotted else re.findall(r'\d+', path))]
    return sorted(map(str, paths), key=version, reverse=True)


def first_file(candidates):
    return next((str(c) for c in candidates if c and Path(c).is_file()), None)


def program_files():
    return Path(os.environ.get('PROGRAMFILES', r'C:\Program Files'))


def python_env():
    """The interpreter of the skill's Python environment, or None before setup."""
    venv = STATE / 'venv'
    return override('THREED_PYTHON') or first_file([venv / 'Scripts' / 'python.exe', venv / 'bin' / 'python'])


def blender():
    """The Blender executable, or None."""
    usual = {'Windows': newest((program_files() / 'Blender Foundation').glob('Blender*/blender.exe')),
             'Darwin': [base / 'Blender.app/Contents/MacOS/Blender' for base in (Path('/Applications'), USER / 'Applications')],
             'Linux': [SNAP_BLENDER]}
    return override('THREED_BLENDER') or shutil.which('blender') or first_file(usual.get(SYSTEM, []))


def blender_command(script, args=()):
    """The command that runs a script in a fresh headless Blender; args reach it after `--`."""
    exe = blender()
    return exe and [exe, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(script), '--', *map(str, args)]


def bambu_studio():
    """The command (a list) that runs Bambu Studio's command line, or None."""
    own = override('BAMBU_STUDIO_CLI')
    if own:
        return [own]
    if SYSTEM == 'Windows':
        found = first_file([program_files() / 'Bambu Studio' / 'bambu-studio.exe']) or shutil.which('bambu-studio')
    elif SYSTEM == 'Darwin':
        found = first_file(base / 'BambuStudio.app/Contents/MacOS/BambuStudio' for base in (Path('/Applications'), USER / 'Applications'))
    else:
        found = shutil.which('bambu-studio') or shutil.which('BambuStudio') or first_file(newest(
            image for folder in (USER / 'Applications', USER / '.local' / 'bin') for image in folder.glob('Bambu*Studio*.AppImage')))
        if not found and shutil.which('flatpak') and subprocess.run(
                ['flatpak', 'info', FLATPAK_ID], capture_output=True).returncode == 0:
            return ['flatpak', 'run', FLATPAK_ID]
    return [found] if found else None


def bambu_studio_ai():
    """The bambu-studio-ai skill folder: beside this skill, or in a usual skills folder. None if absent."""
    own = override('BAMBU_STUDIO_AI')
    folders = [own] if own else [SKILL.parent / 'bambu-studio-ai', USER / '.claude/skills/bambu-studio-ai',
                                 USER / '.agents/skills/bambu-studio-ai']
    return next((Path(f) for f in folders if (Path(f) / 'scripts' / 'slice.py').is_file()), None)


def report():
    """One line per tool for `run.py --check`: (name, what was found or None, what needs it)."""
    cli = bambu_studio()
    profile = STATE / 'profile.md'
    return [
        ('Python environment', python_env(), 'every script; create it by starting `run.py --setup-python` with Python 3.12'),
        ('Bambu Studio', cli and ' '.join(cli), 'slicing checks, opening the hand-over file'),
        ('bambu-studio-ai skill', bambu_studio_ai(), 'plain parametric solids, slicing an STL, printer status'),
        ('Blender', blender(), 'the Blender route, close-ups in critique packs'),
        ('Profile', profile if profile.is_file() else None, f'the user\'s printer, folders and stock ({profile})'),
    ]
