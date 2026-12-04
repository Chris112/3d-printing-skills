"""Known-bad tests for slice_project.py (skill audit, 4 Dec 2026), with a stand-in for Bambu Studio's command
line. Only the first plate's G-code was checked for a prime tower, and an output left in the work folder by an
earlier attempt was accepted when the slicer wrote nothing new. Run with run.py."""
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

here = Path(__file__).parent.parent
SETTINGS = json.dumps({'filament_colour': ['#000000', '#FFFFFF'], 'enable_prime_tower': '1'})
STAND_IN = f'''import json, os, sys, zipfile
from pathlib import Path
args = sys.argv[1:]
out = Path(args[args.index('--outputdir') + 1]); name = args[args.index('--export-3mf') + 1]
towers = os.environ['STAND_IN_TOWERS']        # one character per plate: 1 = tower toolpaths, 0 = none; 'none' writes nothing
if towers != 'none':
    with zipfile.ZipFile(out / name, 'w') as z:
        z.writestr('Metadata/project_settings.config', {SETTINGS!r})
        for plate, tower in enumerate(towers, 1):
            z.writestr(f'Metadata/plate_{{plate}}.gcode', 'T0\\nG1 X1 E1\\nT1\\nG1 X2 E1\\n' + ('; FEATURE: Prime tower\\n' if tower == '1' else ''))
    (out / 'result.json').write_text(json.dumps({{'sliced_plates': [{{'id': p}} for p in range(1, len(towers) + 1)]}}))
'''


def stand_in(folder):
    """An executable that runs the stand-in script, as BAMBU_STUDIO_CLI must name one file."""
    script = folder / 'stand_in.py'; script.write_text(STAND_IN)
    if os.name == 'nt':
        exe = folder / 'studio.cmd'; exe.write_text(f'@"{sys.executable}" "{script}" %*\n')
    else:
        exe = folder / 'studio'; exe.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n'); exe.chmod(0o755)
    return exe


def slice_project(folder, towers):
    folder.mkdir(exist_ok=True)
    env = dict(os.environ, BAMBU_STUDIO_CLI=str(stand_in(folder)), STAND_IN_TOWERS=towers)
    return subprocess.run([sys.executable, str(here / 'slice_project.py'), str(folder / 'in.3mf'), str(folder / 'out.3mf'),
                           '--workdir', str(folder / 'work')], env=env, capture_output=True, encoding='utf-8', errors='replace')


with tempfile.TemporaryDirectory() as d:
    d = Path(d).resolve()
    done = slice_project(d / 'good', '11')
    assert done.returncode == 0 and (d / 'good/out.3mf').exists(), done.stdout + done.stderr

    # known bad: the second plate prints two filaments with no prime tower
    done = slice_project(d / 'plate2', '10')
    assert done.returncode != 0 and 'plate_2' in done.stderr, done.stdout + done.stderr
    assert not (d / 'plate2/out.3mf').exists()

    # known bad: the slicer writes nothing, and a good output from an earlier attempt is still in the work folder
    work = d / 'old/work'; work.mkdir(parents=True)
    with zipfile.ZipFile(work / 'out.3mf', 'w') as z:
        z.writestr('Metadata/project_settings.config', SETTINGS)
        z.writestr('Metadata/plate_1.gcode', 'T0\nG1 X1 E1\n')
    (work / 'result.json').write_text('{"sliced_plates": [{"id": 1}]}')
    done = slice_project(d / 'old', 'none')
    assert done.returncode != 0 and not (d / 'old/out.3mf').exists(), done.stdout + done.stderr
print('PASS: every plate is checked for its prime tower, and an earlier attempt\'s output is never taken for this one\'s')
