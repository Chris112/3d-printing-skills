"""Behavioral checks for facets.py; run with the skill's run.py."""
import subprocess
import sys
import tempfile
from pathlib import Path
import zipfile
import trimesh

here = Path(__file__).parent.parent


def run(path):
    r = subprocess.run([sys.executable, str(here/'facets.py'), str(path), '--show', '0'], capture_output=True, text=True)
    return r.returncode, r.stdout.splitlines()[1:]


# Bambu's saved project: each part's mesh is centred on itself and placed by a component transform.
# A coarse 24-sided disc (faceted) and a 0.1 mm-sampled disc (smooth) sit side by side at different heights.
faceted = trimesh.creation.cylinder(radius=10, height=2, sections=24)
smooth = trimesh.creation.cylinder(radius=10, height=4, sections=629)
place = {'faceted': (0, 0, 1), 'smooth': (30, 0, 2)}
core = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
prod = 'http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
with tempfile.TemporaryDirectory() as directory:
    d = Path(directory)
    comps = ''
    with zipfile.ZipFile(d/'sliced.3mf', 'w') as z:
        for oid, (name, mesh) in enumerate([('faceted', faceted), ('smooth', smooth)], 1):
            v = ''.join(f'<vertex x="{x}" y="{y}" z="{w}"/>' for x, y, w in mesh.vertices)
            f = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
            z.writestr(f'3D/Objects/{name}.model', f'<model xmlns="{core}"><resources><object id="{oid}"><mesh><vertices>{v}</vertices><triangles>{f}</triangles></mesh></object></resources></model>')
            comps += f'<component p:path="/3D/Objects/{name}.model" objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {" ".join(map(str, place[name]))}"/>'
        z.writestr('3D/3dmodel.model', f'<model xmlns="{core}" xmlns:p="{prod}"><resources><object id="3"><components>{comps}</components></object></resources><build><item objectid="3" transform="1 0 0 0 1 0 0 0 1 100 100 0"/></build></model>')
    placed = trimesh.util.concatenate([m.copy().apply_translation(place[n]) for n, m in (('faceted', faceted), ('smooth', smooth))])
    placed.apply_translation([100, 100, 0])
    placed.export(d/'placed.stl')
    code3, lines3 = run(d/'sliced.3mf')
    codes, liness = run(d/'placed.stl')
    assert code3 == 1, 'the faceted disc must be found in the transformed 3MF'
    assert lines3 == liness, f'transformed 3MF must read as the placed geometry:\n{lines3}\n{liness}'
    assert any(l.strip().startswith('z   1.95:') and not l.endswith(' 0 facet kinks') for l in lines3), lines3
    assert any(l.strip().startswith('z   3.95:') and l.endswith(' 0 facet kinks') for l in lines3), 'the smooth disc must pass'
print('test_facets OK')
