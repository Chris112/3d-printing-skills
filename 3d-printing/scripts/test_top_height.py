"""top_height vectorised must equal the per-triangle loop it replaced, on a dome and on points along
shared edges; and be faster. A domed fill's flat top (a fan of long slivers) must stay within bounded memory."""
import time
import tracemalloc
import numpy as np
from relief_geometry import top_height, sweep, cap, rr
from relief_paint import dome
from filament_project import union


def loop_version(solid, points):
    mesh = solid.to_mesh64(); V = np.asarray(mesh.vert_properties)[:, :3]; T = V[np.asarray(mesh.tri_verts)]
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    T = T[area > 1e-12]; area = area[area > 1e-12]
    p = np.asarray(points, float); h = np.zeros(len(p))
    cell = .5; lo = T[:, :, :2].min(1); hi = T[:, :, :2].max(1); origin = lo.min(0)
    i0 = np.floor((lo - origin) / cell).astype(int); i1 = np.floor((hi - origin) / cell).astype(int)
    nx = i1[:, 0].max() + 2; cells = []; tris = []
    for t in range(len(T)):
        ii, jj = np.mgrid[i0[t, 0]:i1[t, 0] + 1, i0[t, 1]:i1[t, 1] + 1]; cells.append((ii * nx + jj).ravel()); tris.append(np.full(ii.size, t))
    cells = np.concatenate(cells); tris = np.concatenate(tris); order = np.argsort(cells, kind='stable'); cells, tris = cells[order], tris[order]
    q = np.floor((p - origin) / cell).astype(int); key = q[:, 0] * nx + q[:, 1]
    start = np.searchsorted(cells, key, 'left'); stop = np.searchsorted(cells, key, 'right'); n = stop - start
    pi = np.repeat(np.arange(len(p)), n); ti = tris[np.repeat(start, n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)]
    a, b, c = T[ti, 0], T[ti, 1], T[ti, 2]; x, y = p[pi, 0], p[pi, 1]
    w0 = ((b[:, 0] - x) * (c[:, 1] - y) - (b[:, 1] - y) * (c[:, 0] - x)) / area[ti]
    w1 = ((c[:, 0] - x) * (a[:, 1] - y) - (c[:, 1] - y) * (a[:, 0] - x)) / area[ti]; w2 = 1 - w0 - w1
    inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6); z = w0 * a[:, 2] + w1 * b[:, 2] + w2 * c[:, 2]
    np.maximum.at(h, pi[inside], z[inside])
    return h


solid = union([sweep(np.c_[np.linspace(0, 40, 401), 10 + 3 * np.sin(np.linspace(0, 6, 401))], 4.0, 2.5, 5.0), cap(6, 4, 1).translate((20, 10, 0))])
rng = np.random.default_rng(0); pts = np.c_[rng.uniform(-3, 45, 20000), rng.uniform(2, 18, 20000)]
mesh = solid.to_mesh64(); V = np.asarray(mesh.vert_properties)[:, :3]
pts = np.vstack([pts, V[:2000, :2], (V[:1000, :2] + V[1000:2000, :2]) / 2])   # vertices and edge midpoints
t0 = time.time(); new = top_height(solid, pts); t_new = time.time() - t0
t0 = time.time(); old = loop_version(solid, pts); t_old = time.time() - t0
assert np.allclose(new, old, rtol=0, atol=1e-9), np.abs(new - old).max()
assert new.max() > 4.9 and (new > 0).sum() > 1000
print(f'PASS: vectorised top_height identical to the loop ({len(mesh.tri_verts)} triangles, {len(pts)} points): {t_old:.2f}s -> {t_new:.2f}s')

# Known bad (Rudolph's head, Nov 2026): a dense dome sampled at drape's 0.1 mm refinement took over 12 GB.
from relief_geometry import cs
t = np.linspace(0, 2 * np.pi, 3000, endpoint=False)
plate = dome(cs(np.c_[22 * np.cos(t), 18 * np.sin(t)]), 5.0, 1.0, 5.0)
g = np.mgrid[-21:21:.05, -17:17:.05].reshape(2, -1).T
tracemalloc.start(); t0 = time.time(); h = top_height(plate, g); peak = tracemalloc.get_traced_memory()[1] / 1e9; tracemalloc.stop()
assert abs(h[np.argmin(np.linalg.norm(g, axis=1))] - 5.0) < 1e-6 and h.max() < 5 + 1e-6, (h.min(), h.max())
assert peak < 1.5, f'top_height on a dense dome peaked at {peak:.1f} GB'
print(f'PASS: dense dome ({plate.num_tri()} triangles), {len(g)} points: {time.time() - t0:.1f}s, peak {peak:.2f} GB')
