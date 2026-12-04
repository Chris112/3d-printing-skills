"""Behavioural checks for tools.py: what the user sets wins, the newest install is picked, and both
environment layouts and a Linux AppImage are found. Run with run.py."""
from pathlib import Path
import os
import tempfile

import tools


def touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('')
    return path


for name in ('THREED_PYTHON', 'THREED_BLENDER', 'BAMBU_STUDIO_CLI', 'BAMBU_STUDIO_AI'):
    os.environ.pop(name, None)
os.environ['PATH'] = ''                      # nothing on PATH: only the fake folders below can be found
with tempfile.TemporaryDirectory() as d:
    home = Path(d).resolve()
    tools.USER, tools.STATE, tools.SKILL = home, home / '.3d-printing', home / 'skills' / '3d-printing'
    assert tools.python_env() is None and tools.bambu_studio_ai() is None

    # the environment is found in either layout
    posix = touch(tools.STATE / 'venv' / 'bin' / 'python')
    assert tools.python_env() == str(posix)
    windows = touch(tools.STATE / 'venv' / 'Scripts' / 'python.exe')
    assert tools.python_env() == str(windows)

    # tools.env beats discovery, the environment variable beats tools.env, other lines are ignored
    mine = touch(home / 'my blender' / 'blender')
    (tools.STATE / 'tools.env').write_text(f'# comment\nTHREED_BLENDER = "{mine}"\nOTHER=x\n', encoding='utf-8')
    assert tools.blender() == str(mine), tools.blender()
    assert tools.blender_command('s.py', ['a', 1])[-5:] == ['--python', 's.py', '--', 'a', '1']
    os.environ['THREED_BLENDER'] = 'from-the-environment'
    assert tools.blender() == 'from-the-environment'
    del os.environ['THREED_BLENDER']
    (tools.STATE / 'tools.env').unlink()

    # Windows: the newest Blender folder wins, by number and not by text order
    os.environ['PROGRAMFILES'] = str(home / 'pf')
    tools.SYSTEM = 'Windows'
    for version in ('4.9', '4.10', '5.2'):
        touch(home / 'pf' / 'Blender Foundation' / f'Blender {version}' / 'blender.exe')
    assert 'Blender 5.2' in tools.blender(), tools.blender()
    (home / 'pf' / 'Blender Foundation' / 'Blender 5.2' / 'blender.exe').unlink()
    assert 'Blender 4.10' in tools.blender(), tools.blender()
    assert tools.bambu_studio() is None
    exe = touch(home / 'pf' / 'Bambu Studio' / 'bambu-studio.exe')
    assert tools.bambu_studio() == [str(exe)]

    # Linux: no Windows folders are read; Blender from Snap and an AppImage in ~/Applications are found, the newest first
    # known bad: the real /snap/bin/blender was read here, so the test failed on a machine with Blender from Snap
    tools.SYSTEM, tools.SNAP_BLENDER = 'Linux', home / 'snap' / 'bin' / 'blender'
    assert tools.blender() is None and tools.bambu_studio() is None
    touch(tools.SNAP_BLENDER)
    assert tools.blender() == str(tools.SNAP_BLENDER), tools.blender()
    touch(home / 'Applications' / 'Bambu_Studio_linux_ubuntu-v02.08.04.57.AppImage')
    touch(home / 'Applications' / 'BambuStudio_ubu26-v02.09.01.70-20261103000000.AppImage')   # newer Ubuntu, older version
    image = touch(home / 'Applications' / 'BambuStudio_ubu24-v02.09.02.62-20261124164959.AppImage')
    assert tools.bambu_studio() == [str(image)], tools.bambu_studio()

    # the Bambu skill is found beside this skill, and only when it holds slice.py
    (tools.SKILL.parent / 'bambu-studio-ai').mkdir(parents=True)
    assert tools.bambu_studio_ai() is None
    touch(tools.SKILL.parent / 'bambu-studio-ai' / 'scripts' / 'slice.py')
    assert tools.bambu_studio_ai() == tools.SKILL.parent / 'bambu-studio-ai'

    names = [row[0] for row in tools.report()]
    assert names[0] == 'Python environment' and 'Profile' in names
print('tools: overrides, newest install, both environment layouts, AppImage and sibling skill PASS')
