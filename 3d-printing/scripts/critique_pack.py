"""Deterministic evidence pack for the print-critique skill: fixed pictures and measured checks of
a print against its reference and its previous version. Size, position, change and print-limit
questions are settled by numbers here, so the critic only judges appearance.

  bash scripts/run.sh critique_pack.py OUT --model new.3mf --reference ref.png --calib cx,cy,sx,sy \\
      --request request.txt --box top=x0,y0,x1,y1 [--box ...] [--previous old.3mf] [--rotate DEG] \\
      [--ref-empty empty_wall.png] [--ignore plate=x0,y0,x1,y1] [--critical opening=x0,y0,x1,y1] \\
      [--extra-reference crown=ref2.jpg]

Only --critical zones (where the part has to fit: the switch opening, a flange, mounting holes)
fail. A flag anywhere else is information: what differs and where, for the reviewer to judge.

Model: STL, or a 3MF (Bambu projects keep one part per filament; their colours come from the
project's filament list). Coordinates are the parts' own (a 3MF build plate offset is ignored),
turned by --rotate degrees about Z, bed at z 0. Boxes and --calib are in those mm: the model
point (x, y) sits at reference pixel (cx + x*sx, cy - y*sy).

The model is cut at every layer's mid-height, as a slicer does, and each 0.1 mm pixel gets the
height of its top layer and the colour printed there. Everything comes from that layer map, so a
surface wobble smaller than a layer can't show, and the same files always give the same pack:
  model_top.png, previous_top.png   colour + relief shading from the layer map, identical settings
  overlay_<box>.png   red = reference only, blue = model only, black = both; 10 mm grid; flags F#
  zoom_<box>.png      reference crop, contrast-stretched, 2 mm grid
  change_<box>.png    (--previous) magenta = height differs by a layer or more, orange = colour
  closeup_<box>.png   angled, smooth-shaded render at the box centre (Blender; --no-closeups skips)
  checks.json, checks.md   every flag with position and size, and PASS / FLAG per check
Differences narrower than --tolerance (0.5 mm) or smaller than --min-area (1 mm2) are not flags.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh64, OpType
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage

HERE = Path(__file__).parent
WALL = np.array([226, 220, 208], float)
GREY = (150, 150, 150)


def floats(s, n):
    v = [float(t) for t in s.split(',')]
    if len(v) != n:
        raise argparse.ArgumentTypeError(f'expected {n} numbers: {s}')
    return v


def rounded_box(s):
    name, _, v = s.partition('=')
    v = [float(t) for t in v.split(',')]
    if len(v) not in (4, 5):
        raise argparse.ArgumentTypeError(f'expected x0,y0,x1,y1[,r]: {s}')
    return name, v


def named(s, n):
    name, _, v = s.partition('=')
    return name, floats(v, n)


# ---------- loading ----------

def hex_rgb(h):
    h = h.lstrip('#')[:6]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load_3mf_bambu(path):
    """[(name, rgb, vertices, faces)] for a Bambu project (components -> parts -> extruder)."""
    z = zipfile.ZipFile(path)
    main = z.read('3D/3dmodel.model').decode()
    comps = re.findall(r'<component p:path="([^"]+)" objectid="(\d+)"[^>]*?(?:transform="([^"]+)")?\s*/>', main)
    if not comps:
        return None
    cfg = z.read('Metadata/model_settings.config').decode()
    parts = {pid: (nm, int(ex)) for pid, nm, ex in re.findall(
        r'<part id="(\d+)"[^>]*>\s*<metadata key="name" value="([^"]*)"/>.*?<metadata key="extruder" value="(\d+)"/>',
        cfg, re.S)}
    # modifier parts (a cylinder that sets 100 % infill) change slicer settings, not geometry
    modifiers = set(re.findall(r'<part id="(\d+)" subtype="(?:modifier_part|negative_part|support_blocker|support_enforcer)"', cfg))
    colours = json.loads(z.read('Metadata/project_settings.config')).get('filament_colour', [])
    files, out = {}, []
    for p, oid, tf in comps:
        key = p.lstrip('/')
        if oid in modifiers:
            continue
        if key not in files:
            files[key] = z.read(key).decode()
        body = re.search(rf'<object id="{oid}"[^>]*>(.*?)</object>', files[key], re.S).group(1)
        v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float)
        f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), np.int64)
        if tf:
            m = np.array(tf.split(), float).reshape(4, 3)      # 3MF: row vector [x y z 1] @ M
            v = v @ m[:3] + m[3]
        name, ex = parts.get(oid, (f'part{oid}', 1))
        rgb = hex_rgb(colours[ex - 1]) if 0 < ex <= len(colours) else GREY
        out.append((name, rgb, v, f))
    return out


def load_model(path, rotate, shift=(0, 0)):
    path = Path(path)
    parts = load_3mf_bambu(path) if path.suffix.lower() == '.3mf' else None
    if parts is None:
        loaded = trimesh.load(path, process=True)
        meshes = loaded.dump() if isinstance(loaded, trimesh.Scene) else [loaded]
        parts = [(f'part{i + 1}', GREY, m.vertices, m.faces) for i, m in enumerate(meshes)]
    t = math.radians(rotate)
    R = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    zmin = min(v[:, 2].min() for _, _, v, _ in parts)
    out = []
    for name, rgb, v, f in parts:
        v = np.c_[v[:, :2] @ R.T + shift, v[:, 2] - zmin]
        solid = Manifold(Mesh64(v.astype(np.float64), f.astype(np.uint64)))
        if solid.status().name != 'NoError':
            raise SystemExit(f'{path.name}: part {name} is not a closed solid ({solid.status().name})')
        out.append((name, rgb, v, f, solid))
    return out


# ---------- layer map ----------

class Grid:
    def __init__(self, x0, y0, x1, y1, P):
        self.x0, self.y0, self.x1, self.y1, self.P = x0, y0, x1, y1, P
        self.W, self.H = int(round((x1 - x0) * P)), int(round((y1 - y0) * P))

    def ij(self, x, y):                      # mm -> (column, row) as floats
        return (np.asarray(x) - self.x0) * self.P, (self.y1 - np.asarray(y)) * self.P

    def xy(self, i, j):                      # pixel centre -> mm
        return self.x0 + (i + .5) / self.P, self.y1 - (j + .5) / self.P

    def sub(self, box):                      # slices of this grid covering a box in mm
        i0, j0 = self.ij(box[0], box[3]); i1, j1 = self.ij(box[2], box[1])
        return slice(max(int(j0), 0), min(int(math.ceil(j1)), self.H)), slice(max(int(i0), 0), min(int(math.ceil(i1)), self.W))


def raster(polys, g):
    """Pixels whose centre is inside the rings (even-odd). The same region gives the same pixels however
    it is split into rings: a ring with a hole, a C-shape once something cuts it, or abutting pieces.
    (Filling each ring with PIL kept the pixels its outline touched, so a hole's edge and a cut ring's
    inner edge differed by a pixel, which read as a height change on every layer contour.)"""
    toggles = np.zeros((g.H, g.W + 1), np.int32)
    for ring in polys:
        u0, v0 = g.ij(ring[:, 0], ring[:, 1])
        u1, v1 = np.roll(u0, -1), np.roll(v0, -1)
        # each edge crosses the row centres j + 0.5 in [min v, max v)
        first = np.clip(np.ceil(np.minimum(v0, v1) - .5), 0, g.H).astype(int)
        stop = np.clip(np.ceil(np.maximum(v0, v1) - .5), 0, g.H).astype(int)
        n = np.maximum(stop - first, 0)
        if not n.any():
            continue
        e = np.repeat(np.arange(len(n)), n)
        j = first[e] + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        x = u0[e] + (j + .5 - v0[e]) / (v1[e] - v0[e]) * (u1[e] - u0[e])
        np.add.at(toggles, (j, np.clip(np.ceil(x - .5), 0, g.W).astype(int)), 1)   # first pixel centre past x
    return np.cumsum(toggles, axis=1)[:, :g.W] % 2 == 1


def layer_map(parts, g, step):
    """top[j,i] = number of steps of material there (0 = empty), cut at mid-step heights as a
    slicer does; col[j,i] = index of the part on top."""
    top = np.zeros((g.H, g.W), np.int16); col = np.full((g.H, g.W), -1, np.int16)
    zmax = max(v[:, 2].max() for _, _, v, _, _ in parts)
    for k in range(int(math.ceil(zmax / step))):
        z = (k + .5) * step
        sections = [solid.slice(z) for _, _, _, _, solid in parts]
        # height from the union: where two parts share an edge, neither part's own outline
        # claims the pixels on it, which would read as a hairline gap. Unite the 2D sections, not
        # the 3D parts: a 3D union of parts sharing long coincident walls (grooves engraved in
        # wood) dropped whole patches of the top layer (Vampire Coffin, 12 mm2 at z 4.9).
        union = CrossSection.batch_boolean(sections, OpType.Add)
        top[raster([np.asarray(r) for r in union.to_polygons()], g)] = k + 1
        for pi, section in enumerate(sections):
            col[raster([np.asarray(r) for r in section.to_polygons()], g)] = pi
    lost = (top > 0) & (col < 0)                         # edge pixels: nearest part's colour
    if lost.any():
        idx = ndimage.distance_transform_edt(col < 0, return_distances=False, return_indices=True)
        col[lost] = col[idx[0][lost], idx[1][lost]]
    col[top == 0] = -1
    return top, col


RENDER_STEP = 0.04     # picture only: fine enough that layer terraces don't read as rings


def render_top(parts, g):
    top, col = layer_map(parts, g, RENDER_STEP)
    h = ndimage.gaussian_filter(top * RENDER_STEP, 1.5)
    gy, gx = np.gradient(h, 1 / g.P)
    n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2)[..., None]
    light = np.array([-.5, .6, .9]); light /= np.linalg.norm(light)
    shade = np.clip(.92 + .6 * (n @ light - light[2]), .35, 1.2)   # flat tops at 92 %
    pal = np.array([p[1] for p in parts] + [GREY], float)
    img = np.where((top > 0)[..., None], pal[col] * shade[..., None], WALL)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


# ---------- measuring ----------

def disk(r):
    r = max(int(round(r)), 1); y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def blobs(mask, g, tol, min_area, zones=()):
    """components wider than tol (mm) and at least min_area (mm2): [(x, y, area, w, h, zone)].
    zone: the first (name, pixel mask) the component's own pixels touch. A bounding box is not
    enough: a frame ring's box covers the opening it surrounds."""
    m = ndimage.binary_opening(mask, disk(tol * g.P / 2)) if tol else mask
    lab, n = ndimage.label(m)
    out = []
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        area = (lab[sl] == k).sum() / g.P ** 2
        if area < min_area:
            continue
        jj, ii = np.nonzero(lab[sl] == k)
        x, y = g.xy(ii.mean() + sl[1].start, jj.mean() + sl[0].start)
        own = lab[sl] == k
        # a fit zone needs min_area of the flag inside it (an edge pixel touching it is not a fit
        # problem); '' (outside the requested-change areas) needs any pixel
        zone = next((name for name, zm in zones
                     if (own & zm[sl]).sum() / g.P ** 2 >= (min_area if name else 1e-9)), None)
        out.append((round(float(x), 1), round(float(y), 1), round(float(area), 1),
                    round((sl[1].stop - sl[1].start) / g.P, 1), round((sl[0].stop - sl[0].start) / g.P, 1), zone))
    return sorted(out, key=lambda b: -b[2])


def reference_mask(a, g, ref_rgb):
    cx, cy, sx, sy = a.calib
    X, Y = np.meshgrid(g.xy(np.arange(g.W), 0)[0], g.xy(0, np.arange(g.H))[1])
    px, py = cx + X * sx, cy - Y * sy
    sample = lambda im, ch, cval: ndimage.map_coordinates(im[..., ch], [py, px], order=1, cval=cval)
    if a.ref_empty:
        empty = np.asarray(Image.open(a.ref_empty).convert('RGB'), float)
        R = np.dstack([sample(ref_rgb, c, 0) for c in range(3)]); E = np.dstack([sample(empty, c, 0) for c in range(3)])
        ratio = R / np.maximum(E, 1); k = ratio.mean(axis=2)
        # a shadow is the empty scene evenly darkened; pale material shifts the colour instead
        shadow = (np.abs(ratio - k[..., None]).max(axis=2) < .05) & (k > .55) & (k < 1.02)
        return (np.abs(R - E).max(axis=2) > 12) & ~shadow
    lum = ref_rgb @ np.array([.299, .587, .114])
    thr = a.threshold
    if thr is None:                                       # Otsu
        hist = np.bincount(lum.astype(int).ravel(), minlength=256).astype(float)
        w = np.cumsum(hist); m = np.cumsum(hist * np.arange(256))
        thr = float(np.argmax((m[-1] * w - m * w[-1]) ** 2 / np.maximum(w * (w[-1] - w), 1)))
    v = ndimage.map_coordinates(lum, [py, px], order=1, cval=0 if a.light else 255)
    return v > thr if a.light else v < thr


# ---------- pictures ----------

def grid_lines(im, g, box, step, colour, label=True):
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    for gx in range(math.ceil(x0 / step) * step, int(x1) + 1, step):
        X = (gx - x0) * g.P; d.line([(X, 0), (X, im.height)], fill=colour)
        if label: d.text((X + 2, 2), str(gx), fill=(0, 110, 0))
    for gy in range(math.ceil(y0 / step) * step, int(y1) + 1, step):
        Y = (y1 - gy) * g.P; d.line([(0, Y), (im.width, Y)], fill=colour)
        if label: d.text((2, Y + 2), str(gy), fill=(0, 110, 0))


def mark(im, flags, box, g):
    d = ImageDraw.Draw(im)
    for f in flags:
        if box[0] <= f['x'] <= box[2] and box[1] <= f['y'] <= box[3]:
            X, Y = (f['x'] - box[0]) * g.P, (box[3] - f['y']) * g.P
            r = max(f['w'], f['h']) * g.P / 2 + 6
            c = (200, 0, 0) if f['level'] == 'critical' else (0, 150, 0)
            d.ellipse([X - r, Y - r, X + r, Y + r], outline=c, width=3)
            d.text((X + r + 2, Y - r), f['id'], fill=c)


def zoom(ref_img, a, box, g):
    cx, cy, sx, sy = a.calib
    x0, y0, x1, y1 = box
    l, t, r, b = cx + x0 * sx, cy - y1 * sy, cx + x1 * sx, cy - y0 * sy
    crop = ref_img.crop((int(l), int(t), int(math.ceil(r)), int(math.ceil(b))))
    S = max(1, int(round(g.P * 1.2 / min(sx, sy))))
    crop = ImageOps.autocontrast(crop, cutoff=1).resize((crop.width * S, crop.height * S), Image.BICUBIC)
    d = ImageDraw.Draw(crop)
    for gx in range(math.ceil(x0 / 2) * 2, int(x1) + 1, 2):
        X = (cx + gx * sx - int(l)) * S
        d.line([(X, 0), (X, crop.height)], fill=(255, 0, 0) if gx % 10 == 0 else (255, 170, 170))
    for gy in range(math.ceil(y0 / 2) * 2, int(y1) + 1, 2):
        Y = (cy - gy * sy - int(t)) * S
        d.line([(0, Y), (crop.width, Y)], fill=(0, 0, 255) if gy % 10 == 0 else (170, 170, 255))
    return crop


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out')
    ap.add_argument('--model', required=True)
    ap.add_argument('--reference', required=True)
    ap.add_argument('--calib', required=True, type=lambda s: floats(s, 4), help='cx,cy,sx,sy')
    ap.add_argument('--request', required=True, help="text file: this design's request (see print-critique)")
    ap.add_argument('--box', action='append', required=True, type=lambda s: named(s, 4), help='name=x0,y0,x1,y1 mm')
    ap.add_argument('--previous', help='the version the user last accepted (STL or 3MF)')
    ap.add_argument('--rotate', type=float, default=0, help='degrees about Z, applied to model and previous')
    ap.add_argument('--shift', type=lambda s: floats(s, 2), default=[0, 0],
                    help='dx,dy mm added after --rotate, so boxes and --calib can be in the design\'s own mm')
    ap.add_argument('--ignore', action='append', default=[], type=lambda s: named(s, 4),
                    help='name=x0,y0,x1,y1: no footprint flags here (a switch plate in the photo)')
    ap.add_argument('--critical', action='append', default=[], type=rounded_box,
                    help='name=x0,y0,x1,y1[,r]: fit-critical area (opening, flange, mounting), r = corner radius '
                         'for a rounded opening. A shape flag with at least --min-area inside fails; colour '
                         'changes never do. Every other flag is information for the reviewer')
    ap.add_argument('--changed', action='append', default=[], type=lambda s: named(s, 4),
                    help='name=x0,y0,x1,y1: an area the user asked to change this round. Flags wholly inside '
                         'are listed as requested changes (checked against request.txt), not as information')
    ap.add_argument('--extra-reference', action='append', default=[], help='name=path, copied as reference_<name>')
    ap.add_argument('--ref-empty', help='the reference scene without the part: material = pixels that differ')
    ap.add_argument('--threshold', type=float, help='reference luminance split (default Otsu)')
    ap.add_argument('--light', action='store_true', help='reference material is lighter than the background')
    ap.add_argument('--layer', type=float, default=0.2)
    ap.add_argument('--min-feature', type=float, default=0.8)
    ap.add_argument('--min-gap', type=float, default=1.0)
    ap.add_argument('--slicer-closes', type=float, default=0.35,
                    help='mm; narrower gaps print closed (checked in Bambu Studio G-code), so they are not flags')
    ap.add_argument('--tolerance', type=float, default=0.5, help='mm; narrower differences are not flags')
    ap.add_argument('--min-area', type=float, default=1.0, help='mm2; smaller differences are not flags')
    ap.add_argument('--px', type=float, default=10.0, help='pixels per mm (default 10)')
    ap.add_argument('--no-closeups', action='store_true')
    a = ap.parse_args()

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ref_img = Image.open(a.reference).convert('RGB')
    ref_rgb = np.asarray(ref_img, float)
    shutil.copy(a.reference, out / f'reference{Path(a.reference).suffix}')
    for spec in a.extra_reference:
        name, _, p = spec.partition('=')
        shutil.copy(p, out / f'reference_{name}{Path(p).suffix}')
    shutil.copy(a.request, out / 'request.txt')

    model = load_model(a.model, a.rotate, a.shift)
    prev = load_model(a.previous, a.rotate, a.shift) if a.previous else None
    allv = np.vstack([v for _, _, v, _, _ in model + (prev or [])])
    boxes = dict(a.box)
    lo = np.minimum(allv[:, :2].min(0), np.min([b[:2] for b in boxes.values()], 0))
    hi = np.maximum(allv[:, :2].max(0), np.max([b[2:] for b in boxes.values()], 0))
    g = Grid(math.floor(lo[0]) - 2, math.floor(lo[1]) - 2, math.ceil(hi[0]) + 2, math.ceil(hi[1]) + 2, a.px)

    top, col = layer_map(model, g, a.layer)
    model_img = render_top(model, g)
    model_img.save(out / 'model_top.png')
    foot = top > 0
    ref = reference_mask(a, g, ref_rgb)
    ignore = np.zeros_like(foot)
    for _, b in a.ignore:
        ignore[g.sub(b)] = True

    # calibration check: the shift that best lines the footprint up with the reference
    corr = np.fft.irfft2(np.fft.rfft2(ref & ~ignore) * np.conj(np.fft.rfft2(foot & ~ignore)), s=foot.shape)
    j, i = np.unravel_index(np.argmax(corr), corr.shape)
    di = (i + g.W // 2) % g.W - g.W // 2; dj = (j + g.H // 2) % g.H - g.H // 2
    shift = (round(di / g.P, 1), round(-dj / g.P, 1))          # model mm the reference sits away by
    cx, cy, sx, sy = a.calib
    calib_ok = math.hypot(*shift) <= a.tolerance
    suggest = f'{cx + shift[0] * sx:.1f},{cy - shift[1] * sy:.1f},{sx},{sy}'

    flags = []
    def box_mask(b):
        x0, y0, x1, y1 = b[:4]; r = b[4] if len(b) > 4 else 0
        jj, ii = np.mgrid[:g.H, :g.W]; x, y = g.xy(ii, jj)
        dx = np.maximum(np.maximum(x0 + r - x, x - (x1 - r)), 0); dy = np.maximum(np.maximum(y0 + r - y, y - (y1 - r)), 0)
        return (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1) & (dx * dx + dy * dy <= r * r)
    critical = [(n, box_mask(b)) for n, b in a.critical]
    outside_changed = ~np.any([box_mask(b) for _, b in a.changed], axis=0) if a.changed else np.ones_like(foot)
    zones = critical + [('', outside_changed)]   # '' = touches pixels outside every --changed area

    def find(mask, tol, fit=True):   # fit=False: colour changes can't decide whether the part fits
        return blobs(mask, g, tol, a.min_area, zones if fit else zones[len(critical):])

    def add(kind, found, **extra):
        for x, y, area, w, h, z in found:
            level = 'critical' if z else ('info' if z == '' else 'requested')
            flags.append(dict(id=f'F{len(flags) + 1}', kind=kind, x=x, y=y, area_mm2=area, w=w, h=h,
                              level=level, zone=z or '', **extra))

    add('missing (reference only)', find(ref & ~foot & ~ignore, a.tolerance))
    add('invented (model only)', find(foot & ~ref & ~ignore, a.tolerance))

    if prev:
        ptop, pcol = layer_map(prev, g, a.layer)
        render_top(prev, g).save(out / 'previous_top.png')
        pnames = [p[0] for p in prev]; names = [p[0] for p in model]
        same_colour = np.array([[names[i] == pnames[j] for j in range(len(pnames))] for i in range(len(names))])
        dh = np.abs(top.astype(int) - ptop) >= 1
        dc = (top > 0) & (ptop > 0) & ~same_colour[np.maximum(col, 0), np.maximum(pcol, 0)]
        add('changed height (vs previous)', find(dh, a.tolerance))
        # Reported wherever the top colour differs, also where the height changed too (a reshaped element that
        # changed colour was otherwise listed only as a height change, and the reviewer missed the colour).
        add('changed colour (vs previous)', find(dc, a.tolerance, fit=False))

    for pi, (name, *_rest) in enumerate(model):
        m = foot & (col == pi)
        thin = m & ~ndimage.binary_opening(m, disk(a.min_feature * g.P / 2))
        add(f'thinner than {a.min_feature} mm', find(thin, 0), colour=name)
    # a gap narrower than a printed line is closed by the slicer (Bat Moon: a 0.1-0.3 mm slit between
    # frame and flange printed as one joined band), so only gaps from --slicer-closes up are flags
    gaps = ndimage.binary_closing(foot, disk(a.min_gap * g.P / 2)) & ~ndimage.binary_closing(foot, disk(a.slicer_closes * g.P / 2))
    add(f'gap narrower than {a.min_gap} mm', find(gaps, 0))

    for name, b in boxes.items():
        sl = g.sub(b)
        ov = np.full(foot[sl].shape + (3,), 245, np.uint8)
        r, m = ref[sl], foot[sl]
        ov[r & ~m] = (220, 30, 30); ov[m & ~r] = (40, 90, 230); ov[r & m] = (20, 20, 20)
        im = Image.fromarray(ov); grid_lines(im, g, b, 10, (200, 200, 200)); mark(im, flags, b, g)
        im.save(out / f'overlay_{name}.png')
        zoom(ref_img, a, b, g).save(out / f'zoom_{name}.png')
        if prev:
            base = np.asarray(model_img.convert('L').convert('RGB'))[sl].copy()
            base = (base * .5 + 120).astype(np.uint8)
            base[dh[sl]] = (220, 0, 200); base[dc[sl] & ~dh[sl]] = (255, 140, 0)
            im = Image.fromarray(base); grid_lines(im, g, b, 10, (210, 210, 210), False); mark(im, flags, b, g)
            im.save(out / f'change_{name}.png')

    if not a.no_closeups:
        stl = out / '_closeup_model.stl'
        trimesh.util.concatenate([trimesh.Trimesh(v, f, process=False) for _, _, v, f, _ in model]).export(stl)
        views = [f'{n}={(b[0] + b[2]) / 2:.1f},{(b[1] + b[3]) / 2:.1f}' for n, b in boxes.items()]
        # Blender is called directly, not through blender.sh: from Windows Python, `bash` can resolve to WSL's launcher
        blender = os.environ.get('THREED_BLENDER') or shutil.which('blender') or next(
            iter(sorted(map(str, Path('C:/Program Files/Blender Foundation').glob('Blender*/blender.exe')), reverse=True)), None)
        if not blender:
            raise SystemExit('Blender not found. Install it (references/setup.md), set THREED_BLENDER, or pass --no-closeups.')
        subprocess.run([blender, '--background', '--factory-startup', '--python-exit-code', '1', '--python',
                        str(HERE / 'blender_closeups.py'), '--', str(stl), str(out)] + views, check=True, capture_output=True)
        for n in boxes:
            (out / f'cu_{n}.png').replace(out / f'closeup_{n}.png')
        stl.unlink()

    kinds = ['missing (reference only)', 'invented (model only)'] + (
        ['changed height (vs previous)', 'changed colour (vs previous)'] if prev else []) + [
        f'thinner than {a.min_feature} mm', f'gap narrower than {a.min_gap} mm']
    count = lambda k, lv: sum(f['kind'] == k and f['level'] == lv for f in flags)
    summary = {k: dict(critical=count(k, 'critical'), info=count(k, 'info'), requested=count(k, 'requested')) for k in kinds}
    fails = sum(s['critical'] for s in summary.values())
    report = dict(model=Path(a.model).name, previous=Path(a.previous).name if prev else None,
                  layer_mm=a.layer, tolerance_mm=a.tolerance, min_area_mm2=a.min_area,
                  parts=[p[0] for p in model], critical_zones=dict(a.critical), changed_areas=dict(a.changed),
                  frame=dict(rotate=a.rotate, shift=a.shift, calib=a.calib, x0=g.x0, y1=g.y1, px=g.P),
                  calibration=dict(ok=calib_ok, shift_mm=shift, suggested=suggest),
                  fit_critical='PASS' if fails == 0 else 'FAIL', summary=summary, flags=flags)
    (out / 'checks.json').write_text(json.dumps(report, indent=1))
    zones = ', '.join(n for n, _ in a.critical) or 'none named'
    warn = ('**WARNING: no fit-critical zones named, so nothing here can fail.** If the part has to fit '
            'something (a switch opening, a flange, a lid seat), rerun with --critical for it.')
    lines = [f'# Measured checks: {report["model"]}' + (f' vs previous {report["previous"]}' if prev else ''), '',
             *([warn, ''] if not a.critical else []),
             f'Layer map at {a.layer} mm layers, {1 / a.px:.1f} mm pixels. Differences narrower than '
             f'{a.tolerance} mm or smaller than {a.min_area} mm2 are not flags.', '',
             f'Fit-critical zones: {zones}. A flag there fails: it decides whether the part fits. '
             'Every other flag is information: it says what differs and where, and the reviewer '
             'decides whether it matters to how the design looks or prints.', '',
             '| Check | Fit-critical zones | Elsewhere (for the reviewer) |', '|---|---|---|']
    lines.append('| calibration (model lines up with reference) | ' + (
        'PASS' if calib_ok else f'FIX FIRST: reference sits {shift[0]}, {shift[1]} mm away; '
        f'rerun with --calib {suggest} before reading any footprint flag') + ' | |')
    lines += [f'| {k} | {"FAIL (" + str(s["critical"]) + ")" if s["critical"] else "PASS"} | '
              f'{str(s["info"]) + " flagged" if s["info"] else "none"} |' for k, s in summary.items()]
    if not prev:
        lines.append('| changed vs previous | not checked: no previous version given | |')
    head = ['| Flag | Kind | Centre x, y (mm) | Area mm2 | Size w x h (mm) | Colour | Zone |', '|---|---|---|---|---|---|---|']
    row = lambda f: (f'| {f["id"]} | {f["kind"]} | {f["x"]}, {f["y"]} | {f["area_mm2"]} | {f["w"]} x {f["h"]} '
                     f'| {f.get("colour", "")} | {f["zone"]} |')
    for title, lv in (('Fit-critical: must be fixed', 'critical'), ('Information for the reviewer', 'info'),
                      ('Inside the requested-change areas: check against request.txt, not the reference', 'requested')):
        if lv == 'requested' and not a.changed:
            continue
        sel = [f for f in flags if f['level'] == lv]
        lines += ['', f'## {title} ({len(sel)})', ''] + ((head + [row(f) for f in sel]) if sel else ['none'])
    info = sum(f['level'] == 'info' for f in flags)
    if info > 30:
        noisy = (f'**{info} information flags: too many to judge one by one.** Mark the areas the user asked '
                 'to change with --changed, or check --calib and --ignore, before dispatching the critic.')
        lines[2:2] = [noisy, '']
        print('WARNING:', noisy.replace('**', ''))
    (out / 'checks.md').write_text('\n'.join(lines) + '\n')
    if not a.critical:
        print('WARNING: no --critical zones named, so nothing can fail. Name the opening/flange/seat the part must fit.')
    print(f'fit-critical: {report["fit_critical"]} ({fails} flags); information: {info} flags; '
          f'requested-change areas: {sum(f["level"] == "requested" for f in flags)} flags; '
          f'calibration: {"PASS" if calib_ok else "FIX FIRST, --calib " + suggest} -> {out / "checks.md"}')


if __name__ == '__main__':
    main()
