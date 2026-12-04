"""Compare a model with the reference image it was drawn from, in millimetres.

  compare_reference.py ref.jpg part.stl --calib 306,464.5,2.72,2.46 \
      [--box top=-45,55,45,135] [--line -25,-67,-25,-76] [--slots 1.0] [--zoom] [--out dir]

--calib cx,cy,sx,sy maps model mm to image pixels: the model origin sits at pixel
(cx, cy) and there are sx pixels per mm across and sy per mm down (image y runs down,
model Y runs up). Find it once from features of known size and keep it in the build
script. sx != sy means the photo is stretched or seen at an angle; say which.

Writes, per --box (model mm x0,y0,x1,y1; default the whole part):
  overlay_<box>.png   red = iron in the reference only (missing or too thin),
                      blue = model only (invented or displaced), black = both;
                      grid every 10 mm, labelled in model mm
  zoom_<box>.png      (--zoom) the reference crop, contrast-stretched, 2 mm grid:
                      read element shapes, joins and widths from this, not a thumbnail
and prints reference area, model area and the two differences in mm2.

--line x0,y0,x1,y1  dark runs along the line in the reference and in the model, with
                    their lengths: rod widths when the line crosses a rod at right angles
--slots W           gaps narrower than W mm between parts of the model footprint. Long ones
                    (several mm2) are rods running too close; they print as hairline cracks:
                    move the rods to overlap by >= 0.5 mm or part by >= 1 mm. Small ones
                    (about 1-1.5 mm2) are the narrow V where rods meet at a shallow angle,
                    which is normal
--threshold T       luminance 0-255 splitting material from background (default: Otsu,
                    which lands on the mid-tone edge); --light if the material is the
                    lighter one
--z Z               model section height for the footprint (default 1.0)
"""
import argparse
import math
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage


def floats(s, n):
    v = [float(t) for t in s.split(',')]
    if len(v) != n:
        raise argparse.ArgumentTypeError(f'expected {n} comma-separated numbers: {s}')
    return v


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('reference')
ap.add_argument('model')
ap.add_argument('--calib', required=True, type=lambda s: floats(s, 4), help='cx,cy,sx,sy (see above)')
ap.add_argument('--box', action='append', default=[], help='name=x0,y0,x1,y1 in model mm (repeatable)')
ap.add_argument('--line', action='append', default=[], type=lambda s: floats(s, 4), help='x0,y0,x1,y1 in model mm')
ap.add_argument('--slots', type=float, help='report gaps narrower than this, mm')
ap.add_argument('--zoom', action='store_true', help='also save contrast-stretched reference crops')
ap.add_argument('--threshold', type=float)
ap.add_argument('--light', action='store_true', help='material is lighter than the background')
ap.add_argument('--z', type=float, default=1.0)
ap.add_argument('--px', type=float, default=10.0, help='output pixels per mm (default 10)')
ap.add_argument('--out', default='.', help='folder for the PNGs (default: current)')
a = ap.parse_args()

cx, cy, sx, sy = a.calib
gray = Image.open(a.reference).convert('L')
ref = np.asarray(gray, float)
if a.threshold is None:                                  # Otsu
    hist = np.bincount(ref.astype(int).ravel(), minlength=256).astype(float)
    w = np.cumsum(hist); m = np.cumsum(hist * np.arange(256))
    between = (m[-1] * w - m * w[-1]) ** 2 / np.maximum(w * (w[-1] - w), 1)
    a.threshold = float(np.argmax(between))
print(f'material: luminance {"above" if a.light else "below"} {a.threshold:.0f}')

mesh = trimesh.load(a.model, force='mesh', process=True)
solid = Manifold(Mesh(mesh.vertices.astype(np.float32), mesh.faces.astype(np.uint32)))
section = solid.slice(a.z).to_polygons()
lo, hi = mesh.bounds[0], mesh.bounds[1]
boxes = {'all': (lo[0] - 3, lo[1] - 3, hi[0] + 3, hi[1] + 3)}
for spec in a.box:
    name, v = spec.split('=')
    boxes[name] = floats(v, 4)
if a.box:
    del boxes['all']
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)


def to_px(x, y):
    return cx + np.asarray(x) * sx, cy - np.asarray(y) * sy


def reference_mask(X, Y):
    px, py = to_px(X, Y)
    lum = ndimage.map_coordinates(ref, [py, px], order=1, cval=255.0 if not a.light else 0.0)
    return lum > a.threshold if a.light else lum < a.threshold


def model_mask(x0, y0, x1, y1, P):
    W, H = int(round((x1 - x0) * P)), int(round((y1 - y0) * P))
    acc = np.zeros((H, W), bool)
    for poly in section:                                 # even-odd fill handles holes
        im = Image.new('1', (W, H), 0)
        ImageDraw.Draw(im).polygon([((x - x0) * P, (y1 - y) * P) for x, y in poly], fill=1)
        acc ^= np.asarray(im, bool)
    return acc


def grid(draw, x0, y0, x1, y1, P, step, color, label=True):
    for gx in range(math.ceil(x0 / step) * step, int(x1) + 1, step):
        X = (gx - x0) * P; draw.line([(X, 0), (X, (y1 - y0) * P)], fill=color)
        if label: draw.text((X + 2, 2), str(gx), fill=(0, 110, 0))
    for gy in range(math.ceil(y0 / step) * step, int(y1) + 1, step):
        Y = (y1 - gy) * P; draw.line([(0, Y), ((x1 - x0) * P, Y)], fill=color)
        if label: draw.text((2, Y + 2), str(gy), fill=(0, 110, 0))


for name, (x0, y0, x1, y1) in boxes.items():
    P = a.px
    W, H = int(round((x1 - x0) * P)), int(round((y1 - y0) * P))
    X, Y = np.meshgrid(x0 + (np.arange(W) + .5) / P, y1 - (np.arange(H) + .5) / P)
    r, m = reference_mask(X, Y), model_mask(x0, y0, x1, y1, P)
    img = np.full((H, W, 3), 245, np.uint8)
    img[r & ~m] = (220, 30, 30); img[m & ~r] = (40, 90, 230); img[r & m] = (20, 20, 20)
    im = Image.fromarray(img); grid(ImageDraw.Draw(im), x0, y0, x1, y1, P, 10, (200, 200, 200))
    im.save(out / f'overlay_{name}.png')
    mm2 = lambda b: b.sum() / P ** 2
    print(f'[{name}] reference {mm2(r):.0f} mm2, model {mm2(m):.0f} mm2, '
          f'reference only {mm2(r & ~m):.0f} mm2, model only {mm2(m & ~r):.0f} mm2  -> {out / f"overlay_{name}.png"}')
    if a.zoom:
        bx = to_px([x0, x1], [y1, y0])
        crop = gray.crop((int(bx[0][0]), int(bx[1][0]), int(math.ceil(bx[0][1])), int(math.ceil(bx[1][1]))))
        S = max(1, int(round(P * 1.2 / min(sx, sy))))
        crop = ImageOps.autocontrast(crop, cutoff=1).resize((crop.width * S, crop.height * S), Image.BICUBIC).convert('RGB')
        d = ImageDraw.Draw(crop)
        for gx in range(math.ceil(x0 / 2) * 2, int(x1) + 1, 2):
            px = (cx + gx * sx - int(bx[0][0])) * S
            d.line([(px, 0), (px, crop.height)], fill=(255, 0, 0) if gx % 10 == 0 else (255, 170, 170))
            if gx % 10 == 0: d.text((px + 2, 2), str(gx), fill=(255, 0, 0))
        for gy in range(math.ceil(y0 / 2) * 2, int(y1) + 1, 2):
            py = (cy - gy * sy - int(bx[1][0])) * S
            d.line([(0, py), (crop.width, py)], fill=(0, 0, 255) if gy % 10 == 0 else (170, 170, 255))
            if gy % 10 == 0: d.text((2, py + 2), str(gy), fill=(0, 0, 255))
        crop.save(out / f'zoom_{name}.png')


def runs(flags, pts):
    res, i = [], 0
    while i < len(flags):
        if flags[i]:
            j = i
            while j < len(flags) and flags[j]: j += 1
            p, q = pts[i], pts[j - 1]
            res.append(f'({p[0]:.1f},{p[1]:.1f})..({q[0]:.1f},{q[1]:.1f}) {math.hypot(*(q - p)):.1f}')
            i = j
        else:
            i += 1
    return res or ['none']


for x0, y0, x1, y1 in a.line:
    L = math.hypot(x1 - x0, y1 - y0); t = np.arange(0, L, .05) / L
    pts = np.c_[x0 + t * (x1 - x0), y0 + t * (y1 - y0)]
    bx0, by0, bx1, by1 = pts[:, 0].min() - 1, pts[:, 1].min() - 1, pts[:, 0].max() + 1, pts[:, 1].max() + 1
    m = model_mask(bx0, by0, bx1, by1, 20.0)
    ii = np.clip(((by1 - pts[:, 1]) * 20).astype(int), 0, m.shape[0] - 1), np.clip(((pts[:, 0] - bx0) * 20).astype(int), 0, m.shape[1] - 1)
    print(f'line ({x0},{y0})->({x1},{y1})')
    print('  reference:', ', '.join(runs(reference_mask(pts[:, 0], pts[:, 1]), pts)))
    print('  model:    ', ', '.join(runs(m[ii], pts)))

if a.slots:
    x0, y0, x1, y1 = lo[0] - 2, lo[1] - 2, hi[0] + 2, hi[1] + 2
    P = 10.0
    m = model_mask(x0, y0, x1, y1, P)
    rad = int(round(a.slots / 2 * P)); yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]
    slot = ndimage.binary_closing(m, structure=xx ** 2 + yy ** 2 <= rad * rad) & ~m
    lab, n = ndimage.label(slot)
    areas = ndimage.sum(slot, lab, range(1, n + 1)) / P ** 2 if n else []
    found = sorted(((ar, ndimage.center_of_mass(lab == i + 1)) for i, ar in enumerate(areas) if ar >= .3), key=lambda k: -k[0])
    print(f'slots narrower than {a.slots} mm (>= 0.3 mm2): {len(found)}, total {sum(f[0] for f in found):.1f} mm2')
    for ar, (r_, c_) in found[:15]:
        print(f'  {ar:5.1f} mm2 at ({x0 + c_ / P:.1f}, {y1 - r_ / P:.1f})')
