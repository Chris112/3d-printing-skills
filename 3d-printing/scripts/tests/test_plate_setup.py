"""Known-bad test for the plate setup (Shower Hooks v1, 16 Oct 2026): every part written into one object made the
user regroup the project by hand. write_project with objects must give one object per piece, each on its plate,
and plate_check must fail the old one-object form when it holds separate pieces. Run with run.py."""
import json
import re
import tempfile
import zipfile
from pathlib import Path

import manifold3d as m3

from filament_project import write_project
from plate_check import check
from project_template import template


def box(x, y, w=20, d=20, h=5, z=0):
    return m3.Manifold.cube((w, d, h)).translate((x, y, z))


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    template(d / 't.3mf')
    # two hooks (body + liner side by side) on plate 1, two toppers (base + letters on top) on plate 2
    objects = [dict(name='hook A', plate=1, parts=[('hook_A', 3, box(20, 20)), ('liner_A', 1, box(40, 20, 3))]),
               dict(name='hook C', plate=1, parts=[('hook_C', 4, box(120, 20)), ('liner_C', 1, box(140, 20, 3))]),
               dict(name='topper A', plate=2, parts=[('base_A', 2, box(20, 200, 40)), ('letters_A', 3, box(25, 205, 30, 10, 1, 5))]),
               dict(name='topper C', plate=2, parts=[('base_C', 2, box(120, 200, 40)), ('letters_C', 4, box(125, 205, 30, 10, 1, 5))])]
    placed = write_project(d / 't.3mf', d / 'plates.3mf', objects, 'kit', colours=['#F4F2EC', '#000000', '#F330F9', '#FFD00B'])
    assert placed == {'hook A': 1, 'hook C': 1, 'topper A': 2, 'topper C': 2}, placed
    rows, fails = check(d / 'plates.3mf')
    assert not fails, fails
    assert [(r['object'], r['plate'], r['bodies']) for r in rows] == [('hook A', 1, 1), ('hook C', 1, 1), ('topper A', 2, 1), ('topper C', 2, 1)], rows
    with zipfile.ZipFile(d / 'plates.3mf') as z:
        written = json.loads(z.read('Metadata/project_settings.config'))
        assert written['wipe_tower_x'] == ['165', '165']
        # only the slots the parts use (Christmas v1, 5 Nov 2026: the user disliked 15 unused template filaments in every file)
        assert written['filament_colour'] == ['#F4F2EC', '#000000', '#F330F9', '#FFD00B'], written['filament_colour']
        assert written['filament_type'] == ['PLA'] * 4 and written['nozzle_diameter'] == ['0.4', '0.4']
        assert written['nozzle_temperature'] == [str(220 + f) for f in range(4) for _ in range(3)], written['nozzle_temperature']
        assert written['flush_volumes_matrix'] == [str(100 * e + 10 * i + j) for e in range(2) for i in range(4) for j in range(4)]
        # known bad: left 7 long with one filament kept, this list crashed the slicer CLI (cookie cutter, 23 Nov 2026)
        assert written['different_settings_to_system'] == ['process', 'f0', 'f1', 'f2', 'f3', 'printer'], written['different_settings_to_system']
        assert re.findall(r'key="filament_maps" value="([^"]*)"', z.read('Metadata/model_settings.config').decode()) == ['1 1 1 2'] * 2
        assert sorted(n for n in z.namelist() if n.startswith('3D/Objects/')) == [f'3D/Objects/object_{k}.model' for k in range(1, 5)]
        # each plate is named after what is on it, not the template's plate (Christmas v1, 5 Nov 2026: 'Haunted House' on Santa)
        names = re.findall(r'key="plater_name" value="([^"]*)"', z.read('Metadata/model_settings.config').decode())
        assert names == ['hook A, hook C', 'topper A, topper C'], names
    # five plates: three columns, a second row below
    five = [dict(name=f'o{k}', plate=k, parts=[(f'p{k}', 1, box(50, 50))]) for k in range(1, 6)]
    write_project(d / 't.3mf', d / 'five.3mf', five, 'five')
    rows, fails = check(d / 'five.3mf')
    assert not fails and [r['plate'] for r in rows] == [1, 2, 3, 4, 5], (rows, fails)
    try:     # a part on slot 6 of a 5-filament template is refused
        write_project(d / 't.3mf', d / 'bad.3mf', [dict(name='x', plate=1, parts=[('x', 6, box(0, 0))])], 'x')
        raise AssertionError('slot 6 accepted')
    except ValueError:
        pass
    # known bad: the old one-object form with every part in it
    flat = [p for o in objects for p in o['parts']]
    write_project(d / 't.3mf', d / 'flat.3mf', flat, 'kit')
    rows, fails = check(d / 'flat.3mf')
    assert len(rows) == 1 and rows[0]['bodies'] == 4 and fails, rows
    # a shell too small to print (here a 0.05 mm cube) beside a piece is not a second piece; two real
    # pieces still fail (Kirby Containers: unions of colour parts leave zero-volume shells on shared faces)
    speck = [dict(name='speck', plate=1, parts=[('body', 1, box(50, 50)), ('dot', 2, box(80, 80, 0.05, 0.05, 0.05))])]
    write_project(d / 't.3mf', d / 'speck.3mf', speck, 'speck')
    rows, fails = check(d / 'speck.3mf')
    assert not fails and rows[0]['bodies'] == 1 and rows[0]['shards'] == 1, (rows, fails)
    two = [dict(name='two', plate=1, parts=[('body', 1, box(50, 50)), ('dot', 2, box(80, 80, 0.5, 0.5, 0.5))])]
    write_project(d / 't.3mf', d / 'two.3mf', two, 'two')
    rows, fails = check(d / 'two.3mf')
    assert fails and rows[0]['bodies'] == 2, (rows, fails)
print('one object per piece on its plate passes (2 and 5 plates); four pieces in one object fail; a speck is not a piece')
