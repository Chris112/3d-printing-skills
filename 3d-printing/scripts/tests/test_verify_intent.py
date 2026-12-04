"""Behavioural and known-bad checks for verify_intent.py. A design with no opening (a name plate, a plaque)
must be checked on its colours and tower with the opening checks marked not applicable: the check used to
crash on such a contract (KeyError 'flange_thickness_mm', name plate, 4 Dec 2026). A surround still passes
on an exact opening and flange, and fails when material sits inside the opening. Run with run.py."""
import json
import tempfile
from pathlib import Path

import manifold3d as m3

from filament_project import write_project
from project_template import template
from relief_geometry import rr
from verify_intent import verify

CENTRE = (165, 160)


def solid(section, z0, z1):
    return m3.Manifold.extrude(section, z1 - z0).translate((*CENTRE, z0))


def design(folder, fit, parts):
    (folder / 'source').mkdir(parents=True); (folder / 'validation').mkdir()
    (folder / 'source/contract.json').write_text(json.dumps({'name': 'd', 'fit': fit}))
    (folder / 'validation/build.json').write_text(json.dumps({'bed_center_xy_mm': CENTRE}))
    write_project(folder / 't.3mf', folder / 'd.3mf', parts, 'd', tower_xy=(250, 250))
    return verify(folder, folder / 'd.3mf', folder / 'validation/intent.json')


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    for name in ('plate', 'surround', 'intruder'):
        (d / name).mkdir(); template(d / name / 't.3mf')

    # a two-colour plate with no opening: the letters stand on the bed through the plate
    letters = rr(20, 10, 1)
    report = design(d / 'plate', {'height_mm': 3.8},
                    [('black', 1, solid(rr(90, 30, 3) - letters, 0, 3)), ('white', 2, solid(letters, 0, 3.8))])
    assert report['pass'], report['failures']
    assert report['rounded_opening_clearance_pass'] is None and report['flange_pass'] is None, report

    # a surround: a frame round a rounded opening, with a 0.2 mm flange ring inside it
    fit = {'opening_mm': [30, 30, 3], 'flange_inner_mm': [26, 26, 2], 'flange_thickness_mm': 0.2, 'height_mm': 5}
    opening, inner = rr(30, 30, 3), rr(26, 26, 2)
    frame = solid(rr(60, 60, 5) - opening, 0, 5) + solid(opening - inner, 0, 0.2)
    report = design(d / 'surround', fit, [('frame', 1, frame)])
    assert report['pass'] and report['flange_pass'] is True and report['rounded_opening_clearance_pass'] is True, report['failures']

    # known bad: a block inside the opening above the flange
    report = design(d / 'intruder', fit, [('frame', 1, frame), ('block', 2, solid(rr(4, 4, 1), 1, 3))])
    assert not report['pass'] and report['rounded_opening_clearance_pass'] is False, report
    assert any('inside the opening' in f for f in report['failures']), report['failures']
print('PASS: a plate with no opening passes with the opening checks not applicable; an exact surround passes; a block in the opening fails')
