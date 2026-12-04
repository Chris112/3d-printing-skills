"""Known-bad checks for gcode_witness.py; run with the skill's run.py."""
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

here = Path(__file__).parent.parent
YELLOW, BLACK = '#FFD21F', '#1C1C1E'


def project(path, layers, tower=True, bed=(330, 320)):
    """layers: [(z, slot[, y])] each printing a 10 mm line at y (default 100); plus a tower at y 280, on a bed of this size."""
    g = ['M83']
    for z, slot, *y in layers:
        y = y[0] if y else 100
        g += [f'; Z_HEIGHT: {z}', f'T{slot - 1}', '; FEATURE: Outer wall', f'G1 X95 Y{y}', f'G1 X105 Y{y} E0.5']
        if tower:
            g += ['; FEATURE: Prime tower', 'G1 X150 Y280', 'G1 X170 Y280 E0.5']
    settings = {'filament_colour': [BLACK, YELLOW], 'enable_prime_tower': '1' if tower else '0', 'initial_layer_print_height': '0.2',
                'printable_area': ['0x0', f'{bed[0]}x0', f'{bed[0]}x{bed[1]}', f'0x{bed[1]}']}
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('Metadata/project_settings.config', json.dumps(settings))
        z.writestr('Metadata/plate_1.gcode', '\n'.join(g) + '\n')


def run(file, witness, *extra):
    w = file.with_suffix('.json'); w.write_text(json.dumps([witness]))
    return subprocess.run([sys.executable, str(here / 'gcode_witness.py'), str(file), str(w), *extra], capture_output=True, text=True)


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    yellow = {'label': 'eye', 'bed_xy': [100, 100], 'only': YELLOW, 'top_mm': 1.0}
    project(d / 'solid.3mf', [(z / 10, 2) for z in range(2, 11, 2)] + [(1.2, 1, 120)])   # yellow column; black 20 mm away
    project(d / 'buried.3mf', [(.2, 1), (.4, 1), (.6, 2), (.8, 2), (1.0, 2)])       # black under a thin yellow skin
    project(d / 'no_tower.3mf', [(z / 10, 2) for z in range(2, 11, 2)] + [(1.2, 1, 120)], tower=False)
    ok = run(d / 'solid.3mf', yellow)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    buried = run(d / 'buried.3mf', yellow)
    assert buried.returncode == 1 and 'FAIL  eye' in buried.stdout, 'black buried under yellow must fail\n' + buried.stdout
    # A narrow stroke's first layer runs 0.4 mm off the witness: found only with a wider first-layer radius.
    project(d / 'offset_first.3mf', [(.2, 2, 100.4)] + [(z / 10, 2) for z in range(4, 11, 2)] + [(1.2, 1, 120)])
    strict = run(d / 'offset_first.3mf', yellow)
    assert strict.returncode == 1, 'first layer 0.4 mm away must fail at the default radius\n' + strict.stdout
    relaxed = run(d / 'offset_first.3mf', yellow, '--first-radius', '0.5')
    assert relaxed.returncode == 0, relaxed.stdout + relaxed.stderr
    no_tower = run(d / 'no_tower.3mf', yellow)
    assert no_tower.returncode == 1 and 'FAIL  prime tower' in no_tower.stdout, 'two filaments without a tower must fail\n' + no_tower.stdout
    # known bad: a tower at y 280 is off a 256 mm bed; it passed while the tower area defaulted to one printer's bed
    project(d / 'small_bed.3mf', [(z / 10, 2) for z in range(2, 11, 2)] + [(1.2, 1, 120)], bed=(256, 256))
    off_bed = run(d / 'small_bed.3mf', yellow)
    assert off_bed.returncode == 1 and 'FAIL  prime tower' in off_bed.stdout, 'a tower outside the project\'s printable area must fail\n' + off_bed.stdout
    given = run(d / 'small_bed.3mf', yellow, '--tower-area', '0', '330', '0', '320')
    assert given.returncode == 0, given.stdout + given.stderr
print('test_gcode_witness OK')
