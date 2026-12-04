"""The defects the user has seen on printed relief, each a build-failing check on the top surface.

    python scripts/run.py relief_checks.py unsliced.3mf --json validation/exported_relief_checks.json \\
        [--allow-recess brown] [--build validation/build.json] [--res 0.1]

    from relief_checks import top_maps, grooves, colour_islands, hairline_gaps, attribute
    maps = top_maps([(name, manifold), ...])          # one frame, bed at z 0
    grooves(maps, ignore=('brown',))                  # a trench round an element's low edge (the 'set' cut)
    colour_islands(maps)                              # specks of one colour on another's top
    hairline_gaps(maps)                               # slots under 1 mm between elements, above the bed

Every check works on the same rasterised top surface: the height and the colour printed at each
pixel, from sections at every layer's mid-height, lowest first, as the slicer prints them. It returns
a list of clusters (area, position, size); a non-empty list is a failure unless the caller allowed it.
The flat-rim 'bleed' (a colour flush on a neighbour's flat top) is filament_project.flush_tops; main()
runs it on the file too (--allow-flush A:B for a deliberate flat inlay).

| Check | Seen on | Flags | Deliberate version |
|---|---|---|---|
| grooves | Halloween v2 (every print): the v1 'set' painter cut each element's low domed edge into the 5 mm wood | a valley narrower than `width` (2 mm) with a vertical cut face taller than `depth` (1.5 mm) on one side | engraving or a sunk band whose colour or element name is in `ignore`; a step wider than `width`; the sloped valley where two domes meet by union |
| colour_islands | raster colour leftovers (Haunted House posts) | a connected top region of one colour under `min_mm2` (1 mm2) | none: move or widen the element |
| hairline_gaps | thickened rods (Scrollwork); claw tips 0.6 mm from the next finger (Vampire Coffin) | slots narrower than `width` (1 mm) and larger than `min_mm2` (2 mm2): empty, or over a surface more than `drop` (2 mm) below both sides | V-tips where rods meet at a shallow angle stay under 2 mm2 |

A finding the user has seen and accepted is waived in `contract.json` (`"relief_checks": {"waive":
{"hairline_gaps": "reason"}}`): the check still runs and the hand-over records WAIVED with the
reason, so nothing is hidden, but the build is not blocked.

With --build, clusters are attributed to the Painter steps (relief_paint) recorded in build.json, so
the report names the element to fix (TraceCAD-style: localise the step, repair that step).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import manifold3d as m3
from PIL import Image, ImageDraw
from scipy import ndimage


def disk(r_px):
    n = int(np.ceil(r_px)); yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    return (xx * xx + yy * yy) <= r_px * r_px + 1e-9


def top_maps(parts, res=.1, layer=.2, pad=1.0, zmax=None):
    """parts: [(name, Manifold)]. Returns {'H': top height (0 = nothing), 'C': 1-based colour index of
    the top colour (0 = nothing), 'names', 'origin' (x0, y0 of pixel 0,0 centre), 'res'}."""
    names = [n for n, _ in parts]
    boxes = np.array([v.bounding_box() for _, v in parts])
    x0, y0 = boxes[:, :2].min(0) - pad; x1, y1 = boxes[:, 3:5].max(0) + pad
    if zmax is None:
        zmax = boxes[:, 5].max()
    nx, ny = int(np.ceil((x1 - x0) / res)) + 1, int(np.ceil((y1 - y0) / res)) + 1
    H = np.zeros((ny, nx)); C = np.zeros((ny, nx), np.int32)
    for z in np.arange(layer / 2, zmax, layer):
        for k, (_, v) in enumerate(parts, 1):
            polys = v.slice(float(z)).to_polygons()
            if not polys:
                continue
            im = Image.new('1', (nx, ny), 0); draw = ImageDraw.Draw(im); acc = None
            for poly in polys:   # even-odd: holes are their own rings
                layer_im = Image.new('1', (nx, ny), 0)
                ImageDraw.Draw(layer_im).polygon([((x - x0) / res, (y - y0) / res) for x, y in poly], fill=1)
                a = np.asarray(layer_im, bool); acc = a if acc is None else acc ^ a
            H[acc] = z; C[acc] = k
    return {'H': H, 'C': C, 'names': names, 'origin': (float(x0), float(y0)), 'res': res}


def _clusters(mask, maps, min_mm2, extra=None):
    res = maps['res']; x0, y0 = maps['origin']; lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    out = []
    for k in range(1, n + 1):
        yy, xx = np.nonzero(lab == k); area = len(yy) * res * res
        if area < min_mm2:
            continue
        c = {'area_mm2': round(float(area), 2), 'x_mm': [round(float(x0 + xx.min() * res), 2), round(float(x0 + xx.max() * res), 2)],
             'y_mm': [round(float(y0 + yy.min() * res), 2), round(float(y0 + yy.max() * res), 2)]}
        if extra:
            c.update(extra(yy, xx))
        out.append(c)
    return sorted(out, key=lambda c: -c['area_mm2'])


def _walls(H, C, depth):
    """Pixels at the foot of a cut face: a neighbour one pixel away, of another colour, stands `depth`
    or more higher. A dome's own edge rises steeply too, but within its own colour; a face cut into a
    neighbour ('set') is a step between two colours."""
    up = np.zeros(H.shape, bool)
    for axis, shift in [(0, 1), (0, -1), (1, 1), (1, -1)]:
        up |= ((np.roll(H, shift, axis) - H) >= depth) & (np.roll(C, shift, axis) != C)
    return up & (H > 0)


def grooves(maps, width=2.0, depth=1.5, min_mm2=0.5, ignore=()):
    """Valleys narrower than `width` mm in the top surface beside a cut face taller than `depth`: a
    step between two colours, which is what 'set' leaves when an element's low domed edge replaces a
    taller neighbour. Two kinds are reported: a trench (along an element's edge) and a sunk element
    (a colour whose top lies almost wholly in valleys: an engraving or carving). A dome's own steep
    rise is within one colour and never counts, so a narrow slot between two elements (the hairline
    check's business) and the sloped valley where two domes meet by union both pass. Clusters whose
    colour is in `ignore` (a deliberate engraving or sunk band) are dropped; `ignore` may also hold
    element names, which the CLI applies after attribute()."""
    H, C, res = maps['H'], maps['C'], maps['res']; names = maps['names']
    closed = ndimage.grey_closing(H, footprint=disk(width / 2 / res))
    valley = (H > 0) & (closed - H > depth)
    sunk = {k: float(((C == k) & valley).sum() / max((C == k).sum(), 1)) for k in range(1, len(names) + 1)}
    mask = valley & ndimage.binary_dilation(_walls(H, C, depth), iterations=2)
    found = _clusters(mask, maps, min_mm2, lambda yy, xx: {'depth_mm': round(float((closed - H)[yy, xx].max()), 2),
                                                           'colours': sorted({names[c - 1] for c in C[yy, xx] if c}),
                                                           'kind': 'sunk' if all(sunk[c] > .5 for c in set(C[yy, xx]) - {0}) else 'trench'})
    return [c for c in found if not set(c['colours']) & set(ignore)]


def colour_islands(maps, min_mm2=1.0, min_width=0.9):
    """Connected top regions of one colour smaller than `min_mm2`: specks the slicer prints as a
    dot of the wrong colour, or not at all. Also lists features narrower than `min_width` as 'thin'
    (information: they print as a single wall line)."""
    C, res = maps['C'], maps['res']; islands = []; thin = []
    for k, name in enumerate(maps['names'], 1):
        own = C == k
        if not own.any():
            continue
        islands += [dict(c, colour=name) for c in _clusters(own, maps, 0) if c['area_mm2'] < min_mm2]
        narrow = own & ~ndimage.binary_opening(own, structure=disk(min_width / 2 / res))
        thin += [dict(c, colour=name) for c in _clusters(narrow, maps, 0.1)]
    return {'islands': islands, 'thin': thin}


def hairline_gaps(maps, width=1.0, min_mm2=2.0, drop=2.0):
    """Slots narrower than `width` between elements, larger than `min_mm2`: empty ones (above the
    bed, where check_parts' first-layer test can't see them) and ones over a surface that lies more
    than `drop` below both sides (two elements nearly touching on a lid). The slicer walls each side
    and leaves a ragged crack (print-geometry.md, "Rods that touch")."""
    H, C, res = maps['H'], maps['res'], maps['res']; filled = H > 0; foot = disk(width / 2 / res)
    empty = ndimage.binary_closing(filled, structure=foot, border_value=0) & ~filled
    deep = filled & (ndimage.grey_closing(H, footprint=foot) - H > drop)
    return _clusters(empty | deep, maps, min_mm2, lambda yy, xx: {'empty': bool(empty[yy, xx].any()),
                                                                  'colours': sorted({maps['names'][c - 1] for c in maps['C'][yy, xx] if c})})


def attribute(clusters, steps, to_frame=None, margin=1.0):
    """Name the Painter steps (build.json 'steps') whose footprint bounds, grown by `margin` mm (a slot
    lies between elements), hold each cluster's centre and whose colour the cluster shows, smallest
    footprint first. to_frame maps (x, y) from the maps' frame into the steps' frame."""
    for c in clusters:
        x, y = np.mean(c['x_mm']), np.mean(c['y_mm'])
        if to_frame:
            x, y = to_frame(x, y)
        hits = [s for s in steps if s['bounds_xyxy_mm'][0] - margin <= x <= s['bounds_xyxy_mm'][2] + margin
                and s['bounds_xyxy_mm'][1] - margin <= y <= s['bounds_xyxy_mm'][3] + margin
                and (not c.get('colours') or s['colour'] in c['colours'])]
        c['elements'] = [s['name'] for s in sorted(hits, key=lambda s: s['footprint_mm2'])][:3]
    return clusters


def main():
    sys.path.insert(0, str(Path(__file__).parent))
    from surface_health import load_parts
    from filament_project import man, flush_tops
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file', type=Path)
    ap.add_argument('--json', type=Path)
    ap.add_argument('--build', type=Path, help='validation/build.json with Painter steps (and bed_center_xy_mm) for attribution')
    ap.add_argument('--allow-recess', nargs='*', default=[], help='colours or element names that are deliberate engravings or sunk bands')
    ap.add_argument('--allow-flush', nargs='*', default=[], metavar='A:B', help='colour pairs that are meant to be flush (a flat inlay)')
    ap.add_argument('--waive', nargs='*', default=[], metavar='CHECK=REASON', help='a known, accepted finding: reported as WAIVED, does not fail')
    ap.add_argument('--res', type=float, default=0.1)
    ap.add_argument('--groove-depth', type=float, default=1.5)
    ap.add_argument('--island-mm2', type=float, default=1.0)
    ap.add_argument('--gap-mm2', type=float, default=2.0)
    a = ap.parse_args()
    parts = [(n, man(m)) for n, m in load_parts(a.file)]
    maps = top_maps(parts, res=a.res)
    found = {'grooves': grooves(maps, depth=a.groove_depth, ignore=a.allow_recess),
             'colour_islands': colour_islands(maps, min_mm2=a.island_mm2),
             'hairline_gaps': hairline_gaps(maps, min_mm2=a.gap_mm2)}
    # The flat-rim 'bleed' on the file itself: check_parts runs it in the build, but a design with its
    # own painter (Graveyard v2's 'max' grass, printed 15 Oct 2026) never calls check_parts.
    allowed = {frozenset(f.split(':')) for f in a.allow_flush}
    found['flush_tops'] = [f for f in flush_tops([(n, i, v) for i, (n, v) in enumerate(parts)]) if frozenset(f['colours']) not in allowed]
    if a.build and a.build.exists():
        b = json.loads(a.build.read_text()); steps = b.get('steps', [])
        to_frame = None
        if 'bed_center_xy_mm' in b and b.get('frame', 'artwork') == 'artwork':   # Halloween family: artwork x = bed y - cy, artwork y = bed x - cx
            cx, cy = b['bed_center_xy_mm']; to_frame = lambda x, y: (y - cy, x - cx)
        for key in ('grooves', 'hairline_gaps'):
            attribute(found[key], steps, to_frame)
        attribute(found['colour_islands']['islands'], steps, to_frame)
        found['grooves'] = [c for c in found['grooves'] if not set(c['elements']) & set(a.allow_recess)]
    waived = dict(w.split('=', 1) for w in a.waive)
    failing = {k: v for k, v in {'grooves': found['grooves'], 'colour_islands': found['colour_islands']['islands'], 'hairline_gaps': found['hairline_gaps'],
                                 'flush_tops': found['flush_tops']}.items() if v}
    report = {'file': str(a.file), 'res_mm': a.res, **found, 'waived': {k: waived[k] for k in failing if k in waived},
              'pass': all(k in waived for k in failing)}
    if a.json:
        a.json.write_text(json.dumps(report, indent=1))
    def line(key, items, extra=''):
        status = 'PASS' if not items else 'WAIVED' if key in waived else 'FAIL'
        print(f"{status}  {key}: {len(items)}" + (f" {items[:3]}" if items else '') + (f" ({waived[key]})" if items and key in waived else '') + extra)
    line('grooves', found['grooves']); line('hairline_gaps', found['hairline_gaps']); line('flush_tops', found['flush_tops'])
    line('colour_islands', found['colour_islands']['islands'], f"; thin features (information): {len(found['colour_islands']['thin'])}")
    sys.exit(0 if report['pass'] else 1)


if __name__ == '__main__':
    main()
