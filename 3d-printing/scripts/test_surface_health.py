"""Behavioral checks for exported surface health; run with the skill's run.sh."""
import tempfile
from pathlib import Path
import zipfile
import numpy as np
import trimesh
from surface_health import inspect, inverted_caps, load_parts, collapse_degenerate_edges

box = trimesh.creation.box((3, 4, 5))
assert inspect(box, axes='xyz')['pass']
inner = trimesh.creation.box((1, 2, 3)); inner.invert()
cavity = trimesh.util.concatenate([box, inner])
assert inspect(cavity, axes='xyz')['pass'], 'sealed cavity must remain valid'
overlap = box.copy(); overlap.apply_translation([1, 1, 1])
intersecting = trimesh.util.concatenate([box, overlap])
assert intersecting.is_watertight and intersecting.is_winding_consistent
assert not inspect(intersecting, axes='xyz')['pass'], 'watertight self-overlap must fail'
inside_out = box.copy(); inside_out.invert()
assert not inspect(inside_out, axes='xyz')['pass']
unit = trimesh.creation.box((3, 4, 1)); unit.apply_translation([0, 0, .5])
assert inverted_caps(unit) == 0
unit.invert(); assert inverted_caps(unit) > 0
collapsed = trimesh.Trimesh(box.vertices, np.vstack([box.faces, [0, 0, 0]]), process=False)
assert inspect(collapsed)['collapsed_triangles'] == 1
repaired = collapse_degenerate_edges(collapsed)
assert inspect(repaired, axes='xyz')['pass']
assert np.allclose(repaired.bounds, box.bounds) and np.isclose(repaired.volume, box.volume)
# An actual Bambu-style cross-file component followed by a build translation.
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory)/'transformed.3mf'
    core = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
    prod = 'http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
    vertices = ''.join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x,y,z in box.vertices)
    faces = ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in box.faces)
    root = f'<model xmlns="{core}" xmlns:p="{prod}"><resources><object id="2"><components><component p:path="/3D/Objects/part.model" objectid="1" transform="1 0 0 0 1 0 0 0 1 2 3 4"/></components></object></resources><build><item objectid="2" transform="1 0 0 0 1 0 0 0 1 10 20 30"/></build></model>'
    part = f'<model xmlns="{core}"><resources><object id="1"><mesh><vertices>{vertices}</vertices><triangles>{faces}</triangles></mesh></object></resources></model>'
    with zipfile.ZipFile(path,'w') as archive:
        archive.writestr('3D/3dmodel.model',root);archive.writestr('3D/Objects/part.model',part)
    meshes = load_parts(path)
    assert len(meshes) == 1 and np.allclose(meshes[0][1].centroid, [12,23,34])
    assert inspect(meshes[0][1], axes='xyz')['pass']
    stl = Path(directory)/'box.stl';box.export(stl)
    assert inspect(load_parts(stl)[0][1], axes='xyz')['pass']
# A collinear cap (every edge long, zero area: no short edge to collapse) bridging a split edge, as booleans leave along
# straight edges (Christmas house, Nov 2026): repaired by an edge flip, watertight, same volume.
cube = trimesh.creation.box((2, 2, 2)); F = cube.faces.tolist(); V = cube.vertices.tolist()
fi = next(i for i, f in enumerate(F) for j in range(3) if any(set((f[j], f[(j + 1) % 3])) == set((g[(k + 1) % 3], g[k])) and g is not f
                                                             for g in F for k in range(3)))
x, u, w = F[fi]; V.append(list((np.array(V[u]) + np.array(V[w])) / 2)); m = len(V) - 1
F[fi] = [x, u, m]; F.append([x, m, w]); F.append([u, w, m])
cap = trimesh.Trimesh(np.array(V), np.array(F), process=False)
assert cap.is_watertight and (cap.area_faces == 0).sum() == 1
fixed = collapse_degenerate_edges(cap)
assert fixed.is_watertight and fixed.is_winding_consistent and (fixed.area_faces == 0).sum() == 0 and abs(fixed.volume - 8) < 1e-9
print('PASS: valid solids, sealed cavity, watertight overlap, inverted solid/caps, collapsed triangle, collinear cap, 3MF transforms, STL reload')
