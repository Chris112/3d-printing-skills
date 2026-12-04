"""Native relief building blocks in millimetres: capped sweeps, domes, rounded rectangles and
curves sampled by length. Used by the Halloween v2 builds; see colour-relief-pipeline.md.

    from relief_geometry import STEP, segs, rr, cs, sample, cubic, cap, sweep, footprint, top_height, drape
    rail = sweep(sample(points), 4.0, 3.0, 4.2)            # half-round rod tapering 4 -> 3 mm, 4.2 tall
    opening = rr(120.6, 78.6, 6.3)                         # CrossSection with exact R6.3 corners
    stem = drape(sweep(path, 4.0, 3.0, 5.8), 1.0, wood)    # lies on the wood, rising 0.2 mm from it at its edge

Curves are cut into pieces of at most STEP mm and arcs within ARC_ERROR mm of the circle
(print-geometry.md, "Curve resolution"), so facets.py passes without a fixed count per curve.
"""
import math

import numpy as np
import trimesh
import manifold3d as m3
from scipy.interpolate import splprep, splev

from filament_project import man, union

STEP = .10
ARC_ERROR = .003


def segs(r):
    """Segments for a full circle of radius r: pieces <= STEP and chord error <= ARC_ERROR."""
    return max(math.ceil(2 * math.pi * r / STEP), math.ceil(math.pi / math.acos(1 - ARC_ERROR / r)), 32)


def rr(w, h, r):
    """Rounded rectangle centred on the origin, as a CrossSection."""
    return m3.CrossSection.square((w - 2 * r, h - 2 * r), True).offset(r, m3.JoinType.Round, 2, segs(r))


def cs(points):
    return m3.CrossSection([np.asarray(points)], m3.FillRule.EvenOdd)


def sample(points, closed=False):
    """C2 spline through the points, resampled every STEP mm along its length."""
    p = np.asarray(points, float); p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-8]]
    if closed:
        p = np.vstack([p, p[0]])
    tck, _ = splprep(p.T, s=0, k=min(3, len(p) - 1), per=closed)
    dense = np.array(splev(np.linspace(0, 1, 12000), tck)).T
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    s = np.linspace(0, d[-1], math.ceil(d[-1] / STEP) + 1)
    out = np.c_[np.interp(s, d, dense[:, 0]), np.interp(s, d, dense[:, 1])]
    return out[:-1] if closed else out


def cubic(p, a, b, q):
    """Cubic Bezier p-a-b-q flattened by its control-hull length."""
    n = math.ceil((np.linalg.norm(a - p) + np.linalg.norm(b - a) + np.linalg.norm(q - b)) / STEP) + 1
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t ** 2 * b + t ** 3 * q


def footprint(m):
    return m3.CrossSection(m.project().to_polygons(), m3.FillRule.Positive)


def top_height(solid, points):
    """Height of the solid's top surface above each (x, y) point (0 where there is nothing): vertical
    rays against its upward-facing triangles, bucketed on a grid of about one triangle per cell (vectorised, in bounded chunks).
    The solid is first split to edges of at most 1 mm (exact: flat faces stay flat): a domed fill's flat top is a fan of
    long slivers, and every (sliver, cell) pair under it times the points in that cell ran to tens of GB (Rudolph, Nov 2026)."""
    mesh = solid.refine_to_length(1.0).to_mesh64(); V = np.asarray(mesh.vert_properties)[:, :3]; T = V[np.asarray(mesh.tri_verts)]
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    T = T[area > 1e-12]; area = area[area > 1e-12]
    p = np.asarray(points, float); h = np.zeros(len(p))
    if not len(T):
        return h
    lo = T[:, :, :2].min(1); hi = T[:, :, :2].max(1); origin = lo.min(0)
    cell = float(np.clip(np.median((hi - lo).max(1)), .05, .5))   # about one triangle per cell: dense tops keep the pairs few
    i0 = np.floor((lo - origin) / cell).astype(int); i1 = np.floor((hi - origin) / cell).astype(int)
    nx = i1[:, 0].max() + 2
    # Every (triangle, cell) pair the triangle's bounding box covers, i-major then j within a triangle.
    wj = i1[:, 1] - i0[:, 1] + 1; counts = (i1[:, 0] - i0[:, 0] + 1) * wj
    tris = np.repeat(np.arange(len(T)), counts)
    offs = np.arange(counts.sum()) - np.repeat(np.cumsum(counts) - counts, counts)
    cells = (i0[tris, 0] + offs // wj[tris]) * nx + i0[tris, 1] + offs % wj[tris]
    order = np.argsort(cells, kind='stable'); cells, tris = cells[order], tris[order]
    q = np.floor((p - origin) / cell).astype(int); key = q[:, 0] * nx + q[:, 1]
    start_all = np.searchsorted(cells, key, 'left'); n_all = np.searchsorted(cells, key, 'right') - start_all
    # (point, triangle) pairs in chunks of about 4 million, so memory stays bounded however dense the points.
    bounds = np.searchsorted(np.cumsum(n_all), np.arange(4_000_000, int(n_all.sum()) + 4_000_000, 4_000_000), 'right')
    for k0, k1 in zip(np.r_[0, bounds[:-1]], np.minimum(bounds, len(p))):
        if k1 <= k0:
            continue
        start, n = start_all[k0:k1], n_all[k0:k1]
        pi = k0 + np.repeat(np.arange(k1 - k0), n); ti = tris[np.repeat(start, n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)]
        a, b, c = T[ti, 0], T[ti, 1], T[ti, 2]; x, y = p[pi, 0], p[pi, 1]
        w0 = ((b[:, 0] - x) * (c[:, 1] - y) - (b[:, 1] - y) * (c[:, 0] - x)) / area[ti]
        w1 = ((c[:, 0] - x) * (a[:, 1] - y) - (c[:, 1] - y) * (a[:, 0] - x)) / area[ti]; w2 = 1 - w0 - w1
        # A point on a shared edge must hit one of its triangles: allow rounding past the edge.
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6); z = w0 * a[:, 2] + w1 * b[:, 2] + w2 * c[:, 2]
        np.maximum.at(h, pi[inside], z[inside])
    return h


def drape(element, edge, beneath, lip=.2, step=.1):
    """Lay a relief element (a dome, cap or sweep standing on the bed) on the surface beneath it.

    The element keeps its own profile p (0 at its outline, 1 at its crest: (top - edge) / (height - edge))
    and its crest height, but rises from the surface it covers instead of from the bed:
        top = max(own top, b + lip + max(0, height - b - lip) * p),    b = top of `beneath` at that point.
    Draping only raises: where the element runs past what it lies on (off a frame's edge onto the bed)
    it keeps its own shape. So its whole footprint stands at least `lip` above what it covers: no groove cut into the neighbour
    round its low edge, and no rim of the neighbour's flat surface in the element's colour (which is what
    taking the higher of the two surfaces and colouring the whole footprint gives). Over a taller
    neighbour it becomes a `lip`-thick skin. Pass the element's own `edge` (the side-wall height given to
    dome, cap or sweep). Returns the element's full column from the bed; the caller removes `beneath`
    under footprint(result) so colours stay disjoint. Don't clip the result to the element's outline
    again: the walls coincide within 0.0001 mm and the intersection leaves collapsed slivers.
    See colour-relief-pipeline.md, "Layering".
    """
    foot = footprint(element); height = element.bounding_box()[5]
    # Points every `step` along the outline: on long straight edges the top's triangulation otherwise
    # fans into collinear slivers that simplify() collapses into zero-area faces.
    rings = []
    for ring in foot.to_polygons():
        q = np.vstack([ring, ring[:1]])
        rings.append(np.vstack([a + (b - a) * np.linspace(0, 1, max(1, math.ceil(np.linalg.norm(b - a) / step)), endpoint=False)[:, None]
                                for a, b in zip(q[:-1], q[1:])]))
    foot = m3.CrossSection(rings, m3.FillRule.Positive)
    x0, y0, x1, y1 = foot.bounds()
    box = m3.Manifold.cube((x1 - x0 + 2, y1 - y0 + 2, height + 30)).translate((x0 - 1, y0 - 1, -1))
    below = beneath ^ box

    def warp(v):
        xy = v[:, :2]
        p = np.clip((top_height(element, xy) - edge) / (height - edge), 0, 1) if height > edge else np.ones(len(v))
        b = top_height(below, xy); own = edge + (height - edge) * p if height > edge else np.full(len(v), height)
        return np.c_[xy, v[:, 2] * np.maximum(own, b + lip + np.maximum(0, height - b - lip) * p)]
    return foot.extrude(1).refine_to_length(step).warp_batch(warp).as_original().simplify(.0001)


def cap(radius, height, edge=1.):
    """Round end cap / dome: vertical edge `edge` mm, then a quarter ellipse to `height`."""
    theta = np.linspace(0, math.pi / 2, math.ceil(math.pi / 2 * max(radius, height - edge) / STEP) + 1)
    arc = np.c_[radius * np.cos(theta), edge + (height - edge) * np.sin(theta)]; arc[-1] = [0, height]
    profile = np.r_[[[0, 0], [radius, 0]], arc]
    return cs(profile).revolve(segs(radius))


def sweep(path, w0, w1, height, closed=False, edge=1.):
    """Half-round rod along path (bed at z 0), width w0 -> w1, round caps on an open path.
    Keep every bend radius >= 1.15 x half-width or the surface folds (print-geometry.md)."""
    p = np.asarray(path, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = d / d[-1]
    widths = w0 + (w1 - w0) * t
    tangent = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0) if closed else np.gradient(p, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]; normal = np.c_[-tangent[:, 1], tangent[:, 0]]
    n = math.ceil(math.pi * max(max(widths) / 2, height - edge) / STEP) + 1; theta = np.linspace(math.pi, 0, n)
    radius = widths / 2
    lateral = radius[:, None] * np.cos(theta); z = np.broadcast_to(edge + (height - edge) * np.sin(theta), (len(p), n))
    lateral = np.c_[lateral, radius, -radius]; z = np.c_[z, np.zeros((len(p), 2))]
    xy = p[:, None, :] + normal[:, None, :] * lateral[:, :, None]; vertices = np.dstack([xy, z]).reshape(-1, 3)
    k = n + 2; faces = []
    for i in range(len(p) if closed else len(p) - 1):
        j = (i + 1) % len(p)
        for a in range(k):
            b = (a + 1) % k; faces.extend([(i * k + a, j * k + a, j * k + b), (i * k + a, j * k + b, i * k + b)])
    if not closed:
        for i in [0, len(p) - 1]:
            center = len(vertices); vertices = np.vstack([vertices, vertices[i * k:(i + 1) * k].mean(0)])
            for a in range(k):
                faces.append((center, i * k + a, i * k + (a + 1) % k))
    mesh = trimesh.Trimesh(vertices, np.asarray(faces), process=False); mesh.fix_normals(multibody=True)
    result = man(mesh)
    if not closed:
        result = union([result, cap(w0 / 2, height, edge).translate((*p[0], 0)), cap(w1 / 2, height, edge).translate((*p[-1], 0))])
    return result.as_original().simplify(.0001)
