"""Known-bad test for the flat-rim 'bleed' checked on the file: Graveyard v2's grass (printed 15 Oct
2026) was a rod whose colour claimed its whole footprint column on a 3.0 mm flat hill ('max' in the
design's own painter), so a green strip lay flush on the hill beside every blade. relief_checks.py
must fail that 3MF without check_parts ever running, and pass the same blade draped."""
import subprocess, sys, tempfile, zipfile
from pathlib import Path
import numpy as np
import manifold3d as m3
from relief_geometry import sweep, drape, footprint
from filament_project import union

hill = m3.Manifold.cube((30, 20, 3.0))
blade = sweep(np.c_[np.full(81, 15.), np.linspace(6, 14, 81)], 1.2, 1.2, 3.6, edge=1.0)
column = footprint(blade).extrude(20).translate((0, 0, -1))
claimed = union([blade, hill ^ column])                     # Graveyard v2 Painter 'max'
draped = drape(blade, 1.0, hill)


def write_3mf(path, parts):
    objs, items = [], []
    for k, (name, v) in enumerate(parts, 1):
        m = v.to_mesh64(); vs = np.asarray(m.vert_properties)[:, :3]; ts = np.asarray(m.tri_verts)
        verts = ''.join(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>' for x, y, z in vs)
        tris = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in ts)
        objs.append(f'<object id="{k}" name="{name}" type="model"><mesh><vertices>{verts}</vertices><triangles>{tris}</triangles></mesh></object>')
        items.append(f'<item objectid="{k}"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objs)}</resources><build>{"".join(items)}</build></model>')
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('3D/3dmodel.model', model)


def run(parts, *extra):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'part.3mf'; write_3mf(f, parts)
        return subprocess.run([sys.executable, Path(__file__).parent.parent / 'relief_checks.py', f, *extra], capture_output=True, text=True)


bad = run([('darkgreen', hill - column), ('green', claimed)])
assert bad.returncode == 1 and 'FAIL  flush_tops: 1' in bad.stdout, bad.stdout + bad.stderr
assert run([('darkgreen', hill - column), ('green', claimed)], '--allow-flush', 'green:darkgreen').returncode == 0   # a deliberate inlay opts out
good = run([('darkgreen', hill - footprint(draped).extrude(20).translate((0, 0, -1))), ('green', draped)])
assert good.returncode == 0 and 'PASS  flush_tops: 0' in good.stdout, good.stdout + good.stderr
print('PASS: claimed grass blade fails flush_tops on the file, allow-flush opts out, draped blade passes')
