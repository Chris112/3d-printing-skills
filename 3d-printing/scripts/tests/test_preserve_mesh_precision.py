"""Known-bad checks for preserve_mesh_precision.py; run with the skill's run.py."""
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import trimesh

from preserve_mesh_precision import restore

core = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
prod = 'http://schemas.microsoft.com/3dmanufacturing/production/2015/06'


def project(path, vertices, faces, digits=None, gcode=None):
    fmt = (lambda x: f'{x:.{digits}f}') if digits else (lambda x: format(float(x), '.17g'))
    v = ''.join(f'<vertex x="{fmt(x)}" y="{fmt(y)}" z="{fmt(z)}"/>' for x, y, z in vertices)
    f = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces)
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('3D/Objects/object_1.model', f'<model xmlns="{core}"><resources><object id="1"><mesh><vertices>{v}</vertices><triangles>{f}</triangles></mesh></object></resources></model>')
        z.writestr('3D/3dmodel.model', f'<model xmlns="{core}" xmlns:p="{prod}"><resources><object id="2"><components><component p:path="/3D/Objects/object_1.model" objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></components></object></resources><build><item objectid="2" transform="1 0 0 0 1 0 0 0 1 100 100 0"/></build></model>')
        if gcode:
            z.writestr('Metadata/plate_1.gcode', gcode)


def refuses(*args):
    try:
        restore(*args)
    except ValueError as e:
        return str(e)
    return None


mesh = trimesh.creation.icosphere(subdivisions=2, radius=7.123456789)
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    project(d / 'unsliced.3mf', mesh.vertices, mesh.faces)
    project(d / 'sliced.3mf', mesh.vertices, mesh.faces, digits=4, gcode='G1 X1 E1\n')      # slicer rounds to 4 decimals
    report = restore(d / 'unsliced.3mf', d / 'sliced.3mf', d / 'report.json')
    assert report['gcode_unchanged'] and report['parts'][0]['max_slicer_drift_mm'] < 1e-4, report
    project(d / 'reindexed.3mf', mesh.vertices, mesh.faces[::-1], digits=4, gcode='G1 X1 E1\n')
    assert 'indices' in (refuses(d / 'unsliced.3mf', d / 'reindexed.3mf', d / 'r.json') or ''), 'reindexed triangles must be refused'
    moved = mesh.vertices + [0.01, 0, 0]
    project(d / 'moved.3mf', moved, mesh.faces, digits=4, gcode='G1 X1 E1\n')
    assert 'positions' in (refuses(d / 'unsliced.3mf', d / 'moved.3mf', d / 'r.json') or ''), 'a 0.01 mm move must be refused'
    project(d / 'unsliced_only.3mf', mesh.vertices, mesh.faces, digits=4)
    assert refuses(d / 'unsliced.3mf', d / 'unsliced_only.3mf', d / 'r.json'), 'a file without G-code must be refused'
print('test_preserve_mesh_precision OK')
