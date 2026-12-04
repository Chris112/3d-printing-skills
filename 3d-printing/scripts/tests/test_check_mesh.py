"""Behavioral check: check_mesh.py reads a transformed 3MF as its placed geometry; run with run.py."""
import subprocess, sys, tempfile, zipfile
from pathlib import Path
import trimesh

here = Path(__file__).parent.parent
core = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
prod = 'http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
box = trimesh.creation.box((10, 20, 4))  # centred on itself, as Bambu saves parts
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    v = ''.join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in box.vertices)
    f = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in box.faces)
    with zipfile.ZipFile(d/'p.3mf', 'w') as z:
        z.writestr('3D/Objects/o.model', f'<model xmlns="{core}"><resources><object id="1"><mesh><vertices>{v}</vertices><triangles>{f}</triangles></mesh></object></resources></model>')
        # Two instances of one part, 50 mm apart: raw coordinates would read as one 10 x 20 box.
        comps = ''.join(f'<component p:path="/3D/Objects/o.model" objectid="1" transform="1 0 0 0 1 0 0 0 1 {x} 0 2"/>' for x in (0, 50))
        z.writestr('3D/3dmodel.model', f'<model xmlns="{core}" xmlns:p="{prod}"><resources><object id="2"><components>{comps}</components></object></resources><build><item objectid="2" transform="1 0 0 0 1 0 0 0 1 100 100 0"/></build></model>')
    r = subprocess.run([sys.executable, str(here/'check_mesh.py'), str(d/'p.3mf')], capture_output=True, text=True)
    assert 'size [60.0, 20.0, 4.0]' in r.stdout, r.stdout + r.stderr
    assert 'solid bodies 2' in r.stdout, r.stdout
print('test_check_mesh OK')
