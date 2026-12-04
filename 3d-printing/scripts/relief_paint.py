"""Paint multi-colour relief as one bed-standing solid per colour (colour-relief-pipeline.md, "Layering").

    from relief_paint import Painter, dome, ellipse, stroke, spiral, qb, straight, densify, tf, rot
    art = Painter()
    art.fill('wood', outline, 5.0, radius=3, edge=1.0, mode='union', name='coffin')
    art.fill('yellow', CROSS, 5.8, 1.2, 1.0, mode='drape', name='cross')      # lies on the wood
    art.recess('brown', groove, depth=.4, floor=.6, name='grain')             # deliberate engraving
    parts = [(c, slot, solid) for c, solid in art.by_colour().items()]

Three ways an element can meet what was painted before it, and no other:
    'union'  it touches or overlaps a neighbour at its side: the higher surface wins and its colour
             follows it (the merged colour claims only the columns where it stands above the others)
    'drape'  it lies on another's surface: relief_geometry.drape lifts its whole outline at least
             0.2 mm off what it covers, crest unchanged, so there is no groove round its low edge and
             no flat rim of the neighbour in its colour (Vampire Coffin v2 'cover', 15 Oct 2026)
    'set'    it replaces everything under its footprint (a lining sunk below the wood, a carved face);
             the low domed edge then digs a groove into a taller neighbour, so use it only where the
             step down is the design. relief_checks.grooves flags the groove when it isn't allowed.
('max' is accepted as the old name of 'union'.)

Every call records a step (name, colour, mode, footprint, top) in Painter.steps; store them in
build.json so a failing check can name the element it sits in (relief_checks.attribute).
Values and formulas follow the Halloween v1 hlib.Art profiles so rebuilt designs match the accepted
v1 art: dome = edge + (height - edge) * quarter-circle(distance in from the edge / radius).
"""
import math

import numpy as np
import manifold3d as m3
from scipy.spatial import cKDTree

from relief_geometry import STEP, segs, cs, sweep, cap, footprint, top_height, drape
from filament_project import union

plan = footprint


def rot(p, deg):
    a = math.radians(deg)
    return np.asarray(p, float) @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]).T


def tf(p, dx, dy, deg=0.):
    return rot(p, deg) + (dx, dy)


def ellipse(cx, cy, rx, ry, deg=0.):
    t = np.linspace(0, 2 * math.pi, segs(max(rx, ry)), endpoint=False)
    return rot(np.c_[rx * np.cos(t), ry * np.sin(t)], deg) + (cx, cy)


def by_length(points, scale=1.):
    """Every piece of a sampled smooth curve is at most STEP long at print scale."""
    longest = np.linalg.norm(np.diff(points, axis=0), axis=1).max() * scale
    assert longest <= STEP + 1e-9, longest
    return points


def even(dense, scale=1.):
    """Resample a densely evaluated curve by arc length, keeping both ends."""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    s = np.linspace(0, d[-1], math.ceil(d[-1] * scale / STEP) + 1)
    return by_length(np.c_[np.interp(s, d, dense[:, 0]), np.interp(s, d, dense[:, 1])], scale)


def qb(p0, c, p1, scale=1.):
    """Quadratic Bezier sampled by length (a fixed count per curve leaves big curves faceted)."""
    p0, c, p1 = map(np.asarray, (p0, c, p1)); t = np.linspace(0, 1, 2000)[:, None]
    return even((1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t * t * p1, scale)


def straight(p0, p1):
    """A straight stroke's centreline, cut into pieces of at most STEP."""
    n = max(1, math.ceil(np.linalg.norm(np.subtract(p1, p0)) / STEP))
    return np.asarray(p0, float) + np.subtract(p1, p0) * np.linspace(0, 1, n + 1)[:, None]


def densify(p, closed=True):
    """Straight runs stay straight; only extra points are inserted so dome warps follow them."""
    p = np.asarray(p, float); q = np.vstack([p, p[:1]]) if closed else p; out = []
    for a, b in zip(q[:-1], q[1:]):
        n = max(1, math.ceil(np.linalg.norm(b - a) / STEP))
        out.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.vstack(out if closed else out + [q[-1:]])


def spiral(cx, cy, r0, r1, a0, turn):
    """Logarithmic spiral from radius r0 to r1 over `turn` degrees, sampled by length."""
    t = np.linspace(0, 1, 4000); a = np.radians(a0 + turn * t); r = r0 * (r1 / r0) ** t
    return even(np.c_[cx + r * np.cos(a), cy + r * np.sin(a)])


def stroke(points, w0, w1, height, edge):
    """Rod along a polyline: round-ended straight pieces, the width tapering along the whole length,
    so a bend (a knuckle) is a rounded corner, as a disc-swept rod."""
    p = np.asarray(points, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    w = w0 + (w1 - w0) * d / d[-1]
    return union([sweep(straight(p[i], p[i + 1]), w[i], w[i + 1], height, edge=edge) for i in range(len(p) - 1)])


def edge_distance(section):
    """Exact distance to the section's boundary (outer outlines and holes), as a vectorised function."""
    pieces = []
    for poly in section.to_polygons():
        for a, b in zip(poly, np.roll(poly, -1, axis=0)):
            n = max(1, math.ceil(np.linalg.norm(b - a) / .05)); t = np.linspace(0, 1, n + 1)[:, None]
            q = a + (b - a) * t; pieces.append(np.c_[q[:-1], q[1:]])
    s = np.vstack(pieces); A, B = s[:, :2], s[:, 2:]; tree = cKDTree((A + B) / 2)

    def distance(x, y):
        q = np.c_[x, y]; idx = tree.query(q, k=6)[1]; a, b = A[idx], B[idx]; v = b - a
        t = np.clip(np.einsum('nki,nki->nk', q[:, None] - a, v) / np.einsum('nki,nki->nk', v, v), 0, 1)
        return np.linalg.norm(q[:, None] - (a + t[..., None] * v), axis=2).min(1)
    return distance


def dome(foot, height, edge, radius):
    """Vertical side wall `edge` mm, then a quarter circle up to `height` over `radius` mm in from the outline."""
    if edge >= height:
        return foot.extrude(height)
    distance = edge_distance(foot); step = min(.25, max(.06, radius / 5))

    def warp(v):
        q = np.clip(distance(v[:, 0], v[:, 1]) / radius, 0, 1)
        return np.c_[v[:, :2], v[:, 2] * (edge + (height - edge) * np.sqrt(1 - (1 - q) ** 2))]
    return foot.extrude(1).refine_to_length(step).warp_batch(warp).as_original().simplify(.0001)


def _column(foot):
    return foot.extrude(20).translate((0, 0, -1))


class Painter:
    """Colour solids painted in order; each call resolves how the new element meets what is there."""

    def __init__(self):
        self.layers = []        # [(colour, Manifold)] in paint order
        self.steps = []         # one record per call, for build.json and defect attribution

    def _record(self, name, colour, mode, foot, solid):
        self.steps.append({'name': name or f'{colour} {len(self.steps) + 1}', 'colour': colour, 'mode': mode,
                           'footprint_mm2': round(foot.area(), 3), 'top_mm': round(solid.bounding_box()[5], 3),
                           'bounds_xyxy_mm': [round(float(b), 3) for b in foot.bounds()]})

    def put(self, colour, foot, solid, mode='set', edge=None, name=None):
        if mode == 'max':
            mode = 'union'
        if mode not in ('union', 'drape', 'set'):
            raise ValueError(f'layering mode {mode!r}: use union, drape or set (or recess())')
        if mode == 'drape' and self.layers:
            if edge is None:
                raise ValueError('drape needs the element\'s own edge height')
            # Lying on what is there: the element keeps its dome but rises from the surface beneath, so its
            # low edge neither digs a groove into a taller neighbour nor claims a flat rim of it in its
            # colour. The result stands on its own outline; clipping it to the stroke's outline again
            # (coincident walls) leaves collapsed slivers, so only the colours beneath are cut away.
            solid = drape(solid, edge, union([s for _, s in self.layers])); column = _column(plan(solid))
            self.layers = [(c, s - column) for c, s in self.layers] + [(colour, solid)]
            self._record(name, colour, mode, plan(solid), solid)
            return
        column = _column(foot)
        # Simplified meshes can stray 0.0001 mm past their footprint; clip so colours stay disjoint.
        if mode == 'set':
            self.layers = [(c, s - column) for c, s in self.layers]; solid = solid ^ column
        else:
            # union: the higher surface wins and its colour follows it. The merged colour claims only
            # the columns where it stands above other colours; the envelope is the union.
            others = [s for c, s in self.layers if c != colour]
            if others:
                column = _column(plan(solid - union(others)))
            claimed = [s ^ column for s in others]
            self.layers = [(c, s - column if c != colour else s) for c, s in self.layers]
            solid = union([solid ^ column] + claimed)
        self.layers.append((colour, solid))
        self._record(name, colour, mode, foot, solid)

    def fill(self, colour, shape, height, radius=1.5, edge=.6, mode='set', holes=(), name=None):
        """A domed fill of a closed outline (points or a CrossSection), minus any holes."""
        foot = shape if isinstance(shape, m3.CrossSection) else cs(densify(shape))
        for h in holes:
            foot = foot - cs(h)
        self.put(colour, foot, dome(foot, height, edge, radius), mode, edge, name)

    def rod(self, colour, path, width, height, width_end=None, edge=.5, mode='set', name=None):
        """Round-ended stroke domed across its width, tapering to width_end along a sampled path."""
        solid = sweep(by_length(np.asarray(path, float)), width, width if width_end is None else width_end, height, edge=edge)
        self.put(colour, plan(solid), solid, mode, edge, name)

    def dot(self, colour, x, y, rad, height, edge=.6, radius=None, mode='set', name=None):
        """A revolved cap (radius None or >= rad) or a domed disc with its own dome radius."""
        if radius is None or radius >= rad:
            solid = cap(rad, height, edge).translate((x, y, 0)); self.put(colour, plan(solid), solid, mode, edge, name)
        else:
            self.fill(colour, ellipse(x, y, rad, rad), height, radius, edge, mode, name=name)

    def clear(self, foot):
        """Bring what follows to the front: remove everything painted earlier under foot."""
        column = _column(foot); self.layers = [(c, s - column) for c, s in self.layers]

    def recess(self, colour, foot, depth, floor, name=None):
        """Sink whatever is under foot by depth (not below floor) and recolour it: a deliberate engraving."""
        x0, y0, x1, y1 = foot.bounds(); box = m3.Manifold.cube((x1 - x0 + 2, y1 - y0 + 2, 30)).translate((x0 - 1, y0 - 1, -1))
        below = union([s for _, s in self.layers]) ^ box; outside = (foot - plan(below)).area()
        assert outside < 1e-4, ('recess off the part', colour, outside)

        def warp(v):
            return np.c_[v[:, :2], v[:, 2] * np.maximum(top_height(below, v[:, :2]) - depth, floor)]
        solid = foot.extrude(1).refine_to_length(.1).warp_batch(warp).as_original().simplify(.0001)
        self.put(colour, foot, solid, 'set', None, name)
        self.steps[-1]['mode'] = 'recess'

    def by_colour(self, colours=None):
        """One solid per colour, in the given order (default: order of first use)."""
        if colours is None:
            colours = list(dict.fromkeys(c for c, _ in self.layers))
        return {c: union([s for k, s in self.layers if k == c]) for c in colours}
